# OilCast Al Dhafra

**An early warning for oil sheens that threaten Al Dhafra's desalination water intakes and the Marawah Marine Biosphere Reserve.**

Built by **Team Infra Nova** for the **Tatweer Hackathon Edition 2, Track 1: Environment** ("Protecting Al Dhafra's water and nature").

> Status: work in progress. Build phase: 1 to 19 December 2026.

---

## The problem

The Al Dhafra coast does two vital jobs:

- **Drinking water.** Desalination plants on the coast, at Mirfa and Shuweihat, take in seawater and turn it into drinking water. More than 80% of the UAE's drinking water comes from desalination.
- **Nature.** The Marawah Marine Biosphere Reserve is the largest marine protected area in the Gulf. It is home to dugongs, turtles, seagrass and mangroves.

Ships and the oil industry work in these waters, so oil can leak into the sea. If it drifts ashore, it can threaten the plants' seawater intakes and harm the reserve, and it is much harder to clean up once it reaches the coast.

Satellites can already see oil, but a satellite image only shows a dark patch on a map. It does not tell the people at a specific plant or reserve **whether the oil is heading their way, how soon it could arrive, or how sure we are**.

## What OilCast does

Think of it as a **weather forecast for oil**:

1. **Spot.** Find likely oil (dark, smooth patches) in Sentinel-1 radar satellite images of the Al Dhafra coast. Radar works day and night and through cloud.
2. **Forecast.** Predict where wind and currents will carry each patch over the next 48 to 72 hours.
3. **Check who's at risk.** Compare the forecast with protection zones (the desalination intake areas, the Marawah reserve, Bu Tinah, the Mirfa mangroves) to estimate the chance and time of arrival.
4. **Warn.** Send a short alert in English and Arabic by Telegram or email, with a map, an arrival time and a confidence level. The person who receives it marks the alert as *Confirm* or *False alarm*.

## Progress

- [x] Load Sentinel-1 images for the Al Dhafra coast (see the [first look](docs/first-look.md))
- [ ] Detect dark patches, with filters for wind, size and shape
- [ ] Cross-check with SkyTruth Cerulean detections
- [ ] Drift forecast (OpenDrift / OpenOil)
- [ ] Protection zones and arrival-time estimate
- [ ] Telegram / email alerts
- [ ] Dashboard (Streamlit)
- [ ] Test on real past spills (October 2026)
- [ ] Testing with at least 2 real users

## Repository layout

```
src/detect/     finding likely oil in satellite images
src/forecast/   drift prediction
src/alerts/     Telegram / email messages
app/            Streamlit dashboard
data/zones/     approximate protection zones (GeoJSON)
data/raw/       downloaded data (not committed)
notebooks/      experiments
evidence/       test results, anonymised tester feedback, partnership proof
docs/           what already exists, AI tools used, lessons learned, submission checklist
```

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then fill in your own values
python src/check_setup.py
```

You will need free accounts with:
- **Google Earth Engine** (non-commercial use) and a Google Cloud project ID
- **Copernicus Marine Service**, for ocean currents
- a **Telegram bot** token, created through @BotFather

Never commit your `.env` file or any keys.

## Run it

```bash
python src/run_core.py --event 2026-10-21 --dry-run   # replay the real 21 Oct 2026 spill (Umm Al Quwain)
python src/run_core.py --drill al-dhafra --dry-run    # HYPOTHETICAL drill spill off Al Dhafra
python src/live_check.py --dry-run                    # detector on the newest Sentinel-1 pass over Al Dhafra
```

Leave out `--dry-run` to send the Telegram message. The live check only sends one when a dark
patch passes every filter, and labels it UNCONFIRMED.
Results go to `evidence/backtests/`, `evidence/drills/` and `evidence/live/`.

## Data and tools

- Copernicus Sentinel-1 radar images (ESA), through Google Earth Engine
- Copernicus Marine Service (ocean currents)
- Open-Meteo (wind)
- OpenDrift / OpenOil (drift forecasting), from the Norwegian Meteorological Institute
- SkyTruth Cerulean (second-opinion oil detections)
- Protected Planet / WDPA (protected area boundaries)

## Responsible use

- Protection zones are **approximate areas**, not exact coordinates of critical infrastructure.
- Every detection is a **possible** sheen until a person confirms it.
- OilCast is an open, local extra layer. It does not replace official monitoring by UAE authorities.

## Team

- Asmita Pal (team leader)
- Kameshwaran Saravanan

## License

MIT. See [LICENSE](LICENSE).
