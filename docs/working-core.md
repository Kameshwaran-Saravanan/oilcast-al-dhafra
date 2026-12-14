# Working core: one past event, end to end

**Milestone 3 · OilCast Al Dhafra · test event: the 21 October 2026 streak off Umm Al Quwain**

## For testers: start here

**Look only at this alert, then fill in this short form: https://docs.google.com/forms/d/e/1FAIpQLSf2E4g670h7oQH9cGKiXI-FyyhCCh1hF-BlTzFE3vxmPaqrmg/viewform — don't read further down until you've answered.**

<img src="../evidence/backtests/2026-10-21/drift_map.png" width="720" alt="Map sent with the alert: 72 hour oil drift forecast, 21 October 2026">

<div lang="en">
⚠️ TEST – replay of a real spill on 21 Oct 2026<br>
Possible oil at sea: a long, thin patch of possible oil, about 40 km long, about 14 km off the Umm Al Quwain coast (see map).<br>
Areas at risk in the next 3 days:<br>
• Umm Al Quwain coast: LIKELY. About half of the oil could get there; some oil is already near the shore.<br>
• Naqa'a desalination area (approx.): UNLIKELY. Less than 1 in 100 parts of the oil could get there; first oil could arrive 23 Oct, about 7 pm UAE time.<br>
How sure are we: LOW. The wind was weak, which makes the satellite less reliable, and nobody has confirmed the oil yet.<br>
Tap Confirm if you can verify oil, or False alarm if not.
</div>

<div dir="rtl" lang="ar">
⚠️ اختبار – إعادة عرض لتسرّب حقيقي في 21 أكتوبر 2026<br>
زيت محتمل في البحر: بقعة طويلة ورفيعة طولها نحو 40 كم، على بعد نحو 14 كم من ساحل أم القيوين (انظر الخريطة).<br>
المناطق المهددة خلال 3 أيام:<br>
• ساحل أم القيوين: مرجّح. قد يصل نحو نصف الزيت إلى هناك؛ بعض الزيت قرب الشاطئ بالفعل.<br>
• منطقة محطة تحلية النقعة (تقريبية): غير مرجّح. قد يصل أقل من 1 من كل 100 جزء من الزيت إلى هناك؛ أول وصول 23 أكتوبر نحو 7 مساءً بتوقيت الإمارات.<br>
ما مدى تأكدنا: منخفض. كانت الرياح ضعيفة، وهذا يجعل صور القمر الصناعي أقل دقة، ولم يؤكد أحد وجود الزيت بعد.<br>
اضغط «تأكيد» إذا استطعت التحقق من وجود الزيت، أو «إنذار خاطئ» إذا لم تستطع.
</div>

Buttons under the alert:

- ✅ Confirm / تأكيد
- ❌ False alarm / إنذار خاطئ

These buttons work in Telegram only. If you're on this page, tell us in the form which one you would tap.

---

## For reviewers: how it works

> [!NOTE]
> **At a glance**
> - One command runs the whole chain on a real past radar image. It spots the slick, forecasts its drift, checks the zones, and sends a bilingual Telegram alert with Confirm / False alarm buttons. The alert reached our test group.
> - The detector now has a lagoon mask, a calm-sea check from the radar itself, and an ERA5 wind check. Together they remove all of the dark patches on 15 October and 89% on 18 October (calm days before the spill), and keep the 21 October streak with **low confidence**.
> - With wind **and ocean currents**, the forecast puts about half of the oil on the Umm Al Quwain coast within 48 hours, and some near the Naqa'a area after about 61 hours. This fits the news reports and the dark coastal patches on the 24 October radar image. The wind-only forecast did not reach the coast.

```bash
python src/run_core.py --event 2026-10-21
```

### What works

| Step | What it does | Code |
|---|---|---|
| 1. Spot | Finds dark patches in the Sentinel-1 pass of 21 Oct 2026, 02:14 UTC, removes lagoons, outlines the main streak, then checks the sea around it and the ERA5 wind. | `src/detect/detector.py`, `src/detect/outline.py`, `src/detect/wind.py` |
| 2. Forecast | Drops 2,000 oil particles inside the outline and drifts them for 96 h with OpenDrift (OpenOil), using ERA5 wind and Open-Meteo ocean currents. | `src/forecast/drift.py` |
| 3. Check who's at risk | For each zone, gives the share of particles that reach it within 48, 72 and 96 h, and the earliest arrival. | `src/forecast/risk.py`, `data/zones/zones.geojson` |
| 4. Warn | Sends the map and a short English and Arabic alert to the Telegram group, with Confirm / False alarm buttons, and logs the taps without names. | `src/alerts/telegram_alert.py` |

