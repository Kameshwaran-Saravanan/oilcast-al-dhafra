# Notes for Claude Code: OilCast Al Dhafra

## What this project is
OilCast Al Dhafra is an early warning for oil sheens that threaten Al Dhafra's desalination water intakes (the Mirfa and Shuweihat areas) and the Marawah Marine Biosphere Reserve in Abu Dhabi, UAE. Team Infra Nova (Asmita Pal and Kameshwaran Saravanan) is building it for the Tatweer Hackathon Edition 2, Track 1: Environment.

It works in four steps:
1. **Spot.** Find dark patches (possible oil) in Sentinel-1 radar images through Google Earth Engine, filtered by wind (3 to 12 m/s), size and shape. Cross-check with the SkyTruth Cerulean API.
2. **Forecast.** Simulate where each patch drifts over 48 to 72 hours with OpenDrift/OpenOil, using Copernicus Marine currents and Open-Meteo wind.
3. **Check who's at risk.** Compare the forecast with the approximate protection zones in `data/zones/`. Output the arrival time and probability for each zone.
4. **Warn.** Send a short alert in English and Arabic by Telegram or email, with Confirm / False alarm buttons. Show everything on a Streamlit dashboard in `app/`.

Read `README.md` and `docs/existing-solutions.md` for the full picture.

The GitHub repository is `Kameshwaran-Saravanan/oilcast-al-dhafra` (renamed from sheenwatch-al-dhafra on 10 Dec 2026). On Kameshwaran's laptop the local folder is still called `sheenwatch-al-dhafra`. Don't rename it, because that breaks `.venv`.

## Hackathon rules: always follow these
- All code must be written during the hackathon (1 to 19 Dec 2026). Do not copy in pre-built projects.
- **Every commit must come from a registered team member**: the person running this session commits under their own Git identity. Make small, clear commits. Never push without asking first.
- The repository becomes public (open source). **Never commit secrets.** Keys live in `.env`, which is gitignored. Never print keys in output.
- Protection zones must stay **approximate**. Never add exact coordinates of intakes or other critical infrastructure.
- Tester feedback: consent first, and remove names before committing.
- Everything is in English.
- Whenever an AI tool is used, add it to `docs/ai-tools-used.md`.

## Key dates (23:59 UAE time = 01:29 India time the next day)
- 10 Dec, Check-in 2: plan plus first piece of work. The first piece of work is `docs/first-look.md`: Sentinel-1 images of the October 2026 tanker spill off Umm Al Quwain / Ras Al Khaimah with the dark patches highlighted, plus a look at the Al Dhafra study box.
- 15 Dec, Milestone 3 (pass/fail): one past image runs end to end (detect, forecast, arrival time, Telegram alert), tested by 2 real people.
- 19 Dec, Final (pass/fail): working code, a demo video of up to 3 minutes, a pitch deck of up to 8 slides, the note on what already exists, the AI tools used, and evidence in `evidence/`.

## Judging (shapes what matters)
Novelty 25, Proof 30, Impact on Al Dhafra 25, Sustainability 20, plus an optional partnership bonus of up to 10. Proof is the biggest share, so test results on past events matter more than polish.

## How to work with this team
- The team is learning as they go. Explain what you are doing in simple words, and keep the code readable, commented and beginner-friendly.
- Prefer simple, working solutions (thresholding plus rules) before machine learning.
- Shared settings go in `src/config.py`. Downloaded data goes in `data/raw/`, which is not committed.
- Run `python src/check_setup.py` to check the environment.
