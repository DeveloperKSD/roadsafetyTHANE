"""SafeRoute Thane dashboard. Run the pipeline first: python -m src.pipeline"""
import json

import geopandas as gpd
import pandas as pd
import plotly.express as px
import streamlit as st
from shapely.geometry import Point
from streamlit_folium import st_folium

from src.config import CENTRE, METRIC_CRS, PED_WEIGHTS, PROCESSED_DIR, RADIUS_M, TW_WEIGHTS
from src.data_loader import NON_ROADS, load
from src.recommendations import explain, priority_table
from src.risk_scoring import add_scores, factor
from src.style import brand, disclaimer, header, legend, tidy
from src.visualisation import COLOURS, folium_map, offline_map

st.set_page_config(page_title="SafeRoute Thane", layout="wide")
MODES = {"Pedestrian": "ped", "Two-wheeler": "tw"}


@st.cache_data
def read_outputs() -> tuple[gpd.GeoDataFrame, pd.DataFrame, dict]:
    return (gpd.read_file(PROCESSED_DIR / "segments.geojson"),
            pd.read_csv(PROCESSED_DIR / "priority_locations.csv"),
            json.loads((PROCESSED_DIR / "model_stats.json").read_text()))


header()
disclaimer()
try:
    segments, _, stats = read_outputs()
except Exception as error:
    st.error(f"Results not found. Run `python -m src.pipeline`, then reload. ({error})")
    st.stop()

brand()
page = st.sidebar.radio("Page", ["Overview", "Risk map", "ML insights", "Recommendations"],
                        label_visibility="collapsed")
label = st.sidebar.radio("Road user", list(MODES))
mode = MODES[label]
defaults = PED_WEIGHTS if mode == "ped" else TW_WEIGHTS
with st.sidebar.expander("What-if: change score weights"):
    raw = {k: st.slider(k.replace("_", " ").capitalize(), 0.0, 1.0, v, 0.05, key=f"{mode}_{k}")
           for k, v in defaults.items()}
total = sum(raw.values())
weights = {k: v / total for k, v in raw.items()} if total else defaults
segments = add_scores(segments, **{mode: weights})
priority = priority_table(segments, top=25)
priority = priority[priority["mode"] == label].copy()
priority["satellite"] = [f"https://www.google.com/maps?q={a},{o}&t=k" for a, o in zip(priority.y, priority.x)]

if page == "Overview":
    st.markdown("SafeRoute screens mapped roads within "
                f"{RADIUS_M / 1000:g} km of Thane station and suggests where to inspect first "
                "for pedestrians and two-wheeler riders, using OpenStreetMap indicators.")
    if weights != defaults:
        st.info("Custom what-if weights are active, so scores differ from the defaults.")
    scored = segments[segments[f"{mode}_score"].notna()]
    roads_raw = load("edges")
    roads_raw = roads_raw[~roads_raw.highway.astype(str).isin(NON_ROADS)]
    metres = roads_raw.to_crs(METRIC_CRS).length

    def share(*cols: str) -> float:
        cols = [c for c in cols if c in roads_raw]
        return 100 * metres[roads_raw[cols].notna().any(axis=1)].sum() / metres.sum()

    attributes = {"Speed limit": share("maxspeed"), "Surface": share("surface"),
                  "Lanes": share("lanes"), "Street lighting": share("lit"),
                  "Sidewalk": share("sidewalk", "sidewalk:both", "sidewalk:left", "sidewalk:right")}
    a, b, c, d = st.columns(4)
    a.metric("Road length assessed", f"{scored.length_m.sum() / 1000:.1f} km",
             help=f"Total length of segments with a {label.lower()} score.")
    b.metric("Road segments analysed", f"{len(segments):,}",
             help="Publicly accessible road segments in the study area.")
    c.metric("High-priority segments", f"{(segments[f'{mode}_category'] == 'High').sum():,}",
             help="Top 10% of scores (ties included). A relative ranking, not a measure of danger.")
    d.metric("Relevant data coverage", f"{sum(attributes.values()) / len(attributes):.1f}%",
             help="Average share of road length tagged for speed limit, surface, lanes, lighting and sidewalk.")
    left, right = st.columns([3, 2])
    with left:
        st.subheader("Priority distribution")
        counts = segments[f"{mode}_category"].value_counts().reindex(list(COLOURS), fill_value=0)
        fig = px.bar(x=counts.index, y=counts.values, color=counts.index,
                     color_discrete_map=COLOURS, text=counts.values)
        fig.update_layout(showlegend=False, xaxis_title=None, yaxis_title="Road segments")
        st.plotly_chart(tidy(fig, 340))
        st.caption(f"{label} view. Not assessed means no score (bridges and flyovers "
                   "for pedestrians). It does not mean lower priority.")
    with right:
        st.subheader("Data coverage by attribute")
        st.dataframe(pd.DataFrame({"Attribute": attributes.keys(), "Road length tagged (%)": attributes.values()}),
                     hide_index=True,
                     column_config={"Road length tagged (%)": st.column_config.NumberColumn(format="%.1f")})
        st.caption("These attributes are not used in the score. Missing OpenStreetMap information "
                   "means unknown, not necessarily absent infrastructure.")
    st.subheader(f"Top-priority locations: {label.lower()}")
    st.dataframe(priority.head(10)[["location", "score", "category", "reasons", "satellite"]], hide_index=True,
                 column_config={"location": "Road or segment",
                                "score": st.column_config.ProgressColumn("Screening score", min_value=0,
                                                                         max_value=100, format="%.1f"),
                                "category": "Priority", "reasons": "Main indicators",
                                "satellite": st.column_config.LinkColumn("Satellite", display_text="View")})
    st.caption("One highest-scoring segment per named road. Scores run from 0 to 100 and are not "
               "accident probabilities. Equal scores are one tier.")

