"""Maps for the dashboard."""
import folium
import geopandas as gpd
import plotly.graph_objects as go

COLOURS = {"High": "#c62828", "Medium": "#ef8a00", "Lower": "#8a9ba8", "Not assessed": "#5e35b1"}


def folium_map(segments: gpd.GeoDataFrame, mode: str, focus: tuple[float, float] | None,
               centre: tuple[float, float]) -> folium.Map:
    m = folium.Map(location=focus or centre, zoom_start=17 if focus else 15, tiles="OpenStreetMap")
    folium.TileLayer(
        "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Imagery (c) Esri", name="Satellite", show=False).add_to(m)
    data = segments[["geometry", "name", f"{mode}_score", f"{mode}_category"]].astype({f"{mode}_score": object}).fillna(
        {"name": "Unnamed road", f"{mode}_score": "not scored"})
    folium.GeoJson(
        data,
        style_function=lambda f: {"color": COLOURS[f["properties"][f"{mode}_category"]],
                                  "weight": 2 if f["properties"][f"{mode}_category"] == "Lower" else 4},
        tooltip=folium.GeoJsonTooltip(fields=["name", f"{mode}_score", f"{mode}_category"],
                                      aliases=["Road", "Score", "Screening priority"]),
    ).add_to(m)
    if focus:
        folium.Marker(focus).add_to(m)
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
    fig.update_layout(height=650, margin={"l": 0, "r": 0, "t": 0, "b": 0})
    return fig
