# Routine live checks, Al Dhafra coast (since 16 December 2026)

We ran the live check on **every Sentinel-1 pass that covers the Al Dhafra area** from 16 Dec 2026
up to the newest pass available on 23 Dec 2026. That makes **3 passes checked**.

- Area: `LIVE_BOX` in `src/config.py`, the coast from Ruwais to Mirfa and the Marawah reserve. It is a broad box only.
- Each pass was run with `--dry-run`, so no Telegram message can be sent. This command checks one pass:

```
python src/live_check.py --date 2026-12-19 --dry-run
```

| Pass (UAE time) | Satellite | Dark patches found | Result | Alert sent |
|---|---|---|---|---|
| 16 Dec 2026, 18:31 | Sentinel-1C (ascending) | 290 (414 km²) | Too calm to judge | No ¹ |
| 19 Dec 2026, 06:22 | Sentinel-1C (descending) | 25 (6 km²) | Too calm to judge | No |
| 22 Dec 2026, 18:31 | Sentinel-1D (ascending) | 113 (108 km²) | Too calm to judge | No |

"Dark patches found" counts the patches that passed every filter. The km² figure is the area of their outlines.
"Too calm to judge" means the calm-scene guard fired. It fires when more than 20 patches, or more than 100 km²,
pass in one scene. Then there are too many look-alikes to trust any of them, so no alert goes out.

¹ The first run on 16 Dec, made on 18 Dec before the guard existed, sent one test message labelled UNCONFIRMED.
The current check, with the guard, sends nothing. The full story is in [`2026-12-16/README.md`](2026-12-16/README.md).

## What we see

- **No likely oil and no unconfirmed patch on any pass.** All three scenes ended as "too calm to judge".
- **The guard fired for different reasons.** On 16 Dec the wind was light, 3.0 to 4.1 m/s, and the dark area was large.
  On 19 Dec the wind was moderate, 3.5 to 8.0 m/s, and the patches were tiny, about 6 km² in all. The guard fired
  only because 25 patches is more than the limit of 20. On 22 Dec the wind was 3.7 to 7.0 m/s, and the dark
  patches hug the island shores and coastal shallows, a typical calm-water look-alike.
- **The label "too calm to judge" is too strong for 19 Dec.** A better label for a scene with many tiny patches
  would be "too many small look-alikes". A shape and size filter would also remove most of them. This is a
  known gap; we have not changed the detector.
- The wind for all three passes is from Open-Meteo's archive of weather forecasts, because ERA5 was not out yet.

## Passes not checked

On 20 Dec 2026 at 02:15 UTC, a Sentinel-1D pass touches the search box in the catalogue but covers 0% of it.
The live check needs at least 95% cover, so this pass was skipped. No pass covering the area was found
on 23 Dec 2026 when we checked, at 07:00 UTC.

## Results per pass

- [`2026-12-16/`](2026-12-16/): [result](2026-12-16/result.md), [quicklook](2026-12-16/quicklook.png), [full story](2026-12-16/README.md)
- [`2026-12-19/`](2026-12-19/): [result](2026-12-19/result.md), [quicklook](2026-12-19/quicklook.png)
- [`2026-12-22/`](2026-12-22/): [result](2026-12-22/result.md), [quicklook](2026-12-22/quicklook.png)

Each folder holds `result.md` (the numbers in words), `result.json` (every patch) and `quicklook.png` (the radar image
with the patches marked). Each run took about 4 to 7 minutes in Google Earth Engine.
