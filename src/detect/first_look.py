"""
First look at the October 2026 tanker oil spill off Ras Al Khaimah / Umm Al Quwain.

Run from the project folder:   python src/detect/first_look.py

What it does:
1. Finds Sentinel-1 radar images (IW mode, VV) over the spill area from
   15 Oct to 5 Nov 2026 and prints the dates.
2. For each date whose images cover the whole spill box, it saves two PNGs
   to docs/images/:
     - "radar":  the plain radar image (dark = smooth water)
     - "patches": the same image with patches that are much darker than
                  the sea around them coloured red
3. Saves one radar image of our Al Dhafra study box (from src/config.py)
   from the most recent passes, to show the area we will watch.

Simple rules only. A red patch is a POSSIBLE oil slick, not a confirmed one:
calm water and other look-alikes are also dark. The wind filter comes next.
"""
import datetime
import io
import os
import sys

import ee
import matplotlib
matplotlib.use("Agg")  # save images to files, no window needed
import matplotlib.pyplot as plt
import requests
from dotenv import load_dotenv
from matplotlib.patches import Patch
from PIL import Image

# Let this script import config.py from the src/ folder
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import STUDY_BOX  # noqa: E402

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
# Box around the spill: west of Al Jazeera (Ras Al Khaimah) down to Umm Al Quwain.
# Format: (min longitude, min latitude, max longitude, max latitude)
SPILL_BOX = (55.2, 25.4, 56.0, 26.0)
START_DATE = "2026-10-15"
END_DATE = "2026-11-06"  # Earth Engine's end date is exclusive, so this includes 5 Nov

# A sea pixel counts as "much darker" if it is this many dB below the
# average of the sea around it.
DARKER_THAN_SURROUNDINGS_DB = 3.0
SURROUNDINGS_RADIUS_M = 3000  # how far "around it" reaches, in metres
SPECKLE_RADIUS_M = 60  # smoothing window for radar speckle, in metres
MIN_PATCH_PIXELS = 20  # ignore dark spots smaller than this (at 50 m pixels)
WORK_SCALE_M = 50  # pixel size used for the calculations, in metres
SURROUNDINGS_SCALE_M = 300  # coarser pixel size for the "surrounding sea" average

OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "docs", "images")


# ---------------------------------------------------------------------------
# Step 1: find the images
# ---------------------------------------------------------------------------
def find_images(box, start, end):
    """All Sentinel-1 IW images with a VV band over the box between two dates."""
    return (
        ee.ImageCollection("COPERNICUS/S1_GRD_FLOAT")  # FLOAT = linear power, not yet dB
        .filterBounds(box)
        .filterDate(start, end)
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .select("VV")
    )


def list_passes(images, box):
    """
    One satellite pass is often split into two or three image files.
    Group them by date and orbit, and work out how much of the box each pass covers.
    """
    def describe(image):
        covered = image.geometry().intersection(box, 100).area().divide(box.area())
        return ee.Feature(None, {
            "date": image.date().format("YYYY-MM-dd"),
            "time": image.date().format("HH:mm"),
            "orbit": image.get("relativeOrbitNumber_start"),
            "direction": image.get("orbitProperties_pass"),
            "satellite": ee.String("Sentinel-1").cat(ee.String(image.get("platform_number"))),
            "covered": covered,
        })

    rows = ee.FeatureCollection(images.map(describe)).getInfo()["features"]
    passes = {}
    for row in rows:
        p = row["properties"]
        key = (p["date"], p["orbit"])
        if key not in passes:
            passes[key] = dict(p, covered=0.0)
        passes[key]["covered"] += p["covered"]  # add up the pieces of one pass
    return sorted(passes.values(), key=lambda p: (p["date"], p["time"]))


# ---------------------------------------------------------------------------
# Step 2: clean up the radar image and find dark patches
# ---------------------------------------------------------------------------
def sea_mask():
    """1 for sea, 0 for land. ESA WorldCover class 80 = permanent water."""
    worldcover = ee.ImageCollection("ESA/WorldCover/v200").first()
    return worldcover.eq(80)


