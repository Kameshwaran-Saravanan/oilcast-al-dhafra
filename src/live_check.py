"""
Live check: run the detector on the newest Sentinel-1 pass over the Al Dhafra coast.

    python src/live_check.py                  # newest pass that covers the area
    python src/live_check.py --date 2026-12-16
    python src/live_check.py --dry-run        # never send anything, even if a patch passes

Area: LIVE_BOX in src/config.py (Ruwais - Mirfa - Marawah). It uses all the
detector's current filters, the same as src/run_core.py:
  1. dark-patch rule (3 dB darker than the sea within 3 km, at least 20 pixels of 50 m)
  2. land and sheltered-water mask (creeks and lagoons)
  3. calm-sea check, per pixel (src/detect/detector.py) and again on a 4 km ring
     around each patch (as in src/run_core.py)
  4. wind at the patch: dropped below WIND_DROP_BELOW_MS or above MAX_WIND_MS,
     "low confidence" below MIN_WIND_MS. ERA5 if it is out yet, otherwise
     Open-Meteo's forecast archive (the output says which).
Not done yet (honest gaps): no shape filter, no SkyTruth Cerulean cross-check.

Outputs go to evidence/live/<date>/: quicklook.png, result.md, result.json.
No alert is sent unless a patch passes every filter; if one does, the Telegram
message is labelled UNCONFIRMED and has no drift forecast.
Calm-scene guard: if more than CALM_SCENE_MAX_PATCHES patches (or more than
CALM_SCENE_MAX_KM2 km² in total) pass, the scene is marked "Sea too calm to judge:
too many look-alikes" and NO alert is sent (lesson from 16 Dec 2026).
"""
import argparse
import datetime as dt
import json
import os
import sys

import ee
from dotenv import load_dotenv

sys.path.insert(0, os.path.dirname(__file__))
from config import (CALM_SCENE_MAX_KM2, CALM_SCENE_MAX_PATCHES, CALM_SEA_DB, CALM_SEA_RADIUS_M,  # noqa: E402
                    LIVE_BOX, MAX_WIND_MS, MIN_WIND_MS, TOO_CALM_TEXT, WIND_DROP_BELOW_MS)

ROOT = os.path.join(os.path.dirname(__file__), "..")
MIN_COVER = 0.95  # the pass must cover at least this share of the box
LOOK_BACK_DAYS = 14
PICTURE_PAD_DEG = 0.05  # the quicklook shows a little around the box, so its outline is visible


def newest_pass(date=None):
    """The newest pass covering the box (or the one on `date`), with its images."""
    from detect.first_look import find_images, list_passes
    box = ee.Geometry.Rectangle(list(LIVE_BOX))
    if date:
        day = dt.date.fromisoformat(date)
        start, end = day, day + dt.timedelta(days=1)
    else:
        end = dt.date.today() + dt.timedelta(days=1)
        start = end - dt.timedelta(days=LOOK_BACK_DAYS)
    images = find_images(box, str(start), str(end))
    passes = list_passes(images, box)
    full = [p for p in passes if p["covered"] >= MIN_COVER]
    if not full:
        sys.exit(f"No Sentinel-1 pass covers at least {MIN_COVER:.0%} of the area between {start} and {end}.")
    return images, full[-1], passes


def patches_as_polygons(final, scale=50):
    """Dark pixels that passed the pixel filters, as polygons (pieces under 300 m apart joined)."""
    from shapely.geometry import shape
    from shapely.ops import unary_union

    from detect.outline import JOIN_GAP_DEG
    region = ee.Geometry.Rectangle(list(LIVE_BOX))
    vectors = final.selfMask().toInt().reduceToVectors(
        geometry=region, scale=scale, geometryType="polygon", eightConnected=True, maxPixels=1e10, bestEffort=True)
    features = vectors.getInfo()["features"]
    if not features:
        return []
    joined = unary_union([shape(f["geometry"]).buffer(JOIN_GAP_DEG) for f in features]).buffer(-JOIN_GAP_DEG)
    parts = list(joined.geoms) if joined.geom_type == "MultiPolygon" else [joined]
    return [p for p in parts if not p.is_empty]


