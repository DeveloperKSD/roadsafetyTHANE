"""Transparent 0-100 screening scores. These are not accident probabilities."""
import pandas as pd

from src.config import CAPS, PED_WEIGHTS, TW_WEIGHTS


def factor(features: pd.DataFrame, name: str) -> pd.Series:
    return (features[name] / CAPS.get(name, 1)).clip(0, 1)


def score(features: pd.DataFrame, weights: dict[str, float]) -> pd.Series:
    return (100 * sum(w * factor(features, n) for n, w in weights.items())).round(1)


def categorise(scores: pd.Series) -> pd.Series:
    """Relative ranking within the study area: top 10% High, next 20% Medium."""
    rank = scores.rank(pct=True, ascending=False, method="min")
    return pd.Series("Lower", scores.index).mask(rank <= .30, "Medium").mask(rank <= .10, "High").mask(scores.isna(), "Not assessed")


def add_scores(features: pd.DataFrame, ped: dict = PED_WEIGHTS, tw: dict = TW_WEIGHTS) -> pd.DataFrame:
    out = features.copy()
    for mode, weights in [("ped", ped), ("tw", tw)]:
        out[f"{mode}_score"] = score(out, weights)
        if mode == "ped" and "elevated" in out:  # ground-level POIs do not apply to bridges
            out.loc[out["elevated"], "ped_score"] = float("nan")
        out[f"{mode}_category"] = categorise(out[f"{mode}_score"])
    return out
