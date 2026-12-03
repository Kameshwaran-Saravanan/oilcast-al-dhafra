"""
Run this once on each laptop:   python src/check_setup.py

1. Checks that the main Python packages are installed.
2. Logs in to Google Earth Engine (opens a browser the first time only).
3. Counts Sentinel-1 radar images over the Al Dhafra coast in October 2026.
"""
import importlib
import os
import sys

from config import STUDY_BOX

# import name -> pip package name
PACKAGES = {
    "numpy": "numpy",
    "skimage": "scikit-image",
    "xarray": "xarray",
    "rasterio": "rasterio",
    "geopandas": "geopandas",
    "shapely": "shapely",
    "requests": "requests",
    "dotenv": "python-dotenv",
    "ee": "earthengine-api",
    "copernicusmarine": "copernicusmarine",
    "opendrift": "opendrift",
    "streamlit": "streamlit",
    "folium": "folium",
    "streamlit_folium": "streamlit-folium",
    "telegram": "python-telegram-bot",
}


def check_packages():
    print("1) Checking Python packages")
    os.environ.setdefault("STREAMLIT_LOG_LEVEL", "error")  # hide a harmless Streamlit warning
    missing = []
    for import_name, pip_name in PACKAGES.items():
        try:
            importlib.import_module(import_name)
            print(f"   ok       {pip_name}")
        except Exception as exc:  # noqa: BLE001 - show any import problem
            print(f"   MISSING  {pip_name}  ({exc.__class__.__name__}: {exc})")
            missing.append(pip_name)
    return missing


def check_earth_engine():
    print("\n2) Checking Google Earth Engine")
    import ee
    from dotenv import load_dotenv

    load_dotenv()
    project = os.getenv("EE_PROJECT")
    if not project:
        print("   EE_PROJECT is empty. Put your Google Cloud project ID in the .env file.")
        return False

    ee.Authenticate()  # opens a browser the first time; reuses saved login after that
    ee.Initialize(project=project)

    box = ee.Geometry.Rectangle(list(STUDY_BOX))
    images = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filterBounds(box)
        .filterDate("2026-10-01", "2026-11-01")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
    )
    count = images.size().getInfo()
    print(f"   Earth Engine works. Sentinel-1 images over the Al Dhafra coast in Oct 2026: {count}")
    return True


if __name__ == "__main__":
    missing = check_packages()
    if missing:
        print("\nInstall the missing packages first:  pip install -r requirements.txt")
        sys.exit(1)
    ok = check_earth_engine()
    print("\nAll good. You're ready to build." if ok else "\nFix the Earth Engine step above, then run this again.")
