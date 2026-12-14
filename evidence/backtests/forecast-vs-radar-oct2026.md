# Backtest: does the drift forecast match what the radar saw later?

**OilCast Al Dhafra · Milestone 3 evidence · made with `python src/forecast/compare_radar.py`**

> [!NOTE]
> **At a glance**
> - **Wind + currents matches better than wind only.** It puts oil on the Umm Al Quwain coast within 2 days (46% of particles by 48 h). It also lands near the dark patches the radar shows along that coast on 24 October: 34% of that coastal dark area has forecast oil within 3 km, against 5% for wind only.
> - **Wind only does not match.** With the light wind of 21 to 23 October, it keeps most of the oil offshore. News reports say oil reached the Umm Al Quwain beaches around 23 October.
> - **It is a rough match, not a proof.** Most of the forecast oil stays offshore, and the coastal dark patches may be partly calm water. We have no official map of where the oil really was.
> - So the alert uses the **wind + currents** run, at **72 h**.

## What we compared

The slick outline from 21 October 2026, 02:14 UTC (`data/detections/2026-10-21.geojson`: about 40 km long, 123 km²) is drifted forward with OpenDrift (OpenOil, 2,000 particles) in two ways:

- **Wind only:** ERA5 10 m wind, with the oil moving at 3% of the wind speed and the currents set to zero.
- **Wind + currents:** the same wind plus hourly surface currents from the free Open-Meteo marine API (a global ocean model on a grid of about 8 km, which includes the tides).
- **No drift:** a baseline where the oil stays where it was on 21 October.

We compare the particles with the dark patches (after the lagoon mask) in the next two full Sentinel-1 passes, which show dark patches along the Umm Al Quwain coast:

- **24 October, 14:23 UTC**, 84 h after the slick image.
- **30 October, 14:24 UTC**, 228 h (9.5 days) after the slick image.

For each one we report three numbers:

- **Particles within 3 km of a dark patch.** Does the forecast oil sit where the radar sees dark water?
- **Particles in the Umm Al Quwain coast zone.** Does the forecast bring oil to that coast?
- **Dark coastal patches with oil forecast within 3 km.** Of the dark area inside the Umm Al Quwain coast zone, how much has forecast oil within 3 km? This is the most useful number. It asks whether the forecast warned about the stretch of coast where something dark later showed up.

## Results

| Radar pass | Hours after 21 Oct image | Run | Particles within 3 km of a dark patch | Particles in UAQ coast zone | Dark coastal patches with oil forecast within 3 km | Picture |
|---|---|---|---|---|---|---|
| 2026-10-24 14:23 UTC | 84 | no drift (oil stays put) | 99% | 1% | 1% | [picture](images/forecast_vs_radar_2026-10-24.png) |
| 2026-10-24 14:23 UTC | 84 | wind only | 85% | 24% | 5% | [picture](images/forecast_vs_radar_2026-10-24.png) |
| 2026-10-24 14:23 UTC | 84 | wind + currents | 75% | 40% | 34% | [picture](images/forecast_vs_radar_2026-10-24.png) |
| 2026-10-30 14:24 UTC | 228 | no drift (oil stays put) | 82% | 1% | 9% | [picture](images/forecast_vs_radar_2026-10-30.png) |
| 2026-10-30 14:24 UTC | 228 | wind only | 85% | 33% | 80% | [picture](images/forecast_vs_radar_2026-10-30.png) |
| 2026-10-30 14:24 UTC | 228 | wind + currents | 87% | 48% | 98% | [picture](images/forecast_vs_radar_2026-10-30.png) |

Forcing used: wind only: WIND ONLY (ERA5), currents set to zero: currents switched off for this run; wind + currents: wind (ERA5) + currents (Open-Meteo marine surface currents (about 8 km grid))

<img src="images/forecast_vs_radar_2026-10-24.png" width="900" alt="Forecast oil vs radar dark patches on 24 October 2026">

<img src="images/forecast_vs_radar_2026-10-30.png" width="900" alt="Forecast oil vs radar dark patches on 30 October 2026">

## What this shows, honestly

**24 October, 84 h later: wind + currents matches better.** The tidal and coastal currents carry part of the oil south-west and strand it along the Umm Al Quwain coast. That is where the radar shows dark coastal patches, and further south-west towards Ajman and Al Hamriyah. With wind + currents, 34% of the dark coastal area in the Umm Al Quwain zone has forecast oil within 3 km. Wind only reaches 5%, and no drift 1%.

**The "within 3 km of a dark patch" number does not help on 24 October.** A broad dark band lies over the whole area where the slick was, so even "no drift" scores 99%. That band may be calm water rather than oil, as the first look noted.

**30 October, 228 h later: the comparison is weak.** After 9.5 days both runs have spread the oil over a large area. So they cover most dark coastal patches (98% for wind + currents, 80% for wind only) partly just because the oil is everywhere. A real forecast would be restarted from each new radar image long before 9 days.

**Arrival time.** With wind + currents, 46% of the particles are in the Umm Al Quwain coast zone within 48 h, 56% within 72 h and 57% within 96 h. Part of the slick's south-western end already lies inside that strip at the image time. Some oil reaches the Naqa'a area after 61 h (late on 23 October, UAE time): fewer than 1% of particles within 72 h and 14% within 96 h. News reports placed oil on the Umm Al Quwain beaches around 23 October and close to the Naqa'a plant, so the timing and place fit. We have no official map to check this properly.

## Which run the alert uses

The alert uses the **wind + currents** run with a **72 h** window. It is the run that brings oil to the coast, as really happened, and it matches the 24 October coastal patches better. 72 h is the longest window in our plan. The risk table also shows 48 h and 96 h (see `docs/working-core.md`).

## Limits

- **Not ground truth.** Dark coastal patches can be calm water near the shore, not oil. We have not compared with an official spill outline or with SkyTruth Cerulean.
- **The Open-Meteo currents come from a global model on a grid of about 8 km.** Near the coast and the lagoon they are rough. We have not checked them against Copernicus Marine yet, because we have no login.
- **The oil moves at 3% of the wind on top of model currents that may already include some wave drift.** That could double-count a little. The settings are not tuned.
- **One event.** This is one comparison, not a measured accuracy.
