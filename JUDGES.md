<div align="center">

<img src="docs/images/banner.png" width="100%" alt="OilCast Al Dhafra: satellite oil-spill early warning for Al Dhafra's coast">

# OilCast Al Dhafra — Judges' Guide

[![Track 1: Environment](https://img.shields.io/badge/Track%201-Environment-10B981)](#oilcast-al-dhafra--judges-guide)
[![Tatweer Hackathon Ed. 2](https://img.shields.io/badge/Tatweer%20Hackathon-Ed.%202-0B132B)](#oilcast-al-dhafra--judges-guide)
[![Python 3](https://img.shields.io/badge/Python-3-38BDF8?logo=python&logoColor=white)](requirements.txt)
[![Sentinel-1 radar](https://img.shields.io/badge/Sentinel--1-radar-1E3A8A)](#2-how-it-works)
[![OpenDrift](https://img.shields.io/badge/OpenDrift-OpenOil-F59E0B)](src/forecast/drift.py)
[![License: MIT](https://img.shields.io/badge/License-MIT-64748B)](LICENSE)

**Satellite radar spots possible oil at sea, a drift forecast shows where it goes, and the safety team at each Al Dhafra coastal site receives a short English and Arabic alert stating whether oil may reach them, and when.**

Team Infra Nova (Asmita Pal, Kameshwaran Saravanan) · Tatweer Hackathon Edition 2 · Track 1: Environment

</div>

**At a glance**

| Item | Detail |
|---|---|
| Demo video | [Watch on YouTube](https://youtu.be/2ttpRYviev4) |
| Run it | 2 commands, no accounts, about **5 min** ([section 3](#3-run-it-yourself)) |
| Real result | Forecast matched the next radar pass: **34%** of the dark coastal area had forecast oil within 3 km, against **5%** for wind only |
| Al Dhafra drill | Shuweihat coast **47%** within 48 h, first oil after about **5 h**; Sir Bani Yas Island about **40%** at 96 h |
| Real users | 2 UAE professionals; clarity and usefulness rated **5/5** by both |
| Hardware | None: software only, runs on a laptop |

**Contents:** [1. See it working](#1-see-it-working) · [2. How it works](#2-how-it-works) · [3. Run it yourself](#3-run-it-yourself) · [4. Technical notes](#4-technical-notes) · [5. What is new](#5-what-is-new-and-where-to-see-it) · [6. Real or simulated](#6-what-is-real-and-what-is-simulated) · [7. Work history](#7-work-history)

---

## 1. See it working

**Demo video: [watch on YouTube](https://youtu.be/2ttpRYviev4)** (1 min 42 s): a walkthrough built from the project's real outputs by [this script](scripts/make_demo_video.py).

**Cinematic overview: [watch on YouTube](https://youtu.be/3n0S0AXQx2Y)** (1 min, 4K): AI-generated visuals labelled Illustrative CGI; all numbers and the alert text come from the real runs.

*Both videos were made before 23 Dec and show alert v3. Alert v4 (pushed 23 Dec) adds the arrival time as the first line; see "Changes since 19 December".*

> [!NOTE]
> **Software only, no hardware.** OilCast runs on a laptop with free satellite and weather data.

<table>
<tr>
<td align="center" width="50%"><img src="docs/images/alert-telegram.png" width="400" alt="Version 3 alert as received in Telegram"><br><b>Real alert in Telegram</b><br>Version 3, as received in the team's test group, with three reply buttons.</td>
<td align="center" width="50%"><img src="docs/images/drift_map.png" width="400" alt="72 h drift forecast of the real 21 Oct 2026 slick"><br><b>Backtest, 21 Oct 2026</b><br>72 h drift forecast of the <b>real</b> slick seen by Sentinel-1 off Umm Al Quwain.</td>
</tr>
<tr>
<td align="center" width="50%"><img src="evidence/drills/al-dhafra-drill/drift_map.png" width="400" alt="Al Dhafra drill drift map"><br><b>Al Dhafra drill</b><br>The same slick shape moved off Shuweihat, drifted with the real weather of 4 Dec 2026. About <b>40%</b> strands on Sir Bani Yas Island.</td>
<td align="center" width="50%"><img src="evidence/live/2026-12-16/quicklook.png" width="400" alt="Live check of the 16 Dec 2026 Sentinel-1 pass"><br><b>Live check, 16 Dec 2026</b><br>Real Sentinel-1C pass. The calm-scene guard judged it "Sea too calm to judge", so no alert was sent.</td>
</tr>
</table>

---

## 2. How it works

Data flows from radar detection to drift forecast, risk check and bilingual alert, and button replies are logged as evidence.

```mermaid
flowchart TD
    S1["Sentinel-1 GRD radar<br/>(Google Earth Engine)"] --> DET
    W["ERA5 / Open-Meteo wind"] --> DET
    DET["Detector<br/>land mask · lagoon mask · calm-sea check<br/>wind confidence · calm-scene guard"] --> GJ["Slick GeoJSON<br/>data/detections/"]
    GJ --> OD["OpenDrift OpenOil<br/>wind + Open-Meteo currents<br/>2,000 particles · 96 h"]
    OD --> RISK["Risk check<br/>vs data/zones/zones.geojson<br/>+ island shores"]
    RISK --> AL["Alert builder<br/>English + Arabic, version 3"]
    AL --> TG["Telegram alert<br/>+ button-tap logger"]
    TG --> CSV["Evidence CSV<br/>evidence/testing/alert-responses.csv"]

    classDef source fill:#0B132B,stroke:#38BDF8,color:#FFFFFF
    classDef process fill:#38BDF8,stroke:#0B132B,color:#0B132B
    classDef risk fill:#F59E0B,stroke:#0B132B,color:#0B132B
    classDef output fill:#10B981,stroke:#0B132B,color:#0B132B
    class S1,W source
    class DET,GJ,OD process
    class RISK risk
    class AL,TG,CSV output
```

<details><summary><b>Data files and key fields</b></summary>

| File | What it is | Key fields |
|---|---|---|
| [data/detections/2026-10-21.geojson](data/detections/2026-10-21.geojson) | Slick outline from the real detection (one polygon) | `date`, `image_time_utc`, `satellite`, `wind_era5_ms`, `wind_class` (low / normal), `sea_background_db`, `area_km2`, `length_km`, `status` |
| [data/zones/zones.geojson](data/zones/zones.geojson) | 5 approximate protection zones: 3 Al Dhafra + 2 for the test event | `name`, `name_ar`, `short`, `group` (Al Dhafra / test event), `note` |
| `summary.json` ([backtest](evidence/backtests/2026-10-21/summary.json), [drill](evidence/drills/al-dhafra-drill/summary.json)) | Machine-readable result of one run | `model`, `forcing`, `probability_any_zone` / `share_any_zone`, `confidence`, `reason`, `alert_id`, `alert_sent`, `next_pass_utc`; the drill adds `zones` and `island_shores_outside_zones` |
| `risk.md` ([backtest](evidence/backtests/2026-10-21/risk.md), [drill](evidence/drills/al-dhafra-drill/risk.md)) | Risk table for people | Share of oil per zone within 48 / 72 / 96 h, earliest arrival (UAE time), hours after the image |
| `alert.txt` ([backtest](evidence/backtests/2026-10-21/alert.txt), [drill](evidence/drills/al-dhafra-drill/alert.txt)) | The exact alert text, English then Arabic | Places at risk with LIKELY / POSSIBLE / UNLIKELY, how sure we are, what to do now, who to contact, next satellite check |
| [evidence/testing/alert-responses.csv](evidence/testing/alert-responses.csv) | Log of reply-button taps | `time_utc`, `alert_id`, `answer`, `tester` (anonymous, such as `tester-1`) |

</details>

---

## 3. Run it yourself

> [!TIP]
> These two runs need **no accounts, no `.env` file and no Earth Engine login**. Internet access is needed only for the free Open-Meteo wind and current data.
>
> ```bash
> git clone https://github.com/Kameshwaran-Saravanan/oilcast-al-dhafra.git
> cd oilcast-al-dhafra
> python3 -m venv .venv
> source .venv/bin/activate          # Windows: .venv\Scripts\activate
> pip install -r requirements.txt
>
> python src/run_core.py --event 2026-10-21 --skip-detect --dry-run   # real 21 Oct 2026 slick
> python src/run_core.py --drill al-dhafra --dry-run                  # HYPOTHETICAL Al Dhafra drill
> ```

**What you should see**

- **Backtest:** the saved detection is reused, OpenDrift runs **2,000** particles, and the risk table shows the Umm Al Quwain coast at **46% / 56% / 57%** within 48 / 72 / 96 h, with first oil at the Naqa'a area on 23 Oct around **19:14** UAE time. The English + Arabic alert is printed with `NOT sent (dry run)`.
- **Drill:** `0 of 4000 points on land`. Shuweihat coast **47%** with first oil after **5 h**, Marawah reserve **3%**, Mirfa **0%**, Sir Bani Yas **34% / 38% / 40%**. The alert starts with `🧪 DRILL – hypothetical spill, not a real event`.

Runs overwrite the committed outputs in `evidence/`; `git checkout -- evidence` restores them. Without Earth Engine, the "Next satellite check" line is left out of the alert.

<details><summary><b>Measured run times</b></summary>

Tested on 19 Dec 2026 in a fresh clone with an empty home folder (no `.env`, no Earth Engine login), on macOS with Python 3.14.

| Step | Time |
|---|---|
| `pip install -r requirements.txt` | about 5 min (up to about 8 min with no pip cache) |
| Backtest run, first time (it also downloads the GSHHG coastline once and builds the Matplotlib font cache) | 2 min 17 s |
| Backtest run, after that | 32 s |
| Drill run | 40 s |

</details>

<details><summary><b>What needs our accounts, and why</b></summary>

| Part | Needs | Why | Without it |
|---|---|---|---|
| Detection on new radar (`run_core.py` without `--skip-detect`, `live_check.py`) | Google Earth Engine login + `EE_PROJECT` | Sentinel-1 images are searched and processed in Earth Engine | `run_core.py` uses the saved real detection automatically. `live_check.py` stops with a clear message, and its saved results are in [evidence/live/2026-12-16/](evidence/live/2026-12-16/). |
| "Next satellite check" line | Earth Engine | It looks up the next Sentinel-1 pass in the catalogue | The line is left out of the alert |
| Sending the alert | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | It posts to a Telegram group | The alert text is printed instead, even without `--dry-run` |
| Copernicus Marine currents | optional login | Finer ocean currents | Open-Meteo marine currents are used (free, no key) |

</details>

---

## 4. Technical notes

<details><summary><b>Main source files</b></summary>

| File | What it does |
|---|---|
| [run_core.py](src/run_core.py) | One command for one past event (`--event`) or a drill (`--drill`): detect → forecast → risk → alert |
| [drill.py](src/drill.py) | Moves the real slick outline to a drill spot, checks it is fully at sea, and runs the normal pipeline with real weather |
| [live_check.py](src/live_check.py) | Detector on the newest Sentinel-1 pass over Al Dhafra, with the calm-scene guard |
| [config.py](src/config.py) | All shared settings: wind limits, calm-sea threshold, forecast hours, events, drills, islands |
| [detect/first_look.py](src/detect/first_look.py) | Finds images and dark patches ("much darker than the sea around it") |
| [detect/detector.py](src/detect/detector.py) | Adds the lagoon mask, the calm-sea check and the ERA5 wind check |
| [detect/outline.py](src/detect/outline.py) | Turns dark pixels into one slick polygon and saves the GeoJSON |
| [detect/wind.py](src/detect/wind.py) | Wind at the image time from Open-Meteo (ERA5, or forecast models for recent dates) |
| [detect/backtest_wind.py](src/detect/backtest_wind.py) | Backtest of the clean-up rules on the October 2026 spill |
| [forecast/drift.py](src/forecast/drift.py) | OpenDrift OpenOil run, wind and current downloads, drift map |
| [forecast/risk.py](src/forecast/risk.py) | Share of oil per zone and per island shore, first arrival, confidence |
| [forecast/compare_radar.py](src/forecast/compare_radar.py) | Compares the forecast with the next radar passes (needs Earth Engine) |
| [alerts/telegram_alert.py](src/alerts/telegram_alert.py) | Builds the bilingual alert, sends it, and logs button taps anonymously |
| [check_setup.py](src/check_setup.py) | Checks packages and the Earth Engine login |

</details>

**Key rules and numbers**

| Rule | Value |
|---|---|
| Dark patch | Sea pixel at least **3 dB darker** than the mean of the sea **within 3 km**, at 50 m pixels, in a patch of **≥ 20 pixels** |
| Calm-sea check | Patch dropped if the median VV of the open sea in a **4 km** ring is darker than **−27 dB** |
| Wind (ERA5) | Below **2 m/s** or above **12 m/s**: dropped. **2 to 3 m/s**: kept, low confidence. **3 to 12 m/s**: normal |
| Calm-scene guard | More than **20** passing patches, or more than **100 km²**, in one scene: "Sea too calm to judge", no alert |
| Forecast | OpenDrift OpenOil, generic medium crude, **2,000 particles**, **96 h**, 15 min time step, fixed random seed (repeatable) |
| Alert words | **LIKELY** ≥ 30% of the oil reaches a place; **POSSIBLE** 5 to 30%; **UNLIKELY** under 5%. The alert uses the 72 h window |

**Backtests:** [calm-sea and wind filter, Oct 2026](evidence/backtests/wind-filter-oct2026.md) · [forecast vs the next radar pass](evidence/backtests/forecast-vs-radar-oct2026.md) · [all evidence](evidence/README.md)

---

## 5. What is new, and where to see it

Radar oil detection and drift models already exist ([docs/existing-solutions.md](docs/existing-solutions.md)); OilCast adds the chain from radar to a named Al Dhafra site, plus these pieces:

| What | Where in the code | Where to see it working |
|---|---|---|
| **Calm-sea check:** the radar itself tells us when the sea is too calm to trust a dark patch | [`detect_pass()`](src/detect/detector.py#L87) in src/detect/detector.py; the ring check in [`step_detect()`](src/run_core.py#L93) in src/run_core.py | [Wind-filter backtest](evidence/backtests/wind-filter-oct2026.md): removed 100% (15 Oct) and 89% (18 Oct) of false patches |
| **Calm-scene guard:** no alert when a whole scene is full of look-alikes | [the check in `main()`](src/live_check.py#L225) in src/live_check.py, limits in [src/config.py](src/config.py#L76) | [Live check, 16 Dec 2026](evidence/live/2026-12-16/) |
| **Risk to named sites,** with first-arrival time and island stranding | [`zone_risk()`](src/forecast/risk.py#L28) and [`island_shores()`](src/forecast/risk.py#L59) in src/forecast/risk.py | [Drill risk table](evidence/drills/al-dhafra-drill/risk.md) |
| **Bilingual plain-language alert** with action steps, contacts and the next satellite check | [`build_caption()`](src/alerts/telegram_alert.py#L267) in src/alerts/telegram_alert.py | [alert.txt](evidence/drills/al-dhafra-drill/alert.txt), [Telegram screenshot](docs/images/alert-telegram.png) |
| **Reply-button logging:** "I can see oil / No oil seen / Can't check", stored without names | [`buttons()`](src/alerts/telegram_alert.py#L369), [`anonymous_tester()`](src/alerts/telegram_alert.py#L411), [`log_response()`](src/alerts/telegram_alert.py#L423) and [`listen()`](src/alerts/telegram_alert.py#L433) in src/alerts/telegram_alert.py | [alert-responses.csv](evidence/testing/alert-responses.csv) |

---

## 6. What is real and what is simulated

| Part | Status | Details and data source |
|---|---|---|
| 21 Oct 2026 slick | 🟢 **Real** | Sentinel-1 radar detection via Earth Engine, saved in [data/detections/2026-10-21.geojson](data/detections/2026-10-21.geojson) |
| Drift of the 21 Oct slick | 🟢 **Real** | ERA5 wind and Open-Meteo marine currents for those dates |
| 24 Oct comparison | 🟢 **Real** | The next Sentinel-1 pass, 84 h later ([evidence](evidence/backtests/forecast-vs-radar-oct2026.md)) |
| Al Dhafra drill | 🟡 **Simulated** | Slick position simulated: the real 21 Oct slick shape, moved off Shuweihat; real weather of 4 Dec 2026 |
| Live check | 🟢 **Real** | The 16 Dec 2026 Sentinel-1C pass over Ruwais–Mirfa–Marawah |
| Protection zones | 🟡 **Approximate** | Broad boxes drawn by eye, not facility coordinates |
| Telegram alerts | 🟢 **Real** | Really sent, to the team's own test group only, labelled TEST, DRILL or UNCONFIRMED |
| Tester feedback | 🟢 **Real** | 2 people outside the team, anonymous, with consent ([summary](evidence/testing/summary.md)) |
| YouTube demo video | 🔵 **Illustration** | AI-generated visuals labelled Illustrative CGI; alert text and all numbers are real ([AI tools used](docs/ai-tools-used.md)) |
| Slide walkthrough ([docs/oilcast-demo.mp4](docs/oilcast-demo.mp4)) | 🟢 **Real** | Built from real outputs by [scripts/make_demo_video.py](scripts/make_demo_video.py) |
| Connection to facilities | ⚪ **None** | Not connected to any real facility or authority |
| Arabic text | ⚪ **Not yet checked** | No native speaker has reviewed it |

---

## 7. Work history

All code was written during the hackathon (1 to 19 Dec 2026), except the small changes in section 8, made after the final for the top-10 demo. All commits are by registered team members.

| Date | Milestone |
|---|---|
| 3 Dec 2026 | Project skeleton |
| 10 Dec 2026 | Renamed to OilCast; Check-in 2: [first look](docs/first-look.md) at the October 2026 spill in Sentinel-1 |
| 14 Dec 2026 | Zones, detector (lagoon mask, calm-sea check, wind), OpenDrift forecast and risk, bilingual Telegram alert, one-command core, forecast-vs-radar comparison; tests with 2 real people |
| 15 Dec 2026 | Milestone 3: tester answers, alert version 3, [working core page](docs/working-core.md) |
| 18 Dec 2026 | Al Dhafra drill, live check on new radar, island stranding, calm-scene guard |
| 19 Dec 2026 | Final submission: README, this page, demo video, judge-runnable dry runs |
| 23 Dec 2026 | After the final, for the top-10 demo: alert version 4 and routine live checks ([section 8](#8-changes-since-19-december)) |

Full history: [commits on main](https://github.com/Kameshwaran-Saravanan/oilcast-al-dhafra/commits/main)

**Further reading:** [README.md](README.md) · [docs/working-core.md](docs/working-core.md) · [docs/lessons-learned.md](docs/lessons-learned.md) · [docs/ai-tools-used.md](docs/ai-tools-used.md)

---

## 8. Changes since 19 December

Made after the final submission, for the top-10 live demo. No forecast numbers or backtest results changed.

| Change | Why | Where to see it |
|---|---|---|
| **Alert version 4: arrival time first.** One line right under the title, in English and Arabic: oil already near a zone plus the next zone's first arrival, or else the earliest first arrival | Both testers missed the arrival time: they answered "next 3 days". Version 3 still had the time inside the list of areas | [alert-v4.txt](evidence/testing/alert-v4.txt), [`first_arrival_line()`](src/alerts/telegram_alert.py#L230) |
| **Routine live checks** on every Sentinel-1 pass over Al Dhafra, 16 to 22 Dec 2026: **3 passes checked** | Show the system on real, current radar, not only past events | [Live-check table](evidence/live/README.md): all three "too calm to judge", no likely oil, no alert sent |
| **Measured run time** of the full 21 Oct replay with `--skip-detect`, forecast to Telegram alert | Show it is fast enough to be useful | **25.5 seconds** on our laptop, 23 Dec 2026, v4 alert sent to the test group |

The new top line:

> 21 Oct: ⏰ Oil is already near the Umm Al Quwain coast. Naqa'a desalination area (approx.): first oil could arrive 23 Oct, about 7 pm UAE time.
>
> Drill: ⏰ First oil could reach Shuweihat coast: around midnight, night of 4–5 Dec (UAE time)

The message sent to the Telegram test group on 23 Dec used an earlier wording of this line. The final wording above was checked with a dry run only.
