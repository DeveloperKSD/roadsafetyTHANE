"""SafeRoute Thane dashboard. Run the pipeline first: python -m src.pipeline"""
import json

import geopandas as gpd
import joblib
import pandas as pd
import plotly.express as px
import streamlit as st
from shapely.geometry import Point
from sklearn.preprocessing import StandardScaler
from streamlit_folium import st_folium

from src.confidence import LEVELS, confidence, known_count
from src.config import AREA_LABEL, CAPS, CENTRE, METRIC_CRS, PED_WEIGHTS, PROCESSED_DIR, ROOT, TW_WEIGHTS
from src.data_loader import NON_ROADS, load
from src.ml_engine import COLUMNS
from src.recommendations import BASIC_CHECKS, explain, inspection_table, priority_table, road_facts
from src.risk_scoring import add_scores, factor, normalise
from src.style import brand, disclaimer, header, legend, tidy
from src.visualisation import COLOURS, folium_map, offline_map

st.set_page_config(page_title="SafeRoute Thane", layout="wide")
MODES = {"Pedestrian": "ped", "Two-wheeler": "tw"}


WEIGHT_HELP = {"road_class": "Mapped road hierarchy", "schools": "Schools and colleges within 200 m",
               "bus_stops": "Bus stops within 150 m", "junction_density": "Junctions within 100 m",
               "hospitals": "Hospitals within 200 m", "complexity": "Arms at the busier junction",
               "roundabout": "Tagged as a roundabout"}
FEATURE_NOTES = [
    ("road_class", "Mapped road hierarchy, 0 to 1", "Higher-order roads may carry faster or heavier traffic"),
    ("junction_density", "Junctions within 100 m", "More points where movements can conflict"),
    ("complexity", "Number of arms at the busier end", "Multi-arm junctions can be harder to read"),
    ("roundabout", "Tagged as a roundabout", "Approaches and merging deserve a look"),
    ("oneway", "Tagged one-way (used by models only)", "Affects expected traffic direction"),
    ("schools", "Schools and colleges within 200 m", "Likely pedestrian activity"),
    ("hospitals", "Hospitals within 200 m", "Visitors and vulnerable road users"),
    ("bus_stops", "Bus stops within 150 m", "People may cross to reach the stop"),
    ("length_m", "Segment length (used by models only)", "Describes layout, not safety"),
]


def show_on_map(segment: int) -> None:
    st.session_state.update(page="Risk map", selected=segment)


@st.cache_data
def anomaly_scores(_segments: gpd.GeoDataFrame) -> list:
    """Scores from the saved forest, using the same standardisation as the pipeline."""
    model = joblib.load(ROOT / "models" / "isolation_forest.joblib")
    return (-model.score_samples(StandardScaler().fit_transform(_segments[COLUMNS]))).tolist()


def details(row: gpd.GeoDataFrame, mode: str, label: str, weights: dict, shown: list) -> None:
    road = row.iloc[0]
    name = road["name"] if isinstance(road["name"], str) else "Unnamed road"
    category, value = road[f"{mode}_category"], road[f"{mode}_score"]
    st.subheader(name)
    st.caption(f"Segment {road.segment_id} · {road.length_m:.0f} m · {label} screening")
    st.button("Clear selection", on_click=lambda: st.session_state.update(road=None, selected=None))
    if category not in shown:
        st.info("This road is hidden on the map by the priority filter.")
    point = road.geometry.interpolate(0.5, normalized=True)
    if pd.isna(value):
        st.warning("Not assessed: bridges and flyovers have no pedestrian score. "
                   "This is different from Lower priority. Inspect separately if people walk here.")
    else:
        a, b = st.columns(2)
        a.metric("Screening score", f"{value:.1f} / 100")
        b.metric("Priority", category)
        parts = [(k.replace("_", " ").capitalize(), float(road[k]), 100 * w * float(factor(row, k).iloc[0]))
                 for k, w in weights.items()]
        top = [f"{n.lower()} ({p:.0f} points)" for n, _, p in sorted(parts, key=lambda x: -x[2]) if p > 0][:3]
        st.markdown("**Why this score**")
        st.write(("The largest contributions come from " + ", ".join(top) + ". " if top else
                  "No scoring factor contributes under these weights. ")
                 + "The score ranks roads for inspection. It is not an accident probability.")
        st.dataframe(pd.DataFrame(parts, columns=["Factor", "Indicator value", "Points"]), hide_index=True,
                     column_config={"Indicator value": st.column_config.NumberColumn(format="%.2f"),
                                    "Points": st.column_config.NumberColumn(format="%.1f")})
        _, action = explain(road, mode, weights)
        checks = [c for c in action.split("; ") if c]
        if checks:
            st.markdown("**Recommendations from mapped indicators**")
            st.markdown("\n".join(f"- {c}" for c in checks))
    st.markdown("**Field checks**")
    st.markdown("\n".join(f"- {c}" for c in BASIC_CHECKS[mode]))
    st.metric("Data confidence", confidence(road), help=f"{known_count(road)} of 6 attributes mapped. "
              "This describes the data, not the road's safety.")
    known, unknown = road_facts(road)
    st.markdown("**Known from OpenStreetMap:** " + "; ".join(known))
    st.markdown("**Unknown:** " + "; ".join(unknown))
    if road.anomaly:
        st.warning("Unusual road layout (Isolation Forest). This does not prove danger.")
    st.link_button("Open satellite view", f"https://www.google.com/maps?q={point.y},{point.x}&t=k")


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
                        label_visibility="collapsed", key="page")
