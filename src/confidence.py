"""Data Confidence: how much relevant information is mapped for a road. It is not a safety rating."""
import pandas as pd

ATTRIBUTES = ["highway", "maxspeed", "surface", "sidewalk", "crossing", "lit"]
LEVELS = ["High", "Moderate", "Low"]


def known_count(row: pd.Series) -> int:
    return sum(pd.notna(row.get(a)) for a in ATTRIBUTES)


def confidence(row: pd.Series) -> str:
    """High: 5-6 of the 6 attributes mapped. Moderate: 3-4. Low: 0-2."""
    n = known_count(row)
    return "High" if n >= 5 else "Moderate" if n >= 3 else "Low"
