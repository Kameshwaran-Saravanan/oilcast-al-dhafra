# Al Dhafra drill: a HYPOTHETICAL spill (not a real event)

**This is a drill. No oil was seen at this place on this date.** We built it to show what
OilCast would do if a slick like the real 21 October 2026 one appeared off Al Dhafra.
Our only real test event is off Umm Al Quwain (see [`../../backtests/2026-10-21/`](../../backtests/2026-10-21/)),
and this drill does not change those results.

## What we moved, and from where

- **The outline:** the real slick that Sentinel-1 picked out on 21 Oct 2026 at 02:14 UTC off Umm Al
  Quwain, stored in [`data/detections/2026-10-21.geojson`](../../../data/detections/2026-10-21.geojson).
  It is a long, thin streak of about 123 km² and about 40.5 km long.
- **The move:** its centre went from about 55.64°E 25.77°N to **52.50°E 24.40°N**. That is about
  317 km west and 153 km south. The shape is the same, with no rotation. We only
  squeezed the east-west extent by about 1%, because a degree of longitude is a little longer
  further south. The area and length in km stay the same (123.0 km² and 40.5 km). The
  moved outline is [`drill_slick.geojson`](drill_slick.geojson).
- **Where that is:** open sea north of the Shuweihat coast zone and west of the Marawah reserve zone.
  - The slick's nearest edge is **17.5 km** from the mainland coast, and its centre is 22.8 km away.
  - The nearest island is 5.5 km away.
  - The slick starts outside every zone.
  - In the north-west wind of that day, the spot is upwind of the Al Dhafra coast.
- **Land check:** OpenDrift's own land mask was checked at 4,000 points along the edge and inside the outline. All 4,000 are at sea. The
  outline also touches no land or island in the GSHHG high-resolution coastline.
- **Why not between Shuweihat and Mirfa:** open sea 15 to 20 km out between those two zones is inside
  our rough Marawah reserve box. A slick placed there would start "already in a zone". We tried it
  first: the oil started inside Marawah and then beached on the coast between the two zones.

## Which weather we used

- **Start:** 4 Dec 2026 at 14:31 UTC, the time of the real Sentinel-1C pass over this area.
  That day was the start of a north-west wind event, called a shamal. ERA5 gives 6.9 m/s at the drill spot, inside our
  3 to 12 m/s range, so radar could have seen a slick then.
- **Forecast:** 96 h of real weather, from 4 Dec to 8 Dec 2026, with the normal OilCast forecast:
  - OpenDrift OpenOil, a generic medium crude, 2,000 particles
  - ERA5 wind (Open-Meteo)
  - Open-Meteo marine surface currents, on a grid of about 8 km
  - oil moves at 3% of the wind speed, plus the current

## Result

See [`risk.md`](risk.md) and [`drift_map.png`](drift_map.png).

| Zone | Within 48 h | Within 72 h | Within 96 h | First arrival (UAE time) |
|---|---|---|---|---|
| Shuweihat coast | 47% | 47% | 47% | 4 Dec 23:31 (5 h after the image) |
| Marawah reserve | 3% | 3% | 3% | 5 Dec 10:31 (16 h) |
| Mirfa coast | 0% | 0% | 0% | not reached |

Island shores outside our zones, where the oil strands:

| Island shore | Within 48 h | Within 72 h | Within 96 h | First stranding (UAE time) |
|---|---|---|---|---|
| Sir Bani Yas Island | 34% | 38% | 40% | 5 Dec 00:31 (6 h) |
| other small islands | 2% | 3% | 5% | 5 Dec 04:31 (10 h) |

- The north-west wind pushes about half of the oil south-east, into the Shuweihat coast zone, within about a day.
- Sir Bani Yas Island lies right in the oil's path. About 2 in 5 parts of the oil end up on its shore.
  None of our zones covers this island, so the risk table alone would miss it.
- A small share drifts east into the Marawah zone.
- Mirfa is not reached in 96 h with this weather.
- "Arrival" means oil entering our rough zone box. The box reaches several km out to sea, so this is not the moment oil reaches the shore.
- "Stranding" means OpenDrift stopped the particle on land in its own land mask. We name the island from the GSHHG coastline polygon nearest to that point.
- The two Umm Al Quwain zones also show up in risk.md, at 0%.
- Confidence is MEDIUM. The wind was fine for radar, the forecast includes currents, but nobody has confirmed the slick. In a drill, nobody can.

**The map** draws OpenDrift's own land mask, the same land the oil strands on, with the coastline on top
of the oil dots. An earlier version used the GSHHG coastline in a pale colour, under the dots. The island was
there but hard to see, so the ring of stranded oil looked like it was in open water.

## The alert

[`alert.txt`](alert.txt) is the version 3 alert in English and Arabic. Its first line is
"🧪 DRILL – hypothetical spill, not a real event", and the Arabic starts with
"🧪 تمرين – تسرّب افتراضي، وليس حدثاً حقيقياً".

- **Sent on 18 Dec 2026** to our Telegram test group, as alert `drill-al-dhafra-sent-20261218T1613Z`.
  That version had no island line and said "about 12 am" for the Shuweihat arrival.
- **Now:** the files here come from a later dry run, which was not sent. The alert has a line for the
  Sir Bani Yas shore. Times between 23:30 and 00:30 read "around midnight, night of 4–5 Dec".
  The forecast numbers did not change.
- The "next satellite check" line is the real next Sentinel-1 pass over the spot after 4 Dec (7 Dec).

## Run it again

```
python src/run_core.py --drill al-dhafra             # sends the drill alert to Telegram
python src/run_core.py --drill al-dhafra --dry-run   # only prints the alert
```

The drill settings (outline, new centre, start time) are in `DRILLS` in `src/config.py`.
The code is `src/drill.py`. The drift has a fixed random seed, so a rerun gives the same numbers.

## Limits

- The slick is made up: a real outline in a place and on a date where it was not seen.
- Zones are rough boxes drawn by eye, not official boundaries. No facility locations are used.
- The forecast has not been checked against real oil in Al Dhafra waters. Our only forecast-versus-radar
  check is the October 2026 Umm Al Quwain event.
