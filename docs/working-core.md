# OilCast Al Dhafra: working core

**Radar spots possible oil at sea, a drift forecast shows where it goes, and site teams get a bilingual Telegram alert before it reaches desalination intakes or the coast.**

Milestone 3 · Tatweer Hackathon Edition 2 · Track 1: Environment · Team Infra Nova

**Demo video: [watch on YouTube](https://youtu.be/2ttpRYviev4)**

**Judges: start here → [JUDGES.md](../JUDGES.md)**, with a 5-minute run that needs no accounts.

Test event: a real oil streak off Umm Al Quwain, seen by Sentinel-1 on 21 October 2026.

## Results at a glance

| Result | Evidence link |
|---|---|
| The full pipeline runs end to end: radar detection → drift forecast → risk check → Telegram alert. One command: `python src/run_core.py --event 2026-10-21` | [`src/run_core.py`](../src/run_core.py), [run outputs](../evidence/backtests/2026-10-21/) |
| Tested by 2 UAE professionals (utility operations; oil and gas engineering; both 10+ years). Clarity 5/5, usefulness 5/5. | [Tester summary](../evidence/testing/summary.md) |
| The forecast with wind + currents matched the next radar pass: 34% of the dark coastal area had forecast oil within 3 km, against 5% for wind only. | [Forecast vs radar](../evidence/backtests/forecast-vs-radar-oct2026.md) |
| The calm-sea check removed 100% (15 Oct) and 89% (18 Oct) of false dark patches on calm days before the spill. | [Wind-filter backtest](../evidence/backtests/wind-filter-oct2026.md) |

## Tested with real people

Two people outside the team tested the alert on 14 December 2026. Both agreed first that their anonymous answers may be published.

| Tester | Sector | Experience | Clarity | Usefulness | Trust | What they chose |
|---|---|---|---|---|---|---|
| Tester 1 | Water/electricity utility, network operations | 10+ yrs | 5 | 5 | 5 | Confirm |
| Tester 2 | Oil and gas, materials engineer | 10+ yrs | 5 | 5 | 4 | Not sure |

Ratings are from 1 to 5. "What they chose" is the button they would tap under the alert.

### What we learned

- Both found where the oil was and saw that the system was not very sure.
- Neither gave the exact arrival time. Both answered "next 3 days".
- Both asked who to contact and what to do next.
- Both need 1 to 2 days of warning, and both accept about 1 false alarm in 5.

### What we changed (version 3)

- A "What to do now" section that depends on the risk level.
- A "Who to contact" line, with roles only.
- Plain likelihood words (LIKELY / POSSIBLE / UNLIKELY) and arrival times like "23 Oct, about 7 pm UAE time".
- The time of the next satellite check.
- Three reply buttons that say what the person saw: "I can see oil", "No oil seen", "Can't check".

Evidence: [tester summary](../evidence/testing/summary.md) · [anonymous form answers](../evidence/testing/form-responses.csv) · [Telegram button taps](../evidence/testing/alert-responses.csv)

## The alert (version 3)

<table>
<tr>
<td align="center" valign="top"><img src="images/alert-telegram.png" width="360" alt="The version 3 alert as received in Telegram"><br><sub>Telegram alert as received</sub></td>
<td align="center" valign="top"><img src="images/drift_map.png" width="420" alt="72 hour oil drift forecast from the 21 October 2026 slick"><br><sub>72 h drift forecast</sub></td>
</tr>
</table>

<details>
<summary>English text of the alert</summary>

⚠️ TEST – replay of a real spill on 21 Oct 2026<br>
Possible oil at sea: a long, thin patch of possible oil, about 40 km long, about 14 km off the Umm Al Quwain coast (see map).<br>
Areas at risk in the next 3 days:<br>
• Umm Al Quwain coast: LIKELY. About half of the oil could get there; some oil is already near the shore.<br>
• Naqa'a desalination area (approx.): UNLIKELY. Less than 1 in 100 parts of the oil could get there; first oil could arrive 23 Oct, about 7 pm UAE time.<br>
How sure are we: LOW. The wind was weak, which makes the satellite less reliable, and nobody has confirmed the oil yet.<br>
What to do now:<br>
• Tell your site safety team and keep watching for updates.<br>
• Check the shoreline near your site for an oily sheen or smell.<br>
• Get ready to protect water intakes, for example with floating booms.<br>
Who to contact: your site safety team first. If oil is confirmed, inform the local environment authority.<br>
Next satellite check: 24 Oct, about 6 pm UAE time.<br>
Tap ✅ if you can see oil, ❌ if you looked and saw none, or ❔ if you can't check.

</details>

<details>
<summary>Arabic version</summary>

<div dir="rtl" lang="ar">
⚠️ اختبار – إعادة عرض لتسرّب حقيقي في 21 أكتوبر 2026<br>
زيت محتمل في البحر: بقعة طويلة ورفيعة طولها نحو 40 كم، على بعد نحو 14 كم من ساحل أم القيوين (انظر الخريطة).<br>
المناطق المهددة خلال 3 أيام:<br>
• ساحل أم القيوين: مرجّح. قد يصل نحو نصف الزيت إلى هناك؛ بعض الزيت قرب الشاطئ بالفعل.<br>
• منطقة محطة تحلية النقعة (تقريبية): غير مرجّح. قد يصل أقل من 1 من كل 100 جزء من الزيت إلى هناك؛ أول وصول 23 أكتوبر نحو 7 مساءً بتوقيت الإمارات.<br>
ما مدى تأكدنا: منخفض. كانت الرياح ضعيفة، وهذا يجعل صور القمر الصناعي أقل دقة، ولم يؤكد أحد وجود الزيت بعد.<br>
ماذا تفعل الآن:<br>
• أبلغ فريق السلامة في موقعك وتابع التحديثات.<br>
• افحص الشاطئ القريب من موقعك بحثاً عن لمعان زيتي أو رائحة زيت.<br>
• استعد لحماية مآخذ المياه، مثلاً بالحواجز العائمة.<br>
بمن تتصل: فريق السلامة في موقعك أولاً. وإذا تأكد وجود الزيت، أبلغ الجهة البيئية المحلية.<br>
الفحص التالي بالقمر الصناعي: 24 أكتوبر نحو 6 مساءً بتوقيت الإمارات.<br>
اضغط ✅ إذا رأيت زيتاً، أو ❌ إذا بحثت ولم ترَ زيتاً، أو ❔ إذا لم تستطع التحقق.
</div>

</details>

## Al Dhafra drill

<img src="../evidence/drills/al-dhafra-drill/drift_map.png" width="720" alt="Drift forecast for a hypothetical drill spill off Al Dhafra">

**Hypothetical, not a real event.** We moved the real 21 October slick outline, with the same shape and size, to open sea off
Shuweihat. Then we drifted it with the real weather of 4 December 2026, the start of a north-west wind.

| Where the oil goes | Within 48 h | Within 72 h | Within 96 h | First arrival (UAE time) |
|---|---|---|---|---|
| Shuweihat coast zone | 47% | 47% | 47% | 4 Dec 23:31 (5 h) |
| Sir Bani Yas Island shore (not a zone) | 34% | 38% | 40% | 5 Dec 00:31 (6 h) |
| Marawah reserve zone | 3% | 3% | 3% | 5 Dec 10:31 (16 h) |
| Mirfa coast zone | 0% | 0% | 0% | not reached |

Command: `python src/run_core.py --drill al-dhafra --dry-run` · [Drill evidence](../evidence/drills/al-dhafra-drill/)

## Live check on new radar

- We ran the detector on the newest Sentinel-1 pass over Ruwais, Mirfa and Marawah: 16 December 2026, 14:31 UTC.
- The wind was light, 3 to 4 m/s, and 290 dark patches passed every filter. They were calm water over shallow banks
north-east of Marawah, not oil.
- Our first run sent an UNCONFIRMED message to the test group, which was a false alarm.
- We added a **calm-scene guard**. If more than 20 patches, or more than 100 km², pass in one scene, the scene is marked
"Sea too calm to judge: too many look-alikes" and no alert is sent. The re-run gives that result.

Command: `python src/live_check.py --dry-run` · [Live-check evidence](../evidence/live/2026-12-16/) · [Lessons learned](lessons-learned.md)

## How it works

| Step | What it does | Tool |
|---|---|---|
| Detect | Finds dark patches in Sentinel-1 radar, masks land and lagoons, and checks that the sea around them is not just calm. | Google Earth Engine |
| Forecast | Drifts 2,000 oil particles for 96 h with wind and ocean currents. | OpenDrift (OpenOil), ERA5 wind, Open-Meteo currents |
| Risk | Works out which zones the oil reaches, how much, and the first arrival time. | Python, Shapely |
| Alert | Sends a bilingual Telegram alert with reply buttons. Every tap is logged without names. | Telegram Bot API |

## Forecast vs what the radar saw next

We drifted the 21 October slick forward and compared it with the next radar pass, on 24 October (84 h later). The number is the share of the dark coastal area with forecast oil within 3 km.

| Forecast run | Match on 24 Oct |
|---|---|
| **Wind + currents (used in the alert)** | **34%** |
| Wind only | 5% |
| No drift (oil stays put) | 1% |

It is a rough match, not a proof. Some coastal dark patches may be calm water.

## Honest limits

- One real event, off Umm Al Quwain, and one hypothetical drill off Al Dhafra. The forecast has not been checked against real oil in Al Dhafra waters.
- The drill alert in our Telegram group, sent on 18 December, is the older version. It has no Sir Bani Yas line and says "about 12 am". The files in the drill folder show the current version.
- In light wind over shallow water the detector finds many look-alikes. The calm-scene guard stops the alert, but it would also hold back a real slick in a very calm scene.
- Zones are broad and approximate. They do not mark exact facility locations.
- The wind was light on 21 October, so the alert has low confidence.
- The Arabic has not yet been checked by a native speaker.
- Only 2 testers so far.

## More detail

- [Full technical detail of the working core](working-core-details.md)
- [First look at the October 2026 spill](first-look.md)
- [Backtests](../evidence/backtests/)
- [Testing evidence](../evidence/testing/)
- [Lessons learned](lessons-learned.md)
- [Project README](../README.md)

---

*Contains modified Copernicus Sentinel data 2026, processed with Google Earth Engine. Wind: ERA5 (Copernicus Climate Change Service) via Open-Meteo. Currents: Open-Meteo marine API. Drift: OpenDrift.*
