"""
The OilCast detector: dark patches in one Sentinel-1 pass, with three clean-up rules.

It reuses the simple "much darker than the sea around it" rule from
src/detect/first_look.py and adds:

1. A lagoon mask. The Umm Al Quwain lagoons and creeks are sheltered, calm water,
   so they always look dark. Two simple rules:
   a) The main Umm Al Quwain lagoon (behind its chain of sand islands) is dropped
      with a rough hand-drawn polygon (UAQ_LAGOON below, about 1 km accuracy).
   b) Small creeks elsewhere: a water pixel is "sheltered" when more than
      SHELTERED_LAND_SHARE of everything within SHELTERED_RADIUS_M of it is land.
      On a straight open coast that share is about half, so open-coast water stays.
   It also fixes a gap in the first-look land map: far offshore, ESA WorldCover has
   no data, and the first look counted that open sea as land. Here it counts as sea.

2. A calm-sea check from the radar itself. For every dark pixel we take the median
   brightness (VV, dB) of the open sea within CALM_SEA_RADIUS_M. A rough sea is bright; a calm sea is dark. If that background
   is darker than CALM_SEA_DB, the sea is calm there and the dark patch is unreliable,
   so it is dropped.

3. ERA5 wind as a second signal (see wind.py and src/config.py). ERA5 is a 25 km
   model and can miss local wind, so it sets confidence rather than deciding alone:
   below WIND_DROP_BELOW_MS or above MAX_WIND_MS -> dropped;
   WIND_DROP_BELOW_MS to MIN_WIND_MS -> kept, "low confidence"; otherwise normal.

A patch that survives is still only a POSSIBLE slick.
"""
import datetime as dt
import os
import sys

import ee

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import (CALM_SEA_DB, CALM_SEA_RADIUS_M, MAX_WIND_MS, MIN_WIND_MS,  # noqa: E402
                    WIND_DROP_BELOW_MS)
from detect import wind  # noqa: E402
from detect.first_look import (WORK_SCALE_M, dark_area_km2, find_dark_patches,  # noqa: E402
                               find_images, list_passes, radar_in_db, sea_mask)

SHELTERED_RADIUS_M = 2000  # how far around a water pixel we look for land
SHELTERED_LAND_SHARE = 0.6  # more land than this around it = sheltered creek water
SHELTER_SCALE_M = 100  # pixel size for the creek rule (coarser = much faster)
BACKGROUND_SCALE_M = 300  # pixel size for the calm-sea background (it changes slowly)

# Rough outline of the main Umm Al Quwain lagoon (lon, lat), drawn by eye on the
# land map. It is a calm-water mask, not the location of any facility.
UAQ_LAGOON = [(55.57, 25.59), (55.61, 25.61), (55.67, 25.63), (55.71, 25.65),
              (55.73, 25.64), (55.68, 25.52), (55.56, 25.51)]


def open_sea_mask():
    """1 for open sea, 0 for land, the main UAQ lagoon and sheltered creeks."""
    worldcover = ee.ImageCollection("ESA/WorldCover/v200").first()
    sea = worldcover.unmask(80).eq(80)  # no data far offshore = open sea

    # Rule 1b: share of land within SHELTERED_RADIUS_M, worked out on a 100 m grid
    sea_100m = sea.reproject(crs="EPSG:4326", scale=SHELTER_SCALE_M)  # nearest 10 m pixel: fast
    land_share = (sea_100m.Not()
                  .reduceNeighborhood(ee.Reducer.mean(), ee.Kernel.circle(SHELTERED_RADIUS_M, "meters"))
                  .reproject(crs="EPSG:4326", scale=SHELTER_SCALE_M))

    # Rule 1a: the main lagoon polygon
    lagoon = ee.Image(0).paint(ee.Geometry.Polygon([UAQ_LAGOON]), 1)

    return sea.And(land_share.lte(SHELTERED_LAND_SHARE)).And(lagoon.Not())


def background_db(db, open_sea):
    """
    Median brightness (dB) of the open sea within CALM_SEA_RADIUS_M of each pixel,
    worked out on a coarse 300 m grid. A median ignores a dark patch unless the
    patch fills more than half of the circle, so we do not need to cut patches out.
    """
    sea_only = db.updateMask(open_sea).reproject(crs="EPSG:4326", scale=BACKGROUND_SCALE_M)
    return (sea_only.reduceNeighborhood(ee.Reducer.median(), ee.Kernel.circle(CALM_SEA_RADIUS_M, "meters"))
            .reproject(crs="EPSG:4326", scale=BACKGROUND_SCALE_M)
            .rename("background_db"))


def image_time(one_pass):
    """The UTC time of a pass from list_passes(), as a datetime."""
    return dt.datetime.fromisoformat(f"{one_pass['date']}T{one_pass['time']}").replace(tzinfo=dt.timezone.utc)


def detect_pass(images, one_pass, box_coords, calm_sea_db=CALM_SEA_DB, areas=True):
    """
    Run the detector on one pass.

    Returns a dict with the Earth Engine images after each rule, the wind grid and,
    if areas=True, the red area (km²) after each rule.
    """
    box = ee.Geometry.Rectangle(list(box_coords))
    db = radar_in_db(images, one_pass["date"], one_pass["orbit"]).clip(box)

    # Before: the first-look rule, exactly as on docs/first-look.md
    before = find_dark_patches(db, sea_mask())

    # Rule 1: drop sheltered lagoon water
    open_sea = open_sea_mask()
    after_lagoons = find_dark_patches(db, open_sea)

    # Rule 2: calm-sea check from the radar itself
    background = background_db(db, open_sea)
    after_calm = after_lagoons.updateMask(background.gte(calm_sea_db)) if calm_sea_db is not None else after_lagoons

    # Rule 3: ERA5 wind sets confidence (and drops the extremes)
    when = image_time(one_pass)
    grid = wind.wind_at(when, box_coords)
    speed = wind.wind_image(grid)
    keep_wind = speed.gte(WIND_DROP_BELOW_MS).And(speed.lte(MAX_WIND_MS))
    normal_wind = speed.gte(MIN_WIND_MS).And(speed.lte(MAX_WIND_MS))
    final = after_calm.updateMask(keep_wind)
    final_normal = final.updateMask(normal_wind)
    final_low = final.updateMask(normal_wind.Not())

    result = {
        "when": when, "db": db, "wind_grid": grid, "background": background, "open_sea": open_sea,
        "before": before, "after_lagoons": after_lagoons, "after_calm": after_calm,
        "final": final, "final_normal": final_normal, "final_low": final_low,
    }
    if areas:
        for name in ["before", "after_lagoons", "after_calm", "final", "final_low"]:
            result[f"km2_{name}"] = dark_area_km2(result[name], box)
    return result


__all__ = ["detect_pass", "open_sea_mask", "background_db", "find_images", "list_passes", "image_time"]
