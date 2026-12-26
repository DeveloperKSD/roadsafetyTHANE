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
- Effect: 32 segments' bus-stop counts, 31 pedestrian scores (corrected; first reported as 60, which counted unscored bridges) (max 5.0 points), 26 pedestrian categories and 22 anomaly flags changed. Two-wheeler scores and the top 15 names per mode are unchanged.
- Seed overlap fell from 0.65-0.80 to 0.58-0.76: anomaly flags are sensitive to small data changes.

`docs/technical_audit.md` describes the code as it was before Phase 1.

## Phase 2: inspection planner (complete, 26 December 2026)
- Sorting (priority, road name, length); search by name or segment ID.
- Each road shows why, known, unknown and suggested action; the CSV includes these plus latitude and longitude.
- Street lighting and side-specific sidewalk tags carried into road features.
- Modified: `app.py`, `src/feature_engineering.py`, `src/recommendations.py`, tests. Regenerated processed data and model.
- Tests: 26 passed (Python 3.12.3). Scores and model statistics are the same as after Phase 1.
- Not checked visually in a browser.

## Phase 3: data confidence (complete, 26 December 2026)
- High / Moderate / Low from six mapped attributes, shown in the overview, road details, planner and CSV.
- Added `src/confidence.py`, `docs/data_confidence.md`; crossings within 30 m carried into road features.
- Modified: `app.py`, `src/feature_engineering.py`, `src/recommendations.py`, `tests/test_core.py`. Regenerated data and model.
- Result: High 0, Moderate 25, Low 2,148 segments. Scores, categories and anomaly flags unchanged.
- Tests: 27 passed (Python 3.12.3). Layout not checked in a browser.

## Pending
- Manual review: nearby junction nodes and possible duplicate POIs.
- Phase 4: field road safety audit (awaiting approval).
- Phases 5-10: not started.
