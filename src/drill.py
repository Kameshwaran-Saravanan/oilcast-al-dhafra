"""
OilCast drill: a HYPOTHETICAL spill off Al Dhafra, to show what the system would do there.

    python src/run_core.py --drill al-dhafra            # run it and send the drill alert to Telegram
    python src/run_core.py --drill al-dhafra --dry-run  # run it, only print the alert

Our only real backtest is off Umm Al Quwain (21 Oct 2026). A drill answers the
question "what if the same slick appeared off Al Dhafra?":

1. Move:     take the real 21 Oct slick outline and move it, with the same shape and
             size in kilometres, so its centre sits on the drill spot from src/config.py
             (open sea off the Al Dhafra coast). Check that every part of it is at sea.
2. Forecast: the normal drift forecast (OpenDrift OpenOil, ERA5 wind + Open-Meteo
             currents, 2,000 particles, 96 h), using the REAL weather of the drill date.
3. Risk:     the normal risk check for every zone (48 / 72 / 96 h, first arrival).
4. Warn:     the normal version 3 alert, but its first line says it is a drill.

The slick itself is made up: nothing was seen at that place on that date.
Outputs go to evidence/drills/<name>/ (drift_map.png, risk.md, alert.txt,
summary.json, drill_slick.geojson). The README.md there is written by hand.
"""
import datetime as dt
import json
import math
import os

import numpy as np
from shapely.affinity import scale, translate
from shapely.geometry import mapping

from config import (ALERT_HOURS, FORECAST_HOURS, MAX_WIND_MS, NAMED_ISLANDS, RISK_WINDOWS_HOURS,
                    WIND_DROP_BELOW_MS)

ISLAND_ALERT_FROM = 0.01  # an island shore goes into the alert from 1% of the oil

ROOT = os.path.join(os.path.dirname(__file__), "..")


# ---------------------------------------------------------------------------
# Step 1: move the outline
# ---------------------------------------------------------------------------
def move_outline(outline, new_centre):
    """
    Move a polygon so its centre lands on new_centre (lon, lat), keeping its shape
    and size in kilometres. One degree of longitude is a little longer further
    south, so we squeeze the east-west extent by cos(old lat) / cos(new lat)
    (about 1% here) to keep the kilometres the same. No rotation, no other change.
    """
    old = outline.centroid
    moved = translate(outline, new_centre[0] - old.x, new_centre[1] - old.y)
    squeeze = math.cos(math.radians(old.y)) / math.cos(math.radians(new_centre[1]))
    return scale(moved, xfact=squeeze, yfact=1.0, origin=(new_centre[0], new_centre[1]))


def coast_geometries(box, margin=0.5):
    """Land polygons (GSHHG, high resolution, via cartopy) around a box."""
    import cartopy.feature as cfeature
    west, south, east, north = box
    return list(cfeature.GSHHSFeature(scale="h").intersecting_geometries(
        (west - margin, east + margin, south - margin, north + margin)))


def km(degrees, lat):
    """Rough degrees -> km at this latitude (good enough for distances to the coast)."""
    return degrees * 111.32 * math.cos(math.radians(lat))


def sea_check(outline):
    """
    Is the whole outline at sea? Two independent land maps:
      - OpenDrift's own land mask (roaring_landmask, GSHHG-based), on 2,000 points
        along the edge plus 2,000 points inside;
      - the GSHHG coastline polygons (all islands included): no overlap allowed.
    Also measures distances to the mainland coast and to the nearest island.
    """
    from roaring_landmask import RoaringLandmask

    from forecast.drift import particles_in

    land = RoaringLandmask.new()
    edge = [outline.exterior.interpolate(t, normalized=True) for t in np.linspace(0, 1, 2000)]
    inside_lon, inside_lat = particles_in(outline, 2000)
    lons = np.concatenate([[p.x for p in edge], inside_lon])
    lats = np.concatenate([[p.y for p in edge], inside_lat])
    points_on_land = int(land.contains_many(lons, lats).sum())

    coast = coast_geometries(outline.bounds)
    mainland = max(coast, key=lambda g: g.area)  # the Arabian Peninsula
    c = outline.centroid
    return {
        "points_checked": int(len(lons)),
        "points_on_land": points_on_land,
        "touches_gshhg_land": any(g.intersects(outline) for g in coast),
        "centre_to_mainland_km": round(km(mainland.boundary.distance(c), c.y), 1),
        "nearest_edge_to_mainland_km": round(km(mainland.distance(outline), c.y), 1),
        "nearest_edge_to_any_land_or_island_km": round(km(min(g.distance(outline) for g in coast), c.y), 1),
    }


