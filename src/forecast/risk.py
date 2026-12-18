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


def island_shores(result, zones, hours_list, named_islands):
    """
    Oil that strands on an ISLAND shore outside all our zones (the zones only cover
    our three Al Dhafra areas, not every island).

    A particle has stranded when OpenDrift stopped tracking it before the end of the run
    and its last position is on land in OpenDrift's own land mask. We then find the
    nearest coastline polygon (GSHHG, high resolution): if that is the mainland, or the
    stranding point is inside a zone, it is not counted here.

    Returns one row per island group, biggest first:
      {island, island_ar, share_<h>h for each window, n_particles, first_arrival, hours_to_arrival}
    Islands in named_islands get their name; all others are added up as "other small islands".
    """
    import cartopy.feature as cfeature
    from roaring_landmask import RoaringLandmask
    from shapely import STRtree, points
    from shapely.geometry import Point

    lon, lat, times = result["lon"], result["lat"], result["times"]
    n = lon.shape[0]
    last = np.array([np.where(~np.isnan(row))[0][-1] for row in lon])  # last tracked hour
    x = lon[np.arange(n), last].astype("f8")
    y = lat[np.arange(n), last].astype("f8")
    stranded = (last < lon.shape[1] - 1) & RoaringLandmask.new().contains_many(x, y)
    for z in zones:
        stranded &= ~contains_xy(z["geometry"], x, y)

    west, south, east, north = np.nanmin(lon), np.nanmin(lat), np.nanmax(lon), np.nanmax(lat)
    coast = list(cfeature.GSHHSFeature(scale="h").intersecting_geometries((west - 1, east + 1, south - 1, north + 1)))
    mainland = max(coast, key=lambda g: g.area)
    nearest = STRtree(coast).nearest(points(x, y))
    names = {}
    for name, info in named_islands.items():
        for k, g in enumerate(coast):
            if g.contains(Point(*info["inside_point"])):
                names[k] = (name, info["name_ar"])

    groups = {}
    for p in np.where(stranded)[0]:
        if coast[nearest[p]] is mainland:
            continue
        key = names.get(nearest[p], ("other small islands outside our zones", "جزر صغيرة أخرى خارج مناطقنا"))
        groups.setdefault(key, []).append(p)

    rows = []
    for (name, name_ar), members in groups.items():
        members = np.array(members)
        first = times[int(last[members].min())]
        row = {"island": name, "island_ar": name_ar, "n_particles": int(len(members)),
               "first_arrival": first, "hours_to_arrival": round((first - times[0]).total_seconds() / 3600, 1)}
        for h in hours_list:
            row[f"share_{h}h"] = float((last[members] <= h).sum() / n)  # output is hourly: index = hours
        rows.append(row)
    return sorted(rows, key=lambda r: -r["n_particles"])


def island_table_markdown(rows, hours_list):
    """The island rows as a Markdown table (UAE time)."""
    import datetime as dt
    uae = dt.timezone(dt.timedelta(hours=4))
    lines = ["| Island shore (outside our zones) | " + " | ".join(f"Share within {h} h" for h in hours_list)
             + " | Earliest stranding (UAE time) | Hours after image |",
             "|" + "---|" * (len(hours_list) + 3)]
    for r in rows:
        lines.append(f"| {r['island']} | " + " | ".join(pct(r[f'share_{h}h']) for h in hours_list)
                     + f" | {r['first_arrival'].astimezone(uae):%d %b %H:%M} | {r['hours_to_arrival']:g} |")
    return "\n".join(lines)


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