label = st.radio("Road user", list(MODES), horizontal=True, key="user",
                 help="Changes the scores, map, tables and checks to suit this road user.")
mode = MODES[label]
defaults = PED_WEIGHTS if mode == "ped" else TW_WEIGHTS
for user, base in [("ped", PED_WEIGHTS), ("tw", TW_WEIGHTS)]:
    for k, v in base.items():  # reassigning keeps the other road user's weights between switches
        st.session_state[f"{user}_{k}"] = st.session_state.get(f"{user}_{k}", v)


def reset_weights(user: str, base: dict) -> None:
    st.session_state.update({f"{user}_{k}": v for k, v in base.items()})


with st.sidebar.expander("What-if: change score weights"):
    st.caption("A higher value gives that factor more influence. Values are rescaled to total 100%.")
    raw = {k: st.slider(k.replace("_", " ").capitalize(), 0.0, 1.0, step=0.05, key=f"{mode}_{k}",
                        help=WEIGHT_HELP[k]) for k in defaults}
    st.button("Reset to default weights", on_click=reset_weights, args=(mode, defaults))
if not sum(raw.values()):
    st.warning("All weights are zero, so the default weights are being used. Raise a slider or reset.")
weights = normalise(raw, defaults)
weights_id = "-".join(f"{v:.3f}" for v in weights.values())  # new weights clear table selections
segments = add_scores(segments, **{mode: weights})
priority = priority_table(segments, top=25, weights={mode: weights})
priority = priority[priority["mode"] == label].copy()
priority["satellite"] = [f"https://www.google.com/maps?q={a},{o}&t=k" for a, o in zip(priority.y, priority.x)]

with st.expander("How to use SafeRoute"):
    st.markdown("""
1. Choose **Pedestrian** or **Two-wheeler**.
2. Start on **Overview** to see where to inspect first.
3. Open **Risk map** and click a road, or search by name, to see why it scored as it did.
4. Use **Recommendations** to build an inspection list and download it as CSV.
5. Verify every finding on site before acting.

**Terms**
- **Screening score:** a 0 to 100 ranking for inspection, not an accident probability.
- **High / Medium / Lower:** top 10%, next 20%, and the rest of scored segments (ties included).
- **Not assessed:** no score was calculated. It does not mean lower priority.
- **Data confidence:** High, Moderate or Low by how many of six road attributes are mapped. Not a safety rating.
- **Segment:** one stretch of mapped road. A named road can have many.
- **Unusual layout:** statistically different from other segments, not proven dangerous.
""")

st.title({"Overview": "Overview", "Risk map": "Risk map", "ML insights": "Machine learning insights",
          "Recommendations": "Inspection planner"}[page], anchor=False)

