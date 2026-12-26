# Methodology
1. **Data:** OpenStreetMap roads and points of interest, a square about 3 km wide centred on Thane station, retrieved 26 Dec 2026, cached locally.
2. **Filtering:** drivable road classes only; private and no-access roads excluded (2,173 segments, 119.5 km).
3. **Features (UTM 43N):** road class, junctions within 100 m, junction arms, roundabout, schools/colleges and hospitals within 200 m, bus stops within 150 m.
4. **Scores (0-100):** weighted sum of capped factors; weights in `src/config.py` are our judgement. Top 10% High, next 20% Medium. Bridges are not scored for pedestrians.
5. **Isolation Forest:** 200 trees, 5% contamination, 109 flagged; seed overlap (Jaccard) 0.58-0.76. Does not affect scores.
6. **DBSCAN:** 3 clusters, 2.8% noise, silhouette 0.157: weak, one dominant cluster.
