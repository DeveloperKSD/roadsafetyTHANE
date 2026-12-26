"""SYNTHETIC TEST DATA only."""
import geopandas as gpd
import pandas as pd
from shapely.geometry import LineString, Point

from src.config import PED_WEIGHTS, TW_WEIGHTS
from src.feature_engineering import build_features
from src.ml_engine import run_models
from src.risk_scoring import add_scores, categorise


def synthetic():
    edges = gpd.GeoDataFrame(
        {"u": range(30), "v": range(1, 31), "highway": ["primary"] * 28 + ["footway", "residential"],
         "oneway": [False] * 30, "access": [None] * 29 + ["private"]},
        geometry=[LineString([(72.97 + i * .001, 19.18), (72.971 + i * .001, 19.18)]) for i in range(30)],
        crs=4326)
    nodes = gpd.GeoDataFrame({"osmid": range(31)},
                             geometry=[Point(72.97 + i * .001, 19.18) for i in range(31)], crs=4326)
    pois = gpd.GeoDataFrame({"amenity": ["school"]}, geometry=[Point(72.97, 19.1801)], crs=4326)
    return build_features(edges, nodes, pois)


def test_features_filter_and_keep_unknowns():
    f = synthetic()
    assert len(f) == 28 and f.schools.iloc[0] == 1 and f.schools.iloc[-1] == 0
    assert f.maxspeed.isna().all()


def test_scores_and_categories():
    assert abs(sum(PED_WEIGHTS.values()) - 1) < 1e-9 and abs(sum(TW_WEIGHTS.values()) - 1) < 1e-9
    f = add_scores(synthetic())
    assert f.ped_score.between(0, 100).all() and f.ped_score.iloc[0] > f.ped_score.iloc[-1]
    assert categorise(pd.Series(range(10))).iloc[-1] == "High"


def test_models_run():
    out, stats, _ = run_models(synthetic())
    assert {"cluster", "anomaly"} <= set(out) and stats["isolation_forest"]["flagged"] >= 0


def test_bridges_not_scored_for_pedestrians():
    f = synthetic()
    f.loc[0, "elevated"] = True
    s = add_scores(f)
    assert s.ped_category.iloc[0] == "Not assessed" and s.tw_score.notna().all()