### The steps in more detail

#### 1. Spot

The first look showed that "much darker than the sea around it" also marks calm water, lagoons and other look-alikes. So the core does this:

1. **Dark patches, without lagoons.** It uses the first-look rule, minus the main Umm Al Quwain lagoon (a rough hand-drawn outline) and small creeks (water with more than 60% land within 2 km).
2. **The main slick.** The dark pixels in a search box around the streak become polygons. Pieces less than 300 m apart are joined, holes are filled, and the biggest piece is kept. It is saved to [`data/detections/2026-10-21.geojson`](../data/detections/2026-10-21.geojson).
3. **Calm-sea check, from the radar itself.** It takes the median brightness of the open sea in a 4 km ring around the slick, leaving out the dark patches. If that is darker than **-27 dB**, the sea is calm, the dark patch says nothing about oil, and there is no alert. We chose -27 dB from the data, between the calm days before the spill and the sea around the 21 October streak. See [the wind-filter backtest](../evidence/backtests/wind-filter-oct2026.md).
4. **ERA5 wind as a second signal.** ERA5 is a weather model on a 25 km grid, and we take its wind at the slick's centre. Below 2 m/s or above 12 m/s means no alert. From 2 to 3 m/s the slick is kept with **low confidence**, and from 3 to 12 m/s it is normal. These numbers are in `src/config.py`.

For 21 October the slick is **about 40 km long and 123 km²**. The sea around it is **-21.4 dB**, so rough enough, and ERA5 wind at its centre is **2.0 m/s**, which means low confidence.

**Why the first alert said "16 km" and now says "40 km".** The first version drew the outline only from pixels that passed every filter, square by square. One 25 km ERA5 square over the middle of the streak has 1.8 m/s, so that part was dropped, and only the 16 km north-eastern arm was left. Now the outline is the whole dark streak, about 40 km as on `docs/first-look.md`, and the calm-sea and wind checks judge that one patch as a whole. The alert, this page and the first look now agree.

#### 2. Forecast

- **Particles.** 2,000 particles start inside the outline at the image time and are followed for 96 hours.
- **Wind.** Hourly ERA5 10 m wind comes from Open-Meteo. The oil moves at 3% of the wind speed, the usual rule of thumb.
- **Currents.** These are hourly surface currents from the free **Open-Meteo marine API**, on a grid of about 8 km, including the tides. If a Copernicus Marine login is in `.env`, the code uses Copernicus Marine instead.
- **Oil.** It is treated as "generic medium crude", because we don't know the real oil. All oil stays at the surface, and particles that reach the coast stop there.
- **The alert uses the 72 h results.** The risk table below also shows 48 h and 96 h.

#### 3. Risk

| Zone | Group | Share within 48 h (particles) | Share within 72 h (particles) | Share within 96 h (particles) | Earliest arrival (UAE time) | Hours after image |
|---|---|---|---|---|---|---|
| Naqa'a desalination area (approx.) | test event | 0% (0) | <1% (6) | 14% (272) | 23 Oct 19:14 | 61 |
| Umm Al Quwain coast | test event | 46% (913) | 56% (1121) | 57% (1136) | already at the image time | 0 |
| Shuweihat coast | Al Dhafra | 0% (0) | 0% (0) | 0% (0) | not reached | – |
| Mirfa coast | Al Dhafra | 0% (0) | 0% (0) | 0% (0) | not reached | – |
| Marawah reserve | Al Dhafra | 0% (0) | 0% (0) | 0% (0) | not reached | – |

The Umm Al Quwain coast zone shows "already at the image time" because the south-western end of the slick already lies inside that coastal strip. Within 72 h, 56% of the oil reaches a zone. All of it reaches the Umm Al Quwain coast, and the Naqa'a area gets fewer than 1% of the particles. No oil reaches the Al Dhafra zones, which are about 300 km away.

