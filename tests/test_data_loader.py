"""All geometries here are SYNTHETIC TEST DATA, not real Thane data."""
import geopandas as gpd
import networkx as nx
import pytest
from shapely.geometry import LineString, Point

from src import data_loader as dl


def fake_edges() -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame(
        {"highway": ["primary", "residential", "footway"], "maxspeed": ["40", None, None]},
        geometry=[LineString([(72.970, 19.18), (72.971, 19.18)]),
                  LineString([(72.970, 19.19), (72.971, 19.19)]),
                  LineString([(72.970, 19.20), (72.971, 19.20)])],
        crs="EPSG:4326")


def test_coverage_ignores_footways_and_keeps_unknowns() -> None:
    table = dl.coverage(fake_edges()).set_index("tag")
    assert table.loc["maxspeed", "percent_of_road_length"] == pytest.approx(50, abs=0.2)
    assert table.loc["surface", "segments_tagged"] == 0


def test_distance_is_in_metres() -> None:
    length = fake_edges().to_crs(dl.METRIC_CRS).length.iloc[0]
    assert 100 < length < 110


def test_clean_joins_lists_and_round_trips(tmp_path, monkeypatch) -> None:
    gdf = gpd.GeoDataFrame({"highway": [["primary", "secondary"]]},
                           geometry=[Point(72.97, 19.18)], crs="EPSG:4326")
    dl.clean(gdf).to_file(tmp_path / "x.geojson", driver="GeoJSON")
    monkeypatch.setattr(dl, "RAW_DIR", tmp_path)
    assert dl.load("x")["highway"].iloc[0] == "primary;secondary"


def test_missing_cache_explains_fix(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(dl, "RAW_DIR", tmp_path)
    with pytest.raises(FileNotFoundError, match="src.data_loader"):
        dl.load("edges")


def test_retries_then_succeeds() -> None:
    calls = []

    def flaky() -> dict:
        calls.append(1)
        if len(calls) < 2:
            raise TimeoutError("test timeout")
        return {}

    assert dl.with_retries(flaky, wait_s=0) == {} and len(calls) == 2


def test_report_from_cache(tmp_path, monkeypatch) -> None:
    nodes = gpd.GeoDataFrame({"street_count": [3, 1]},
                             geometry=[Point(72.97, 19.18), Point(72.98, 19.18)], crs="EPSG:4326")
    pois = gpd.GeoDataFrame({"amenity": ["school"]}, geometry=[Point(72.97, 19.18)], crs="EPSG:4326")
    for name, gdf in [("edges", fake_edges()), ("nodes", nodes), ("pois", pois)]:
        gdf.to_file(tmp_path / f"{name}.geojson", driver="GeoJSON")
    (tmp_path / "metadata.json").write_text("{}")
    monkeypatch.setattr(dl, "RAW_DIR", tmp_path)
    monkeypatch.setattr(dl, "PROCESSED_DIR", tmp_path)
    report = dl.write_report()
    assert "amenity=school: 1" in report and "3+ streets meet: 1" in report


def test_network_download_with_fake_graph(tmp_path, monkeypatch) -> None:
    graph = nx.MultiDiGraph(crs="EPSG:4326")
    graph.add_node(1, x=72.970, y=19.18, street_count=1)
    graph.add_node(2, x=72.971, y=19.18, street_count=3)
    graph.add_node(3, x=72.972, y=19.18, street_count=1)
    graph.add_edge(1, 2, osmid=[10, 11], highway="primary", length=105.0, oneway=False, reversed=False)
    graph.add_edge(2, 3, osmid=12, highway=["primary", "residential"], length=105.0,
                   oneway=True, reversed=False)
    monkeypatch.setattr(dl.ox, "graph_from_point", lambda *a, **k: graph)
    for name, gdf in dl.download_network().items():
        gdf.to_file(tmp_path / f"{name}.geojson", driver="GeoJSON")
    monkeypatch.setattr(dl, "RAW_DIR", tmp_path)
    assert len(dl.load("edges")) == 2 and len(dl.load("nodes")) == 3
