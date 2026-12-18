"""
Drift forecast: where could the oil go in the next 48 hours?

We drop a few thousand "particles" (small parcels of oil) inside the slick outline
and let OpenDrift's OpenOil model move them with the wind and the ocean currents.

- Wind:     10 m wind from the Open-Meteo historical API (ERA5), every hour, on a 0.25° grid.
- Currents, the first one that works:
    1. Copernicus Marine global ocean currents, if COPERNICUSMARINE_SERVICE_USERNAME
       and COPERNICUSMARINE_SERVICE_PASSWORD are set in .env;
    2. the free Open-Meteo marine API (hourly surface currents from a global
       ocean model on a grid of about 8 km, including the tides);
    3. none: the run is WIND ONLY (current taken as zero) and the result says so.
- Oil moves at about 3% of the wind speed (the classic rule of thumb, which also
  covers the push from waves), plus the current, plus a little random spreading.
- Particles that reach the coast stop there ("stranded").

If OpenDrift fails for any reason, a simple fallback moves the particles with the
same rule (current + 3% of the wind + random spreading) and the result says so.

Try it:   python src/forecast/drift.py data/detections/2026-10-21.geojson 2026-10-21T02:14
"""
import datetime as dt
import json
import os
import sys
import warnings

import numpy as np
import requests
from shapely.geometry import shape
from shapely import contains_xy

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import FORECAST_HOURS  # noqa: E402
from detect import wind  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
RAW_DIR = os.path.join(ROOT, "data", "raw")

N_PARTICLES = 2000
WIND_DRIFT_FACTOR = 0.03  # oil moves at about 3% of the wind speed
HORIZONTAL_DIFFUSIVITY = 10.0  # m²/s, random spreading (an untuned first guess)
TIME_STEP_MIN = 15  # model time step
OUTPUT_STEP_MIN = 60  # we keep one position per particle every hour
FORCING_MARGIN_DEG = 1.0  # wind and current data cover the slick plus this margin
OIL_TYPE = "GENERIC MEDIUM CRUDE"  # we do not know the real oil; a medium crude is a fair guess
CURRENTS_DATASET = "cmems_mod_glo_phy-cur_anfc_0.083deg_PT6H-i"  # global currents, 1/12°, every 6 h
OPEN_METEO_MARINE = "https://marine-api.open-meteo.com/v1/marine"
CURRENTS_STEP_DEG = 0.1  # grid spacing for Open-Meteo currents (the model itself is about 0.08°)
CURRENTS_MARGIN_DEG = 0.6  # currents cover the slick plus this margin (smaller than the wind box)
RANDOM_SEED = 1  # same random numbers every run, so results can be repeated


