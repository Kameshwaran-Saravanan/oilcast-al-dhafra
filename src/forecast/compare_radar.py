"""
Does the drift forecast match what the radar saw later?

Run from the project folder (after run_core has saved the slick outline):
    python src/forecast/compare_radar.py

The 21 Oct 2026 slick is drifted forward to the later Sentinel-1 passes of
24 Oct (14:23 UTC, 84 h later) and 30 Oct (14:24 UTC, 228 h later), in two ways:
  - wind only (ERA5),
  - wind + ocean currents (Open-Meteo marine, or Copernicus Marine if there is a login).
A "no drift" baseline keeps the oil where it started.

At each pass we compare the particles with the dark patches the radar shows there
(after the lagoon mask):
  - hits:      share of particles within MATCH_KM of a dark patch
  - at coast:  share of particles inside the "Umm Al Quwain coast" zone
  - coverage:  share of the dark-patch area inside the Umm Al Quwain coast zone
               that has a particle within MATCH_KM
Writes evidence/backtests/forecast-vs-radar-oct2026.md and a picture per pass.
"""
import datetime as dt
import json
import math
import os
import sys

import ee
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from dotenv import load_dotenv  # noqa: E402
from shapely import STRtree, contains_xy, points  # noqa: E402
from shapely.geometry import shape  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import EVENTS  # noqa: E402
from detect.detector import detect_pass, find_images, list_passes  # noqa: E402
from forecast.drift import forecast, load_outline, particles_in  # noqa: E402
from forecast.risk import load_zones  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
EVENT = "2026-10-21"
LATER_PASSES = ["2026-10-24", "2026-10-30"]
MATCH_KM = 3.0
OUT_MD = os.path.join(ROOT, "evidence", "backtests", "forecast-vs-radar-oct2026.md")
IMAGE_DIR = os.path.join(ROOT, "evidence", "backtests", "images")
KM_PER_DEG = 111.32


def positions_at(result, when):
    """Where each particle is at `when` (its last known position if it stopped earlier)."""
    k = min(range(len(result["times"])), key=lambda i: abs((result["times"][i] - when).total_seconds()))
    lon, lat = result["lon"][:, :k + 1], result["lat"][:, :k + 1]
    last = np.array([np.where(~np.isnan(row))[0][-1] for row in lon])
    idx = np.arange(len(last))
    return lon[idx, last], lat[idx, last]


def radar_patches(images, one_pass, scene_box):
    """Dark patches (after the lagoon mask) of one pass, as shapely polygons."""
    r = detect_pass(images, one_pass, scene_box, areas=False)
    vectors = r["after_lagoons"].selfMask().toInt().reduceToVectors(
        geometry=ee.Geometry.Rectangle(list(scene_box)), scale=100, geometryType="polygon",
        eightConnected=True, maxPixels=1e10, bestEffort=True)
    return [shape(f["geometry"]) for f in vectors.getInfo()["features"]]


def scores(lon, lat, patches, coast_zone):
    """hits, at-coast share and coverage (see the top of this file)."""
    cos = math.cos(math.radians(25.7))
    # Work in a simple km grid so distances are in km
    def to_km(x, y):
        return np.asarray(x) * KM_PER_DEG * cos, np.asarray(y) * KM_PER_DEG

    from shapely.affinity import scale
    patches_km = [scale(p, xfact=KM_PER_DEG * cos, yfact=KM_PER_DEG, origin=(0, 0)) for p in patches]
    xs, ys = to_km(lon, lat)
    pts = points(xs, ys)
    tree = STRtree(patches_km)
    near = tree.query(pts, predicate="dwithin", distance=MATCH_KM)
    hits = len(set(near[0])) / len(pts)

    at_coast = contains_xy(coast_zone, lon, lat).mean()

    coast_km = scale(coast_zone, xfact=KM_PER_DEG * cos, yfact=KM_PER_DEG, origin=(0, 0))
    coastal = [p.intersection(coast_km) for p in patches_km if p.intersects(coast_km)]
    coastal = [p for p in coastal if not p.is_empty]
    total = sum(p.area for p in coastal)
    if total == 0:
        return hits, at_coast, None
    ptree = STRtree(pts)
    covered = sum(p.area for p in coastal if len(ptree.query(p, predicate="dwithin", distance=MATCH_KM)) > 0)
    return hits, at_coast, covered / total