def wind_at_start(centre, start):
    """Wind (m/s) at the drill centre at the start time, and where the number came from."""
    from detect import wind
    pad = 0.3
    grid = wind.wind_at(start, (centre[0] - pad, centre[1] - pad, centre[0] + pad, centre[1] + pad))
    return wind.speed_at_point(grid, *centre), grid[0]["source"]


# ---------------------------------------------------------------------------
def run_drill(name, drill, dry_run=False):
    from alerts.telegram_alert import build_caption, send_alert
    from detect.outline import area_km2, length_km
    from forecast.drift import forecast, load_outline, save_map, save_tracks
    from forecast.risk import (any_zone_share, confidence, island_shores, island_table_markdown, load_zones,
                               risk_table_markdown, zone_risk)
    from run_core import next_pass, wind_class

    out_dir = os.path.join(ROOT, drill["out_dir"])
    os.makedirs(out_dir, exist_ok=True)
    start = dt.datetime.fromisoformat(drill["start_utc"]).replace(tzinfo=dt.timezone.utc)

    print(f"DRILL '{name}': hypothetical spill, not a real event")
    print("1) Move the real slick outline")
    source_path = os.path.join(ROOT, drill["source_outline"])
    source, source_props = load_outline(source_path)
    moved = move_outline(source, drill["drill_centre"])
    check = sea_check(moved)
    print(f"   from {source.centroid.x:.3f}E {source.centroid.y:.3f}N to "
          f"{moved.centroid.x:.3f}E {moved.centroid.y:.3f}N")
    print(f"   area {area_km2(source):.1f} -> {area_km2(moved):.1f} km², "
          f"length {length_km(source):.1f} -> {length_km(moved):.1f} km")
    print(f"   land check: {check['points_on_land']} of {check['points_checked']} points on land, "
          f"touches GSHHG land: {check['touches_gshhg_land']}")
    print(f"   centre {check['centre_to_mainland_km']} km from the mainland coast; nearest edge "
          f"{check['nearest_edge_to_mainland_km']} km from the mainland, "
          f"{check['nearest_edge_to_any_land_or_island_km']} km from the nearest land or island")
    if check["points_on_land"] or check["touches_gshhg_land"]:
        raise SystemExit("The moved outline touches land. Pick another drill_centre in src/config.py.")

    speed, wind_source = wind_at_start(drill["drill_centre"], start)
    klass = wind_class(speed)
    print(f"   wind at the drill spot at {start:%d %b %Y %H:%M} UTC: {speed:.1f} m/s ({wind_source}), class {klass}")
    if klass == "drop":
        raise SystemExit(f"Wind {speed:.1f} m/s is outside {WIND_DROP_BELOW_MS:g}–{MAX_WIND_MS:g} m/s: "
                         "radar could not see a slick then. Pick another start_utc.")

    props = {
        "status": "HYPOTHETICAL DRILL SLICK - not a real detection",
        "drill": name,
        "moved_from": drill["source_outline"],
        "image_time_utc": start.strftime("%Y-%m-%dT%H:%M"),
        "wind_ms": round(speed, 1), "wind_source": wind_source, "wind_class": klass,
        "area_km2": round(area_km2(moved), 1), "length_km": round(length_km(moved), 1),
    }
    outline_path = os.path.join(out_dir, "drill_slick.geojson")
    geometry = json.loads(json.dumps(mapping(moved)), parse_float=lambda x: round(float(x), 5))
    with open(outline_path, "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "name": "HYPOTHETICAL drill slick (not real)",
                   "features": [{"type": "Feature", "properties": props, "geometry": geometry}]}, f, indent=1)
    print(f"   saved {os.path.relpath(outline_path)}")

    print(f"\n2) Forecast: {FORECAST_HOURS} h drift with the real weather from {start:%d %b %Y %H:%M} UTC")
    result = forecast(outline_path, start, FORECAST_HOURS)
    save_tracks(result, os.path.join(ROOT, "data", "forecasts", f"drill_{name}_tracks.npz"))

    print("\n3) Risk")
    zones = load_zones()
    by_window = {h: zone_risk(result, zones, h) for h in RISK_WINDOWS_HOURS}
    rows = by_window[ALERT_HOURS]
    probability = {h: any_zone_share(result, zones, h) for h in RISK_WINDOWS_HOURS}
    level, reason_en, reason_ar, plain_en, plain_ar = confidence(klass, result["wind_only"])
    table = risk_table_markdown(by_window)
    print(table)
    print(f"   any zone within {ALERT_HOURS} h: {probability[ALERT_HOURS]:.0%}   confidence: {level} ({reason_en})")
    islands = island_shores(result, zones, RISK_WINDOWS_HOURS, NAMED_ISLANDS)
    island_table = island_table_markdown(islands, RISK_WINDOWS_HOURS) if islands else "No oil strands on island shores outside our zones."
    print(island_table)

    keep = [k for k, t in enumerate(result["times"]) if (t - result["times"][0]).total_seconds() <= ALERT_HOURS * 3600]
    shown = dict(result, times=[result["times"][k] for k in keep], lon=result["lon"][:, keep], lat=result["lat"][:, keep])
    map_path = os.path.join(out_dir, "drift_map.png")
    save_map(shown, zones, map_path,
             f"DRILL – hypothetical spill off Al Dhafra (not real): {ALERT_HOURS} h oil drift forecast\n"
             f"real weather of {start:%d %b %Y}, slick outline copied from 21 Oct 2026 off Umm Al Quwain",
             rows, banner="DRILL – HYPOTHETICAL SPILL, NOT A REAL EVENT", slick_label="hypothetical drill slick",
             legend_below=True, land="opendrift",
             labels=[(f"{i['island']} (not a zone)\n{pct_text(i[f'share_{ALERT_HOURS}h'])} of oil strands on its shore",
                      NAMED_ISLANDS[i["island"]]["inside_point"], NAMED_ISLANDS[i["island"]]["label_at"])
                     for i in islands if i["island"] in NAMED_ISLANDS])
    print(f"   saved {os.path.relpath(map_path)}")

    print("\n4) Warn (drill)")
    c = moved.centroid
    alert = {
        "icon": drill["icon"], "label": drill["label"], "label_ar": drill["label_ar"], "start": result["times"][0],
        "length_km": props["length_km"], "km_off": check["centre_to_mainland_km"],
        "coast_en": drill["nearest_coast_en"], "coast_ar": drill["nearest_coast_ar"],
        "zones": [{"name": r["zone"], "name_ar": r["zone_ar"], "share": r["share"], "first_arrival": r["first_arrival"]}
                  for r in rows if r["share"] > 0],
        "confidence": level, "plain_en": plain_en, "plain_ar": plain_ar, "hours": ALERT_HOURS,
        "next_pass": next_pass(moved, result["times"][0]),
        "islands": [{"name": i["island"], "name_ar": i["island_ar"], "share": i[f"share_{ALERT_HOURS}h"],
                     "first_arrival": i["first_arrival"]}
                    for i in islands if i["island"] in NAMED_ISLANDS and i[f"share_{ALERT_HOURS}h"] >= ISLAND_ALERT_FROM],
    }
    caption = build_caption(alert)
    with open(os.path.join(out_dir, "alert.txt"), "w", encoding="utf-8") as f:
        f.write(caption + "\n")
    alert_id = f"drill-{name}-sent-{dt.datetime.now(dt.timezone.utc):%Y%m%dT%H%MZ}"
    sent = send_alert(alert, map_path, alert_id, dry_run=dry_run)

    uae = dt.timezone(dt.timedelta(hours=4))
    summary = {
        "DRILL": "HYPOTHETICAL spill, not a real event. The slick outline is a real one from another place and date, moved here.",
        "drill": name,
        "moved_outline": {
            "from_file": drill["source_outline"],
            "from_centre_lon_lat": [round(source.centroid.x, 4), round(source.centroid.y, 4)],
            "from_detected_utc": source_props.get("image_time_utc"),
            "to_centre_lon_lat": [round(c.x, 4), round(c.y, 4)],
            "shift_km_east": round(km(c.x - source.centroid.x, (c.y + source.centroid.y) / 2), 1),
            "shift_km_north": round((c.y - source.centroid.y) * 111.32, 1),
            "area_km2_before_after": [round(area_km2(source), 1), round(area_km2(moved), 1)],
            "length_km_before_after": [round(length_km(source), 1), round(length_km(moved), 1)],
            "rotation": "none",
        },
        "sea_check": check,
        "met_start_utc": start.isoformat(),
        "met_start_note": "time of the real Sentinel-1C pass over the area on 4 Dec 2026; real weather from then on",
        "wind_at_start": {"ms": round(speed, 1), "source": wind_source, "class": klass},
        "model": result["model"], "forcing": result["forcing"], "wind_only": result["wind_only"],
        "forecast_hours": FORECAST_HOURS, "alert_hours": ALERT_HOURS,
        "share_any_zone": {f"{h}h": round(float(p), 3) for h, p in probability.items()},
        "zones": {
            r["zone"]: {
                **{f"share_{h}h": round(float(by_window[h][k]["share"]), 3) for h in RISK_WINDOWS_HOURS},
                "first_arrival_uae": r["first_arrival"].astimezone(uae).strftime("%Y-%m-%d %H:%M") if r["first_arrival"] else None,
                "hours_to_arrival": r["hours_to_arrival"],
            } for k, r in enumerate(by_window[RISK_WINDOWS_HOURS[-1]])
        },
        "island_shores_outside_zones": {
            i["island"]: {
                **{f"share_{h}h": round(i[f"share_{h}h"], 3) for h in RISK_WINDOWS_HOURS},
                "first_stranding_uae": i["first_arrival"].astimezone(uae).strftime("%Y-%m-%d %H:%M"),
                "hours_to_arrival": i["hours_to_arrival"],
            } for i in islands
        },
        "map_land": "OpenDrift's own land mask (roaring_landmask), the same land the particles strand on",
        "confidence": level, "reason": reason_en,
        "next_pass_utc": alert["next_pass"].isoformat() if alert["next_pass"] else None,
        "alert_id": alert_id, "alert_sent": sent,
    }
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=1, ensure_ascii=False)
    with open(os.path.join(out_dir, "risk.md"), "w", encoding="utf-8") as f:
        f.write(f"# Risk table: DRILL – hypothetical spill off Al Dhafra (not a real event)\n\n"
                f"The slick is the real 21 Oct 2026 outline from off Umm Al Quwain, moved to "
                f"{c.x:.2f}°E {c.y:.2f}°N. The weather is real: {start:%d %b %Y %H:%M} UTC onwards.\n\n"
                f"Model: {result['model']}. Forcing: {result['forcing']}.\n\n{table}\n\n"
                f"Share of oil reaching any zone: "
                + ", ".join(f"{pct_text(probability[h])} within {h} h" for h in RISK_WINDOWS_HOURS)
                + f". The alert uses {ALERT_HOURS} h.\n\n"
                f"## Island shores outside our zones\n\nOil that strands on an island shore that is not in any zone "
                f"(OpenDrift stopped the particle on land in its own land mask; the island is the nearest GSHHG "
                f"coastline polygon).\n\n{island_table}\n\n"
                f"Confidence: {level}. {reason_en}\n\n"
                f"Times are UAE time (UTC+4). Zones are approximate boxes drawn by eye.\n")
    print(f"\nDone. Results in {os.path.relpath(out_dir)}/")


def pct_text(share):
    from forecast.risk import pct
    return pct(share)
