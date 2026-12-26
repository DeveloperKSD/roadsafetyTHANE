"""DBSCAN clusters and Isolation Forest anomalies, with stability checks."""
import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN
from sklearn.ensemble import IsolationForest
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

COLUMNS = ["road_class", "junction_density", "complexity", "roundabout", "oneway",
           "schools", "hospitals", "bus_stops", "length_m"]
MIN_SAMPLES = 15


def run_models(f: pd.DataFrame) -> tuple[pd.DataFrame, dict, IsolationForest]:
    if f.empty:
        raise ValueError("No public roads to model. Check the data in data/raw.")
    x = StandardScaler().fit_transform(f[COLUMNS])
    mid = f.geometry.interpolate(0.5, normalized=True)
    spatial = np.column_stack([x, mid.x / 250, mid.y / 250])  # 250 m = one unit

    k = min(MIN_SAMPLES, len(f))
    distances = NearestNeighbors(n_neighbors=k).fit(spatial).kneighbors(spatial)[0][:, -1]
    eps = float(np.quantile(distances, 0.90))
    labels = {m: DBSCAN(eps=eps * m, min_samples=k).fit_predict(spatial) for m in (0.9, 1.0, 1.1)}
    main = labels[1.0]
    keep = main >= 0
    n = len(set(main[keep]))

    forests = [IsolationForest(n_estimators=200, contamination=0.05, random_state=s).fit(x)
               for s in (42, 7, 99)]
    flags = [m.predict(x) == -1 for m in forests]
    overlap = [float((flags[0] & o).sum() / max((flags[0] | o).sum(), 1)) for o in flags[1:]]

    out = f.copy()
    out["cluster"] = main
    out["anomaly"] = flags[0]
    stats = {
        "dbscan": {"eps": round(eps, 3), "min_samples": k, "clusters": n,
                   "noise_share": round(float(1 - keep.mean()), 3),
                   "silhouette_without_noise": round(float(silhouette_score(spatial[keep], main[keep])), 3) if n > 1 else None,
                   "stability_ari": {str(m): round(float(adjusted_rand_score(main, labels[m])), 3) for m in (0.9, 1.1)}},
        "isolation_forest": {"trees": 200, "contamination": 0.05, "flagged": int(flags[0].sum()),
                             "seed_overlap_jaccard": [round(v, 3) for v in overlap]},
    }
    return out, stats, forests[0]