elif page == "Risk map":
    st.subheader(f"Risk map: {label.lower()}")
    shown = st.multiselect("Priority levels", list(COLOURS), default=list(COLOURS))
    roads = sorted(segments.name.dropna().unique())
    choice = st.selectbox("Find a road", roads, index=None, placeholder="Type a road name")
    picked, focus = None, None
    if choice:
        picked = segments[segments.name == choice].sort_values(f"{mode}_score", ascending=False).iloc[0]
        point = picked.geometry.interpolate(0.5, normalized=True)
        focus = (point.y, point.x)
    view = segments[segments[f"{mode}_category"].isin(shown)]
    left, right = st.columns([3, 1])
    with left:
        if view.empty:
            st.warning("Select at least one priority level.")
        elif st.toggle("Offline map (no background)"):
            st.plotly_chart(offline_map(view, mode, focus))
        else:
            out = st_folium(folium_map(view, mode, focus, CENTRE), height=620,
                            use_container_width=True, key=f"map_{choice}_{mode}",
                            returned_objects=["last_object_clicked"])
            click = (out or {}).get("last_object_clicked")
            if click:
                spot = Point(click["lng"], click["lat"])
                picked = view.loc[view.geometry.distance(spot).idxmin()]
        legend()
    with right:
        if picked is None:
            st.info("Click a road on the map, or search for one, to see why it scored as it did.")
        else:
            st.subheader(picked["name"] if isinstance(picked["name"], str) else "Unnamed road")
            value = picked[f"{mode}_score"]
            if pd.isna(value):
                st.write("Bridge or flyover: not scored for pedestrians.")
            else:
                st.metric("Screening score", f"{value:.1f} / 100", picked[f"{mode}_category"],
                          delta_color="off", delta_arrow="off")
                one = picked.to_frame().T
                for name, weight in weights.items():
                    part = float(factor(one.astype({name: float}), name).iloc[0])
                    st.progress(part, text=f"{name.replace('_', ' ').capitalize()}: {100 * weight * part:.0f} points")
                why, action = explain(picked, mode)
                st.markdown("**Suggested checks**")
                for item in filter(None, action.split("; ")):
                    st.markdown(f"- {item}")
            if picked.anomaly:
                st.warning("Unusual road layout (Isolation Forest). Not proof of danger.")

elif page == "ML insights":
    forest, dbscan = stats["isolation_forest"], stats["dbscan"]
    st.subheader("Isolation Forest: unusual road layouts")
    a, b = st.columns(2)
    a.metric("Segments flagged", forest["flagged"])
    b.metric("Overlap across random seeds",
             " / ".join(f"{v:.0%}" for v in forest["seed_overlap_jaccard"]))
    st.write("Unusual means statistically different, not dangerous. Flags do not change scores.")
    features = ["road_class", "junction_density", "complexity", "schools", "bus_stops", "length_m"]
    compare = segments.groupby("anomaly")[features].mean().T
    compare.columns = ["Flagged average" if c else "Others average" for c in compare.columns]
    st.dataframe(compare.round(2))
    st.subheader("DBSCAN: spatial clusters")
    a, b, c = st.columns(3)
    a.metric("Clusters", dbscan["clusters"])
    b.metric("Noise share", f"{dbscan['noise_share']:.1%}")
    c.metric("Silhouette", dbscan["silhouette_without_noise"])
    st.warning("Weak clustering: most segments fall in one cluster, so it does not "
               "separate distinct road environments here.")
    st.dataframe(segments.cluster.value_counts().rename_axis("cluster (-1 is noise)")
                 .reset_index(name="segments"), hide_index=True)
    with st.expander("Score weights and model parameters"):
        st.json({"pedestrian_weights": PED_WEIGHTS, "two_wheeler_weights": TW_WEIGHTS, **stats})

else:
    st.subheader(f"Inspection list: {label.lower()}")
    query = st.text_input("Filter by road name")
    table = priority[priority.location.str.contains(query, case=False, regex=False)]
    columns = ["location", "score", "category", "reasons", "actions", "satellite"]
    st.dataframe(table[columns], hide_index=True,
                 column_config={"score": st.column_config.ProgressColumn("score", min_value=0, max_value=100, format="%.1f"),
                                "satellite": st.column_config.LinkColumn("satellite", display_text="View")})
    st.write("Equal scores are one tier, not a ranking. Check crossings, sidewalks, "
             "speed limit and road surface on site: the map data rarely records them.")
    st.download_button("Download CSV", table[columns].to_csv(index=False),
                       f"saferoute_{mode}.csv", "text/csv")
