"""
Turn the dark pixels of one pass into a slick outline (a polygon) and save it as GeoJSON.

1. Earth Engine turns the dark pixels inside a search box into polygons.
2. Pieces less than about 300 m apart are joined (a long streak is often broken up).
3. The biggest joined piece is "the main slick". Holes inside it are filled and
   its outline is simplified a little.
"""
import json
import os

import ee
from shapely.geometry import Polygon, mapping, shape
from shapely.ops import unary_union

JOIN_GAP_DEG = 0.003  # about 300 m: pieces closer than this are joined
SIMPLIFY_DEG = 0.0005  # about 50 m: smooths the pixel steps of the outline


def main_slick(patches, search_box, scale=50):
    """The biggest dark patch inside search_box, as a shapely polygon (or None)."""
    region = ee.Geometry.Rectangle(list(search_box))
    vectors = patches.selfMask().toInt().reduceToVectors(
        geometry=region, scale=scale, geometryType="polygon", eightConnected=True,
        maxPixels=1e10, bestEffort=True)
    features = vectors.getInfo()["features"]
    if not features:
        return None
    pieces = [shape(f["geometry"]) for f in features]
    joined = unary_union([p.buffer(JOIN_GAP_DEG) for p in pieces]).buffer(-JOIN_GAP_DEG)
    parts = list(joined.geoms) if joined.geom_type == "MultiPolygon" else [joined]
    biggest = max(parts, key=lambda p: p.area)
    # Fill holes: the darkest middle of a thick slick is often not marked
    # (too dark for the radar to measure), but it is part of the slick.
    filled = Polygon(biggest.exterior)
    return filled.simplify(SIMPLIFY_DEG)


def area_km2(polygon):
    """Rough area in km² (good enough at this latitude)."""
    import math
    lat = polygon.centroid.y
    return polygon.area * 111.32 * 111.32 * math.cos(math.radians(lat))


def length_km(polygon):
    """Rough length: the longest side of the smallest rotated box around it."""
    import math
    box = polygon.minimum_rotated_rectangle
    xs, ys = box.exterior.coords.xy
    lat = polygon.centroid.y
    sides = [math.hypot((xs[i + 1] - xs[i]) * 111.32 * math.cos(math.radians(lat)), (ys[i + 1] - ys[i]) * 111.32)
             for i in range(4)]
    return max(sides)


def save_outline(polygon, path, properties):
    """Save the polygon with its properties as a GeoJSON FeatureCollection."""
    rounded = json.loads(json.dumps(mapping(polygon)), parse_float=lambda x: round(float(x), 5))
    props = dict(properties, area_km2=round(area_km2(polygon), 1), length_km=round(length_km(polygon), 1))
    data = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": props, "geometry": rounded}]}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    return props
