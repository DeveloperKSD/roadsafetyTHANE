"""SYNTHETIC TEST DATA only."""
import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import LineString, Point

from src.confidence import ATTRIBUTES, confidence
from src.config import METRIC_CRS, PED_WEIGHTS
from src.feature_engineering import build_features, count_within
from src.ml_engine import run_models
from src.recommendations import explain, inspection_table
from src.risk_scoring import add_scores, categorise, normalise

X, Y = 300_000, 2_120_000  # metres, UTM 43N


def layer(geometry: list, **columns) -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame(columns, geometry=geometry, crs=METRIC_CRS)


def star():
    """Three roads meeting at node 0."""
    ends = [(100, 0), (-100, 0), (0, 100)]
    edges = layer([LineString([(X, Y), (X + a, Y + b)]) for a, b in ends],
                  u=[0, 0, 0], v=[1, 2, 3], highway=["primary", "residential", "motorway"])
    nodes = layer([Point(X, Y)] + [Point(X + a, Y + b) for a, b in ends], osmid=[0, 1, 2, 3])
    pois = layer([Point(X, Y - 10)], highway=["bus_stop"], amenity=["bus_station"])
    return edges, nodes, pois


def test_count_within_respects_distance() -> None:
    roads = layer([LineString([(X, Y), (X + 100, Y)]), LineString([(X, Y + 1000), (X + 100, Y + 1000)])])
    points = layer([Point(X, Y + 199), Point(X, Y + 201)]).geometry
    assert count_within(roads, points, 200) == [1, 0]
    assert count_within(roads, points.iloc[:0], 200) == [0, 0]


def test_junctions_motorway_and_double_tagged_stop() -> None:
    f = build_features(*star())
    assert len(f) == 3 and list(f.junction_density) == [1, 1, 1]
    assert list(f.bus_stops) == [1, 1, 1]


def test_missing_attributes_and_empty_pois() -> None:
    edges, nodes, pois = star()
    f = build_features(edges, nodes, pois.iloc[:0][["geometry"]])
    assert not f[["schools", "hospitals", "bus_stops", "oneway"]].any().any()
    assert f[["name", "maxspeed", "surface", "sidewalk"]].isna().all().all()


def test_empty_roads() -> None:
    edges, nodes, pois = star()
    f = add_scores(build_features(edges.iloc[:0], nodes, pois))
    assert f.empty
    with pytest.raises(ValueError, match="No public roads"):
        run_models(f)


def test_weights_are_normalised() -> None:
    assert normalise({"a": 1, "b": 3}, {}) == {"a": .25, "b": .75}
    assert normalise({"a": 0}, {"a": 1}) == {"a": 1}


def test_score_value_and_categories() -> None:
    f = add_scores(build_features(*star()))
    # primary road: .9 * 35 + 1/4 stop * 20 + 1/10 junction * 15
    assert f.ped_score.iloc[0] == pytest.approx(38, abs=.1)
    result = categorise(pd.Series([*range(10), None]))
    assert list(result.iloc[[0, 7, 9, 10]]) == ["Lower", "Medium", "High", "Not assessed"]


def test_recommendations_follow_weights() -> None:
    f = add_scores(build_features(*star()))
    road = f.iloc[0]
    assert "bus stop" in explain(road, "ped", PED_WEIGHTS)[0]
    off = {**PED_WEIGHTS, "bus_stops": 0}
    assert "bus stop" not in explain(road, "ped", off)[0]
    assert not inspection_table(f, "ped", off).indicators.str.contains("bus stop").any()


def test_known_and_unknown_are_not_invented() -> None:
    edges, nodes, pois = star()
    edges["lit"] = ["yes", None, None]
    edges["sidewalk:left"] = [None, "yes", None]
    table = inspection_table(add_scores(build_features(edges, nodes, pois)), "ped").set_index("segment_id")
    assert "Street lighting (as mapped): yes" in table.known[0] and "Street lighting" not in table.unknown[0]
    assert "Sidewalk (as mapped): left: yes" in table.known[1]
    assert "Posted speed limit" in table.unknown[2] and "Actual vehicle speeds" in table.unknown[2]


def test_data_confidence_levels_and_independence() -> None:
    row = pd.Series({"highway": "primary", "maxspeed": None, "surface": None})
    assert confidence(row) == "Low"
    assert confidence(pd.Series({**row, "maxspeed": "40", "lit": "yes"})) == "Moderate"
    assert confidence(pd.Series({a: "no" for a in ATTRIBUTES})) == "High"
    edges, nodes, pois = star()
    before = add_scores(build_features(edges, nodes, pois))
    edges["maxspeed"] = "40"
    edges["lit"] = "yes"
    after = add_scores(build_features(edges, nodes, pois))
    assert before.ped_score.equals(after.ped_score)
