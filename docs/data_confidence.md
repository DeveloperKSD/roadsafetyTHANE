# Data Confidence

Inspection priority says where to look first. Data Confidence says how much the map tells us about that road.
They are independent: confidence never changes a score or a priority.

Six attributes, equally weighted: road classification, posted speed limit, surface material, sidewalk,
pedestrian crossing (mapped within 30 m) and street lighting.

| Mapped attributes | Data Confidence |
|---|---|
| 5-6 | High |
| 3-4 | Moderate |
| 0-2 | Low |

- A missing value means unknown. It is not evidence that a road is unsafe or safe.
- A tag such as `sidewalk=no` counts as information.
- High confidence means more is mapped, not that the map has been field-verified.
- The thresholds are the team's judgement. Road classification is always present, so it does not separate roads.
- A crossing within 30 m may belong to an adjoining road.
