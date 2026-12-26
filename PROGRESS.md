# Progress

## Phase 0: project audit (complete, 26 December 2026)
- Added: `docs/technical_audit.md`, `PROGRESS.md`. No other files changed.
- Tests: 17 passed (Python 3.12.3, pinned requirements).
- Pipeline re-run on a copy reproduced `model_stats.json` and `priority_locations.csv` exactly.

## Phase 1: core fixes (complete, 26 December 2026)
- Area relabelled as a square about 3 km wide; data download unchanged.
- Empty road data and a missing `oneway` column no longer crash feature building.
- Doubly tagged bus stop counted once. `motorway` added to road classes.
- Weight rescaling moved to `risk_scoring.normalise`; reasons skip zero-weighted factors; table selections reset when weights change.
- Modified: `app.py`, `src/config.py`, `src/data_loader.py`, `src/feature_engineering.py`, `src/ml_engine.py`, `src/recommendations.py`, `src/risk_scoring.py`, `docs/methodology.md`, `docs/limitations.md`. Added: `tests/test_core.py`.
- Regenerated: processed data and Isolation Forest model.
- Tests: 24 passed (Python 3.12.3).
- Effect: 32 segments' bus-stop counts, 60 pedestrian scores (max 5.0 points), 26 pedestrian categories and 22 anomaly flags changed. Two-wheeler scores and the top 15 names per mode are unchanged.
- Seed overlap fell from 0.65-0.80 to 0.58-0.76: anomaly flags are sensitive to small data changes.

`docs/technical_audit.md` describes the code as it was before Phase 1.

## Pending
- Manual review: nearby junction nodes and possible duplicate POIs (not changed).
- Phase 2: inspection planner (awaiting approval).
- Phases 3-10: not started.
