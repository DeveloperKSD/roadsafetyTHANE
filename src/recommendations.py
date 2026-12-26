"""Rule-based reasons and actions, only where an indicator supports them."""
import pandas as pd

RULES = {
    "ped": [
        ("schools", 1, "school/college within 200 m", "Check school-zone traffic calming"),
        ("bus_stops", 1, "bus stop within 150 m", "Check crossing access at bus stops"),
        ("road_class", .6, "higher-order road", "Check crossings, sidewalk continuity and visibility on site"),
        ("junction_density", 5, "many junctions nearby", "Check pedestrian visibility at junctions"),
    ],
    "tw": [
        ("road_class", .6, "higher-order road", "Review speed management and signage"),
        ("junction_density", 5, "many junctions nearby", "Inspect junction sightlines and markings"),
        ("complexity", 1, "4+ arm junction", "Inspect the multi-arm junction"),
        ("roundabout", 1, "roundabout", "Review roundabout approach signage and road surface"),
    ],
}


def explain(row: pd.Series, mode: str) -> tuple[str, str]:
    hits = [(why, action) for col, limit, why, action in RULES[mode] if row[col] >= limit]
    return ("; ".join(h[0] for h in hits), "; ".join(h[1] for h in hits))


def priority_table(f: pd.DataFrame, top: int = 15) -> pd.DataFrame:
    """Best-scoring segment per named road (unnamed segments stay separate)."""
    rows = []
    for mode, label in [("ped", "Pedestrian"), ("tw", "Two-wheeler")]:
        d = f[f[f"{mode}_score"].notna()].sort_values([f"{mode}_score", "length_m"], ascending=False).copy()
        d["location"] = d["name"].fillna("Unnamed segment " + d["segment_id"].astype(str))
        for _, r in d.drop_duplicates("location").head(top).iterrows():
            why, action = explain(r, mode)
            point = r.geometry.interpolate(0.5, normalized=True)
            rows.append({"mode": label, "location": r["location"], "segment_id": r["segment_id"],
                         "score": r[f"{mode}_score"], "category": r[f"{mode}_category"],
                         "unusual_layout": r["anomaly"], "reasons": why, "actions": action,
                         "x": point.x, "y": point.y})
    return pd.DataFrame(rows)
