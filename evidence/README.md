# Evidence

This folder holds the proof the judges score (Proof is worth 30 points):

- `backtests/`: results of running OilCast on real past satellite images. Record how many hours earlier it would have warned, how close the forecast was to where the oil was really seen, and how many false alarms it gave on clean images.
- `drills/`: HYPOTHETICAL spills, never real events. A real slick outline is moved to Al Dhafra waters and run with real weather from another date, to show what the alert would say there. Command: `python src/run_core.py --drill al-dhafra`.
- `live/<date>/`: the detector run on the newest Sentinel-1 pass over the Al Dhafra coast, with the pass time, a quicklook picture and the result, reported as it came out. Command: `python src/live_check.py`. The routine checks since 16 Dec 2026 are listed in [`live/README.md`](live/README.md).
- `testing/`: notes, screenshots and feedback from real testers. **Get consent first, and remove names before committing.**
- `partnerships/`: letters, emails or photos from any Al Dhafra entity we work with (optional bonus of up to 10 points).
