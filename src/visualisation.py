"""Maps for the dashboard."""
import folium
import geopandas as gpd
import plotly.graph_objects as go

COLOURS = {"High": "#C62828", "Medium": "#F2B705", "Lower": "#8a9ba8", "Not assessed": "#5e35b1"}


def folium_map(segments: gpd.GeoDataFrame, mode: str, selected: gpd.GeoDataFrame | None,
               centre: tuple[float, float]) -> folium.Map:
    focus = None
    if selected is not None:
        point = selected.geometry.iloc[0].interpolate(0.5, normalized=True)
        focus = (point.y, point.x)
    m = folium.Map(location=focus or centre, zoom_start=17 if focus else 15, tiles="OpenStreetMap",
                   control_scale=True)
    folium.TileLayer(
        "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Imagery (c) Esri", name="Satellite", show=False).add_to(m)
    score, category = f"{mode}_score", f"{mode}_category"
    data = segments[["geometry", "name", "segment_id", score, category]].astype({score: object}).fillna(
        {"name": "Unnamed road", score: "not scored"})
    if selected is not None:  # halo under the selected road
        folium.GeoJson(selected[["geometry"]], interactive=False,
                       style_function=lambda f: {"color": "#17252A", "weight": 13, "opacity": .9}).add_to(m)
    outlined = data[data[category] == "Medium"]
    if not outlined.empty:  # dark edge keeps amber visible on the street map
        folium.GeoJson(outlined[["geometry"]], interactive=False,
                       style_function=lambda f: {"color": "#5C4400", "weight": 6}).add_to(m)
    folium.GeoJson(
        data,
        style_function=lambda f: {"color": COLOURS[f["properties"][category]],
                                  "weight": {"High": 5, "Medium": 4}.get(f["properties"][category], 2.5),
                                  "dashArray": "6 5" if f["properties"][category] == "Not assessed" else None},
        highlight_function=lambda f: {"weight": 8},
        tooltip=folium.GeoJsonTooltip(fields=["name", "segment_id", score, category],
                                      aliases=["Road", "Segment ID", "Screening score", "Priority"]),
    ).add_to(m)
    folium.LayerControl().add_to(m)
    return m


def offline_map(segments: gpd.GeoDataFrame, mode: str, focus: tuple[float, float] | None) -> go.Figure:
    """Road lines without a background map; needs no internet."""
    fig = go.Figure()
    for category, colour in COLOURS.items():
        x, y = [], []
        for line in segments[segments[f"{mode}_category"] == category].geometry:
            xs, ys = line.xy
            x += [*xs, None]
            y += [*ys, None]
        fig.add_scatter(x=x, y=y, mode="lines", name=category, line={"color": colour, "width": 2})
    if focus:
        fig.add_scatter(x=[focus[1]], y=[focus[0]], mode="markers", name="Selected",
                        marker={"size": 16, "symbol": "x", "color": "black"})
    fig.update_yaxes(scaleanchor="x", scaleratio=1.06, visible=False)
    fig.update_xaxes(visible=False)
    fig.update_layout(height=650, margin={"l": 0, "r": 0, "t": 0, "b": 0}, showlegend=False)
    return fig
