# First look: the October 2026 tanker spill in Sentinel-1 radar

*Check-in 2, first piece of work. Made with [`src/detect/first_look.py`](../src/detect/first_look.py).*

## What we wanted to find out

In late October 2026 a crude tanker leaked oil roughly 13 nautical miles west of Al Jazeera (Ras Al Khaimah). The oil spread toward the beaches of Umm Al Quwain and came within about 2 km of a desalination plant. It was reported around 20 to 25 October.

This is the same kind of event OilCast must warn Al Dhafra about. So before building anything for Al Dhafra, we asked two questions:

1. Can free Sentinel-1 radar images show this spill?
2. Can a very simple rule ("much darker than the sea around it") pick it out?

## How we did it

1. **Find images.** Sentinel-1 radar images (IW mode, VV polarisation) from Google Earth Engine, over a box from 55.2°E to 56.0°E and 25.4°N to 26.0°N, from 15 October to 5 November 2026.
2. **Convert to decibels (dB).** Radar brightness is easier to compare on a log scale. Calm or oily water is very dark, and rough sea is brighter.
3. **Smooth the speckle.** Radar images are grainy, so we use a small median filter (60 m).
4. **Mask the land.** We keep only water, using the ESA WorldCover map (class "permanent water bodies").
5. **Colour dark patches red.** A sea pixel is marked when it is at least 3 dB darker than the average sea within 3 km of it. Dark spots smaller than about 20 pixels (50 m pixels) are dropped.

Each date has two pictures: the plain radar image (*radar*) and the same image with dark patches in red (*patches*).

## Images found

Sentinel-1 passed over the spill area every 1 to 3 days. Eight passes covered the whole box, and three more covered only a corner (27%), so we skipped those.

| Date (UTC) | Satellite and pass | Covers box | Red area | Pictures |
|---|---|---|---|---|
| 15 Oct, 02:14 | Sentinel-1C, morning (descending) | 100% | about 173 km² | [radar](images/spill_2026-10-15_radar.png), [patches](images/spill_2026-10-15_patches.png) |
| 18 Oct, 14:24 | Sentinel-1D, evening (ascending) | 100% | about 180 km² | [radar](images/spill_2026-10-18_radar.png), [patches](images/spill_2026-10-18_patches.png) |
| 19 Oct, 14:15 | Sentinel-1C, evening | 27% | skipped | |
| **21 Oct, 02:14** | **Sentinel-1D, morning** | **100%** | **about 119 km²** | [radar](images/spill_2026-10-21_radar.png), [patches](images/spill_2026-10-21_patches.png) |
| 24 Oct, 14:23 | Sentinel-1C, evening | 100% | about 168 km² | [radar](images/spill_2026-10-24_radar.png), [patches](images/spill_2026-10-24_patches.png) |
| 25 Oct, 14:16 | Sentinel-1D, evening | 27% | skipped | |
| 27 Oct, 02:14 | Sentinel-1C, morning | 100% | about 377 km² | [radar](images/spill_2026-10-27_radar.png), [patches](images/spill_2026-10-27_patches.png) |
| 30 Oct, 14:24 | Sentinel-1D, evening | 100% | about 148 km² | [radar](images/spill_2026-10-30_radar.png), [patches](images/spill_2026-10-30_patches.png) |
| 31 Oct, 14:15 | Sentinel-1C, evening | 27% | skipped | |
| 2 Nov, 02:14 | Sentinel-1D, morning | 100% | about 297 km² | [radar](images/spill_2026-11-02_radar.png), [patches](images/spill_2026-11-02_patches.png) |
| 5 Nov, 14:23 | Sentinel-1C, evening | 100% | about 206 km² | [radar](images/spill_2026-11-05_radar.png), [patches](images/spill_2026-11-05_patches.png) |

## What we see

### 21 October: the clearest picture, and the most slick-like shape

![Radar, 21 October 2026](images/spill_2026-10-21_radar.png)

![Dark patches, 21 October 2026](images/spill_2026-10-21_patches.png)

The sea is fairly rough and grey on this morning, which is good for spotting oil. One long, narrow dark streak stands out. It runs about 35 to 40 km from southwest to northeast, from about 55.45°E 25.66°N to about 55.72°E 25.92°N, and has sharp edges and a wider "head" at its northern end. It starts offshore between Umm Al Quwain and Ras Al Khaimah, in the area where the leak was reported, and it was seen at the start of the reported period.

