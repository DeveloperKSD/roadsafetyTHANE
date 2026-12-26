"""Run offline from cached data:  python -m src.pipeline"""
import json

import geopandas as gpd
import joblib

from src.config import METRIC_CRS, PROCESSED_DIR, ROOT
from src.data_loader import load
from src.feature_engineering import build_features
from src.ml_engine import run_models
from src.recommendations import priority_table
from src.risk_scoring import add_scores


def main() -> None:
    features = add_scores(build_features(load("edges"), load("nodes"), load("pois")))
    scored, stats, forest = run_models(features)
    table = priority_table(scored)
    points = gpd.GeoSeries(gpd.points_from_xy(table.pop("x"), table.pop("y")), crs=METRIC_CRS).to_crs(4326)
    table["lat"], table["lon"] = points.y.round(6), points.x.round(6)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    scored.to_crs(4326).to_file(PROCESSED_DIR / "segments.geojson", driver="GeoJSON")
    table.to_csv(PROCESSED_DIR / "priority_locations.csv", index=False)
    (PROCESSED_DIR / "model_stats.json").write_text(json.dumps(stats, indent=2))
    (ROOT / "models").mkdir(exist_ok=True)
    joblib.dump(forest, ROOT / "models" / "isolation_forest.joblib")
    print(f"Segments assessed: {len(scored)} ({scored.length_m.sum() / 1000:.1f} km)")
    print(json.dumps(stats, indent=2))
    for mode, group in table.groupby("mode"):
        print(f"\nTop {mode}:\n", group[["location", "score", "reasons"]].head(8).to_string(index=False))


if __name__ == "__main__":
    main()
