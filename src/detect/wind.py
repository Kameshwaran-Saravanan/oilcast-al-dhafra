"""
Wind at the moment a radar image was taken, from the Open-Meteo historical API (ERA5).

Why this matters: Sentinel-1 only sees oil reliably in light-to-moderate wind.
  - Below about 3 m/s the whole sea is smooth and dark, so "dark" means nothing.
  - Above about 12 m/s waves break up the slick and mix the oil down.
The limits live in src/config.py (MIN_WIND_MS and MAX_WIND_MS).

How it works:
1. Lay a coarse grid over the box: the ERA5 grid points, one every 0.25 degrees
   (about 25 km).
2. Ask Open-Meteo for the hourly 10 m wind at every grid point on that day.
3. Interpolate between the two hours either side of the image time.
4. Turn the grid into an Earth Engine image, so the detector can drop dark
   patches that lie where the wind was out of range.

Try it:   python src/detect/wind.py 2026-10-21T02:14
"""
import datetime as dt
import math
import os
import sys

import requests

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import MAX_WIND_MS, MIN_WIND_MS  # noqa: E402

OPEN_METEO_ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"
# ERA5 reaches Open-Meteo about 5 days late. For newer dates we fall back to Open-Meteo's
# archive of weather forecasts (its best-match models, not ERA5), and say so.
OPEN_METEO_HISTORICAL_FORECAST = "https://historical-forecast-api.open-meteo.com/v1/forecast"
ERA5_NAME = "ERA5"
FALLBACK_NAME = "Open-Meteo historical forecast (best-match models, not ERA5)"
GRID_STEP_DEG = 0.25  # ERA5 grid spacing


def grid_points(box, step=GRID_STEP_DEG):
    """
    ERA5 grid points (multiples of 0.25 degrees) that cover the box: a list of (lon, lat).
    Each point stands for the 0.25 x 0.25 degree square around it.
    """
    west, south, east, north = box
    first_x = math.floor(west / step + 0.5) * step  # the node whose square contains the west edge
    first_y = math.floor(south / step + 0.5) * step
    xs, ys = [], []
    x = first_x
    while x - step / 2 < east:
        xs.append(round(x, 4))
        x += step
    y = first_y
    while y - step / 2 < north:
        ys.append(round(y, 4))
        y += step
    return [(x, y) for y in ys for x in xs]


def hourly_wind(points, start_date, end_date):
    """
    Hourly 10 m wind for each point between two dates (inclusive), in m/s.

    Returns a list with one dict per point:
      {"lon", "lat", "times" (UTC datetimes), "speed" (m/s), "direction" (degrees, FROM which it blows),
       "source" (ERA5, or the forecast archive when ERA5 is not out yet)}
    """
    params = {
        "latitude": ",".join(str(lat) for _, lat in points),
        "longitude": ",".join(str(lon) for lon, _ in points),
        "start_date": start_date,
        "end_date": end_date,
        "hourly": "wind_speed_10m,wind_direction_10m",
        "wind_speed_unit": "ms",
        "models": "era5",
        "timezone": "UTC",
    }
    response = requests.get(OPEN_METEO_ARCHIVE, params=params, timeout=120)
    response.raise_for_status()
    answer = response.json()
    if isinstance(answer, dict):  # only one point: Open-Meteo returns a dict, not a list
        answer = [answer]
    source = ERA5_NAME

    # ERA5 not out yet for these dates (empty hours): use the forecast archive instead
    if any(x is None for one in answer for x in one["hourly"]["wind_speed_10m"]):
        fallback = {k: v for k, v in params.items() if k != "models"}
        response = requests.get(OPEN_METEO_HISTORICAL_FORECAST, params=fallback, timeout=120)
        response.raise_for_status()
        answer = response.json()
        if isinstance(answer, dict):
            answer = [answer]
        source = FALLBACK_NAME

    result = []
    for (lon, lat), one in zip(points, answer):
        hourly = one["hourly"]
        result.append({
            "lon": lon,
            "lat": lat,
            "times": [dt.datetime.fromisoformat(t).replace(tzinfo=dt.timezone.utc) for t in hourly["time"]],
            "speed": hourly["wind_speed_10m"],
            "direction": hourly["wind_direction_10m"],
            "source": source,
        })
    return result