def check_patches(patches, r):
    """
    Calm-sea check on a 4 km ring around each patch and wind at its centre, as in
    run_core.py. All rings go to Earth Engine in ONE request (one per patch is far too slow).
    """
    from detect import wind
    from detect.outline import SIMPLIFY_DEG, area_km2, length_km
    from run_core import wind_class

    rings = []
    for k, patch in enumerate(patches):
        patch_ee = ee.Geometry(json.loads(json.dumps(patch.simplify(SIMPLIFY_DEG).__geo_interface__)))
        rings.append(ee.Feature(patch_ee.buffer(CALM_SEA_RADIUS_M).difference(patch_ee, 10), {"k": k}))
    sea_around = r["db"].updateMask(r["open_sea"]).updateMask(r["after_lagoons"].unmask(0).Not())
    answers = sea_around.reduceRegions(ee.FeatureCollection(rings), ee.Reducer.median(), 100).getInfo()["features"]
    background = {f["properties"]["k"]: f["properties"].get("median") for f in answers}

    checks = []
    for k, patch in enumerate(patches):
        c = patch.centroid
        speed = wind.speed_at_point(r["wind_grid"], c.x, c.y)
        klass = wind_class(speed)
        bg = background.get(k)
        calm = bg is None or bg < CALM_SEA_DB
        checks.append({
            "centre_lon_lat": [round(c.x, 2), round(c.y, 2)],  # rounded: about 1 km
            "area_km2": round(area_km2(patch), 2), "length_km": round(length_km(patch), 1),
            "sea_background_db": None if bg is None else round(bg, 1),
            "wind_ms": round(speed, 1), "wind_class": klass,
            "passes_all": (not calm) and klass != "drop",
            "why_dropped": "calm sea around it" if calm else ("wind out of range" if klass == "drop" else None),
        })
    return checks