if page == "Overview":
    st.markdown(f"SafeRoute screens mapped roads in {AREA_LABEL} and suggests where to inspect first "
                "for pedestrians and two-wheeler riders, using OpenStreetMap indicators.")
    if weights != defaults:
        st.info("Custom what-if weights are active, so scores differ from the defaults.")
    scored = segments[segments[f"{mode}_score"].notna()]
    try:
        roads_raw = load("edges")
    except Exception as error:
        st.error(f"Road data is missing. Run `python -m src.data_loader`, then reload. ({error})")
        st.stop()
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
    levels = segments.apply(confidence, axis=1).value_counts().reindex(LEVELS, fill_value=0)
    st.markdown("**Data confidence (segments):** " + " · ".join(f"{k} {v:,}" for k, v in levels.items()))
    st.caption("How much is mapped about each road. It is separate from priority and does not change scores.")
    st.subheader(f"Top-priority locations: {label.lower()}")
    event = st.dataframe(priority.head(10)[["location", "score", "category", "reasons", "satellite"]], hide_index=True, on_select="rerun", selection_mode="single-row", key=f"top_{mode}_{weights_id}",
                 column_config={"location": "Road or segment",
                                "score": st.column_config.ProgressColumn("Screening score", min_value=0,
                                                                         max_value=100, format="%.1f"),
                                "category": "Priority", "reasons": "Main indicators",
                                "satellite": st.column_config.LinkColumn("Satellite", display_text="View")})
    rows = event.selection.rows
    if rows and rows[0] < len(priority.head(10)):
        chosen = priority.iloc[rows[0]]
        st.button(f"Show {chosen.location} on risk map", on_click=show_on_map, args=(int(chosen.segment_id),))
    else:
        st.caption("Select a row to open that road on the map.")
    st.caption("One highest-scoring segment per named road. Scores run from 0 to 100 and are not "
               "accident probabilities. Equal scores are one tier.")

elif page == "Risk map":
    state = st.session_state

    def pick_road() -> None:
        if state.road:
            match = segments[segments.name == state.road]
            state.selected = int(match.sort_values(f"{mode}_score", ascending=False).iloc[0].segment_id)
        else:
            state.selected = None

    def clear() -> None:
        state.road, state.selected = None, None

    current = segments[segments.segment_id == state.get("selected", -1)]
    state.road = current.name.iloc[0] if len(current) and isinstance(current.name.iloc[0], str) else None
    one, two = st.columns([2, 3])
    one.selectbox("Find a road", sorted(segments.name.dropna().unique()), index=None, key="road",
                  placeholder="Type a road name", on_change=pick_road)
    shown = two.pills("Priority filter", list(COLOURS), selection_mode="multi", default=list(COLOURS))
    view = segments[segments[f"{mode}_category"].isin(shown)]
    selected = state.get("selected")
    row = segments[segments.segment_id == selected] if selected is not None else None
    left, right = st.columns([5, 3])
    with left:
        offline = st.toggle("Offline map (no background)")
        if view.empty:
            st.warning("No roads to show. Select at least one priority level.")
        elif offline:
            focus = None
            if row is not None:
                point = row.geometry.iloc[0].interpolate(0.5, normalized=True)
                focus = (point.y, point.x)
            st.plotly_chart(offline_map(view, mode, focus))
        else:
            out = st_folium(folium_map(view, mode, row, CENTRE), height=640, use_container_width=True,
                            key=f"map_{selected}_{mode}_{'-'.join(shown)}",
                            returned_objects=["last_object_clicked"])
            click = (out or {}).get("last_object_clicked")
            if click:
                nearest = view.geometry.distance(Point(click["lng"], click["lat"])).idxmin()
                clicked = int(view.loc[nearest, "segment_id"])
                if clicked != selected:
                    state.selected = clicked
                    st.rerun()
        legend()
        st.caption("Missing OpenStreetMap information means unknown, not necessarily absent infrastructure.")
    with right:
        if row is None:
            st.info("Click a road on the map, or search for one, to see why it scored as it did.")
        else:
            details(row, mode, label, weights, shown)

