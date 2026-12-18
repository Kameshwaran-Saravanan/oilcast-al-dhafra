# Live check, Al Dhafra coast: 2026-12-16

**Result: 290 dark patch(es) pass all filters (UNCONFIRMED possible oil).**

- Sentinel-1 pass: 2026-12-16 14:31 UTC, Sentinel-1C, ascending, relative orbit 28. It covers 100% of the area.
- Area: the Al Dhafra coast from Ruwais to Mirfa and the Marawah reserve, box (52.6, 23.95, 53.75, 24.6) (lon/lat). A broad search box only.
- Wind at the image time: 3.0 to 4.1 m/s (mean 3.4), from Open-Meteo historical forecast (best-match models, not ERA5).
- Checked on 2026-12-18T16:44Z.

| Step | Dark area left (km²) |
|---|---|
| dark patches, land masked (first-look rule) | 234.76 |
| after lagoon / sheltered-water mask | 239.24 |
| after calm-sea check (per pixel) | 222.08 |
| after wind check | 222.08 |

Patches left after the pixel filters, then checked one by one: 290. Passing every filter: 290.


Patches that pass every filter (biggest 20 shown; all are in result.json):

| Centre (lon, lat, about 1 km) | Area (km²) | Length (km) | Sea around (dB) | Wind (m/s) |
|---|---|---|---|---|
| 53.62, 24.33 | 50.38 | 16.5 | -24.6 | 3.3 (normal) |
| 53.59, 24.51 | 48.05 | 23.7 | -24.9 | 3.2 (normal) |
| 53.38, 24.54 | 33.01 | 16.3 | -23.6 | 3.1 (normal) |
| 53.45, 24.53 | 29.55 | 11.3 | -24.1 | 3.1 (normal) |
| 53.31, 24.53 | 21.48 | 14.8 | -23.1 | 3.1 (normal) |
| 53.23, 24.56 | 20.96 | 9.1 | -22.7 | 3.1 (normal) |
| 53.7, 24.55 | 19.74 | 16.9 | -25.4 | 3.3 (normal) |
| 53.42, 24.42 | 19.38 | 10.3 | -23.1 | 3.2 (normal) |
| 53.54, 24.57 | 14.71 | 10.3 | -25.3 | 3.1 (normal) |
| 53.39, 24.36 | 11.76 | 8.7 | -21.6 | 3.3 (normal) |
| 53.62, 24.45 | 9.01 | 9.0 | -25.4 | 3.2 (normal) |
| 53.71, 24.47 | 5.6 | 5.8 | -25.4 | 3.3 (normal) |
| 53.11, 24.59 | 5.4 | 5.5 | -22.1 | 3.3 (normal) |
| 53.72, 24.53 | 4.99 | 5.9 | -25.4 | 3.3 (normal) |
| 53.68, 24.41 | 4.87 | 8.6 | -25.4 | 3.2 (normal) |
| 53.73, 24.31 | 4.56 | 6.7 | -26.2 | 3.1 (normal) |
| 53.51, 24.52 | 4.08 | 5.2 | -24.6 | 3.1 (normal) |
| 53.09, 24.53 | 3.53 | 4.0 | -20.8 | 3.3 (normal) |
| 53.73, 24.25 | 3.25 | 4.4 | -24.9 | 3.0 (normal) |
| 53.04, 24.59 | 2.76 | 2.7 | -21.3 | 3.3 (normal) |

Notes:

- The dark area can go up after the lagoon mask: that step also fixes the first-look land map, which counted far-offshore sea (no WorldCover data) as land.
- Our wind and calm-sea checks only drop a patch when the wind is below 2 m/s or above 12 m/s, or the sea around it is darker than -27 dB. In light wind just above 3 m/s, calm water over shallow banks and natural films also look dark and can pass.

Not done yet: a shape filter and the SkyTruth Cerulean cross-check. A patch that passes is only a POSSIBLE slick, never confirmed oil.

Alert sent: yes, labelled UNCONFIRMED.

Picture: [quicklook.png](quicklook.png). Command: `python src/live_check.py`

## Our reading (written by hand after looking at the picture)

All 290 dark patches passed every current filter, so by our own rule the script sent a Telegram
message labelled UNCONFIRMED. It went to the test group and had no forecast. We do **not** think this is oil:

- Almost all of the dark area is in the calmest part of the image, north-east of the Marawah islands,
  where the whole sea is dark. The wind was light, 3.0 to 4.1 m/s, just above our 3 m/s limit.
- The patches are branching, net-like shapes that follow the shallow banks and channels. A ship's
  slick is usually a long, straight or gently curved streak.
- No other source reports a spill there. We have not run a SkyTruth Cerulean check yet.

What this shows: in light wind over shallow water, our filters let look-alikes through. The calm-sea
cut-off of −27 dB was set on the October 2026 Umm Al Quwain images. The sea here measured −21 to −26 dB, so
nothing was dropped. A shape filter that drops branching, net-like patches and a stricter wind limit
near shallow banks are the obvious next steps. We have not made these changes.