def picture(patches, runs, coast_zone, outline, title, path, box):
    fig, axes = plt.subplots(1, len(runs), figsize=(6 * len(runs), 5.6), sharey=True)
    for ax, (name, (lon, lat)) in zip(axes, runs.items()):
        for p in patches:
            for g in getattr(p, "geoms", [p]):
                ax.fill(*g.exterior.xy, color="#ff2a2a", linewidth=0)
        ax.plot(*coast_zone.exterior.xy, color="#2a6aff", linewidth=1)
        ax.plot(*outline.exterior.xy, color="#6f42c1", linewidth=1)
        ax.scatter(lon, lat, s=2, color="black")
        ax.set_xlim(box[0], box[2])
        ax.set_ylim(box[1], box[3])
        ax.set_aspect(1 / math.cos(math.radians(25.7)))
        ax.set_title(name, fontsize=10)
        ax.set_xlabel("Longitude (°E)")
    axes[0].set_ylabel("Latitude (°N)")
    fig.suptitle(title + "\nred: dark patches seen by radar · black: forecast oil · purple: 21 Oct slick · blue: UAQ coast zone",
                 fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=90)
    plt.close(fig)


def main():
    load_dotenv(os.path.join(ROOT, ".env"))
    ee.Initialize(project=os.getenv("EE_PROJECT"))
    event = EVENTS[EVENT]
    outline_path = os.path.join(ROOT, "data", "detections", f"{EVENT}.geojson")
    outline, props = load_outline(outline_path)
    start = dt.datetime.fromisoformat(props["image_time_utc"]).replace(tzinfo=dt.timezone.utc)
    coast_zone = next(z["geometry"] for z in load_zones() if z["name"] == "Umm Al Quwain coast")

    scene = ee.Geometry.Rectangle(list(event["scene_box"]))
    images = find_images(scene, LATER_PASSES[0], (dt.date.fromisoformat(LATER_PASSES[-1]) + dt.timedelta(days=1)).isoformat())
    passes = [p for p in list_passes(images, scene) if p["covered"] >= 0.95 and p["date"] in LATER_PASSES]
    last = max(dt.datetime.fromisoformat(f"{p['date']}T{p['time']}").replace(tzinfo=dt.timezone.utc) for p in passes)
    hours = math.ceil((last - start).total_seconds() / 3600) + 1

    print(f"Forecasts from {start:%d %b %H:%M} UTC for {hours} h")
    runs = {"wind only": forecast(outline_path, start, hours, use_currents=False),
            "wind + currents": forecast(outline_path, start, hours, use_currents=True)}
    base_lon, base_lat = particles_in(outline)

    rows = []
    for p in passes:
        when = dt.datetime.fromisoformat(f"{p['date']}T{p['time']}").replace(tzinfo=dt.timezone.utc)
        after = round((when - start).total_seconds() / 3600)
        print(f"   radar {p['date']} {p['time']} UTC ({after} h after the slick image)")
        patches = radar_patches(images, p, event["scene_box"])
        shown = {"no drift (oil stays put)": (base_lon, base_lat)}
        for name, result in runs.items():
            shown[name] = positions_at(result, when)
        for name, (lon, lat) in shown.items():
            hits, at_coast, coverage = scores(lon, lat, patches, coast_zone)
            rows.append(dict(date=p["date"], time=p["time"], after=after, run=name, hits=hits,
                             at_coast=at_coast, coverage=coverage, image=f"forecast_vs_radar_{p['date']}.png"))
            cov = "n/a" if coverage is None else f"{coverage:.0%}"
            print(f"      {name:<26} hits {hits:.0%}  at UAQ coast {at_coast:.0%}  coastal patches covered {cov}")
        picture(patches, shown, coast_zone, outline,
                f"Forecast from 21 Oct 02:14 UTC vs radar {p['date']} {p['time']} UTC ({after} h later)",
                os.path.join(IMAGE_DIR, f"forecast_vs_radar_{p['date']}.png"), (55.2, 25.4, 56.0, 26.0))

    with open(os.path.join(ROOT, "data", "forecasts", "compare_rows.json"), "w") as f:
        json.dump(rows, f, indent=1)
    write_table(rows, {k: v["forcing"] for k, v in runs.items()})


def write_table(rows, forcing):
    lines = ["| Radar pass | Hours after 21 Oct image | Run | Particles within 3 km of a dark patch | Particles in UAQ coast zone "
             "| Dark coastal patches with oil forecast within 3 km | Picture |",
             "|---|---|---|---|---|---|---|"]
    for r in rows:
        cov = "n/a" if r["coverage"] is None else f"{r['coverage']:.0%}"
        lines.append(f"| {r['date']} {r['time']} UTC | {r['after']} | {r['run']} | {r['hits']:.0%} | {r['at_coast']:.0%} | {cov} "
                     f"| [picture](images/{r['image']}) |")
    lines += ["", "Forcing used: " + "; ".join(f"{k}: {v}" for k, v in forcing.items())]
    path = OUT_MD.replace(".md", "-table.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"saved {os.path.relpath(path)}")


if __name__ == "__main__":
    main()
