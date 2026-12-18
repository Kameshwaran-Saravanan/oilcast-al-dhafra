# Lessons learned

Things that went wrong or surprised us, and what we changed. Newest first.

## 18 Dec 2026: a calm sea fooled the live check

**What happened.** We ran the detector on the newest Sentinel-1 pass over the Al Dhafra coast:
Sentinel-1C on 16 Dec 2026 at 14:31 UTC. All 290 dark patches, about 222 km², passed every filter.
By our rule, the script sent a Telegram message to the test group, labelled UNCONFIRMED and with no forecast.

**Why it was a false alarm.**
- The wind was light, 3.0 to 4.1 m/s, just above our 3 m/s limit.
- Almost all the dark area was north-east of the Marawah islands, over calm, shallow banks and channels.
- The patches were branching, net-like shapes that follow the banks. A ship's slick is usually one long streak.
- The sea around the patches measured about −21 to −26 dB. Our calm-sea cut-off is −27 dB, which we
  tuned on the October 2026 Umm Al Quwain images, so nothing was dropped.

**What we changed.**
- **Calm-scene guard.** If more than 20 patches, or more than 100 km² in total, pass the filters in
  one scene, the live check sends no alert. It marks the scene "Sea too calm to judge: too many look-alikes"
  and saves that in the result. The 16 Dec scene now gets that label. The limits live in `src/config.py`.
- Still to do: a shape filter for branching, net-like patches, and a check against SkyTruth Cerulean.

Evidence: [`evidence/live/2026-12-16/`](../evidence/live/2026-12-16/).

## 18 Dec 2026: the drill map hid an island

**What happened.** On the Al Dhafra drill map, a ring of oil dots seemed to float in open water at
about 24.3°N 52.6°E. That ring is oil stranding on the shore of Sir Bani Yas Island. The island was
drawn, from the GSHHG coastline, but in a pale colour under the dots, so it was easy to miss. Our risk table
only covered our zones, so it said nothing about this island.

**What we changed.**
- The drill map now draws OpenDrift's own land mask, the land the oil really strands on, with the coastline on top.
- The risk check now also reports oil that strands on island shores outside our zones. In the drill,
  about 38% of the oil reaches the shore of Sir Bani Yas Island within 72 h. That goes into risk.md, summary.json and the alert.

Evidence: [`evidence/drills/al-dhafra-drill/`](../evidence/drills/al-dhafra-drill/).

## 18 Dec 2026: alert wording

- "About 12 am" is easy to read as noon or as the wrong day. Times from 23:30 to 00:30 UAE time
  now read "around midnight, night of 4–5 Dec", and the Arabic says "نحو منتصف الليل، ليلة 4–5 ديسمبر".
- An Arabic line that starts with Latin text or a number, such as "Sentinel-1 2026-12-16 …", is shown
  left-to-right on phones and reads in the wrong order. Arabic lines now always start with an Arabic word,
  for example "صورة القمر الصناعي Sentinel-1 بتاريخ …". The alert code refuses to build a message that
  breaks this rule.