# ---------------------------------------------------------------------------
# Inputs
# ---------------------------------------------------------------------------
def load_outline(path):
    """The slick outline (a polygon) and its properties from a GeoJSON file."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    feature = data["features"][0] if data.get("type") == "FeatureCollection" else data
    return shape(feature["geometry"]), feature.get("properties", {})


def particles_in(outline, n=N_PARTICLES, seed=RANDOM_SEED):
    """n random starting points spread evenly inside the outline."""
    rng = np.random.default_rng(seed)
    west, south, east, north = outline.bounds
    lons, lats = [], []
    while len(lons) < n:
        x = rng.uniform(west, east, n * 4)
        y = rng.uniform(south, north, n * 4)
        inside = contains_xy(outline, x, y)
        lons.extend(x[inside])
        lats.extend(y[inside])
    return np.array(lons[:n]), np.array(lats[:n])


def forcing_box(outline):
    west, south, east, north = outline.bounds
    m = FORCING_MARGIN_DEG
    return (west - m, south - m, east + m, north + m)


def wind_netcdf(box, start, hours):
    """
    Hourly ERA5 wind for the whole forecast window, saved as a small NetCDF file
    that OpenDrift can read. Returns the file path.
    """
    import xarray as xr

    path = os.path.join(RAW_DIR, f"wind_era5_{start:%Y%m%d%H%M}_{hours}h_{box[0]:.2f}_{box[1]:.2f}.nc")
    if os.path.exists(path):  # already downloaded for this start, length and box
        return path
    points = wind.grid_points(box)
    end = start + dt.timedelta(hours=hours + 1)
    series = wind.hourly_wind(points, start.date().isoformat(), end.date().isoformat())

    lons = sorted({p[0] for p in points})
    lats = sorted({p[1] for p in points})
    times = series[0]["times"]
    u = np.zeros((len(times), len(lats), len(lons)))
    v = np.zeros_like(u)
    for s in series:
        i, j = lats.index(s["lat"]), lons.index(s["lon"])
        for t, (speed, direction) in enumerate(zip(s["speed"], s["direction"])):
            u[t, i, j], v[t, i, j] = wind.to_uv(speed, direction)

    ds = xr.Dataset(
        {"x_wind": (("time", "lat", "lon"), u, {"standard_name": "x_wind", "units": "m s-1"}),
         "y_wind": (("time", "lat", "lon"), v, {"standard_name": "y_wind", "units": "m s-1"})},
        coords={"time": [t.replace(tzinfo=None) for t in times],
                "lat": ("lat", lats, {"standard_name": "latitude", "units": "degrees_north"}),
                "lon": ("lon", lons, {"standard_name": "longitude", "units": "degrees_east"})},
    )
    os.makedirs(RAW_DIR, exist_ok=True)
    ds.to_netcdf(path)
    return path


def currents_netcdf(box, start, hours):
    """
    Copernicus Marine surface currents for the window, or None if there are no
    credentials in .env (or the download fails). Returns (path or None, message).
    """
    user = os.getenv("COPERNICUSMARINE_SERVICE_USERNAME")
    password = os.getenv("COPERNICUSMARINE_SERVICE_PASSWORD")
    if not user or not password:
        return None, "no Copernicus Marine login in .env"
    try:
        import copernicusmarine

        west, south, east, north = box
        os.makedirs(RAW_DIR, exist_ok=True)
        filename = f"currents_{start:%Y%m%d%H%M}.nc"
        copernicusmarine.subset(
            dataset_id=CURRENTS_DATASET, variables=["uo", "vo"],
            minimum_longitude=west, maximum_longitude=east,
            minimum_latitude=south, maximum_latitude=north,
            start_datetime=(start - dt.timedelta(hours=6)).strftime("%Y-%m-%dT%H:%M:%S"),
            end_datetime=(start + dt.timedelta(hours=hours + 6)).strftime("%Y-%m-%dT%H:%M:%S"),
            minimum_depth=0, maximum_depth=1,
            output_directory=RAW_DIR, output_filename=filename,
            username=user, password=password, overwrite=True,
        )
        return os.path.join(RAW_DIR, filename), "Copernicus Marine global currents (1/12°)"
    except Exception as exc:  # noqa: BLE001 - any problem: carry on with wind only
        return None, f"Copernicus Marine download failed ({exc.__class__.__name__})"


def open_meteo_currents_netcdf(box, start, hours):
    """
    Hourly surface currents from the free Open-Meteo marine API on a 0.1° grid,
    saved as NetCDF for OpenDrift. Returns (path or None, message).
    """
    import xarray as xr

    west, south, east, north = box
    lons = np.round(np.arange(west, east + 1e-9, CURRENTS_STEP_DEG), 3)
    lats = np.round(np.arange(south, north + 1e-9, CURRENTS_STEP_DEG), 3)
    points = [(x, y) for y in lats for x in lons]
    end = start + dt.timedelta(hours=hours + 1)
    try:
        answers = []
        for i in range(0, len(points), 100):  # ask for 100 points at a time
            chunk = points[i:i + 100]
            response = requests.get(OPEN_METEO_MARINE, timeout=120, params={
                "latitude": ",".join(str(y) for _, y in chunk),
                "longitude": ",".join(str(x) for x, _ in chunk),
                "start_date": start.date().isoformat(), "end_date": end.date().isoformat(),
                "hourly": "ocean_current_velocity,ocean_current_direction",
                "timezone": "UTC", "cell_selection": "sea",
            })
            response.raise_for_status()
            answer = response.json()
            answers.extend(answer if isinstance(answer, list) else [answer])
    except (requests.RequestException, ValueError) as exc:
        return None, f"Open-Meteo marine download failed ({exc.__class__.__name__})"

    times = [dt.datetime.fromisoformat(t) for t in answers[0]["hourly"]["time"]]
    u = np.zeros((len(times), len(lats), len(lons)))
    v = np.zeros_like(u)
    for k, one in enumerate(answers):
        i, j = divmod(k, len(lons))
        speed = np.array([np.nan if x is None else x for x in one["hourly"]["ocean_current_velocity"]]) / 3.6  # km/h -> m/s
        towards = np.radians([np.nan if x is None else x for x in one["hourly"]["ocean_current_direction"]])
        u[:, i, j] = np.nan_to_num(speed * np.sin(towards))  # direction is where the water flows TO
        v[:, i, j] = np.nan_to_num(speed * np.cos(towards))

    ds = xr.Dataset(
        {"x_sea_water_velocity": (("time", "lat", "lon"), u, {"standard_name": "x_sea_water_velocity", "units": "m s-1"}),
         "y_sea_water_velocity": (("time", "lat", "lon"), v, {"standard_name": "y_sea_water_velocity", "units": "m s-1"})},
        coords={"time": times,
                "lat": ("lat", lats, {"standard_name": "latitude", "units": "degrees_north"}),
                "lon": ("lon", lons, {"standard_name": "longitude", "units": "degrees_east"})},
    )
    os.makedirs(RAW_DIR, exist_ok=True)
    path = os.path.join(RAW_DIR, f"currents_openmeteo_{start:%Y%m%d%H%M}_{hours}h_{west:.2f}_{south:.2f}.nc")
    if not os.path.exists(path):
        ds.to_netcdf(path)
    return path, "Open-Meteo marine surface currents (about 8 km grid)"


# ---------------------------------------------------------------------------
# The two ways to move the particles
# ---------------------------------------------------------------------------
def run_opendrift(lons, lats, start, hours, wind_file, currents_file):
    """OpenOil run. Returns times, lon and lat arrays (particles x hours)."""
    from opendrift.models.openoil import OpenOil
    from opendrift.readers import reader_netCDF_CF_generic

    model = OpenOil(loglevel=50)  # 50 = only show serious errors
    model.add_reader(reader_netCDF_CF_generic.Reader(wind_file))
    if currents_file:
        model.add_reader(reader_netCDF_CF_generic.Reader(currents_file))
    else:
        model.set_config("environment:fallback:x_sea_water_velocity", 0)
        model.set_config("environment:fallback:y_sea_water_velocity", 0)
    model.set_config("environment:fallback:horizontal_diffusivity", HORIZONTAL_DIFFUSIVITY)
    model.set_config("drift:vertical_mixing", False)  # keep all oil at the surface (simpler, 48 h)
    model.set_config("drift:use_tabularised_stokes_drift", False)  # the 3% rule already includes waves
    model.set_config("general:coastline_action", "stranding")

    np.random.seed(RANDOM_SEED)
    model.seed_elements(lon=lons, lat=lats, z=0, time=start.replace(tzinfo=None),
                        wind_drift_factor=WIND_DRIFT_FACTOR, oil_type=OIL_TYPE)
    model.run(duration=dt.timedelta(hours=hours),
              time_step=dt.timedelta(minutes=TIME_STEP_MIN),
              time_step_output=dt.timedelta(minutes=OUTPUT_STEP_MIN))

    result = model.result
    times = [dt.datetime.fromisoformat(str(t)[:19]).replace(tzinfo=dt.timezone.utc) for t in result.time.values]
    return times, result.lon.values, result.lat.values


def run_simple(lons, lats, start, hours, wind_file, currents_file=None):
    """
    Fallback: current + 3% of the wind + random spreading, one step per hour.
    Particles that land on the coast stop there.
    """
    import xarray as xr
    from roaring_landmask import RoaringLandmask

    land = RoaringLandmask.new()
    w = xr.open_dataset(wind_file)
    c = xr.open_dataset(currents_file) if currents_file else None
    rng = np.random.default_rng(RANDOM_SEED)
    step_s = 3600
    n_steps = hours
    lon = np.full((len(lons), n_steps + 1), np.nan)
    lat = np.full_like(lon, np.nan)
    lon[:, 0], lat[:, 0] = lons, lats
    stopped = np.zeros(len(lons), bool)
    times = [start + dt.timedelta(hours=k) for k in range(n_steps + 1)]
    for k in range(n_steps):
        now = np.datetime64(times[k].replace(tzinfo=None))
        here = w.interp(time=now, lon=xr.DataArray(lon[:, k]), lat=xr.DataArray(lat[:, k]), method="linear")
        u = WIND_DRIFT_FACTOR * np.nan_to_num(here.x_wind.values)
        v = WIND_DRIFT_FACTOR * np.nan_to_num(here.y_wind.values)
        if c is not None and "x_sea_water_velocity" in c:  # Open-Meteo currents file
            water = c.interp(time=now, lon=xr.DataArray(lon[:, k]), lat=xr.DataArray(lat[:, k]), method="linear")
            u = u + np.nan_to_num(water.x_sea_water_velocity.values)
            v = v + np.nan_to_num(water.y_sea_water_velocity.values)
        spread = np.sqrt(2 * HORIZONTAL_DIFFUSIVITY / step_s)  # random walk speed for the diffusivity
        u = u + rng.normal(0, spread, len(u))
        v = v + rng.normal(0, spread, len(v))
        metres_per_deg_lat = 111_320
        new_lon = lon[:, k] + u * step_s / (metres_per_deg_lat * np.cos(np.radians(lat[:, k])))
        new_lat = lat[:, k] + v * step_s / metres_per_deg_lat
        on_land = land.contains_many(new_lon, new_lat)
        stopped |= on_land
        lon[:, k + 1] = np.where(stopped, lon[:, k], new_lon)  # stranded particles stay put
        lat[:, k + 1] = np.where(stopped, lat[:, k], new_lat)
    return times, lon, lat


def forecast(outline_path, start, hours=FORECAST_HOURS, use_currents=True):
    """
    Run the whole forecast from a slick outline at a start time (UTC datetime).
    With use_currents=False the run is wind only (useful for comparison).

    Returns a dict:
      times (list of UTC datetimes), lon / lat (particles x times, NaN once a particle
      is no longer tracked), model (text), forcing (text), wind_only (True/False).
    """
    outline, _ = load_outline(outline_path)
    lons, lats = particles_in(outline)
    box = forcing_box(outline)

    print(f"   wind: Open-Meteo ERA5, hourly, box {tuple(round(b, 2) for b in box)}")
    wind_file = wind_netcdf(box, start, hours)

    currents_file, currents_note = None, "currents switched off for this run"
    if use_currents:
        currents_file, currents_note = currents_netcdf(box, start, hours)  # Copernicus Marine
        if currents_file is None:
            print(f"   Copernicus Marine: {currents_note}; trying Open-Meteo marine currents")
            west, south, east, north = outline.bounds
            m = CURRENTS_MARGIN_DEG
            currents_file, note = open_meteo_currents_netcdf((west - m, south - m, east + m, north + m), start, hours)
            currents_note = note if currents_file else f"{currents_note}; {note}"
    wind_only = currents_file is None
    forcing = (f"wind (ERA5) + currents ({currents_note})" if not wind_only
               else f"WIND ONLY (ERA5), currents set to zero: {currents_note}")
    print(f"   forcing: {forcing}")

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            times, lon, lat = run_opendrift(lons, lats, start, hours, wind_file, currents_file)
        model = f"OpenDrift OpenOil ({OIL_TYPE}, {N_PARTICLES} particles)"
    except Exception as exc:  # noqa: BLE001 - keep going with the simple model
        print(f"   OpenDrift failed ({exc.__class__.__name__}: {exc}); using the simple drift instead")
        times, lon, lat = run_simple(lons, lats, start, hours, wind_file, currents_file)
        model = f"simple particle drift (current + 3% of wind), {N_PARTICLES} particles"
    print(f"   model: {model}")
    return {"times": times, "lon": lon, "lat": lat, "model": model, "forcing": forcing,
            "wind_only": wind_only, "outline": outline, "start": start}


def save_tracks(result, path):
    """Save the particle positions so they can be looked at later (not committed)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    np.savez_compressed(path, lon=result["lon"], lat=result["lat"],
                        times=np.array([t.isoformat() for t in result["times"]]))


