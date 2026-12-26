"""Download, cache and profile OpenStreetMap data.

Run once while online:  python -m src.data_loader   (add --refresh to re-download)
"""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone
from typing import Callable

import geopandas as gpd
import osmnx as ox
import pandas as pd

from src.config import CENTRE, METRIC_CRS, PROCESSED_DIR, RADIUS_M, RAW_DIR, ROOT

ROAD_TAGS = ["maxspeed", "surface", "lanes", "lit", "sidewalk",
             "sidewalk:both", "sidewalk:left", "sidewalk:right"]
POI_TAGS = {
    "highway": ["crossing", "bus_stop"],
    "footway": ["sidewalk", "crossing"],
    "amenity": ["school", "college", "hospital", "bus_station"],
    "railway": ["station", "halt"],
}
NON_ROADS = {"footway", "path", "pedestrian", "steps", "cycleway", "corridor",
             "platform", "bridleway", "track", "elevator"}


def clean(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Flatten the index and join list values so the frame can be saved as GeoJSON."""
    out = gdf.reset_index()
    for col in out.columns.drop("geometry"):
        if out[col].map(lambda v: isinstance(v, list)).any():
            out[col] = out[col].map(
                lambda v: ";".join(map(str, v)) if isinstance(v, list)
                else v if pd.isna(v) else str(v))
    return out


def download_network() -> dict[str, gpd.GeoDataFrame]:
    ox.settings.useful_tags_way = sorted(set(ox.settings.useful_tags_way) | set(ROAD_TAGS))
    graph = ox.graph_from_point(CENTRE, dist=RADIUS_M, network_type="all")
    nodes, edges = ox.graph_to_gdfs(ox.convert.to_undirected(graph))
    return {"nodes": clean(nodes), "edges": clean(edges)}


def download_pois() -> dict[str, gpd.GeoDataFrame]:
    return {"pois": clean(ox.features_from_point(CENTRE, tags=POI_TAGS, dist=RADIUS_M))}


def with_retries(fetch: Callable, attempts: int = 3, wait_s: float = 20) -> dict:
    for attempt in range(1, attempts + 1):
        try:
            return fetch()
        except Exception as error:  # network, timeout or server-side failure
            print(f"Attempt {attempt}/{attempts} failed: {error}")
            if attempt == attempts:
                raise
            time.sleep(wait_s * attempt)
    raise ValueError("attempts must be at least 1")


def load(name: str) -> gpd.GeoDataFrame:
    """Read a cached layer. Works offline."""
    path = RAW_DIR / f"{name}.geojson"
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing. Run: python -m src.data_loader")
    return gpd.read_file(path)


def coverage(edges: gpd.GeoDataFrame) -> pd.DataFrame:
    """Share of road length (not footpaths) that has each tag. Untagged means unknown."""
    roads = edges[~edges["highway"].astype(str).isin(NON_ROADS)]
    length = roads.to_crs(METRIC_CRS).length
    total = length.sum()
    rows = []
    for tag in ["name", *ROAD_TAGS]:
        known = roads[tag].notna() if tag in roads else pd.Series(False, index=roads.index)
        pct = 100 * length[known].sum() / total if total else 0.0
        rows.append({"tag": tag, "segments_tagged": int(known.sum()),
                     "percent_of_road_length": round(float(pct), 1)})
    return pd.DataFrame(rows)


def poi_counts(pois: gpd.GeoDataFrame) -> dict[str, int]:
    counts = {}
    for key, values in POI_TAGS.items():
        for value in values:
            counts[f"{key}={value}"] = int((pois[key] == value).sum()) if key in pois else 0
    return counts


def write_report() -> str:
    edges, nodes, pois = load("edges"), load("nodes"), load("pois")
    meta = json.loads((RAW_DIR / "metadata.json").read_text())
    is_road = ~edges["highway"].astype(str).isin(NON_ROADS)
    km = edges.to_crs(METRIC_CRS).length / 1000
    table = coverage(edges)
    lines = [
        "# Data quality report", "",
        "Source: OpenStreetMap via Overpass (c) OpenStreetMap contributors",
        f"Retrieved (UTC): {meta}",
        f"Area: square extending {RADIUS_M} m north, south, east and west of {CENTRE}", "",
        f"- Road segments: {int(is_road.sum())} ({km[is_road].sum():.1f} km)",
        f"- Footpath-type segments: {int((~is_road).sum())} ({km[~is_road].sum():.1f} km)",
        f"- Nodes where 3+ streets meet: {int((nodes['street_count'] >= 3).sum())}", "",
        "## Road tag coverage", "",
        "| Tag | Segments tagged | % of road length |", "|---|---|---|",
        *[f"| {r.tag} | {r.segments_tagged} | {r.percent_of_road_length} |"
          for r in table.itertuples()],
        "", "## Mapped features", "",
        *[f"- {k}: {v}" for k, v in poi_counts(pois).items()], "",
        "## Caveats", "",
        "- A missing tag means unknown, not absent in the real world.",
        "- A count of 0 means nothing is mapped, not that nothing exists.",
        "- OSMnx's oneway=False can include roads with no oneway tag.",
    ]
    text = "\n".join(lines) + "\n"
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    (PROCESSED_DIR / "data_quality_report.md").write_text(text, encoding="utf-8")
    return text


def main(refresh: bool = False) -> None:
    ox.settings.use_cache = True
    ox.settings.cache_folder = str(ROOT / "cache")
    ox.settings.requests_timeout = 180
    if refresh:
        ox.settings.use_cache = False
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    meta_path = RAW_DIR / "metadata.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    for group, names, fetch in [("network", ["nodes", "edges"], download_network),
                                ("pois", ["pois"], download_pois)]:
        if not refresh and all((RAW_DIR / f"{n}.geojson").exists() for n in names):
            print(f"{group}: using cached files")
            continue
        print(f"{group}: downloading...")
        for name, gdf in with_retries(fetch).items():
            gdf.to_file(RAW_DIR / f"{name}.geojson", driver="GeoJSON")
        meta[group] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        meta_path.write_text(json.dumps(meta))
    print(write_report())


if __name__ == "__main__":
    main(refresh="--refresh" in sys.argv)
