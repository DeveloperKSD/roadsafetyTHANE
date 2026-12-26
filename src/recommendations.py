"""Rule-based reasons and actions, only where an indicator supports them."""
import pandas as pd

from src.confidence import confidence, known_count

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


def explain(row: pd.Series, mode: str, weights: dict | None = None) -> tuple[str, str]:
    """Indicators weighted zero are left out, because they add nothing to the score."""
    hits = [(why, action) for col, limit, why, action in RULES[mode]
            if row[col] >= limit and (weights is None or weights.get(col, 0) > 0)]
    return ("; ".join(h[0] for h in hits), "; ".join(h[1] for h in hits))


def priority_table(f: pd.DataFrame, top: int = 15, weights: dict | None = None) -> pd.DataFrame:
    """Best-scoring segment per named road (unnamed segments stay separate)."""
    rows = []
    for mode, label in [("ped", "Pedestrian"), ("tw", "Two-wheeler")]:
        d = f[f[f"{mode}_score"].notna()].sort_values([f"{mode}_score", "length_m"], ascending=False).copy()
        d["location"] = d["name"].fillna("Unnamed segment " + d["segment_id"].astype(str))
        for _, r in d.drop_duplicates("location").head(top).iterrows():
            why, action = explain(r, mode, (weights or {}).get(mode))
            point = r.geometry.interpolate(0.5, normalized=True)
            rows.append({"mode": label, "location": r["location"], "segment_id": r["segment_id"],
                         "score": r[f"{mode}_score"], "category": r[f"{mode}_category"],
                         "unusual_layout": r["anomaly"], "reasons": why, "actions": action,
                         "x": point.x, "y": point.y})
    return pd.DataFrame(rows)


BASIC_CHECKS = {
    "ped": ["Verify crossing availability", "Inspect sidewalk continuity",
            "Confirm the posted speed limit and consider speed-management measures"],
    "tw": ["Inspect road surface condition", "Review junction visibility",
           "Confirm the posted speed limit and consider speed-management measures"],
}
# Options to consider only if a site visit confirms the need. Keyed by the triggering indicator.
INTERVENTIONS = {
    "ped": {"schools": "School-zone signage and traffic calming", "bus_stops": "Safer crossing near the bus stop",
            "road_class": "Speed management or a crossing refuge", "junction_density": "Better junction visibility"},
    "tw": {"road_class": "Speed management and signage", "junction_density": "Clearer markings and sightlines",
           "complexity": "Junction layout review", "roundabout": "Approach warning signs"},
}


TAG_NAMES = {"maxspeed": "Posted speed limit", "surface": "Surface material",
             "lit": "Street lighting", "sidewalk": "Sidewalk", "crossing": "Pedestrian crossing"}
# OpenStreetMap indicators cannot show these, so they are unknown for every road.
ALWAYS_UNKNOWN = ["Actual vehicle speeds", "Surface condition", "Footpath condition"]
ACTIONS = {"High": "Conduct a physical road safety inspection",
           "Medium": "Schedule a physical road safety inspection",
           "Lower": "Check during routine rounds or if local reports arise",
           "Not assessed": "Inspect separately if people walk here"}


def road_facts(row: pd.Series) -> tuple[list[str], list[str]]:
    """What the map data says and does not say about one road. Nothing is inferred."""
    known = [f"Road class: {row['highway']}"]
    unknown = []
    for tag, name in TAG_NAMES.items():
        value = row.get(tag)
        if pd.notna(value):
            known.append(f"{name} (as mapped): {value}")
        else:
            unknown.append(name)
    return known, unknown + ALWAYS_UNKNOWN


def inspection_table(f: pd.DataFrame, mode: str, weights: dict | None = None) -> pd.DataFrame:
    """One row for every segment, highest score first; unscored segments come last."""
    rows = []
    for _, r in f.sort_values([f"{mode}_score", "length_m"], ascending=False).iterrows():
        scored = pd.notna(r[f"{mode}_score"])
        hits = [(col, why, action) for col, limit, why, action in RULES[mode] if scored and r[col] >= limit and (weights is None or weights.get(col, 0) > 0)]
        point = r.geometry.interpolate(0.5, normalized=True)
        where = f"{point.y:.6f},{point.x:.6f}"
        known, unknown = road_facts(r)
        rows.append({
            "segment_id": int(r["segment_id"]),
            "road": r["name"] if isinstance(r["name"], str) else f"Unnamed segment {r['segment_id']}",
            "score": r[f"{mode}_score"], "category": r[f"{mode}_category"],
            "road_user": "Pedestrian" if mode == "ped" else "Two-wheeler",
            "data_confidence": confidence(r), "attributes_mapped": f"{known_count(r)} of 6",
            "indicators": "; ".join(h[1] for h in hits) or ("No indicator triggered" if scored else "Not assessed"),
            "known": "; ".join(known), "unknown": "; ".join(unknown),
            "suggested_action": ACTIONS[r[f"{mode}_category"]]
            + (". Physical verification required" if confidence(r) == "Low" else ""), "length_m": r["length_m"],
            "lat": round(point.y, 6), "lon": round(point.x, 6),
            "field_checks": "; ".join([h[2] for h in hits] + BASIC_CHECKS[mode]),
            "potential_interventions": "; ".join(INTERVENTIONS[mode][h[0]] for h in hits) or "Decide after site visit",
            "satellite": f"https://www.google.com/maps?q={where}&t=k",
            "map": f"https://www.google.com/maps?q={where}",
        })
    return pd.DataFrame(rows)
