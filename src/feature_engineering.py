"""Road-segment features for publicly accessible roads."""
import geopandas as gpd
import pandas as pd

from src.config import CLASS_LEVEL, METRIC_CRS


def class_level(value: str) -> float:
    return max((CLASS_LEVEL.get(t.removesuffix("_link"), 0) for t in str(value).split(";")), default=0)


def count_within(roads: gpd.GeoDataFrame, points: gpd.GeoSeries, metres: float) -> list[int]:
    if points.empty:
        return [0] * len(roads)
    hits = points.sindex.query(roads.geometry, predicate="dwithin", distance=metres)[0]
    return pd.Series(hits).value_counts().reindex(range(len(roads)), fill_value=0).tolist()


def build_features(edges: gpd.GeoDataFrame, nodes: gpd.GeoDataFrame,
                   pois: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    access = edges.get("access", pd.Series(index=edges.index, dtype=object)).fillna("")
    private = access.str.split(";").map(lambda v: bool({"private", "no"} & set(v)))
    drivable = edges["highway"].map(class_level).astype(float) > 0  # astype keeps empty input working
    usable = edges.geometry.notna() & ~edges.geometry.is_empty
    roads = edges[drivable & usable & ~private].to_crs(METRIC_CRS).reset_index(drop=True)
    nodes, pois = nodes.to_crs(METRIC_CRS), pois.to_crs(METRIC_CRS)

    degree = pd.concat([roads["u"], roads["v"]]).value_counts()  # public roads only
    junctions = nodes[nodes["osmid"].isin(degree[degree >= 3].index)].geometry

    def select(column: str, values: list[str]) -> gpd.GeoSeries:
        if column not in pois:
            return pois.geometry.iloc[:0]
        return pois[pois[column].isin(values)].geometry

    f = roads[["u", "v", "highway", "geometry"]].copy()
    f["segment_id"] = range(len(f))
    f["name"] = roads.get("name")
    f["length_m"] = roads.length.round(1)
    f["road_class"] = roads["highway"].map(class_level)
    f["junction_density"] = count_within(roads, junctions, 100)
    ends = pd.concat([roads["u"].map(degree), roads["v"].map(degree)], axis=1).max(axis=1)
    f["complexity"] = ((ends - 2) / 2).clip(0, 1)
    f["roundabout"] = (roads.get("junction", pd.Series(index=roads.index, dtype=object)) == "roundabout").astype(int)
    oneway = roads.get("oneway", pd.Series(index=roads.index, dtype=object))
    f["oneway"] = oneway.astype(str).str.contains("True").astype(int)  # untagged counts as 0
    f["schools"] = count_within(roads, select("amenity", ["school", "college"]), 200)
    f["hospitals"] = count_within(roads, select("amenity", ["hospital"]), 200)
    is_stop = pd.Series(False, index=pois.index)
    for column, value in [("highway", "bus_stop"), ("amenity", "bus_station")]:
        if column in pois:
            is_stop |= pois[column] == value
    stops = pois[is_stop].geometry  # a feature with both tags counts once
    f["bus_stops"] = count_within(roads, stops, 150)
    bridge = roads.get("bridge", pd.Series(index=roads.index, dtype=object)).fillna("no")
    f["elevated"] = bridge.astype(str).str.contains("yes|viaduct")
    for tag in ["maxspeed", "surface", "sidewalk", "lit"]:
        f[tag] = roads.get(tag)  # missing stays missing (unknown)
    for side in ["both", "left", "right"]:  # side-specific sidewalk tags, only where the main tag is missing
        column = f"sidewalk:{side}"
        if column in roads:
            label = (f"{side}: " + roads[column].astype(str)).where(roads[column].notna())
            f["sidewalk"] = f["sidewalk"].where(f["sidewalk"].notna(), label)
    crossings = pd.Series(False, index=pois.index)
    for column in ["highway", "footway"]:
        if column in pois:
            crossings |= pois[column] == "crossing"
    near = count_within(roads, pois[crossings].geometry, 30)
    f["crossing"] = ["within 30 m" if n else None for n in near]  # none mapped means unknown
    return f
