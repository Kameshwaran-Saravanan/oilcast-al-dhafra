"""
OilCast working core: one past event, end to end.

    python src/run_core.py --event 2026-10-21            # run everything, send the Telegram alert
    python src/run_core.py --event 2026-10-21 --dry-run  # run everything, only print the alert

Steps:
1. Spot:     find dark patches in the Sentinel-1 pass of that day (lagoon mask),
             take the biggest one in the event's search box, check the sea
             around it (calm-sea check) and the ERA5 wind at it, and save the
             outline to data/detections/<date>.geojson
2. Forecast: drift the oil for FORECAST_HOURS (96 h) with OpenDrift (OpenOil),
             wind from ERA5 and ocean currents (Copernicus Marine or Open-Meteo marine)
3. Risk:     share of oil reaching each zone within 48, 72 and 96 h, and the
             earliest arrival; the alert uses ALERT_HOURS (72 h)
4. Warn:     map + English/Arabic Telegram alert with Confirm / False alarm buttons

Outputs for the event go to evidence/backtests/<date>/.
"""
import argparse
import datetime as dt
import json
import os
import sys

from dotenv import load_dotenv

sys.path.insert(0, os.path.dirname(__file__))
from config import (ALERT_HOURS, CALM_SEA_DB, CALM_SEA_RADIUS_M, EVENTS, FORECAST_HOURS, MAX_WIND_MS,
                    MIN_WIND_MS, RISK_WINDOWS_HOURS, WIND_DROP_BELOW_MS)  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")


def wind_class(speed):
    """'drop', 'low' or 'normal', following the limits in src/config.py."""
    if speed < WIND_DROP_BELOW_MS or speed > MAX_WIND_MS:
        return "drop"
    return "low" if speed < MIN_WIND_MS else "normal"


def km_to_coast(point, box):
    """Rough distance (km) from a point to the nearest coastline (GSHHG, via cartopy)."""
    import math

    import cartopy.feature as cfeature
    west, south, east, north = box
    coast = list(cfeature.GSHHSFeature(scale="h").intersecting_geometries((west - 0.5, east + 0.5, south - 0.5, north + 0.5)))
    degrees = min(g.boundary.distance(point) for g in coast)
    return degrees * 111.32 * math.cos(math.radians(point.y))  # roughly: 1° ≈ 100 km here


# ---------------------------------------------------------------------------
def step_detect(date, event, outline_path):
    import ee

    from detect import wind
    from detect.detector import detect_pass, find_images, list_passes
    from detect.outline import main_slick, save_outline

    ee.Initialize(project=os.getenv("EE_PROJECT"))
    scene = ee.Geometry.Rectangle(list(event["scene_box"]))
    day = dt.date.fromisoformat(date)
    images = find_images(scene, str(day), str(day + dt.timedelta(days=1)))
    passes = [p for p in list_passes(images, scene) if p["covered"] >= 0.95]
    if not passes:
        sys.exit(f"No Sentinel-1 pass covers the scene on {date}.")
    one_pass = passes[0]
    print(f"   pass: {one_pass['date']} {one_pass['time']} UTC, {one_pass['satellite']}")

    r = detect_pass(images, one_pass, event["scene_box"], areas=False)

    # The main slick: the biggest dark patch (after the lagoon mask) in the search box
    slick = main_slick(r["after_lagoons"], event["slick_search_box"])
    if slick is None:
        sys.exit("No dark patch found in the search box: no alert.")
    slick_ee = ee.Geometry(json.loads(json.dumps(slick.__geo_interface__)))

    # Calm-sea check for this patch: median brightness of the open sea in a ring
    # CALM_SEA_RADIUS_M wide around it, leaving out all dark patches
    ring = slick_ee.buffer(CALM_SEA_RADIUS_M).difference(slick_ee, 10)
    sea_around = r["db"].updateMask(r["open_sea"]).updateMask(r["after_lagoons"].unmask(0).Not())
    background = sea_around.reduceRegion(ee.Reducer.median(), ring, 100, maxPixels=1e9).get("VV_dB").getInfo()
    if background is None or background < CALM_SEA_DB:
        sys.exit(f"The sea around the patch is calm ({background} dB < {CALM_SEA_DB} dB): dark patch unreliable, no alert.")

    # ERA5 wind judges the whole patch, using the wind at its centre
    centre = slick.centroid
    speed = wind.speed_at_point(r["wind_grid"], centre.x, centre.y)
    klass = wind_class(speed)
    if klass == "drop":
        sys.exit(f"ERA5 wind at the slick is {speed:.1f} m/s, outside {WIND_DROP_BELOW_MS:g} to {MAX_WIND_MS:g}: no alert.")

    props = save_outline(slick, outline_path, {
        "date": date,
        "image_time_utc": r["when"].strftime("%Y-%m-%dT%H:%M"),
        "satellite": one_pass["satellite"],
        "rules": "lagoon mask; calm-sea check on a 4 km ring around the patch; ERA5 wind at its centre sets confidence",
        "wind_era5_ms": round(speed, 1),
        "wind_class": klass,
        "sea_background_db": None if background is None else round(background, 1),
        "status": "possible slick, not confirmed",
    })
    print(f"   main slick: {props['area_km2']} km², about {props['length_km']} km long; "
          f"ERA5 wind {props['wind_era5_ms']} m/s ({props['wind_class']}); sea background {props['sea_background_db']} dB")
    print(f"   saved {os.path.relpath(outline_path)}")
    return r["when"], props