A long, sharp-edged dark streak in an otherwise rough sea is the typical look of an oil slick. The simple red rule marks most of it. **This is still only a possible slick.** We have not matched it against an official map of the spill.

### 24 and 30 October: harder to read

![Radar, 24 October 2026](images/spill_2026-10-24_radar.png)

![Radar, 30 October 2026](images/spill_2026-10-30_radar.png)

On 24 October a broad dark band lies along the coast with some darker shapes inside it. On 30 October there are broken dark patches with sharp edges close to the Umm Al Quwain coast. Either could be oil drifting toward the shore, which fits the reports, or simply calm water near the coast. We cannot tell from these images alone.

### 15 and 18 October: before the spill, and already full of "dark patches"

![Dark patches, 15 October 2026](images/spill_2026-10-15_patches.png)

Before the reported spill, much of the sea is already very dark, and the red rule marks about as much area (173 and 180 km²) as on 21 October (119 km²). The most likely reason is low wind. With little wind the sea is smooth, and smooth water looks dark to radar just like oil does.

This is the most important lesson from this first look. **The total red area does not tell spill days from calm days.** The shape and the sea around a patch matter more.

### Other things in the images

- **Lagoons.** The Umm Al Quwain lagoons and creeks are marked red on every date. They count as water in the land map but are sheltered and calm, so they will need their own mask.
- **Ships.** Small bright dots are ships. Some have thin dark tails behind them.
- **A straight dotted bright line** crosses the sea in the same place on every morning pass. Because it never moves, it is not oil. It is probably an artefact of the image or a fixed structure.

## Our study area: the Al Dhafra coast

![Al Dhafra study box](images/al_dhafra_study_box.png)

This is the area OilCast will watch, from 51.5°E to 54.0°E and 23.8°N to 25.0°N (`STUDY_BOX` in `src/config.py`). It is a broad search box, not the location of any specific site, and we do not mark plant locations.

The box is wider than one satellite strip. So this picture joins the most recent passes, from 28 November to 9 December 2026. The straight seams and changes in brightness are where one pass meets another, taken on different days with different wind.

Google Earth Engine found **53 Sentinel-1 images** of this box in October 2026. One satellite pass is often split into two or three image files, so the number of separate looks is smaller. Over the spill area, a new pass arrived every 1 to 3 days.

## Honest limits

- **Dark is not the same as oil.** Calm water, low wind, rain cells, sheltered lagoons and natural films (for example algae) all look dark in radar. These are called look-alikes. Without more checks, many red patches will be false alarms, as the 15 and 18 October images show.
- **No wind filter yet.** Radar only finds oil reliably when the wind is about 3 to 12 m/s. **The wind filter comes next**: we will skip images, or parts of images, where the wind is too low or too high, using Open-Meteo wind data.
- **No shape or size rules yet.** A next step is to keep long, sharp-edged patches like the one on 21 October and drop blurry, wide areas.
- **Not checked against the truth yet.** We have not compared our patches with an official outline of the spill or with SkyTruth Cerulean detections. Until then we cannot say how accurate this is.
- **The land map is not perfect at the coast.** Oil right at the shoreline or inside harbours may be masked out, and sheltered lagoons are kept in.
- **The settings are first guesses.** The 3 dB, 3 km and 20-pixel values were picked by eye for this first look and have not been tuned.

## Next steps

1. Add the wind filter (Open-Meteo, 3 to 12 m/s).
2. Add simple shape rules (long and narrow, sharp edges) and mask the lagoons.
3. Compare with SkyTruth Cerulean and any official spill outline for 20 to 25 October.
4. Use the 21 October streak as the first test case for the drift forecast (OpenDrift), toward Milestone 3 on 15 December.

## How to run it again

```bash
source .venv/bin/activate
python src/detect/first_look.py
```

It takes about 5 minutes and rewrites the PNGs in `docs/images/`. It needs `EE_PROJECT` set in `.env`.

*Contains modified Copernicus Sentinel data 2026, processed with Google Earth Engine. Land mask: ESA WorldCover 2021.*
