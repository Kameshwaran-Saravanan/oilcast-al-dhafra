# AI tools used

*Required for the 19 December submission. Add every AI tool as you use it.*

| Tool | What we used it for |
|---|---|
| Claude (Anthropic) | Research on Al Dhafra and on existing oil-spill solutions, project planning, the starter repository files, and drafting the written text |
| Claude Code (Anthropic) | Setting up the repository, the Python environment and the setup check; writing the first-look script (`src/detect/first_look.py`) and drafting `docs/first-look.md` |
| Claude Code (Anthropic) | Milestone 3 working core: the wind filter, lagoon mask and calm-sea check (`src/detect/`), the drift forecast and risk check (`src/forecast/`), the Telegram alert (`src/alerts/`), `src/run_core.py`, the approximate zones, and drafting `docs/working-core.md` and the backtest notes. The Arabic alert text was drafted with Claude Code and still needs checking by a native speaker. |
| Claude Code (Anthropic) | Summarising the tester form answers (`evidence/testing/summary.md`) and writing alert version 3 from that feedback: "What to do now", "Who to contact", the next satellite check and the three answer buttons, in English and Arabic. The Arabic still needs checking by a native speaker. |
| Claude Code (Anthropic) | The Al Dhafra drill (`src/drill.py`, `--drill` in `src/run_core.py`): moving the 21 Oct slick outline to Al Dhafra waters with a land check, running the forecast with real December weather, and the drill alert. The live check on the newest Sentinel-1 pass (`src/live_check.py`), the labelled wind fallback for dates that ERA5 does not cover yet, and drafting the evidence notes. The Arabic drill line still needs checking by a native speaker. |
| Claude Code (Anthropic) | Final fixes: OpenDrift's land mask on the drill map, oil stranding on island shores outside our zones, "around midnight" wording, the Arabic line-start check, the calm-scene guard in the live check, and drafting `docs/lessons-learned.md`. The new Arabic text still needs checking by a native speaker. |
| Claude Code (Anthropic) | Final submission docs: rewriting the README by judging criterion, updating `docs/existing-solutions.md` and `docs/working-core.md`, counting Sentinel-1 passes over Al Dhafra in Earth Engine, and checking every link and image path. |
| Claude Code (Anthropic) | Judge readiness: a clean-clone test of the two dry runs with no accounts, the fallback to the saved detection when Earth Engine is not available (`src/run_core.py`), a clear message in `src/live_check.py`, two missing packages in `requirements.txt`, and drafting `JUDGES.md`. |
| Google Gemini / ChatGPT (AI video tools) | Demo video (YouTube): cinematic visuals generated with AI video tools (Google Gemini / ChatGPT), labelled 'Illustrative CGI' in the video. All numbers, captions and the alert text in it come from our real runs in this repo. The slide video docs/oilcast-demo.mp4 was rendered by scripts/make_demo_video.py from real repo images. |
| Claude Code (Anthropic) | Visual polish of README.md and JUDGES.md: the banner script (`scripts/make_banner.py`), badges, callouts, collapsible sections and Mermaid colours. No facts or numbers were changed. |
| | |