def main():
    parser = argparse.ArgumentParser(description="Run the OilCast core on one past event.")
    parser.add_argument("--event", required=True, choices=sorted(EVENTS), help="event date, e.g. 2026-10-21")
    parser.add_argument("--dry-run", action="store_true", help="do everything but only print the alert")
    parser.add_argument("--skip-detect", action="store_true", help="reuse the saved slick outline (no Earth Engine)")
    args = parser.parse_args()

    load_dotenv(os.path.join(ROOT, ".env"))
    date, event = args.event, EVENTS[args.event]
    out_dir = os.path.join(ROOT, "evidence", "backtests", date)
    os.makedirs(out_dir, exist_ok=True)
    outline_path = os.path.join(ROOT, "data", "detections", f"{date}.geojson")

    print(f"1) Spot: Sentinel-1 on {date}")
    if args.skip_detect and os.path.exists(outline_path):
        props = json.load(open(outline_path))["features"][0]["properties"]
        when = dt.datetime.fromisoformat(props["image_time_utc"]).replace(tzinfo=dt.timezone.utc)
        print(f"   reusing {os.path.relpath(outline_path)}")
    else:
        when, props = step_detect(date, event, outline_path)

    print(f"\n2) Forecast: {FORECAST_HOURS} h drift")
    from forecast.drift import forecast, save_map, save_tracks
    result = forecast(outline_path, when, FORECAST_HOURS)
    save_tracks(result, os.path.join(ROOT, "data", "forecasts", f"{date}_tracks.npz"))

    print("\n3) Risk")
    from forecast.risk import any_zone_share, confidence, load_zones, risk_table_markdown, zone_risk
    zones = load_zones()
    by_window = {h: zone_risk(result, zones, h) for h in RISK_WINDOWS_HOURS}
    rows = by_window[ALERT_HOURS]  # the alert uses this window
    probability = any_zone_share(result, zones, ALERT_HOURS)
    level, reason_en, reason_ar = confidence(props["wind_class"], result["wind_only"])
    table = risk_table_markdown(by_window)
    print(table)
    print(f"   any zone within {ALERT_HOURS} h: {probability:.0%}   confidence: {level} ({reason_en})")

    # Map of the alert window: keep only the positions up to ALERT_HOURS
    keep = [k for k, t in enumerate(result["times"]) if (t - result["times"][0]).total_seconds() <= ALERT_HOURS * 3600]
    shown = dict(result, times=[result["times"][k] for k in keep], lon=result["lon"][:, keep], lat=result["lat"][:, keep])
    map_path = os.path.join(out_dir, "drift_map.png")
    save_map(shown, zones, map_path, f"{event['label']}: {ALERT_HOURS} h oil drift forecast", rows)
    print(f"   saved {os.path.relpath(map_path)}")

    print("\n4) Warn")
    from forecast.drift import load_outline
    from alerts.telegram_alert import build_caption, send_alert
    outline, _ = load_outline(outline_path)
    c = outline.centroid
    km = km_to_coast(c, event["scene_box"])
    reached = [r for r in rows if r["share"] > 0]
    alert = {
        "label": event["label"], "label_ar": event["label_ar"], "start": result["times"][0],
        "where_en": f"{props['length_km']:.0f} km streak, centre {c.y:.2f}°N {c.x:.2f}°E, about {km:.0f} km off {event['nearest_coast_en']}",
        "where_ar": f"شريط بطول {props['length_km']:.0f} كم، مركزه {c.y:.2f}° شمالاً {c.x:.2f}° شرقاً، على بعد نحو {km:.0f} كم من ساحل {event['nearest_coast_ar']}",
        "zones": [{"name": r["zone"], "name_ar": r["zone_ar"], "short": r["short"], "short_ar": r["short_ar"],
                   "share": r["share"], "first_arrival": r["first_arrival"]}
                  for r in sorted(reached, key=lambda r: r["first_arrival"])],
        "probability": probability, "confidence": level, "reason_en": reason_en, "reason_ar": reason_ar,
        "hours": ALERT_HOURS,
    }
    alert_id = f"{date}-sent-{dt.datetime.now(dt.timezone.utc):%Y%m%dT%H%MZ}"
    with open(os.path.join(out_dir, "alert.txt"), "w", encoding="utf-8") as f:
        f.write(build_caption(alert) + "\n")
    sent = send_alert(alert, map_path, alert_id, dry_run=args.dry_run)

    # A small summary that docs/working-core.md quotes
    summary = {
        "event": date, "image_time_utc": props["image_time_utc"], "slick": props,
        "model": result["model"], "forcing": result["forcing"], "wind_only": result["wind_only"],
        "alert_hours": ALERT_HOURS, "forecast_hours": FORECAST_HOURS,
        "probability_any_zone": round(float(probability), 3), "confidence": level, "reason": reason_en,
        "alert_id": alert_id, "alert_sent": sent,
    }
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=1, ensure_ascii=False)
    with open(os.path.join(out_dir, "risk.md"), "w", encoding="utf-8") as f:
        f.write(f"# Risk table, {event['label']}\n\nModel: {result['model']}. Forcing: {result['forcing']}.\n\n"
                f"{table}\n\nShare of oil reaching any zone within {ALERT_HOURS} h (used in the alert): {probability:.0%}. "
                f"Confidence: {level}. {reason_en}\n")
    print(f"\nDone. Results in {os.path.relpath(out_dir)}/")


if __name__ == "__main__":
    main()
