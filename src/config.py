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

# Drills: a HYPOTHETICAL spill, made by moving a real slick outline (same shape and
# size) to another place, then running the real forecast with real weather of another
# date. Used to show what OilCast would do off Al Dhafra. Never a real event.
#     python src/run_core.py --drill al-dhafra
DRILLS = {
    "al-dhafra": {
        "label": "DRILL – hypothetical spill, not a real event",
        "label_ar": "تمرين – تسرّب افتراضي، وليس حدثاً حقيقياً",
        "icon": "🧪",
        # The outline we copy: the real slick seen off Umm Al Quwain on 21 Oct 2026
        "source_outline": "data/detections/2026-10-21.geojson",
        # Where its centre goes: open sea north of the Shuweihat zone and west of the
        # Marawah zone, upwind of the Al Dhafra coast in a north-west "shamal". Its nearest
        # edge is about 17.5 km from the mainland, it touches no island and no zone.
        # (Between Shuweihat and Mirfa, open sea 15-20 km out is all inside our rough
        # Marawah box, so a slick there would start "already in a zone".)
        # A spot in open water picked for the drill, not the location of any facility.
        "drill_centre": (52.50, 24.40),
        # Real weather for the forecast: the Sentinel-1C pass over this area on
        # 4 Dec 2026 at 14:31 UTC, at the start of a north-west wind (shamal) event.
        "start_utc": "2026-12-04T14:31",
        "nearest_coast_en": "Al Dhafra",
        "nearest_coast_ar": "الظفرة",
        "out_dir": "evidence/drills/al-dhafra-drill",
    },
}

# Live check: the Al Dhafra coast from Ruwais to Mirfa and the Marawah reserve.
# A broad search box, not the location of any specific site.
#     python src/live_check.py
LIVE_BOX = (52.6, 23.95, 53.75, 24.6)

# Calm-scene guard for the live check. In light wind a whole area of sea can look dark
# (calm water over shallow banks, natural films). If more than CALM_SCENE_MAX_PATCHES
# patches, or more than CALM_SCENE_MAX_KM2 of dark area, pass all filters in one scene,
# we do not trust any of them: the scene is marked "Sea too calm to judge" and no alert
# is sent. Learned on 16 Dec 2026 (290 patches, see evidence/live/2026-12-16/README.md).
CALM_SCENE_MAX_PATCHES = 20
CALM_SCENE_MAX_KM2 = 100.0
TOO_CALM_TEXT = "Sea too calm to judge: too many look-alikes"

# Islands we can name in the risk table and alert when forecast oil strands on their
# shore OUTSIDE our zones. Each point is a rough spot inside the island (public
# geography, not a facility); the island is the coastline polygon that contains it.
# Oil on other islands outside our zones is reported as "other small islands".
NAMED_ISLANDS = {
    # label_at: where the map writes the name (open water to the east, with an arrow)
    "Sir Bani Yas Island": {"name_ar": "جزيرة صير بني ياس", "inside_point": (52.60, 24.31),
                            "label_at": (52.90, 24.29)},
}
