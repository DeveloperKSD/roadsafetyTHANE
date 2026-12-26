# Architecture
```mermaid
flowchart LR
  A[OpenStreetMap / Overpass] --> B[data_loader: cached GeoJSON]
  B --> C[feature_engineering]
  C --> D[risk_scoring]
  D --> E[ml_engine: DBSCAN, Isolation Forest]
  E --> F[recommendations]
  F --> G[Streamlit dashboard and CSV]
```