**Confidence: Low.** The reason is light wind (ERA5 about 2 m/s, so the radar view is less certain) and a slick not yet confirmed by another source.

#### 4. The alert

The alert shown at the top (version 2) uses plain words for non-experts. `src/alerts/telegram_alert.py` writes it from the risk results each run, so nothing about the event is typed in by hand. It went to the "OilCast test" Telegram group as two messages: first the map, then the English and Arabic text as a reply, with the buttons "✅ Confirm / تأكيد" and "❌ False alarm / إنذار خاطئ". Both languages together are longer than the 1,024 characters Telegram allows under a photo. A shorter alert goes as one message.

These rules turn the risk results into plain words:

| In the alert | Comes from |
|---|---|
| "about 40 km long, about 14 km off the Umm Al Quwain coast" | Slick length 40.5 km, rounded to the nearest 5 km. The slick centre is at 25.77°N 55.64°E, 14 km from the nearest coastline. |
| LIKELY / POSSIBLE / UNLIKELY | The share of particles reaching the zone within 72 h: 30% or more, 5 to 30%, or under 5%. Umm Al Quwain coast 56% (LIKELY), Naqa'a area under 1%, 6 of 2,000 particles (UNLIKELY). |
| "about half", "less than 1 in 100" | The same share, said in words. |
| "some oil is already near the shore" | Part of the slick lies inside the zone at the image time (0 h). |
| "23 Oct, about 7 pm UAE time" | The first particle arrives at 23 Oct 19:14 UAE time, 61 h after the image, rounded to the nearest hour. |
| "How sure are we: LOW" | ERA5 wind 2.0 m/s at the slick, in the 2 to 3 m/s "low confidence" band, and the slick not confirmed by another source. Technical reason: "light wind (ERA5 2-3 m/s); slick not yet confirmed by another source". |

**Version 1** was the first, more technical alert, with coordinates, ERA5 wind and percentages. It is saved in [`evidence/testing/alert-v1.txt`](../evidence/testing/alert-v1.txt):

```text
⚠️ TEST – past event, 21 Oct 2026: possible oil slick (OilCast)
Where: 40 km streak, centre 25.77°N 55.64°E, about 14 km off Umm Al Quwain
Zones at risk (72 h): Umm Al Quwain coast 56%; Naqa'a desalination area (approx.) <1%
Earliest arrival: oil already at Umm Al Quwain coast; Naqa'a area from 23 Oct 19:14 UAE
Probability: 56% of forecast oil reaches a zone
Confidence: Low. Reason: light wind (ERA5 2-3 m/s); slick not yet confirmed by another source.
```

<div dir="rtl" lang="ar">
⚠️ اختبار – حدث سابق، 21 أكتوبر 2026: بقعة زيت محتملة (أويل كاست)<br>
الموقع: شريط بطول 40 كم، مركزه 25.77° شمالاً 55.64° شرقاً، على بعد نحو 14 كم من ساحل أم القيوين<br>
المناطق المعرضة للخطر (72 ساعة): ساحل أم القيوين 56%؛ منطقة محطة تحلية النقعة (تقريبية) &lt;1%<br>
أقرب وصول: الزيت موجود بالفعل عند ساحل أم القيوين؛ منطقة النقعة من 23 أكتوبر 19:14 بتوقيت الإمارات<br>
الاحتمال: 56% من الزيت المتوقع يصل إلى منطقة<br>
الثقة: منخفضة. السبب: رياح خفيفة (2-3 م/ث)؛ البقعة غير مؤكدة من مصدر آخر بعد.
</div>

Each button tap is saved to [`evidence/testing/alert-responses.csv`](../evidence/testing/alert-responses.csv) (created after the first tester taps a button) with the time, the alert ID, the answer and an anonymous tester number, without names.

### The map

<img src="../evidence/backtests/2026-10-21/drift_map.png" width="720" alt="72 hour drift forecast from the 21 October 2026 slick">

The purple shape is the slick at 02:14 UTC on 21 October. The grey lines are particle tracks (every 10th) and the red dots are where the oil is after 72 hours. The orange shapes are approximate zones that the oil reaches. The line of red dots along the shore is oil that has stranded on the Umm Al Quwain coast.

### Does the forecast match what happened?