elif page == "ML insights":
    forest, dbscan = stats["isolation_forest"], stats["dbscan"]
    st.write("The two models describe patterns in road layout. Neither predicts accidents or changes any score.")
    t1, t2, t3, t4 = st.tabs(["Isolation Forest", "DBSCAN", "Risk scoring", "Features"])
    with t1:
        flagged = int(segments.anomaly.sum())
        a, b, c = st.columns(3)
        a.metric("Segments flagged", f"{flagged:,}")
        b.metric("Segments not flagged", f"{len(segments) - flagged:,}")
        c.metric("Overlap across random seeds", " / ".join(f"{v:.0%}" for v in forest["seed_overlap_jaccard"]),
                 help="Jaccard overlap of flagged sets when the random seed changes. 100% would be identical.")
        st.write(f"An anomaly is a segment whose combination of features is statistically unusual. "
                 f"The share to flag was set in advance ({forest['contamination']:.0%}), so the count "
                 "is not a finding about safety. Unusual does not mean dangerous.")
        try:
            values = anomaly_scores(segments)
        except Exception as error:
            st.error(f"The saved model could not be loaded. Run `python -m src.pipeline`, then reload. ({error})")
            st.stop()
        dist = pd.DataFrame({"Anomaly score": values,
                             "Result": segments.anomaly.map({True: "Flagged", False: "Not flagged"})})
        fig = px.histogram(dist, x="Anomaly score", color="Result", nbins=50,
                           color_discrete_map={"Flagged": "#C62828", "Not flagged": "#0B6E69"})
        fig.update_layout(yaxis_title="Road segments", legend={"title": "", "orientation": "h", "y": 1.12})
        st.plotly_chart(tidy(fig, 340))
        st.caption("Higher anomaly score means more unusual.")
        compare = segments.groupby("anomaly")[COLUMNS].mean().T
        compare.columns = ["Flagged average" if c else "Others average" for c in compare.columns]
        compare.index = [c.replace("_m", " (m)").replace("_", " ").capitalize() for c in compare.index]
        st.dataframe(compare.round(2))
    with t2:
        counts = segments.cluster.value_counts().sort_index()
        a, b, c = st.columns(3)
        a.metric("Clusters", dbscan["clusters"])
        b.metric("Noise points", f"{(segments.cluster == -1).sum():,}", f"{dbscan['noise_share']:.1%} of segments",
                 delta_color="off", delta_arrow="off")
        c.metric("Silhouette (without noise)", dbscan["silhouette_without_noise"],
                 help="Ranges from -1 to 1. Values near 0 mean clusters overlap.")
        names = ["Noise" if i == -1 else f"Cluster {i}" for i in counts.index]
        fig = px.bar(x=names, y=counts.values, text=counts.values, color_discrete_sequence=["#0B6E69"])
        fig.update_layout(xaxis_title=None, yaxis_title="Road segments")
        st.plotly_chart(tidy(fig, 320))
        ari = dbscan["stability_ari"]
        st.warning(f"Weak clustering: the largest cluster holds {counts.drop(-1, errors='ignore').max() / len(segments):.0%} "
                   "of segments, so it does not separate distinct road environments here. "
                   "Clusters do not establish accident risk.")
        st.write(f"Stability (adjusted Rand index) when the neighbourhood radius changes: "
                 f"{ari['0.9']} at 90% and {ari['1.1']} at 110%. Results depend on this setting "
                 f"(eps {dbscan['eps']}, minimum samples {dbscan['min_samples']}).")
    with t3:
        st.write("Risk scoring is a transparent rule, not machine learning. Score = 100 × sum of "
                 "(weight × factor), where each factor is scaled from 0 to 1. Weights are the team's "
                 "judgement, not fitted to accident data. Scores are not accident probabilities.")
        pretty = lambda k: k.replace("_", " ").capitalize()
        for column, title, base in zip(st.columns(2), ["Pedestrian", "Two-wheeler"], [PED_WEIGHTS, TW_WEIGHTS]):
            column.markdown(f"**{title}: default weights**")
            column.dataframe(pd.DataFrame(
                {"Factor": [pretty(k) for k in base], "Weight": [f"{v:.0%}" for v in base.values()],
                 "Full points at": [f"{CAPS[k]} or more" if k in CAPS else "scale maximum (1)" for k in base]}),
                hide_index=True)
        scored = segments[segments[f"{mode}_score"].notna()]
        rows = [{"Factor": pretty(k), "Group": group, "Average points": 100 * w * factor(part, k).mean()}
                for group, part in [("All scored", scored), ("High priority", scored[scored[f"{mode}_category"] == "High"])]
                for k, w in weights.items()]
        st.markdown(f"**Average contribution: {label.lower()}, current weights**")
        fig = px.bar(pd.DataFrame(rows), x="Average points", y="Factor", color="Group", barmode="group",
                     orientation="h", color_discrete_map={"All scored": "#0B6E69", "High priority": "#C62828"})
        fig.update_layout(yaxis_title=None, legend_title_text="")
        st.plotly_chart(tidy(fig, 360))
    with t4:
        st.dataframe(pd.DataFrame(FEATURE_NOTES, columns=["Feature", "What it measures", "Why an inspector may care"]),
                     hide_index=True)
        st.caption("Features come from OpenStreetMap. A count of 0 means nothing is mapped, not that nothing exists.")

