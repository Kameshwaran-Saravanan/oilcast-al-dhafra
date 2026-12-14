"""Shared settings for OilCast Al Dhafra."""

# Rough study box over the Al Dhafra coast and the Marawah reserve.
# Format: (min longitude, min latitude, max longitude, max latitude).
# This is a broad search area, not the location of any specific site.
STUDY_BOX = (51.5, 23.8, 54.0, 25.0)

# Sentinel-1 radar detects oil reliably only in light-to-moderate wind (textbook: 3 to 12 m/s).
# ERA5 wind (a 25 km model) is a second signal that sets confidence, not a hard cut:
#   below WIND_DROP_BELOW_MS or above MAX_WIND_MS   -> drop the patch
#   WIND_DROP_BELOW_MS to MIN_WIND_MS               -> keep, but "low confidence"
#   MIN_WIND_MS to MAX_WIND_MS                      -> normal
WIND_DROP_BELOW_MS = 2.0
MIN_WIND_MS = 3.0
MAX_WIND_MS = 12.0

# Calm-sea check from the radar itself: if the open sea around a dark patch
# (median VV, within CALM_SEA_RADIUS_M) is darker than CALM_SEA_DB, the sea is
# calm there and the patch is unreliable, so it is dropped.
CALM_SEA_RADIUS_M = 4000
CALM_SEA_DB = -27.0  # chosen from the October 2026 data, see evidence/backtests/wind-filter-oct2026.md

# How far ahead the drift forecast runs, in hours. The risk table shows every
# window in RISK_WINDOWS_HOURS; the alert uses ALERT_HOURS (72 h: the longest
# window in our plan, and long enough to show the coast being reached).
FORECAST_HOURS = 96
RISK_WINDOWS_HOURS = (48, 72, 96)
ALERT_HOURS = 72

# Past events the core can replay end to end:  python src/run_core.py --event 2026-10-21
EVENTS = {
    "2026-10-21": {
        "label": "TEST – replay of a real spill on 21 Oct 2026",
        "label_ar": "اختبار – إعادة عرض لتسرّب حقيقي في 21 أكتوبر 2026",
        # Area of the radar image we look at (the October 2026 spill box from the first look)
        "scene_box": (55.2, 25.4, 56.0, 26.0),
        # Where to look for the main slick (around the streak seen on 21 Oct)
        "slick_search_box": (55.40, 25.60, 55.80, 25.97),
        "nearest_coast_en": "Umm Al Quwain",
        "nearest_coast_ar": "أم القيوين",
    },
}