We compared the forecast with the next two radar passes, on 24 and 30 October, which show dark patches along the Umm Al Quwain coast. See [forecast vs radar](../evidence/backtests/forecast-vs-radar-oct2026.md).

| Run | 24 Oct (84 h later): dark coastal area with forecast oil within 3 km | Oil on the UAQ coast within 48 h |
|---|---|---|
| No drift (baseline) | 1% | – |
| Wind only | 5% | 21% |
| **Wind + currents (used in the alert)** | **34%** | **46%** |

Wind + currents fits much better than wind only. It is still a rough match. Most forecast oil stays offshore, and the coastal dark patches may be partly calm water.

### Honest limits

- **The forecast uses the wind + currents run.** The currents come from Open-Meteo's global model on a grid of about 8 km, which is coarse near the coast and the lagoon. We have not compared it with Copernicus Marine, because there is no Copernicus Marine login yet. A wind-only run did not reach the coast, so the currents matter a lot.
- **Light wind on 21 October.** ERA5 says about 2 m/s at the slick, below the textbook 3 m/s. We keep the slick because the radar shows a rough, brighter sea around it (-21.4 dB, against about -32 dB on the calm days), but we mark it low confidence. ERA5 is a 25 km grid and can miss local wind.
- **Radar brightness also depends on the viewing angle.** The same sea looks darker at the far edge of a radar strip than at the near edge. The -27 dB threshold does not correct for this. It was chosen from one area and one month.
- **Approximate zones.** All zones are broad areas drawn by eye. None marks a facility or an intake. The Marawah box is not the official boundary.
- **Untuned settings.** The thresholds, the 3% wind factor, the spreading and the oil type are first guesses, tested on one event.
- **Not checked against the truth.** The slick has not been compared with SkyTruth Cerulean or an official outline. It is a possible slick. The comparison uses radar dark patches, which can be look-alikes.
- **The darkest middle of the streak is not marked as dark.** It is probably below the radar's noise floor, so those pixels drop out when the image is converted to decibels. The outline fills this hole.
- **Arabic text.** The Arabic alert was drafted with an AI tool and must be checked by a native speaker.
- **Past events only.** ERA5 arrives about 5 days late. Live alerts will need forecast wind and currents.

### How to run it

```bash
source .venv/bin/activate
python src/run_core.py --event 2026-10-21            # everything, and send the Telegram alert (about 5 min)
python src/run_core.py --event 2026-10-21 --dry-run  # everything, but only print the alert
python src/run_core.py --event 2026-10-21 --skip-detect --dry-run  # reuse the saved outline, no Earth Engine (about 1 min)
python src/alerts/telegram_alert.py --listen 60      # record Confirm / False alarm taps for 60 minutes
python src/detect/backtest_wind.py                   # rerun the October backtest of the detector rules (about 30 min)
python src/forecast/compare_radar.py                 # rerun the forecast vs radar comparison (about 10 min)
```

It needs `EE_PROJECT`, `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` in `.env`. Without the Telegram values the alert is only printed. The Copernicus Marine login is optional.

To find a group's chat ID, add the bot to the group, then run the command below and send `/start@oilcast_dhafra_bot` in the group while it waits.

```bash
python src/alerts/telegram_alert.py --get-chat-id
```

It writes `TELEGRAM_CHAT_ID` into `.env`.

Results go to `evidence/backtests/2026-10-21/`: the map (`drift_map.png`, shown at the top and under "The map"), the alert text (`alert.txt`), the risk table (`risk.md`) and a summary (`summary.json`).

### Who tested it

*To be filled in by the team. Get consent first, and use no names: write "Tester 1", "Tester 2".*

| Tester | Role (e.g. student, engineer) | Date | Did the alert arrive? | Was it clear? (English / Arabic) | Confirm or False alarm? | Comments |
|---|---|---|---|---|---|---|
| Tester 1 | | | | | | |
| Tester 2 | | | | | | |

Button taps are logged without names in [`evidence/testing/alert-responses.csv`](../evidence/testing/alert-responses.csv) (created after the first tester taps a button).

---

*Contains modified Copernicus Sentinel data 2026, processed with Google Earth Engine. Wind: ERA5 (Copernicus Climate Change Service) via Open-Meteo. Currents: Open-Meteo marine API. Drift: OpenDrift.*