def radar_in_db(images, date, orbit):
    """Join the pieces of one pass, smooth the speckle, and convert to decibels (dB)."""
    day = ee.Date(date)
    one_pass = images.filterDate(day, day.advance(1, "day")).filter(
        ee.Filter.eq("relativeOrbitNumber_start", orbit))
    linear = one_pass.mosaic()
    # Radar images look grainy ("speckle"). A median filter smooths it out.
    smooth = linear.focalMedian(SPECKLE_RADIUS_M, "circle", "meters")
    # dB = 10 x log10(power). Calm, oily water is around -22 dB or lower; rough sea is brighter.
    return smooth.log10().multiply(10).rename("VV_dB")


def find_dark_patches(db, sea):
    """Sea pixels much darker than the sea around them, without tiny specks."""
    db = db.reproject(crs="EPSG:4326", scale=WORK_SCALE_M)
    sea_only = db.updateMask(sea)
    # The average of the surrounding sea changes slowly, so work it out on a
    # coarser grid. This keeps Earth Engine fast.
    surroundings = (sea_only.focalMean(SURROUNDINGS_RADIUS_M, "circle", "meters")
                    .reproject(crs="EPSG:4326", scale=SURROUNDINGS_SCALE_M))
    dark = sea_only.lt(surroundings.subtract(DARKER_THAN_SURROUNDINGS_DB))
    dark = dark.selfMask()  # keep only the dark pixels
    # Count connected dark pixels and drop small specks
    size = dark.connectedPixelCount(MIN_PATCH_PIXELS * 2, True)
    big_enough = dark.updateMask(size.gte(MIN_PATCH_PIXELS))
    return big_enough.reproject(crs="EPSG:4326", scale=WORK_SCALE_M)


def dark_area_km2(patches, box):
    """Total area of the red patches inside the box, in square kilometres."""
    area = ee.Image.pixelArea().divide(1e6).updateMask(patches)
    total = area.reduceRegion(ee.Reducer.sum(), box, WORK_SCALE_M, maxPixels=1e10)
    return total.getInfo().get("area", 0) or 0


# ---------------------------------------------------------------------------
# Saving pictures
# ---------------------------------------------------------------------------
def download_png(image, box, width=1200):
    """Ask Earth Engine for a PNG of an image that is already coloured."""
    url = image.getThumbURL({"region": box, "dimensions": width, "format": "png"})
    response = requests.get(url, timeout=300)
    if not response.ok:  # show Earth Engine's own error message
        raise RuntimeError(f"Earth Engine could not make the picture: {response.text[:500]}")
    return Image.open(io.BytesIO(response.content))


def save_figure(picture, bounds, title, filename, legend=None):
    """Put the picture on a map with longitude/latitude axes and a title."""
    west, south, east, north = bounds
    fig, ax = plt.subplots(figsize=(9, 9 * (north - south) / (east - west) + 0.6))
    ax.imshow(picture, extent=(west, east, south, north))
    ax.set_xlabel("Longitude (°E)")
    ax.set_ylabel("Latitude (°N)")
    ax.set_title(title, fontsize=11)
    if legend:
        ax.legend(handles=legend, loc="lower left", fontsize=9, framealpha=0.9)
    fig.text(0.99, 0.01, "Contains modified Copernicus Sentinel data 2026, processed with Google Earth Engine",
             ha="right", fontsize=7, color="gray")
    fig.tight_layout()
    path = os.path.join(OUT_DIR, filename)
    fig.savefig(path, dpi=110)
    plt.close(fig)
    print(f"   saved {os.path.relpath(path)}")


GREY = {"min": -25, "max": 0, "palette": ["000000", "ffffff"]}  # dB range shown from black to white


