# Live check, Al Dhafra coast: 2026-12-22

**Result: Sea too calm to judge: too many look-alikes (113 dark patches, 108 km², pass the filters; limit 20 patches or 100 km²). No alert.**

Scene status: Sea too calm to judge: too many look-alikes. Calm-scene guard: more than 20 passing patches or more than 100 km² means no alert.

- Sentinel-1 pass: 2026-12-22 14:31 UTC, Sentinel-1D, ascending, relative orbit 28. It covers 100% of the area.
- Area: the Al Dhafra coast from Ruwais to Mirfa and the Marawah reserve, box (52.6, 23.95, 53.75, 24.6) (lon/lat). A broad search box only.
- Wind at the image time: 3.7 to 7.0 m/s (mean 5.1), from Open-Meteo historical forecast (best-match models, not ERA5).
- Checked on 2026-12-23T06:59Z.

| Step | Dark area left (km²) |
|---|---|
| dark patches, land masked (first-look rule) | 64.89 |
| after lagoon / sheltered-water mask | 60.94 |
| after calm-sea check (per pixel) | 60.63 |
| after wind check | 60.63 |

Patches left after the pixel filters, then checked one by one: 113. Passing every filter: 113.


Patches that pass every filter (biggest 20 shown; all are in result.json):

| Centre (lon, lat, about 1 km) | Area (km²) | Length (km) | Sea around (dB) | Wind (m/s) |
|---|---|---|---|---|
| 53.4, 24.34 | 18.27 | 8.3 | -22.6 | 5.2 (normal) |
| 53.4, 24.23 | 9.56 | 8.7 | -22.2 | 4.9 (normal) |
| 53.3, 24.32 | 8.58 | 7.2 | -21.7 | 5.1 (normal) |
| 53.25, 24.12 | 6.79 | 6.3 | -21.2 | 4.5 (normal) |
| 52.82, 24.19 | 4.73 | 5.8 | -19.1 | 5.2 (normal) |
| 53.3, 24.12 | 4.67 | 5.8 | -21.4 | 4.5 (normal) |
| 53.41, 24.19 | 3.01 | 5.3 | -21.9 | 4.9 (normal) |
| 53.24, 24.31 | 2.44 | 4.3 | -21.2 | 4.9 (normal) |
| 53.41, 24.41 | 2.36 | 4.0 | -21.6 | 5.7 (normal) |
| 53.47, 24.24 | 2.34 | 4.1 | -22.2 | 5.1 (normal) |
| 53.08, 24.35 | 2.27 | 2.2 | -20.4 | 5.5 (normal) |
| 53.31, 24.27 | 2.19 | 3.1 | -22.6 | 4.9 (normal) |
| 53.21, 24.15 | 1.88 | 2.6 | -20.7 | 4.6 (normal) |
| 53.1, 24.33 | 1.83 | 1.9 | -20.9 | 5.3 (normal) |
| 53.56, 24.08 | 1.75 | 2.0 | -23.9 | 4.4 (normal) |
| 53.36, 24.12 | 1.72 | 3.4 | -21.7 | 4.5 (normal) |
| 53.25, 24.15 | 1.69 | 4.5 | -21.1 | 4.6 (normal) |
| 53.4, 24.26 | 1.68 | 2.5 | -22.4 | 5.0 (normal) |
| 52.88, 24.19 | 1.42 | 2.9 | -19.3 | 5.1 (normal) |
| 53.19, 24.31 | 1.36 | 3.3 | -20.6 | 5.0 (normal) |

Notes:

- The dark area can go up after the lagoon mask: that step also fixes the first-look land map, which counted far-offshore sea (no WorldCover data) as land.
- Our wind and calm-sea checks only drop a patch when the wind is below 2 m/s or above 12 m/s, or the sea around it is darker than -27 dB. In light wind just above 3 m/s, calm water over shallow banks and natural films also look dark and can pass.

Not done yet: a shape filter and the SkyTruth Cerulean cross-check. A patch that passes is only a POSSIBLE slick, never confirmed oil.

Alert sent by this run: no.

Picture: [quicklook.png](quicklook.png). Command: `python src/live_check.py`