# ---------------------------------------------------------------------------
# Map
# ---------------------------------------------------------------------------
def draw_opendrift_land(ax, extent, max_cells=1400):
    """
    Draw OpenDrift's own land mask (roaring_landmask) on a fine grid: land filled,
    coastline as a dark line ABOVE the oil dots, so stranded oil sits visibly on it.
    """
    import cartopy.crs as ccrs
    from matplotlib.colors import ListedColormap
    from roaring_landmask import RoaringLandmask

    west, east, south, north = extent
    step = max((east - west) / max_cells, (north - south) / max_cells, 0.0005)  # about 50 m at most
    xs = np.arange(west, east + step, step)
    ys = np.arange(south, north + step, step)
    gx, gy = np.meshgrid(xs, ys)
    is_land = RoaringLandmask.new().contains_many(gx.ravel().astype("f8"), gy.ravel().astype("f8")).reshape(gx.shape)
    ax.pcolormesh(xs, ys, np.where(is_land, 1.0, np.nan), cmap=ListedColormap(["#cdbf9f"]),
                  transform=ccrs.PlateCarree(), zorder=1, shading="auto")
    ax.contour(xs, ys, is_land.astype(float), levels=[0.5], colors="#3d3527", linewidths=0.8,
               transform=ccrs.PlateCarree(), zorder=5)