def to_uv(speed, direction_from):
    """Speed + 'blowing from' direction -> east (u) and north (v) parts, in m/s."""
    rad = math.radians(direction_from)
    return -speed * math.sin(rad), -speed * math.cos(rad)


def wind_at(when, box, step=GRID_STEP_DEG):
    """
    10 m wind on the coarse grid at one moment (a UTC datetime).

    Returns a list of {"lon", "lat", "speed", "u", "v"}. Values are interpolated
    linearly between the two hourly values either side of `when`.
    """
    day = when.date().isoformat()
    next_day = (when + dt.timedelta(hours=1)).date().isoformat()  # in case the image is at 23:xx
    points = grid_points(box, step)
    series = hourly_wind(points, day, next_day)

    hour_before = when.replace(minute=0, second=0, microsecond=0)
    weight = (when - hour_before).total_seconds() / 3600  # 0 at the hour, 1 an hour later

    grid = []
    for s in series:
        i = s["times"].index(hour_before)
        u0, v0 = to_uv(s["speed"][i], s["direction"][i])
        u1, v1 = to_uv(s["speed"][i + 1], s["direction"][i + 1])
        u = u0 + weight * (u1 - u0)
        v = v0 + weight * (v1 - v0)
        grid.append({"lon": s["lon"], "lat": s["lat"], "u": u, "v": v, "speed": math.hypot(u, v),
                     "source": s["source"]})
    return grid


def speed_at_point(grid, lon, lat):
    """
    Wind speed at one point, interpolated between the grid points around it
    (each nearby grid point counts more the closer it is: inverse-distance weighting).
    """
    weights, total = 0.0, 0.0
    for g in grid:
        d2 = (g["lon"] - lon) ** 2 + (g["lat"] - lat) ** 2
        if d2 < 1e-12:
            return g["speed"]
        if d2 <= (1.5 * GRID_STEP_DEG) ** 2:  # only the neighbouring grid points
            weights += 1 / d2
            total += g["speed"] / d2
    if weights == 0:
        return min(grid, key=lambda g: (g["lon"] - lon) ** 2 + (g["lat"] - lat) ** 2)["speed"]
    return total / weights


def wind_ok(speed):
    """True when radar can see oil at this wind speed."""
    return MIN_WIND_MS <= speed <= MAX_WIND_MS


def wind_image(grid, step=GRID_STEP_DEG):
    """
    The wind grid as an Earth Engine image with one band, "speed" (m/s).
    Each grid point fills its own 0.25 degree square.
    """
    import ee  # only needed here, so the rest of this file works without Earth Engine

    half = step / 2
    cells = [ee.Feature(ee.Geometry.Rectangle([g["lon"] - half, g["lat"] - half, g["lon"] + half, g["lat"] + half]),
                        {"speed": g["speed"]}) for g in grid]
    return (ee.FeatureCollection(cells)
            .reduceToImage(["speed"], ee.Reducer.first())
            .rename("speed"))


def summary(grid, box=None):
    """Short text summary: lowest, average and highest wind on the grid (only points inside `box` if given)."""
    if box:
        west, south, east, north = box
        grid = [g for g in grid if west <= g["lon"] <= east and south <= g["lat"] <= north] or grid
    speeds = [g["speed"] for g in grid]
    return min(speeds), sum(speeds) / len(speeds), max(speeds)


if __name__ == "__main__":
    when_text = sys.argv[1] if len(sys.argv) > 1 else "2026-10-21T02:14"
    when = dt.datetime.fromisoformat(when_text).replace(tzinfo=dt.timezone.utc)
    spill_box = (55.2, 25.4, 56.0, 26.0)
    print(f"10 m wind (ERA5 via Open-Meteo) at {when:%Y-%m-%d %H:%M} UTC")
    for g in wind_at(when, spill_box):
        flag = "ok" if wind_ok(g["speed"]) else "OUT OF RANGE"
        print(f"   {g['lon']:.3f}E {g['lat']:.3f}N   {g['speed']:4.1f} m/s   {flag}")
