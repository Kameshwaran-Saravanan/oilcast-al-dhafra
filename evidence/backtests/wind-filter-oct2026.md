# Backtest: wind filter, calm-sea check and lagoon mask on the October 2026 spill

**OilCast Al Dhafra · Milestone 3 evidence · made with `python src/detect/backtest_wind.py`**

> [!NOTE]
> **At a glance**
> - **15 October (calm, before the spill) drops completely**, from 173 km² of "dark patches" to 0 km².
> - **18 October (before the spill) drops by 89%**, from 180 km² to 20 km². The 20 km² left are small scattered patches where ERA5 shows 3 to 4 m/s.
> - **The 21 October streak survives**, marked **low confidence**. ERA5 says the wind there was only about 2 m/s.
> - With a hard 3 m/s ERA5 cut, 21 October would have dropped completely. We don't use that cut, for the reasons below.

## The rules we tested

1. **Lagoon mask.** A rough outline removes the main Umm Al Quwain lagoon. Small creeks are removed where more than 60% of everything within 2 km is land. This also adds back open sea far offshore that the first-look land map wrongly left out, so on some dates the area goes **up** after this step.
2. **Calm-sea check, from the radar itself.** For each dark pixel, we take the median brightness (VV, dB) of the open sea within 4 km. If that is darker than **-27 dB**, the sea is calm there and the patch is dropped.
3. **ERA5 wind as a second signal.** ERA5 10 m wind at the image time comes from the Open-Meteo historical API, on its 0.25° grid of about 25 km. Below 2 m/s or above 12 m/s the patch is dropped. From 2 to 3 m/s it is kept with low confidence, and from 3 to 12 m/s it is normal. The numbers are in `src/config.py`.

## Results for every date

"Red area before" is the first-look rule, and it reproduces the numbers on `docs/first-look.md`. The pictures show kept patches in red, kept low-confidence patches in orange, and dropped patches in yellow, with the ERA5 wind written on each grid square.

| Date | Time (UTC) | ERA5 wind in box, m/s (mean) | Open-sea median, dB | Red area before | After lagoon mask | After calm-sea check | After ERA5 wind (final) | of which low confidence | Picture |
|---|---|---|---|---|---|---|---|---|---|
| 2026-10-15 | 02:14 | 0.5 to 1.6 (0.9) | -33.7 | 173 km² | 170 km² | 30 km² | **0 km²** | 0 km² | [picture](images/wind_2026-10-15.png) |
| 2026-10-18 | 14:24 | 1.0 to 3.8 (2.5) | -25.6 | 180 km² | 211 km² | 21 km² | **20 km²** | 8 km² | [picture](images/wind_2026-10-18.png) |
| 2026-10-21 | 02:14 | 1.1 to 2.7 (2.0) | -21.6 | 119 km² | 99 km² | 63 km² | **37 km²** | 37 km² | [picture](images/wind_2026-10-21.png) |
| 2026-10-24 | 14:23 | 2.4 to 4.3 (3.4) | -22.9 | 168 km² | 142 km² | 62 km² | **62 km²** | 7 km² | [picture](images/wind_2026-10-24.png) |
| 2026-10-27 | 02:14 | 0.6 to 2.2 (1.7) | -26.1 | 377 km² | 414 km² | 183 km² | **87 km²** | 87 km² | [picture](images/wind_2026-10-27.png) |
| 2026-10-30 | 14:24 | 1.2 to 4.6 (3.2) | -23.4 | 148 km² | 122 km² | 72 km² | **72 km²** | 0 km² | [picture](images/wind_2026-10-30.png) |
| 2026-11-02 | 02:14 | 1.1 to 3.0 (2.3) | -25.1 | 297 km² | 292 km² | 156 km² | **147 km²** | 147 km² | [picture](images/wind_2026-11-02.png) |
| 2026-11-05 | 14:23 | 1.5 to 3.9 (2.9) | -25.6 | 206 km² | 228 km² | 54 km² | **54 km²** | 16 km² | [picture](images/wind_2026-11-05.png) |

In this table, rules 2 and 3 are applied **pixel by pixel**, using each pixel's own 4 km circle and its own 25 km ERA5 square. That is a fair way to compare whole dates.

