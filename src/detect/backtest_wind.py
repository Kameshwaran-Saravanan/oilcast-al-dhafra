"""
Backtest of the detector's clean-up rules on the October 2026 tanker spill.

Run from the project folder:   python src/detect/backtest_wind.py

For every Sentinel-1 pass that covers the whole spill box (15 Oct to 5 Nov 2026)
it measures the red "possible oil" area after each rule:
  - before:            the first-look rule (docs/first-look.md)
  - lagoon mask:       the main UAQ lagoon and small creeks removed
  - calm-sea check:    dropped where the open sea around is darker than CALM_SEA_DB
  - ERA5 wind:         dropped where ERA5 wind < WIND_DROP_BELOW_MS or > MAX_WIND_MS;
                       kept as "low confidence" from WIND_DROP_BELOW_MS to MIN_WIND_MS
It writes the table to evidence/backtests/wind-filter-oct2026-table.md and one
picture per date to evidence/backtests/images/. Takes about 10 minutes.
"""
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import ee
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from dotenv import load_dotenv  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import CALM_SEA_DB, MAX_WIND_MS, MIN_WIND_MS, WIND_DROP_BELOW_MS  # noqa: E402
from detect import wind  # noqa: E402
from detect.detector import detect_pass  # noqa: E402
from detect.first_look import (END_DATE, GREY, SPILL_BOX, START_DATE, download_png,  # noqa: E402
                               find_images, list_passes)

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
EVIDENCE_DIR = os.path.join(ROOT, "evidence", "backtests")
IMAGE_DIR = os.path.join(EVIDENCE_DIR, "images")
TABLE = os.path.join(EVIDENCE_DIR, "wind-filter-oct2026-table.md")


def colour_picture(r, box):
    """Radar in grey; kept patches red (normal) or orange (low confidence); dropped patches yellow."""
    radar = r["db"].visualize(**GREY)
    land = ee.Image(1).updateMask(r["open_sea"].Not()).visualize(palette=["#d9d3c7"])
    dropped = r["after_lagoons"].updateMask(r["final"].mask().Not()).visualize(palette=["#ffd400"])
    low = r["final_low"].visualize(palette=["#ff8c00"])
    normal = r["final_normal"].visualize(palette=["#ff2a2a"])
    return download_png(ee.ImageCollection([radar, land, dropped, low, normal]).mosaic(), box)


def one_date(images, p, box):
    r = detect_pass(images, p, SPILL_BOX)
    sea = r["db"].updateMask(r["open_sea"]).reduceRegion(ee.Reducer.median(), box, 300, maxPixels=1e10)
    low, mean, high = wind.summary(r["wind_grid"], SPILL_BOX)
    row = dict(date=p["date"], time=p["time"], satellite=p["satellite"], low=low, mean=mean, high=high,
               sea_db=list(sea.getInfo().values())[0], grid=r["wind_grid"],
               before=r["km2_before"], lagoons=r["km2_after_lagoons"], calm=r["km2_after_calm"],
               final=r["km2_final"], final_low=r["km2_final_low"], image=f"wind_{p['date']}.png")
    row["picture"] = colour_picture(r, box)
    print(f"   {p['date']} done", flush=True)
    return row


def save_figure(row):
    west, south, east, north = SPILL_BOX
    fig, ax = plt.subplots(figsize=(9, 9 * (north - south) / (east - west) + 0.6))
    ax.imshow(row["picture"], extent=(west, east, south, north))
    for g in row["grid"]:  # ERA5 wind at each grid point, coloured by class
        if west <= g["lon"] <= east and south <= g["lat"] <= north:
            s = g["speed"]
            colour = "#cf222e" if (s < WIND_DROP_BELOW_MS or s > MAX_WIND_MS) else ("#bf8700" if s < MIN_WIND_MS else "#1a7f37")
            ax.text(g["lon"], g["lat"], f"{s:.1f} m/s", ha="center", va="center", fontsize=9, color="white",
                    bbox={"facecolor": colour, "alpha": 0.85, "boxstyle": "round,pad=0.2"})
    ax.set_xlim(west, east)
    ax.set_ylim(south, north)
    ax.set_xlabel("Longitude (°E)")
    ax.set_ylabel("Latitude (°N)")
    ax.set_title(f"Detector rules, {row['date']} {row['time']} UTC, {row['satellite']}", fontsize=11)
    ax.legend(handles=[
        Patch(color="#ff2a2a", label="kept: possible oil"),
        Patch(color="#ff8c00", label=f"kept, low confidence (ERA5 wind {WIND_DROP_BELOW_MS:g} to {MIN_WIND_MS:g} m/s)"),
        Patch(color="#ffd400", label="dropped: calm sea around it, or ERA5 wind out of range"),
        Patch(color="#d9d3c7", label="land, lagoon and creeks (masked)"),
    ], loc="lower left", fontsize=8, framealpha=0.9)
    fig.text(0.99, 0.01, "Contains modified Copernicus Sentinel data 2026 (Google Earth Engine). Wind: ERA5 via Open-Meteo.",
             ha="right", fontsize=7, color="gray")
    fig.tight_layout()
    fig.savefig(os.path.join(IMAGE_DIR, row["image"]), dpi=100)
    plt.close(fig)


def write_table(rows):
    lines = [
        f"| Date | Time (UTC) | ERA5 wind in box, m/s (mean) | Open-sea median, dB | Red area before | After lagoon mask "
        f"| After calm-sea check | After ERA5 wind (final) | of which low confidence | Picture |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['date']} | {r['time']} | {r['low']:.1f} to {r['high']:.1f} ({r['mean']:.1f}) | {r['sea_db']:.1f} "
            f"| {r['before']:.0f} km² | {r['lagoons']:.0f} km² | {r['calm']:.0f} km² | **{r['final']:.0f} km²** "
            f"| {r['final_low']:.0f} km² | [picture](images/{r['image']}) |")
    with open(TABLE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main():
    load_dotenv(os.path.join(ROOT, ".env"))
    ee.Initialize(project=os.getenv("EE_PROJECT"))
    os.makedirs(IMAGE_DIR, exist_ok=True)
    box = ee.Geometry.Rectangle(list(SPILL_BOX))
    images = find_images(box, START_DATE, END_DATE)
    passes = [p for p in list_passes(images, box) if p["covered"] >= 0.95]  # same rule as the first look
    print(f"Running {len(passes)} passes (calm-sea threshold {CALM_SEA_DB} dB)", flush=True)
    with ThreadPoolExecutor(max_workers=4) as pool:  # Earth Engine works on several dates at once
        rows = list(pool.map(lambda p: one_date(images, p, box), passes))
    for row in rows:
        save_figure(row)
        print(f"{row['date']}  ERA5 {row['low']:.1f}-{row['high']:.1f} m/s  sea {row['sea_db']:.1f} dB  red area "
              f"{row['before']:.0f} -> {row['lagoons']:.0f} -> {row['calm']:.0f} -> {row['final']:.0f} km² "
              f"(low conf {row['final_low']:.0f})")
    write_table(rows)
    print(f"saved {os.path.relpath(TABLE)}")


if __name__ == "__main__":
    main()
