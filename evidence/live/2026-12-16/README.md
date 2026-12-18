# Live check, 16 Dec 2026: a false alarm, and the guard we added

**Current result: "Sea too calm to judge: too many look-alikes". No alert.**
We read the dark patches as calm water over shallow banks, not oil.

## The pass

Sentinel-1C, 16 Dec 2026 at 14:31 UTC (18:31 UAE time), ascending, relative orbit 28. It covers 100% of
the area checked, the Al Dhafra coast from Ruwais to Mirfa and the Marawah reserve.
The wind at the image time was 3.0 to 4.1 m/s. ERA5 was not out yet, so the wind is from Open-Meteo's archive of weather forecasts.

## What happened first (18 Dec 2026, 16:44 UTC)

- All 290 dark patches passed every filter we had then. They cover 222 km² of dark pixels.
  Their outlines add up to 414 km², because outlines join pieces less than 300 m apart.
- By our rule, "send only if something passes all filters, labelled UNCONFIRMED", the script
  sent one Telegram message to our test group. It was labelled UNCONFIRMED, had no forecast, and said
  the wind was light and most patches were probably look-alikes.
- That run is kept as [`first_run_result.json`](first_run_result.json) and
  [`first_run_quicklook.png`](first_run_quicklook.png).

## Why it was a false alarm

- **Light wind:** 3.0 to 4.1 m/s, just above our 3 m/s limit. In light wind, smooth water looks dark to radar.
- **Where:** almost all of the dark area is north-east of the Marawah islands, over calm,
  shallow banks and channels. It is the darkest part of the whole image.
- **Shape:** the patches are branching, net-like shapes that follow the banks. A ship's slick
  is usually one long, straight or gently curved streak.
- **Why our filters let it through:** the sea around the patches measured about −21 to −26 dB. Our
  calm-sea cut-off, −27 dB, was tuned on the October 2026 Umm Al Quwain images, so it dropped nothing here.
  We have no shape filter and no SkyTruth Cerulean check yet.

## What we changed

**Calm-scene guard** in `src/live_check.py`, with limits in `src/config.py`.
- If more than 20 patches, or more than 100 km² of patch outlines, pass the filters in one scene, the live
  check sends no alert.
- It marks the scene "Sea too calm to judge: too many look-alikes" and saves that in `result.json`,
  as `scene_status` and `calm_scene_guard`.

Re-run on 18 Dec 2026 with `--dry-run` (nothing sent): the same 290 patches pass the filters, the
guard triggers, and the result is "Sea too calm to judge". See [`result.md`](result.md) and
[`quicklook.png`](quicklook.png).

Also fixed: the Arabic half of the UNCONFIRMED message started a line with "Sentinel-1 2026-12-16",
which phones lay out left-to-right. Arabic lines now start with an Arabic word.

## Command

```
python src/live_check.py --date 2026-12-16 --dry-run
```

Lesson written up in [`docs/lessons-learned.md`](../../../docs/lessons-learned.md).