The working core (`src/run_core.py`) judges **one patch as a whole**. It takes the median brightness of the open sea in a 4 km ring around the patch, leaving out the dark patches, and the ERA5 wind interpolated at the patch's centre. For the 21 October streak these are **-21.4 dB** for the sea around it and **2.0 m/s** of ERA5 wind, which gives "kept, low confidence".

## ERA5 says about 2 m/s on 21 October, below the textbook 3 m/s

ERA5 gives 1.1 to 2.7 m/s over the whole box at 02:14 UTC on 21 October, and about 2 m/s at the streak. The textbook says radar sees oil reliably only from about 3 m/s. So a hard 3 m/s ERA5 cut would throw the 21 October streak away.

We trust the radar's own view over the model here, for three reasons:

- **ERA5 is coarse.** One ERA5 value covers about 25 × 25 km, and is a model, not a measurement. Near the coast, land and sea breezes and local gusts are easily missed.
- **The radar shows wind around the streak.** The open sea around the streak is bright and grainy, with a median of **-21.4 dB** in the 4 km ring. On the calm days the sea is far darker: the median background under the patches is -32.7 dB on 15 October and -31.7 dB on 18 October. A sea that bright scatters the radar back, which only happens when there is enough wind to roughen it.
- **The shape fits oil, not calm water.** A long, sharp-edged streak inside a rough sea is the classic look of a slick. Calm water looks like broad, blurry areas, as on 15 and 18 October.

So ERA5 still counts, but as a confidence signal. Between 2 and 3 m/s we keep the patch and say "low confidence" in the alert.

## How we chose -27 dB

We measured the median sea background (within 4 km) under the dark patches on the two calm days before the spill, and around the 21 October streak:

| Date | Background under dark patches: 10th / 25th / 50th / 75th / 90th percentile | Around the streak area | Whole open sea in the box |
|---|---|---|---|
| 15 Oct (calm, before the spill) | -35.9 / -34.6 / -32.7 / -29.1 / -24.7 dB | -30.5 dB | -33.7 dB |
| 18 Oct (calm, before the spill) | -34.3 / -33.0 / -31.7 / -29.5 / -26.9 dB | -30.5 dB | -25.6 dB |
| 21 Oct (streak) | -30.1 / -28.8 / -24.4 / -21.9 / -20.9 dB | -23.3 dB | -21.6 dB |

On the calm days, three quarters of the patch pixels sit in a sea darker than about -29 dB. Around the 21 October streak the sea is about -23 dB. We put the threshold at **-27 dB**, about halfway between the two, so that most calm-day patches drop and the streak keeps a safety margin of a few dB.

This was measured on one area in one month. It needs checking on more dates and other places, especially Al Dhafra.

## What each rule does

- **Lagoon mask.** It removes the Umm Al Quwain lagoon and creeks, which were red on every date. Where the total area goes up, the reason is the offshore sea added back, not new lagoons.
- **Calm-sea check.** This rule does most of the work. It removes 82% of the area on 15 October and 90% on 18 October, against 36% on 21 October.
- **ERA5 wind.** It removes the last 30 km² on 15 October (wind under 2 m/s everywhere). On 21 October it cuts the area from 63 to 37 km², because one 25 km square over the middle of the streak has 1.8 m/s. Applied square by square, the wind rule can cut a single slick in half. That is why the core judges the whole patch by the wind at its centre.
- **After the spill** (24 October to 5 November), 54 to 147 km² remain on each date. Some of it is probably oil drifting along the coast, and some is look-alikes. We have not checked these dates against an official map.

## Honest limits

- **Brightness also depends on the radar's viewing angle.** The same sea looks darker at the far edge of a Sentinel-1 strip than at the near edge. The -27 dB threshold does not correct for this yet. A fairer version would compare against the expected brightness for that angle and wind.
- **The very darkest middle of the 21 October streak is not marked at all**, here or in the first look. It is probably below the radar's noise floor, so those pixels drop out when the image is converted to decibels. The core fills this hole when it draws the outline.
- **ERA5 arrives about 5 days late**, so live alerts will need a forecast wind instead.
- **One event, one month.** These numbers are a first check, not a measured false-alarm rate.