def save_spill_pictures(images, one_pass, box, sea):
    date, orbit = one_pass["date"], one_pass["orbit"]
    label = f"{date} {one_pass['time']} UTC, {one_pass['satellite']}, {one_pass['direction'].lower()} pass"
    db = radar_in_db(images, date, orbit).clip(box)
    patches = find_dark_patches(db, sea)

    # "radar": plain radar image in grey
    radar = db.visualize(**GREY)
    save_figure(download_png(radar, box), SPILL_BOX,
                f"Sentinel-1 radar (VV, dB), {label}", f"spill_{date}_radar.png")

    # "patches": land greyed out, possible oil in red
    land = ee.Image(1).updateMask(sea.Not()).visualize(palette=["#d9d3c7"])
    red = patches.visualize(palette=["#ff2a2a"])
    coloured = ee.ImageCollection([radar, land, red]).mosaic()
    legend = [Patch(color="#ff2a2a", label="much darker than surrounding sea (possible oil or look-alike)"),
              Patch(color="#d9d3c7", label="land (masked)")]
    save_figure(download_png(coloured, box), SPILL_BOX,
                f"Dark patches, {label}", f"spill_{date}_patches.png", legend)
    return dark_area_km2(patches, box)


# ---------------------------------------------------------------------------
# Step 3: the Al Dhafra study box
# ---------------------------------------------------------------------------
def save_study_box_picture():
    box = ee.Geometry.Rectangle(list(STUDY_BOX))

    # The same count that src/check_setup.py prints
    october = (ee.ImageCollection("COPERNICUS/S1_GRD").filterBounds(box)
               .filterDate("2026-10-01", "2026-11-01")
               .filter(ee.Filter.eq("instrumentMode", "IW")))
    print(f"   Sentinel-1 images of the Al Dhafra study box in Oct 2026: {october.size().getInfo()}")

    # The box is wider than one satellite strip, so join the passes of the last 12 days
    # (Sentinel-1 covers this area every few days). Newest images go on top.
    today = datetime.date.today()
    recent = find_images(box, str(today - datetime.timedelta(days=12)), str(today + datetime.timedelta(days=1)))
    dates = sorted(set(recent.aggregate_array("system:time_start").map(
        lambda t: ee.Date(t).format("YYYY-MM-dd")).getInfo()))
    print(f"   recent pass dates used: {', '.join(dates)}")

    db = (recent.sort("system:time_start").mosaic()
          .focalMedian(SPECKLE_RADIUS_M, "circle", "meters").log10().multiply(10))
    picture = db.visualize(**GREY).clip(box)
    save_figure(download_png(picture, box, width=1600), STUDY_BOX,
                f"Al Dhafra study box, Sentinel-1 radar (VV, dB), passes {dates[0]} to {dates[-1]}",
                "al_dhafra_study_box.png")
    return dates


# ---------------------------------------------------------------------------
def main():
    load_dotenv(os.path.join(os.path.dirname(__file__), "..", "..", ".env"))
    ee.Initialize(project=os.getenv("EE_PROJECT"))
    os.makedirs(OUT_DIR, exist_ok=True)

    box = ee.Geometry.Rectangle(list(SPILL_BOX))
    images = find_images(box, START_DATE, END_DATE)
    sea = sea_mask()

    print(f"1) Sentinel-1 passes over the spill box, {START_DATE} to 5 Nov 2026")
    passes = list_passes(images, box)
    for p in passes:
        print(f"   {p['date']} {p['time']} UTC  {p['satellite']}  {p['direction']:<10} "
              f"orbit {p['orbit']:>3}  covers {p['covered']:.0%} of the box")

    print("\n2) Pictures of every pass that covers the whole box")
    for p in passes:
        if p["covered"] >= 0.95:
            km2 = save_spill_pictures(images, p, box, sea)
            print(f"   {p['date']}: dark patches cover about {km2:.0f} km² of sea")

    print("\n3) Al Dhafra study box")
    save_study_box_picture()


if __name__ == "__main__":
    main()