else:
    st.write("Choose priorities, then select a row to open its inspection card. Indicators come from "
             "mapped data; interventions are options to consider only after a site visit confirms the need.")
    every = inspection_table(segments, mode, weights)
    one, two, three = st.columns([2, 3, 2])
    query = one.text_input("Search road name or segment ID").strip()
    order = three.selectbox("Sort by", ["Priority (highest first)", "Priority (lowest first)",
                                        "Road name (A to Z)", "Length (longest first)"])
    shown = two.pills("Priority filter", list(COLOURS), selection_mode="multi", default=["High"], key="plan_filter")
    match = every.road.str.contains(query, case=False, regex=False) | (every.segment_id.astype(str) == query)
    table = every[every.category.isin(shown) & match]
    if order == "Priority (lowest first)":
        table = table.sort_values("score", kind="stable")  # unscored stay last
    elif order == "Road name (A to Z)":
        table = table.sort_values("road", key=lambda s: s.str.lower(), kind="stable")
    elif order == "Length (longest first)":
        table = table.sort_values("length_m", ascending=False, kind="stable")
    if table.empty:
        st.info("No segments match. Select another priority level or clear the name filter.")
    else:
        st.caption(f"{len(table):,} of {len(every):,} segments shown. Equal scores are one tier, not a ranking.")
        event = st.dataframe(
            table, hide_index=True, on_select="rerun", selection_mode="single-row",
            key=f"plan_{mode}_{query}_{'-'.join(shown)}_{order}_{weights_id}",
            column_order=["road", "segment_id", "score", "category", "data_confidence", "road_user", "indicators", "unknown",
                          "suggested_action",
                          "field_checks", "potential_interventions", "satellite", "map"],
            column_config={
                "road": "Road", "segment_id": "ID", "category": "Priority", "road_user": "Road user",
                "data_confidence": "Data confidence", "indicators": "Main indicators", "unknown": "Unknown",
                "suggested_action": "Suggested action", "field_checks": "Suggested field checks",
                "potential_interventions": "Potential interventions",
                "score": st.column_config.ProgressColumn("Screening score", min_value=0, max_value=100, format="%.1f"),
                "satellite": st.column_config.LinkColumn("Satellite", display_text="View"),
                "map": st.column_config.LinkColumn("Map", display_text="Open")})
        picked = event.selection.rows
        card = table.iloc[picked[0] if picked and picked[0] < len(table) else 0]

        with st.expander(f"Inspection card: {card.road} (ID {card.segment_id})", expanded=True):
            score_text = "Not assessed" if pd.isna(card.score) else f"{card.score:.1f} / 100, {card.category} priority"
            st.markdown(f"**{card.road_user} screening:** {score_text}")
            st.markdown(f"**Data confidence:** {card.data_confidence} ({card.attributes_mapped} attributes mapped)")
            st.markdown(f"**Why (contributing indicators):** {card.indicators}")
            st.markdown(f"**Known:** {card.known}")
            st.markdown(f"**Unknown:** {card.unknown}")
            st.markdown(f"**Suggested action:** {card.suggested_action}")
            first, second = st.columns(2)
            first.markdown("**Field checks**\n" + "".join(f"\n- {c}" for c in card.field_checks.split("; ")))
            second.markdown("**Potential interventions, if verified**\n"
                            + "".join(f"\n- {c}" for c in card.potential_interventions.split("; ")))
            st.button("Show on risk map", on_click=show_on_map, args=(int(card.segment_id),))
        st.download_button(f"Download {len(table):,} rows as CSV", table.to_csv(index=False).encode("utf-8-sig"),
                           f"saferoute_{mode}_inspection.csv", "text/csv")
    st.caption("Missing OpenStreetMap information means unknown, not necessarily absent infrastructure.")