def save_quicklook(r, one_pass, patches, checks, path, too_calm=False):
    """
    Radar picture of the area with the box and the zones outlined. Earth Engine only
    draws the plain radar and the land (cheap); the dark patches are drawn here from
    the polygons we already have: red = passes every filter, orange = dropped.
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch, Polygon as PolygonPatch, Rectangle

    from detect.first_look import GREY, download_png, sea_mask
    from forecast.risk import load_zones

    west, south, east, north = LIVE_BOX
    view = (west - PICTURE_PAD_DEG, south - PICTURE_PAD_DEG, east + PICTURE_PAD_DEG, north + PICTURE_PAD_DEG)
    view_ee = ee.Geometry.Rectangle(list(view))
    radar = r["db_full"].clip(view_ee).visualize(**GREY)
    land = ee.Image(1).updateMask(sea_mask().unmask(1).Not()).visualize(palette=["#d9d3c7"])
    picture = download_png(ee.ImageCollection([radar, land]).mosaic().clip(view_ee), view_ee, width=1200)

    fig, ax = plt.subplots(figsize=(11, 11 * (view[3] - view[1]) / (view[2] - view[0]) + 1.2))
    ax.imshow(picture, extent=(view[0], view[2], view[1], view[3]))
    for patch, check in zip(patches, checks):
        colour = "#ff2a2a" if check["passes_all"] else "#f5a623"
        for part in getattr(patch, "geoms", [patch]):
            ax.add_patch(PolygonPatch(list(part.exterior.coords), closed=True, facecolor=colour + "99",
                                      edgecolor=colour, linewidth=0.6))
    ax.add_patch(Rectangle((west, south), east - west, north - south, fill=False, edgecolor="#00b7ff", linewidth=2))
    for z in load_zones():
        if z["group"] != "Al Dhafra":
            continue
        xs, ys = z["geometry"].exterior.xy
        ax.plot(xs, ys, color="#2a6aff", linewidth=1, linestyle="--")
        p = z["geometry"].representative_point()
        ax.text(p.x, p.y, z["short"], fontsize=8, color="#2a6aff", ha="center",
                bbox={"facecolor": "white", "alpha": 0.7, "edgecolor": "none", "pad": 1})
    ax.set_xlim(view[0], view[2])
    ax.set_ylim(view[1], view[3])
    ax.set_xlabel("Longitude (°E)")
    ax.set_ylabel("Latitude (°N)")
    n_pass = sum(c["passes_all"] for c in checks)
    if too_calm:
        verdict = f"{TOO_CALM_TEXT} ({n_pass} dark patches pass the filters), no alert"
    elif n_pass:
        verdict = f"{n_pass} of {len(checks)} dark patches pass all current filters: UNCONFIRMED"
    else:
        verdict = "no likely oil detected"
    ax.set_title(f"Live check, Al Dhafra coast: Sentinel-1 {one_pass['date']} {one_pass['time']} UTC "
                 f"({one_pass['satellite']}, {one_pass['direction'].lower()})\nResult: {verdict}", fontsize=11)
    ax.legend(handles=[Patch(edgecolor="#00b7ff", facecolor="none", linewidth=2, label="area checked"),
                       Patch(edgecolor="#2a6aff", facecolor="none", linestyle="--", label="zone (approximate)"),
                       Patch(color="#ff2a2a", label="dark patch, passes every filter"),
                       Patch(color="#f5a623", label="dark patch, dropped (calm sea or wind)"),
                       Patch(color="#d9d3c7", label="land")],
              loc="lower left", fontsize=8, framealpha=0.9)
    fig.text(0.99, 0.005, "Contains modified Copernicus Sentinel data 2026, processed with Google Earth Engine",
             ha="right", fontsize=7, color="gray")
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description="Detector on the newest Sentinel-1 pass over Al Dhafra.")
    parser.add_argument("--date", help="use the pass on this date (YYYY-MM-DD) instead of the newest one")
    parser.add_argument("--dry-run", action="store_true", help="never send a Telegram message")
    args = parser.parse_args()

    load_dotenv(os.path.join(ROOT, ".env"))
    try:  # the live check searches new radar images, so it cannot run without Earth Engine
        ee.Initialize(project=os.getenv("EE_PROJECT"))
    except Exception as error:
        sys.exit(f"The live check needs a Google Earth Engine login and EE_PROJECT in .env ({type(error).__name__}).\n"
                 "Its saved results are in evidence/live/. Without Earth Engine, try:\n"
                 "  python src/run_core.py --event 2026-10-21 --dry-run\n"
                 "  python src/run_core.py --drill al-dhafra --dry-run")
    from detect.detector import detect_pass
    from detect.first_look import radar_in_db

    print("1) Newest Sentinel-1 pass over the Al Dhafra coast")
    images, one_pass, passes = newest_pass(args.date)
    for p in passes[-6:]:
        print(f"   {p['date']} {p['time']} UTC {p['satellite']} {p['direction']:<10} covers {p['covered']:.0%}")
    print(f"   using {one_pass['date']} {one_pass['time']} UTC ({one_pass['satellite']})")

    print("\n2) Detector, all current filters")
    r = detect_pass(images, one_pass, LIVE_BOX, areas=True)
    r["db_full"] = radar_in_db(images, one_pass["date"], one_pass["orbit"])
    wind_source = r["wind_grid"][0]["source"]
    from detect import wind
    low, mean, high = wind.summary(r["wind_grid"], LIVE_BOX)
    print(f"   wind ({wind_source}): {low:.1f} to {high:.1f} m/s, mean {mean:.1f}")
    steps = [("dark patches, land masked (first-look rule)", "km2_before"),
             ("after lagoon / sheltered-water mask", "km2_after_lagoons"),
             ("after calm-sea check (per pixel)", "km2_after_calm"),
             ("after wind check", "km2_final")]
    for label, key in steps:
        print(f"   {label}: {r[key]:.2f} km²")

    patches = patches_as_polygons(r["final"])
    print(f"   {len(patches)} patch(es) left; checking each (calm-sea ring + wind at centre)")
    checks = check_patches(patches, r) if patches else []
    survivors = [c for c in checks if c["passes_all"]]
    for reason in sorted({c["why_dropped"] for c in checks if c["why_dropped"]}):
        print(f"   dropped ({reason}): {sum(c['why_dropped'] == reason for c in checks)}")
    for c in sorted(survivors, key=lambda c: -c["area_km2"])[:15]:  # the biggest ones
        print(f"   PASSES {c['centre_lon_lat']}: {c['area_km2']} km², {c['length_km']} km long, "
              f"sea around {c['sea_background_db']} dB, wind {c['wind_ms']} m/s ({c['wind_class']})")
    survivor_km2 = sum(c["area_km2"] for c in survivors)
    too_calm = len(survivors) > CALM_SCENE_MAX_PATCHES or survivor_km2 > CALM_SCENE_MAX_KM2
    if too_calm:  # calm-scene guard: too many look-alikes to trust any of them
        verdict = (f"{TOO_CALM_TEXT} ({len(survivors)} dark patches, {survivor_km2:.0f} km², pass the filters; "
                   f"limit {CALM_SCENE_MAX_PATCHES} patches or {CALM_SCENE_MAX_KM2:g} km²). No alert")
    elif survivors:
        verdict = f"{len(survivors)} dark patch(es) pass all filters (UNCONFIRMED possible oil)"
    else:
        verdict = "no likely oil detected"
    print(f"   RESULT: {verdict}")

    out_dir = os.path.join(ROOT, "evidence", "live", one_pass["date"])
    os.makedirs(out_dir, exist_ok=True)
    result = {
        "area_box": list(LIVE_BOX),
        "pass": {k: one_pass[k] for k in ("date", "time", "satellite", "direction", "orbit")},
        "pass_covers_area": round(one_pass["covered"], 3),
        "checked_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "wind": {"source": wind_source, "min_ms": round(low, 1), "mean_ms": round(mean, 1), "max_ms": round(high, 1)},
        "filters": {"calm_sea_db": CALM_SEA_DB, "calm_sea_radius_m": CALM_SEA_RADIUS_M,
                    "wind_drop_below_ms": WIND_DROP_BELOW_MS, "wind_low_below_ms": MIN_WIND_MS,
                    "wind_max_ms": MAX_WIND_MS, "not_implemented": ["shape filter", "SkyTruth Cerulean cross-check"]},
        "dark_area_km2": {key: round(r[key], 2) for _, key in steps},
        "patches_after_pixel_filters": checks,
        "patches_passing_all": len(survivors),
        "area_passing_all_km2": round(survivor_km2, 1),
        "calm_scene_guard": {"max_patches": CALM_SCENE_MAX_PATCHES, "max_km2": CALM_SCENE_MAX_KM2,
                             "triggered": too_calm},
        "scene_status": TOO_CALM_TEXT if too_calm else ("possible oil, UNCONFIRMED" if survivors else "clear"),
        "result": verdict,
        "alert_sent": False,
    }

    def save():
        with open(os.path.join(out_dir, "result.json"), "w", encoding="utf-8") as f:
            json.dump(result, f, indent=1)
        write_result_md(out_dir, result, steps)

    print("\n3) Saving")
    save()  # first, so a failure in the picture or in Telegram loses nothing
    picture = os.path.join(out_dir, "quicklook.png")
    save_quicklook(r, one_pass, patches, checks, picture, too_calm)
    print(f"   saved {os.path.relpath(picture)}")

    if too_calm:
        print("   calm-scene guard: no alert")
    elif survivors and not args.dry_run:
        result["alert_sent"] = send_unconfirmed(one_pass, survivors, result["wind"], picture)
        save()
    print(f"Done. Results in {os.path.relpath(out_dir)}/")


def write_result_md(out_dir, result, steps):
    p = result["pass"]
    lines = [f"# Live check, Al Dhafra coast: {p['date']}", "",
             f"**Result: {result['result']}.**", "",
             f"Scene status: {result.get('scene_status', '')}. Calm-scene guard: more than "
             f"{CALM_SCENE_MAX_PATCHES} passing patches or more than {CALM_SCENE_MAX_KM2:g} km² means no alert.", "",
             f"- Sentinel-1 pass: {p['date']} {p['time']} UTC, {p['satellite']}, {p['direction'].lower()}, "
             f"relative orbit {p['orbit']}. It covers {result['pass_covers_area']:.0%} of the area.",
             f"- Area: the Al Dhafra coast from Ruwais to Mirfa and the Marawah reserve, box "
             f"{tuple(result['area_box'])} (lon/lat). A broad search box only.",
             f"- Wind at the image time: {result['wind']['min_ms']} to {result['wind']['max_ms']} m/s "
             f"(mean {result['wind']['mean_ms']}), from {result['wind']['source']}.",
             f"- Checked on {result['checked_utc']}.", "",
             "| Step | Dark area left (km²) |", "|---|---|"]
    lines += [f"| {label} | {result['dark_area_km2'][key]} |" for label, key in steps]
    lines += ["", f"Patches left after the pixel filters, then checked one by one: {len(result['patches_after_pixel_filters'])}. "
              f"Passing every filter: {result['patches_passing_all']}.", ""]
    checks = result["patches_after_pixel_filters"]
    for reason in sorted({c["why_dropped"] for c in checks if c["why_dropped"]}):
        lines.append(f"- Dropped because of {reason}: {sum(c['why_dropped'] == reason for c in checks)}")
    passing = sorted([c for c in checks if c["passes_all"]], key=lambda c: -c["area_km2"])
    if passing:
        lines += ["", f"Patches that pass every filter (biggest {min(20, len(passing))} shown; all are in result.json):", "",
                  "| Centre (lon, lat, about 1 km) | Area (km²) | Length (km) | Sea around (dB) | Wind (m/s) |",
                  "|---|---|---|---|---|"]
        for c in passing[:20]:
            lines.append(f"| {c['centre_lon_lat'][0]}, {c['centre_lon_lat'][1]} | {c['area_km2']} | {c['length_km']} | "
                         f"{c['sea_background_db']} | {c['wind_ms']} ({c['wind_class']}) |")
    lines.append("")
    lines += ["Notes:", "",
              "- The dark area can go up after the lagoon mask: that step also fixes the first-look land map, "
              "which counted far-offshore sea (no WorldCover data) as land.",
              f"- Our wind and calm-sea checks only drop a patch when the wind is below {WIND_DROP_BELOW_MS:g} m/s or "
              f"above {MAX_WIND_MS:g} m/s, or the sea around it is darker than {CALM_SEA_DB:g} dB. In light wind just "
              f"above {MIN_WIND_MS:g} m/s, calm water over shallow banks and natural films also look dark and can pass.",
              ""]
    lines += ["Not done yet: a shape filter and the SkyTruth Cerulean cross-check. A patch that passes is only a "
              "POSSIBLE slick, never confirmed oil.", "",
              f"Alert sent by this run: {'yes, labelled UNCONFIRMED' if result['alert_sent'] else 'no'}."
              + (" See README.md for the full story of this scene, including earlier runs."
                 if os.path.exists(os.path.join(out_dir, "README.md")) else ""), "",
              "Picture: [quicklook.png](quicklook.png). Command: `python src/live_check.py`", ""]
    with open(os.path.join(out_dir, "result.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def send_unconfirmed(one_pass, survivors, wind_info, picture):
    """Short UNCONFIRMED message (no forecast) to the Telegram group."""
    from alerts.telegram_alert import call, settings
    token, chat_id = settings()
    if not token or not chat_id:
        print("   Telegram not set up in .env: nothing sent")
        return False
    biggest = max(survivors, key=lambda c: c["area_km2"])
    text = (f"❓ UNCONFIRMED – possible dark patch, Al Dhafra coast\n"
            f"Sentinel-1 {one_pass['date']} {one_pass['time']} UTC: {len(survivors)} dark patch(es) passed all "
            f"filters; biggest about {biggest['area_km2']} km². Wind was light ({wind_info['min_ms']}-{wind_info['max_ms']} m/s), "
            f"so most are probably calm-water look-alikes, not oil. Not checked by anyone. No forecast was run.\n\n"
            f"❓ غير مؤكد – بقعة داكنة محتملة، ساحل الظفرة\n"
            f"صورة القمر الصناعي Sentinel-1 بتاريخ {one_pass['date']} الساعة {one_pass['time']} UTC: "
            f"{len(survivors)} بقعة داكنة اجتازت كل المرشحات؛ "
            f"أكبرها نحو {biggest['area_km2']} كم². كانت الرياح خفيفة ({wind_info['min_ms']}-{wind_info['max_ms']} م/ث)، "
            f"لذلك معظمها على الأرجح مياه هادئة تشبه الزيت وليست زيتاً. لم يتحقق منها أحد، ولم يُشغَّل أي توقع.")
    from alerts.telegram_alert import check_arabic_lines
    check_arabic_lines(text.split("\n\n", 1)[1])  # the Arabic half: no line may start with Latin or a number
    with open(picture, "rb") as f:
        call("sendPhoto", token, files={"photo": f}, chat_id=chat_id, caption=text[:1024])
    print("   UNCONFIRMED message sent to Telegram")
    return True


if __name__ == "__main__":
    main()
