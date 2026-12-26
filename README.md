# SafeRoute Thane
Geospatial road safety screening for pedestrians and two-wheeler riders in Thane.

Preliminary screening only; it does not predict accidents.

## Setup (Python 3.11)
    py -3.11 -m venv .venv          # macOS/Linux: python3.11 -m venv .venv
    .venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
    pip install -r requirements.txt
    python -m streamlit run app.py

## Test
    python -m pytest

## Status
Run `python -m src.data_loader` once online, then `python -m src.pipeline`, then `python -m streamlit run app.py`. Scores are relative screening ranks. Map data (c) OpenStreetMap contributors.
