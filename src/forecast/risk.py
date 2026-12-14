"""
Who is at risk? Compare the drift forecast with the protection zones.

For each zone in data/zones/zones.geojson:
  - share:          the share of particles that enter the zone at least once
                    within the forecast window (0 to 1). We use it as the probability.
  - first_arrival:  the earliest time any particle is inside the zone.

Also gives a confidence level (High / Medium / Low) with a one-line reason.
"""
import json
import os

import numpy as np
from shapely import contains_xy
from shapely.geometry import shape

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
ZONES_FILE = os.path.join(ROOT, "data", "zones", "zones.geojson")


def load_zones(path=ZONES_FILE):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return [dict(f["properties"], geometry=shape(f["geometry"])) for f in data["features"]]


def zone_risk(result, zones, hours):
    """
    One row per zone: {zone, zone_ar, group, share, n_particles, first_arrival, hours_to_arrival}.
    `result` comes from forecast.drift.forecast(): lon/lat are (particles x times).
    """
    lon, lat, times = result["lon"], result["lat"], result["times"]
    start = times[0]
    in_window = np.array([(t - start).total_seconds() <= hours * 3600 for t in times])
    lon, lat = lon[:, in_window], lat[:, in_window]
    tracked = ~np.isnan(lon)
    n = lon.shape[0]

    rows = []
    for z in zones:
        inside = np.zeros_like(tracked)
        inside[tracked] = contains_xy(z["geometry"], lon[tracked], lat[tracked])
        reached = inside.any(axis=1)  # particles that entered the zone at least once
        first = None
        if reached.any():
            first_step = np.argmax(inside.any(axis=0))  # first hour with any particle inside
            first = times[first_step]
        rows.append({
            "zone": z["name"], "zone_ar": z.get("name_ar", z["name"]), "group": z.get("group", ""),
            "short": z.get("short", z["name"]), "short_ar": z.get("short_ar", z.get("name_ar", z["name"])),
            "share": reached.sum() / n, "n_particles": int(reached.sum()),
            "first_arrival": first,
            "hours_to_arrival": None if first is None else round((first - start).total_seconds() / 3600, 1),
        })
    return rows


def any_zone_share(result, zones, hours):
    """Share of particles that reach at least one zone (the alert's overall probability)."""
    lon, lat, times = result["lon"], result["lat"], result["times"]
    start = times[0]
    keep = np.array([(t - start).total_seconds() <= hours * 3600 for t in times])
    lon, lat = lon[:, keep], lat[:, keep]
    tracked = ~np.isnan(lon)
    hit = np.zeros(lon.shape[0], bool)
    for z in zones:
        inside = np.zeros_like(tracked)
        inside[tracked] = contains_xy(z["geometry"], lon[tracked], lat[tracked])
        hit |= inside.any(axis=1)
    return hit.mean()


def pct(share):
    """A share as text: '<1%' when it is above zero but rounds to 0%."""
    return "<1%" if 0 < share < 0.005 else f"{share:.0%}"


LEVELS = ["Low", "Medium", "High"]


def confidence(wind_class, wind_only, confirmed_elsewhere=False):
    """
    Simple rules. Start at High and step down for each known weakness:
      - ERA5 wind 2 to 3 m/s ("low"):           -> Low  (radar is less reliable in light wind)
      - forecast without ocean currents:        -> at most Medium
      - slick not confirmed by another source:  -> at most Medium
    Returns (level, reason_en, reason_ar, plain_en, plain_ar):
      reason_*  short technical reason (for reviewers, risk.md and summary.json)
      plain_*   the same reason in everyday words (for the Telegram alert)
    """
    level = 2
    reasons_en, reasons_ar, plain_en, plain_ar = [], [], [], []
    if wind_class == "low":
        level = 0
        reasons_en.append("light wind (ERA5 2-3 m/s)")
        reasons_ar.append("رياح خفيفة (2-3 م/ث)")
        plain_en.append("the wind was weak, which makes the satellite less reliable")
        plain_ar.append("كانت الرياح ضعيفة، وهذا يجعل صور القمر الصناعي أقل دقة")
    if wind_only:
        level = min(level, 1)
        reasons_en.append("no ocean currents in the forecast")
        reasons_ar.append("التوقع بدون تيارات بحرية")
        plain_en.append("the forecast does not include sea currents")
        plain_ar.append("التوقع لا يشمل تيارات البحر")
    if not confirmed_elsewhere:
        level = min(level, 1)
        reasons_en.append("slick not yet confirmed by another source")
        reasons_ar.append("البقعة غير مؤكدة من مصدر آخر بعد")
        plain_en.append("nobody has confirmed the oil yet")
        plain_ar.append("لم يؤكد أحد وجود الزيت بعد")
    reason_en = ("Reason: " + "; ".join(reasons_en[:2]) + ".") if reasons_en else "Clear radar view with full forecast."
    reason_ar = ("السبب: " + "؛ ".join(reasons_ar[:2]) + ".") if reasons_ar else "رؤية رادارية واضحة وتوقع كامل."
    # Plain words: "A, and B" / "A، وB"
    plain_en = ", and ".join(plain_en[:2]) if plain_en else "the satellite view was clear and the forecast is complete"
    plain_ar = "، و".join(plain_ar[:2]) if plain_ar else "صورة القمر الصناعي واضحة والتوقع كامل"
    return LEVELS[level], reason_en, reason_ar, plain_en, plain_ar


def risk_table_markdown(rows_by_window):
    """
    The risk table as Markdown, one row per zone and one column pair per window.
    rows_by_window: {hours: zone_risk(...) rows}. Times are UAE time (UTC+4).
    """
    import datetime as dt
    uae = dt.timezone(dt.timedelta(hours=4))
    windows = sorted(rows_by_window)
    header = "| Zone | Group | " + " | ".join(f"Share within {h} h (particles)" for h in windows) + " | Earliest arrival (UAE time) | Hours after image |"
    lines = [header, "|" + "---|" * (len(windows) + 4)]
    longest = rows_by_window[windows[-1]]
    for k, r in enumerate(longest):
        shares = " | ".join(f"{pct(rows_by_window[h][k]['share'])} ({rows_by_window[h][k]['n_particles']})" for h in windows)
        if r["first_arrival"] is None:
            first = "not reached"
        elif r["hours_to_arrival"] == 0:
            first = "already at the image time"
        else:
            first = r["first_arrival"].astimezone(uae).strftime("%d %b %H:%M")
        after = f"{r['hours_to_arrival']:g}" if r["hours_to_arrival"] is not None else "–"
        lines.append(f"| {r['zone']} | {r['group']} | {shares} | {first} | {after} |")
    return "\n".join(lines)
