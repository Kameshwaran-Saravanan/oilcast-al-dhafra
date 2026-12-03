"""Shared settings for SheenWatch Al Dhafra."""

# Rough study box over the Al Dhafra coast and the Marawah reserve.
# Format: (min longitude, min latitude, max longitude, max latitude).
# This is a broad search area, not the location of any specific site.
STUDY_BOX = (51.5, 23.8, 54.0, 25.0)

# Sentinel-1 radar detects oil reliably only in light-to-moderate wind.
MIN_WIND_MS = 3.0
MAX_WIND_MS = 12.0

# How far ahead the drift forecast runs, in hours.
FORECAST_HOURS = 72