def save_map(result, zones, path, title, risk_rows=None, banner=None, slick_label="possible slick",
             legend_below=False, land="gshhg", labels=None):
    """
    Map of the forecast: slick outline, particle tracks, where particles are at the
    end, and the zones (with their risk if risk_rows is given).
    banner: optional red line of text across the top (used to mark drills).
    legend_below: put the legend under the map instead of on it (so it hides no zone).
    land: "gshhg" draws the GSHHG high-resolution coastline (cartopy); "opendrift" draws
          OpenDrift's own land mask (roaring_landmask), the exact land the particles stranded
          on, sampled on a fine grid, with the coastline drawn on top of the oil.
    labels: optional list of (text, (lon, lat) of the place, (lon, lat) of the text), e.g. island
            names, drawn with an arrow so the text does not hide the place.
    """
    import cartopy.crs as ccrs
    import cartopy.feature as cfeature
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    lon, lat = result["lon"], result["lat"]
    last = np.array([row[~np.isnan(row)][-1] for row in lon])
    last_lat = np.array([row[~np.isnan(row)][-1] for row in lat])

    # Map area: the particles, the slick and the zones that are close by
    west, south, east, north = np.nanmin(lon), np.nanmin(lat), np.nanmax(lon), np.nanmax(lat)
    near = [z for z in zones if z["geometry"].distance(result["outline"]) < 1.0]
    for z in near:
        zw, zs, ze, zn = z["geometry"].bounds
        west, south, east, north = min(west, zw), min(south, zs), max(east, ze), max(north, zn)
    pad = 0.08
    extent = (west - pad, east + pad, south - pad, north + pad)

    fig = plt.figure(figsize=(9, 8))
    ax = plt.axes(projection=ccrs.PlateCarree())
    ax.set_extent(extent, crs=ccrs.PlateCarree())
    if land == "opendrift":
        draw_opendrift_land(ax, extent)
    else:
        ax.add_feature(cfeature.GSHHSFeature(scale="h"), facecolor="#e8e2d6", edgecolor="#555", linewidth=0.6)
    for text, (x, y), (tx, ty) in labels or []:  # label text, the place, where the text goes
        ax.annotate(text, xy=(x, y), xytext=(tx, ty), fontsize=7.5, ha="center", va="center", fontstyle="italic",
                    xycoords=ccrs.PlateCarree()._as_mpl_transform(ax), textcoords=ccrs.PlateCarree()._as_mpl_transform(ax),
                    zorder=7, arrowprops={"arrowstyle": "->", "color": "#333", "linewidth": 0.8},
                    bbox={"facecolor": "white", "alpha": 0.9, "edgecolor": "#555", "pad": 1.5})
    grid = ax.gridlines(draw_labels=True, linewidth=0.3, color="gray")
    grid.top_labels = grid.right_labels = False

    risk = {r["zone"]: r for r in (risk_rows or [])}
    for z in near:
        g = z["geometry"]
        r = risk.get(z["name"])
        hit = r is not None and r["share"] > 0
        ax.add_geometries([g], crs=ccrs.PlateCarree(), facecolor="#2a6aff22" if not hit else "#ff8c0033",
                          edgecolor="#2a6aff" if not hit else "#d35400", linewidth=1.2)
        label = z["name"]
        if r is not None:
            from forecast.risk import pct
            label += f"\n{pct(r['share'])} of oil"
            if hit:
                uae = r["first_arrival"].astimezone(dt.timezone(dt.timedelta(hours=4)))
                label += ", already there" if r["hours_to_arrival"] == 0 else f", from {uae:%d %b %H:%M} UAE"
        c = g.representative_point()
        ax.text(c.x, c.y, label, fontsize=7.5, ha="center", transform=ccrs.PlateCarree(), zorder=6,
                bbox={"facecolor": "white", "alpha": 0.8, "edgecolor": "none", "pad": 1.5})

    for row_lon, row_lat in zip(lon[::10], lat[::10]):  # every 10th track, so the map stays readable
        ax.plot(row_lon, row_lat, color="#666", linewidth=0.3, alpha=0.4, transform=ccrs.PlateCarree())
    ax.scatter(last, last_lat, s=3, color="#d62728", transform=ccrs.PlateCarree(), zorder=3)
    ax.add_geometries([result["outline"]], crs=ccrs.PlateCarree(), facecolor="#6f42c155",
                      edgecolor="#6f42c1", linewidth=1.5, zorder=4)

    hours = round((result["times"][-1] - result["times"][0]).total_seconds() / 3600)
    land_handle = ([Line2D([], [], color="#cdbf9f", linewidth=6, label="land (OpenDrift land mask)")]
                   if land == "opendrift" else [])
    ax.legend(handles=land_handle + [
        Line2D([], [], color="#6f42c1", linewidth=4, label=f"{slick_label} at {result['start']:%d %b %H:%M} UTC"),
        Line2D([], [], color="#666", linewidth=1, label="particle tracks (every 10th)"),
        Line2D([], [], marker="o", color="#d62728", linestyle="none", markersize=4, label=f"oil after {hours} h"),
        Line2D([], [], color="#2a6aff", linewidth=2, label="zone (approximate)"),
        Line2D([], [], color="#d35400", linewidth=2, label="zone reached"),
    ], fontsize=8, framealpha=0.9,
        **({"loc": "upper center", "bbox_to_anchor": (0.5, -0.06), "ncol": 3} if legend_below else {"loc": "lower right"}))
    ax.set_title(title, fontsize=11)
    if banner:
        ax.text(0.5, 0.97, banner, transform=ax.transAxes, ha="center", va="top", fontsize=12, color="white",
                fontweight="bold", zorder=10, bbox={"facecolor": "#c0392b", "edgecolor": "none", "pad": 4})
    fig.text(0.01, 0.01, f"Model: {result['model']}. Forcing: {result['forcing']}.", fontsize=7, color="#444", wrap=True)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path, dpi=110, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv(os.path.join(ROOT, ".env"))
    outline_file = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "detections", "2026-10-21.geojson")
    start_text = sys.argv[2] if len(sys.argv) > 2 else "2026-10-21T02:14"
    start_time = dt.datetime.fromisoformat(start_text).replace(tzinfo=dt.timezone.utc)
    res = forecast(outline_file, start_time)
    afloat = np.sum(~np.isnan(res["lon"][:, -1]))
    print(f"   {afloat} of {res['lon'].shape[0]} particles still tracked after {FORECAST_HOURS} h")
