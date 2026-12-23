# Live check, Al Dhafra coast: 2026-12-19

**Result: Sea too calm to judge: too many look-alikes (25 dark patches, 6 km², pass the filters; limit 20 patches or 100 km²). No alert.**

Scene status: Sea too calm to judge: too many look-alikes. Calm-scene guard: more than 20 passing patches or more than 100 km² means no alert.

- Sentinel-1 pass: 2026-12-19 02:22 UTC, Sentinel-1C, descending, relative orbit 64. It covers 100% of the area.
- Area: the Al Dhafra coast from Ruwais to Mirfa and the Marawah reserve, box (52.6, 23.95, 53.75, 24.6) (lon/lat). A broad search box only.
- Wind at the image time: 3.5 to 8.0 m/s (mean 6.0), from Open-Meteo historical forecast (best-match models, not ERA5).
- Checked on 2026-12-23T06:52Z.

| Step | Dark area left (km²) |
|---|---|
| dark patches, land masked (first-look rule) | 4.5 |
| after lagoon / sheltered-water mask | 3.46 |
| after calm-sea check (per pixel) | 3.36 |
| after wind check | 3.36 |

Patches left after the pixel filters, then checked one by one: 25. Passing every filter: 25.


Patches that pass every filter (biggest 20 shown; all are in result.json):

| Centre (lon, lat, about 1 km) | Area (km²) | Length (km) | Sea around (dB) | Wind (m/s) |
|---|---|---|---|---|
| 53.24, 24.11 | 1.65 | 3.2 | -16.6 | 4.6 (normal) |
| 53.4, 24.23 | 0.68 | 1.7 | -16.1 | 6.5 (normal) |
| 53.26, 24.13 | 0.44 | 1.6 | -16.4 | 4.9 (normal) |
| 52.96, 24.5 | 0.41 | 1.1 | -16.8 | 7.2 (normal) |
| 53.42, 24.33 | 0.37 | 1.5 | -16.3 | 6.9 (normal) |
| 52.7, 24.15 | 0.32 | 0.9 | -17.4 | 5.1 (normal) |
| 53.31, 24.1 | 0.21 | 0.7 | -15.9 | 4.6 (normal) |
| 52.7, 24.17 | 0.19 | 0.8 | -17.6 | 5.1 (normal) |
| 53.73, 24.42 | 0.14 | 1.7 | -13.8 | 7.4 (normal) |
| 53.41, 24.33 | 0.12 | 0.6 | -16.4 | 6.8 (normal) |
| 52.7, 24.59 | 0.12 | 0.7 | -16.7 | 7.8 (normal) |
| 53.38, 24.48 | 0.11 | 0.9 | -16.1 | 7.5 (normal) |
| 53.49, 24.46 | 0.1 | 1.0 | -15.2 | 7.8 (normal) |
| 53.09, 24.32 | 0.09 | 0.4 | -16.9 | 5.9 (normal) |
| 52.65, 24.35 | 0.09 | 0.5 | -17.3 | 6.3 (normal) |
| 53.51, 24.46 | 0.08 | 0.8 | -14.9 | 7.8 (normal) |
| 53.46, 24.46 | 0.08 | 0.7 | -15.2 | 7.7 (normal) |
| 53.61, 24.44 | 0.07 | 0.6 | -14.2 | 7.5 (normal) |
| 53.59, 24.44 | 0.07 | 0.8 | -14.4 | 7.6 (normal) |
| 53.45, 24.47 | 0.07 | 0.7 | -15.3 | 7.7 (normal) |

Notes:

- The dark area can go up after the lagoon mask: that step also fixes the first-look land map, which counted far-offshore sea (no WorldCover data) as land.
- Our wind and calm-sea checks only drop a patch when the wind is below 2 m/s or above 12 m/s, or the sea around it is darker than -27 dB. In light wind just above 3 m/s, calm water over shallow banks and natural films also look dark and can pass.

Not done yet: a shape filter and the SkyTruth Cerulean cross-check. A patch that passes is only a POSSIBLE slick, never confirmed oil.

Alert sent by this run: no.

Picture: [quicklook.png](quicklook.png). Command: `python src/live_check.py`
