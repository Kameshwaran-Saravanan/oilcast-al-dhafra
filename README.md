<div align="center">

<img src="docs/images/banner.png" width="100%" alt="OilCast Al Dhafra: satellite oil-spill early warning for Al Dhafra's coast">

# OilCast Al Dhafra

[![Track 1: Environment](https://img.shields.io/badge/Track%201-Environment-10B981)](JUDGES.md)
[![Tatweer Hackathon Ed. 2](https://img.shields.io/badge/Tatweer%20Hackathon-Ed.%202-0B132B)](JUDGES.md)
[![Python 3](https://img.shields.io/badge/Python-3-38BDF8?logo=python&logoColor=white)](requirements.txt)
[![Sentinel-1 radar](https://img.shields.io/badge/Sentinel--1-radar-1E3A8A)](#how-it-works)
[![OpenDrift](https://img.shields.io/badge/OpenDrift-OpenOil-F59E0B)](src/forecast/drift.py)
[![License: MIT](https://img.shields.io/badge/License-MIT-64748B)](LICENSE)

**Satellite radar spots possible oil at sea. A drift forecast shows where it goes. The safety team at each Al Dhafra coastal site gets a short English and Arabic alert saying whether oil may reach them, and when.**

Team **Infra Nova** (Asmita Pal, Kameshwaran Saravanan) · Tatweer Hackathon Edition 2 · Track 1: Environment

[Judges' guide](JUDGES.md) · **Demo video: [watch on YouTube](https://youtu.be/2ttpRYviev4)** · [Cinematic overview](https://youtu.be/3n0S0AXQx2Y) · [Run it](#try-it) · [Results](#results)
</div>

> [!IMPORTANT]
> **Judges: start here → [JUDGES.md](JUDGES.md)**: proof it works, how to run it in 5 minutes and what is real vs simulated.

<details><summary><b>Where to find each judging criterion</b></summary>

| Judging criterion | Where to look |
|---|---|
| Working MVP | [How it works](#how-it-works) · [Try it](#try-it) · [Results](#results) |
| Problem & fit | [The problem in Al Dhafra](#the-problem-in-al-dhafra) · [Who it is for](#who-it-is-for) · [Al Dhafra drill](evidence/drills/al-dhafra-drill/) |
| Evidence from real users | [Tested with real people](#tested-with-real-people) |
| Novelty | [Novelty](#novelty) |
| Feasibility & impact | [Feasibility and impact](#feasibility-and-impact) |

</details>

---

## The problem in Al Dhafra

- **Drinking water.** Desalination plants on the Al Dhafra coast, around Mirfa and Shuweihat, draw in seawater through intakes. Oil that reaches an intake can force the plant to shut it down. Most of the UAE's drinking water comes from desalination.
- **Nature.** The Marawah Marine Biosphere Reserve has seagrass, dugongs, turtles and mangroves. Sir Bani Yas Island, a wildlife reserve, lies offshore between Shuweihat and Marawah.
- **Oil risk.** Tankers and the oil industry work in these waters, so oil can leak into the sea.
- **Late warning.** Sites usually learn about oil when it arrives. Our two testers said they hear about it today from the news, or from an alarm in the control room.

A satellite image only shows a dark patch on a map. It does not tell a site team whether the oil is heading their way, how soon, or how sure anyone is.

## Who it is for

- **First:** site safety and HSE teams at coastal facilities on the Al Dhafra coast, such as desalination plants.
- **Second contact:** the local environment authority, once someone confirms the oil.

We have no partnership with any company or authority, and no endorsement from one. Our testers gave feedback in a personal capacity.

---

## How it works

| Step | What it does | Tools |
|---|---|---|
| 1.&nbsp;Detect | Finds dark patches in Sentinel-1 radar images. It masks land and sheltered lagoons, drops patches where the sea around them is just calm or the wind is out of range, and holds back the alert when a whole scene is too calm to judge. | Google Earth Engine, ERA5 wind |
| 2.&nbsp;Forecast | Drifts 2,000 oil particles for 96 h with wind and ocean currents. | OpenDrift (OpenOil), ERA5 wind, Open-Meteo marine currents |
| 3.&nbsp;Risk | Works out the share of oil reaching each zone within 48, 72 and 96 h, and the first arrival time. Zones are Shuweihat coast, Mirfa coast and Marawah reserve. It also reports oil stranding on island shores outside the zones, such as Sir Bani Yas. | Python, Shapely |
| 4.&nbsp;Alert | Sends a short English and Arabic Telegram alert with a map. It covers what to do now, who to contact, when the next satellite check is, and three reply buttons. Every tap is logged without names. | Telegram Bot API |

The full data-flow diagram is in [JUDGES.md](JUDGES.md#2-how-it-works).

<p align="center"><img src="evidence/drills/al-dhafra-drill/drift_map.png" width="720" alt="Drift forecast for a hypothetical drill spill off Al Dhafra"></p>

> [!NOTE]
> The Al Dhafra drill is a **hypothetical** spill: a real slick outline moved off Shuweihat, drifted with the real weather of 4 December 2026. Not a real event.

---

## Try it

> [!TIP]
> **No accounts needed** for these two runs: no `.env` and no Earth Engine login, only internet for the free Open-Meteo data.
> Without Earth Engine, `run_core.py` reuses the saved real detection in `data/detections/` (the same as `--skip-detect`).
> Without a Telegram token, the alert is printed instead of sent. See [JUDGES.md](JUDGES.md#3-run-it-yourself).
> ```bash
> python src/run_core.py --event 2026-10-21 --skip-detect --dry-run   # replay the real 21 Oct 2026 spill (saved detection)
> python src/run_core.py --drill al-dhafra --dry-run    # HYPOTHETICAL drill spill off Al Dhafra
> ```

Setup:

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # put your Earth Engine project ID and Telegram bot details here
python src/check_setup.py          # checks packages and opens the Google Earth Engine login once
```

<details><summary><b>Accounts for the full system, and all run commands</b></summary>

You need:
- a free **Google Earth Engine** account for non-commercial use, and a Google Cloud project ID (`EE_PROJECT`);
- a **Telegram bot** token from @BotFather and a group chat ID, only to send alerts. Run `python src/alerts/telegram_alert.py --get-chat-id` to find the ID.

Copernicus Marine login is optional. Without it, currents come from the free Open-Meteo marine API.
Never commit `.env`. It is in `.gitignore`.

Run it. `--dry-run` does everything but only prints the alert:

```bash
python src/run_core.py --event 2026-10-21 --skip-detect --dry-run   # replay the real 21 Oct 2026 spill (saved detection)
python src/run_core.py --event 2026-10-21 --dry-run   # same, but re-detects the slick in Earth Engine
python src/run_core.py --drill al-dhafra --dry-run    # HYPOTHETICAL drill spill off Al Dhafra
python src/live_check.py --dry-run                    # detector on the newest Sentinel-1 pass over Al Dhafra
python src/live_check.py --date 2026-12-16 --dry-run  # the 16 Dec 2026 live check
```

Leave out `--dry-run` to send the Telegram message. The live check sends one only when a dark patch
passes every filter and the scene is not too calm, and labels it UNCONFIRMED.
Results go to `evidence/backtests/`, `evidence/drills/` and `evidence/live/`.

</details>

<details><summary><b>Repository layout</b></summary>

```
src/run_core.py     one past event end to end, or a drill (--drill)
src/live_check.py   detector on the newest Sentinel-1 pass over Al Dhafra
src/drill.py        the hypothetical Al Dhafra drill
src/detect/         finding likely oil in radar images, wind
src/forecast/       drift forecast, risk check, forecast-vs-radar comparison
src/alerts/         Telegram alert and button logging
src/config.py       shared settings (zones, filters, drills, live-check area)
scripts/            make_demo_video.py: builds docs/oilcast-demo.mp4 from the images in this repo
                    make_banner.py: builds docs/images/banner.png
data/zones/         approximate protection zones (GeoJSON)
data/detections/    the 21 Oct 2026 slick outline
evidence/           backtests, drill, live check, anonymous tester feedback
docs/               working core, what already exists, lessons learned, AI tools used
```

</details>

---

## Results

| Test | Key result | Evidence |
|---|---|---|
| **Real event:** slick off Umm Al Quwain, 21 Oct 2026, compared with the next radar pass 84 h later | With wind + currents, **34%** of the dark coastal area had forecast oil within 3 km. Wind only reached **5%**, and no drift reached **1%**. | [Forecast vs radar](evidence/backtests/forecast-vs-radar-oct2026.md) |
| **Calm-sea check** on calm days before the spill | Removed **100%** (15 Oct) and **89%** (18 Oct) of the false dark patches | [Wind-filter backtest](evidence/backtests/wind-filter-oct2026.md) |
| **Al Dhafra drill** (hypothetical), real weather of 4 Dec 2026 | Shuweihat coast zone **47%** within 48 h, first oil after **5 h**; Sir Bani Yas Island shore **40%** within 96 h | [Drill](evidence/drills/al-dhafra-drill/) |
| **Live check** on new radar, 16 Dec 2026 | **290** dark patches passed every filter in light wind: a false alarm, which led to the calm-scene guard | [Live check](evidence/live/2026-12-16/) |

<details><summary><b>Details: real event, drill table and live check</b></summary>

**1. Real event: a slick off Umm Al Quwain, 21 Oct 2026.** [Evidence](evidence/backtests/forecast-vs-radar-oct2026.md)
- We drifted the radar-detected slick forward and compared it with the next radar pass, 84 h later.
- With wind + currents, 34% of the dark coastal area had forecast oil within 3 km. Wind only reached 5%, and no drift reached 1%.
- This is a rough match, not a proof: some coastal dark patches may be calm water.
- On calm days before the spill, the calm-sea check removed 100% (15 Oct) and 89% (18 Oct) of the false dark patches. [Evidence](evidence/backtests/wind-filter-oct2026.md)

**2. Al Dhafra drill, hypothetical.** [Evidence](evidence/drills/al-dhafra-drill/)
The 21 Oct slick outline was moved to open sea off Shuweihat, with the same shape and size, and drifted with the real weather from 4 Dec 2026.

| Where the oil goes | Within 48 h | Within 72 h | Within 96 h | First arrival (UAE time) |
|---|---|---|---|---|
| Shuweihat coast zone | 47% | 47% | 47% | 4 Dec 23:31 (5 h) |
| Sir Bani Yas Island shore (not a zone) | 34% | 38% | 40% | 5 Dec 00:31 (6 h) |
| Marawah reserve zone | 3% | 3% | 3% | 5 Dec 10:31 (16 h) |
| Mirfa coast zone | 0% | 0% | 0% | not reached |

**3. Live check on new radar, 16 Dec 2026.** [Evidence](evidence/live/2026-12-16/)
- All 290 dark patches passed every filter. The wind was light, 3 to 4 m/s, and the patches were calm water over shallow banks north-east of Marawah.
- Our first run sent an UNCONFIRMED message: a false alarm.
- We added a **calm-scene guard**: more than 20 passing patches, or more than 100 km², means "Sea too calm to judge" and no alert.
- See [lessons learned](docs/lessons-learned.md).

</details>

## Tested with real people

Two UAE professionals outside the team (utility operations; oil and gas engineering; both 10+ years) rated alert version 2: clarity **5/5** and usefulness **5/5** from both, trust **5** and **4**.
Both asked who to contact and what to do, so alert version 3 adds exactly that. [Tester summary](evidence/testing/summary.md)

<details><summary><b>Testing details</b></summary>

- Two UAE professionals outside the team tested alert version 2 on 14 December 2026. One works in water or electricity utility operations and one is an oil and gas engineer. Both have more than 10 years of experience.
- Both agreed first that their anonymous answers may be published.
- Both found where the oil was and saw that the system was not very sure. Clarity was 5/5 from both, usefulness 5/5 from both, and trust 5 and 4.
- Both asked who to contact and what to do. We built alert version 3 from that, and sent it to the test group on 15 Dec. They have not re-rated version 3.
- Details: [tester summary](evidence/testing/summary.md) · [all testing evidence](evidence/testing/) · [working core page](docs/working-core.md)

</details>

---

## Novelty

Radar oil detection and drift forecasting both already exist. Our difference is that we connect them into **one free, open pipeline for Al Dhafra**:
radar detection → drift forecast → named Al Dhafra sites, including island shores outside them → a short bilingual alert with reply buttons.
It is honest about confidence: it says when the wind is light, when nobody has confirmed the oil, and when a scene is too calm to judge.

<details><summary><b>Existing tools, and what the alert adds</b></summary>

Oil detection from radar and oil drift forecasting both already exist:
- **Detection services:** SkyTruth Cerulean is free and global. EMSA CleanSeaNet covers Europe. Commercial providers sell satellite oil-spill detection with alerts. The UAE has its own national monitoring.
- **Drift models:** OpenDrift, which we use, NOAA GNOME, MEDSLIK-II, and commercial models such as OILMAP.

Our difference is that we connect these into **one free, open pipeline for Al Dhafra**. It goes from radar detection, to a drift forecast, to named Al Dhafra sites, including island shores outside them, to a short bilingual alert. The alert has plain likelihood words, what to do now, who to contact, and reply buttons that record what people saw.
We tuned it with real users, and it is honest about confidence: it says when the wind is light, when nobody has confirmed the oil, and when a scene is too calm to judge.

</details>

Full comparison: [docs/existing-solutions.md](docs/existing-solutions.md).

## Feasibility and impact

Runs on **one laptop or one small cloud machine** with open-source software (Python, OpenDrift) and free data (Copernicus Sentinel-1, ERA5, Open-Meteo).
Sentinel-1 covers the Ruwais–Mirfa–Marawah area about every **3 days**. Operational use needs a commercial Earth Engine licence, or a move to the free Copernicus Data Space Ecosystem.

<details><summary><b>Who would run it, run time, costs, revisit time and who benefits</b></summary>

**Who would run it:**
- a site HSE team, for its own coastline;
- or the environment authority, for the whole Al Dhafra coast, sending alerts to each site's team.

**What it needs:**
- one laptop or one small cloud machine;
- Python and OpenDrift, which are open source;
- free data: Copernicus Sentinel-1 radar, ERA5 wind and Open-Meteo currents.

**Run time:** a drill or backtest forecast takes a few minutes. A live check takes about 25 minutes per scene, mostly waiting for Earth Engine.

**Costs:**
- The data and the software are free.
- Google Earth Engine is free only for non-commercial use. Operational use would need a commercial Earth Engine licence, or moving the detector to the free Copernicus Data Space Ecosystem.
- Telegram is free.

**How often it can check.** We counted the Sentinel-1 passes over the Ruwais–Mirfa–Marawah area in Earth Engine:

| Sentinel-1 passes over the Ruwais–Mirfa–Marawah area | 60 days, 20 Oct to 18 Dec 2026 |
|---|---|
| Passes that cover the whole area | 20 |
| Average gap between passes | 3.0 days (longest 3.5 days) |
| Times | alternating, about 06:20 and 18:30 UAE time |

That is enough to catch a slick that drifts for days. It can miss oil that reaches the coast within hours of a spill, as in our drill. The newest pass in Earth Engine on 18 Dec was from 16 Dec.

**Who benefits:**
- plant operators, through earlier warning and time to protect intakes;
- the people who rely on desalinated drinking water;
- the Marawah and Sir Bani Yas reserves;
- fishing communities whose grounds and catch oil can foul.

</details>

## Changes since Milestone 3

- **Alert version 3,** built from tester feedback: what to do now, who to contact by role, plain likelihood words, the next satellite check, and three reply buttons.
- **Al Dhafra drill:** a hypothetical spill off Shuweihat, run with real 4 Dec weather (`--drill al-dhafra`).
- **Island stranding** in the risk output. The drill shows about 40% of the oil on the Sir Bani Yas shore within 96 h, outside any zone. The drill map now draws OpenDrift's own land mask.
- **Live check** on the newest radar: 16 Dec 2026 (`src/live_check.py`).
- **Calm-scene guard,** after the 16 Dec false alarm.
- **Midnight wording:** "around midnight, night of 4–5 Dec" instead of "about 12 am".
- **Arabic line fix:** Arabic lines always start with an Arabic word, so they display right-to-left.

## Changes since 19 December

Made after the final submission, for the top-10 live demo. No forecast numbers or backtest results changed.

- **Alert version 4: arrival time first.** Both testers missed the arrival time: they answered "next 3 days", the forecast window. Version 3 still had the time inside the list of areas. Version 4 adds one line right under the title, in English and Arabic. If oil is already near a zone, it says so and gives the next zone's first arrival. Otherwise it gives the earliest first arrival among all zones. [Alert v4 text](evidence/testing/alert-v4.txt)
  > 21 Oct: ⏰ Oil is already near the Umm Al Quwain coast. Naqa'a desalination area (approx.): first oil could arrive 23 Oct, about 7 pm UAE time.
  >
  > Drill: ⏰ First oil could reach Shuweihat coast: around midnight, night of 4–5 Dec (UAE time)

  The message sent to the Telegram test group on 23 Dec used an earlier wording of this line. The final wording above was checked with a dry run only.
- **Routine live checks.** We ran the live check on every Sentinel-1 pass over Al Dhafra from 16 to 22 Dec 2026: **3 passes checked**. All three were "too calm to judge", with no likely oil and no alert sent. [Live-check table](evidence/live/README.md)
- **Measured run time.** The full 21 Oct replay with `--skip-detect`, from forecast to the v4 alert sent to Telegram, took **25.5 seconds** on our laptop on 23 Dec 2026. Each live check took about 4 to 7 minutes, mostly waiting for Earth Engine.

---

## Honest limits

> [!WARNING]
> The only real event is off Umm Al Quwain, not Al Dhafra; the Al Dhafra result is a **drill**. The forecast has not been checked against real oil in Al Dhafra waters.
> The detector gives false alarms in light wind over shallow water. Only **two** testers, and no native speaker has checked the Arabic yet.

<details><summary><b>All known limits</b></summary>

- **One real event, one drill.** The only real event is off Umm Al Quwain, not Al Dhafra. The Al Dhafra result is a drill, not a real spill.
- **Forecast not tested here.** The forecast has not been checked against real oil in Al Dhafra waters. The Umm Al Quwain check is a rough match.
- **False alarms in light wind.** The detector gives false alarms in light wind over shallow water. The calm-scene guard is a blunt rule: it would also hold back a real slick in a very calm scene.
- **Missing checks.** There is no shape filter and no SkyTruth Cerulean cross-check yet.
- **Rough zones.** Zones are broad boxes drawn by eye, not official boundaries. No facility locations are used.
- **Few testers.** We have only two testers, and they read version 2. Neither reads Arabic, and no native speaker has checked the Arabic yet.
- **Revisit time.** A Sentinel-1 pass comes about every 3 days, and ERA5 wind arrives about 5 days late. For newer dates we use forecast-model wind and say so.
- **Old drill alert.** The drill alert in our Telegram group, sent on 18 Dec, is the older version. It has no island line and says "about 12 am".
- **Not built.** We did not build the Streamlit dashboard or email alerts.
- **Earth Engine licence.** Operational use needs a commercial Earth Engine licence or a move to Copernicus Data Space.

</details>

**Responsible use**
- Protection zones are **approximate areas**, not exact coordinates of critical infrastructure.
- Every detection is a **possible** sheen until a person confirms it.
- OilCast is an open, local extra layer. It does not replace official monitoring by UAE authorities.

## AI tools used

See [docs/ai-tools-used.md](docs/ai-tools-used.md).

---

## Team & credits

Infra Nova: **Asmita Pal** (team leader) and **Kameshwaran Saravanan**.

Contains modified Copernicus Sentinel data 2026, processed with Google Earth Engine.
Wind: ERA5 (Copernicus Climate Change Service) via Open-Meteo · Currents: Open-Meteo marine API · Drift: OpenDrift, Norwegian Meteorological Institute · Coastline: GSHHG · Land cover: ESA WorldCover.

License: MIT. See [LICENSE](LICENSE).
