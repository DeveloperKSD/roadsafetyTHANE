# Phase 0 technical audit (26 December 2026)

No source code, data or model was changed.

## How this was checked
- Read all modules in `src/`, `app.py`, `src/visualisation.py`, tests and docs (`src/style.py` not reviewed).
- Ran the test suite on a copy with the pinned requirements, Python 3.12.3: **17 passed**. The README's Python 3.11 was not tested.
- Compared POI and junction counts with a brute-force distance calculation.
- Re-ran `src.pipeline` on a copy: `model_stats.json` and `priority_locations.csv` were byte-identical.
- Checked saved segment features, scores and Isolation Forest flags against a fresh build and the saved model: they match.

## Suspicions from the plan
| Suspicion | Finding |
|---|---|
| `count_within()` queries roads against roads | **Not confirmed.** The index is built on the points and queried with road geometries; `[0]` is the road index. Zero mismatches for schools, hospitals, bus stops and junctions on 2,173 segments. Do not change it. |
| Units or CRS wrong | **Not confirmed.** Distances are in metres in EPSG:32643 (UTM 43N). No invalid or duplicate road geometries. |
| Planner does not render or export | **Not confirmed.** Table, name filter, priority filter, road card, CSV download and map link exist. |
| Weights not normalised | **Not confirmed.** Defaults sum to 1; slider values are rescaled in `app.py`. |
| ML presented as accident prediction | **Not confirmed.** Disclaimers are present and weak clustering is stated. |

## Confirmed bugs
1. **Study area is mislabelled (medium).** OSMnx's default `dist_type="bbox"` downloads a square about 3 km wide, not a 1.5 km radius. 367 of 2,173 segments lie more than 1.5 km from the centre (furthest 2,063 m). The Overview text, data-quality report and methodology say "1.5 km around/radius".
2. **Motorways would be silently dropped (low now, high for expansion).** `CLASS_LEVEL` has no `motorway`, so those roads get level 0 and are filtered out. None exist in the current data.
3. **Empty road data crashes (low).** `build_features` raises `TypeError` on zero edges.
4. **Missing `oneway` column crashes (low).** `KeyError`, while other optional columns are handled.
5. **One bus stop is counted twice (low).** One feature carries both `highway=bus_stop` and `amenity=bus_station`.

## Potential bugs and data-quality risks
- **Possible duplicate mapping.** Within 50 m there are 2 school pairs (node and building), 17 hospital pairs and 34 bus-stop pairs. Many may be real neighbours or stops on opposite sides of a road, so they need manual review, not automatic merging.
- **Junction density may be inflated.** 389 pairs of junction nodes are under 15 m apart, and 48% of segments reach the cap of 10. One physical intersection may be counted several times.
- **Reasons can disagree with the score.** `explain()` uses fixed thresholds and ignores weights, so a factor weighted 0 can still be listed, and a factor below its threshold can add points without being listed.
- **Table selection after a weight change** (not reproduced): table keys do not include the weights, so a selected row position might point to a different road.
- **Coverage population differs from scored roads.** Coverage uses 2,934 segments, including 736 private/no-access ones and 25 `steps;footway`; scores use 2,173.
- **Map click** picks the nearest road using degrees, a slight distortion.

## Incomplete features (against the new plan)
- Planner: no sort control beyond clicking column headers, and no list of unknown attributes per road (lighting is not carried into features).
- No data confidence indicator, field audit, persistent storage, report export or intervention tracking.
- Study areas are listed in config but only Thane station is processed.
- README lacks the eight submission sections.
- No tests for junction counts, inspection table text, weight rescaling or empty data. Some app tests depend on current data ("2,173", "Old Pune Road").

## Technical limitations
- Not validated against accident data; weights are judgement-based. A score is a ranking, not a probability.
- Unmapped features add zero points, so poorly mapped roads can rank lower than they should.
- Tag coverage by road length: speed limit 2.9%, surface 6.0%, lanes 10.0%, lighting 3.7%, sidewalk 0.7%.
- Ties: two-wheeler scores have only 99 distinct values, so "High" covers 251 segments (11.6%), not exactly 10%.
- Segments vary from 1 m to 987 m. A named road has many segments.
- Features near the download edge can be undercounted.
- Anomaly flags depend on the random seed (overlap 0.65-0.80); DBSCAN silhouette is 0.156.

## Recommended fixes (Phase 1)
| Order | Fix | Changes scores? |
|---|---|---|
| 1 | Correct the area wording to "about 3 km square centred on the station" | No |
| 2 | Handle empty edges and missing `oneway` | No |
| 3 | Add tests for counts, junctions, categories, weights, recommendations, empty data | No |
| 4 | Move weight rescaling into `risk_scoring.py`; align reasons with weights | No |
| 5 | Add `motorway` to `CLASS_LEVEL` | Not on current data |
| 6 | De-duplicate the doubly tagged bus stop | Yes, slightly |
| Review first | Merge nearby junction nodes; review duplicate POIs | Yes |

Clipping to a true 1.5 km circle is the alternative to fix 1. It would change segment counts, rankings and model outputs.
