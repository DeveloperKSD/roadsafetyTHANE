from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_app_renders() -> None:
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py")).run(timeout=30)
    assert not app.exception
    assert any("SafeRoute Thane" in m.value for m in app.markdown)


def test_every_page_renders() -> None:
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py")).run(timeout=60)
    for page in ["Overview", "Risk map", "ML insights", "Recommendations"]:
        app.sidebar.radio[0].set_value(page).run(timeout=60)
        assert not app.exception and not app.error, page
    app.sidebar.radio[0].set_value("Risk map").run(timeout=60)
    app.toggle[0].set_value(True).run(timeout=60)
    assert not app.exception


def test_road_search_and_weight_change() -> None:
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py")).run(timeout=60)
    for user in ["Pedestrian", "Two-wheeler"]:
        app.radio(key="user").set_value(user).run(timeout=60)
        app.sidebar.radio[0].set_value("Risk map").run(timeout=60)
        app.selectbox[0].set_value("Old Pune Road").run(timeout=60)
        app.sidebar.slider[0].set_value(1.0).run(timeout=60)
        assert not app.exception, app.exception
    app.sidebar.radio[0].set_value("Recommendations").run(timeout=60)
    app.text_input[0].set_value("road").run(timeout=60)
    assert not app.exception


def test_selected_road_details_and_clear() -> None:
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py")).run(timeout=60)
    app.sidebar.radio[0].set_value("Risk map").run(timeout=60)
    app.selectbox[0].set_value("Old Pune Road").run(timeout=60)
    assert any(m.label == "Screening score" for m in app.metric)
    next(b for b in app.button if b.label == "Clear selection").click().run(timeout=60)
    assert not app.exception and app.selectbox[0].value is None


def test_planner_covers_every_segment_and_opens_map() -> None:
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py")).run(timeout=60)
    app.sidebar.radio[0].set_value("Recommendations").run(timeout=60)
    app.button_group(key="plan_filter").set_value(["High", "Medium", "Lower", "Not assessed"]).run(timeout=60)
    assert any("2,173 of 2,173" in c.value for c in app.caption)
    next(b for b in app.button if b.label == "Show on risk map").click().run(timeout=60)
    assert not app.exception and app.sidebar.radio[0].value == "Risk map"


def test_weights_persist_and_reset() -> None:
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py")).run(timeout=60)
    app.slider(key="ped_schools").set_value(1.0).run(timeout=60)
    app.radio(key="user").set_value("Two-wheeler").run(timeout=60)
    app.radio(key="user").set_value("Pedestrian").run(timeout=60)
    assert app.slider(key="ped_schools").value == 1.0
    next(b for b in app.button if b.label == "Reset to default weights").click().run(timeout=60)
    assert not app.exception and app.slider(key="ped_schools").value == 0.25


def test_planner_search_and_sort() -> None:
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py")).run(timeout=60)
    app.sidebar.radio[0].set_value("Recommendations").run(timeout=60)
    app.button_group(key="plan_filter").set_value(["High", "Medium", "Lower", "Not assessed"]).run(timeout=60)
    for order in ["Priority (lowest first)", "Road name (A to Z)", "Length (longest first)"]:
        next(s for s in app.selectbox if s.label == "Sort by").set_value(order).run(timeout=60)
        assert not app.exception, order
    next(s for s in app.selectbox if s.label == "Sort by").set_value("Priority (highest first)").run(timeout=60)
    app.text_input[0].set_value("664").run(timeout=60)
    assert not app.exception and any("Chendani Bunder Road" in e.label for e in app.expander)
