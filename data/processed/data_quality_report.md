# Data quality report

Source: OpenStreetMap via Overpass (c) OpenStreetMap contributors
Retrieved (UTC): {'network': '2026-12-26T07:08:40+00:00', 'pois': '2026-12-26T07:08:41+00:00'}
Area: square extending 1500 m north, south, east and west of (19.186, 72.9758)

- Road segments: 2934 (156.1 km)
- Footpath-type segments: 245 (8.4 km)
- Nodes where 3+ streets meet: 1897

## Road tag coverage

| Tag | Segments tagged | % of road length |
|---|---|---|
| name | 1169 | 44.8 |
| maxspeed | 10 | 2.9 |
| surface | 73 | 6.0 |
| lanes | 138 | 10.0 |
| lit | 77 | 3.7 |
| sidewalk | 13 | 0.7 |
| sidewalk:both | 2 | 0.1 |
| sidewalk:left | 0 | 0.0 |
| sidewalk:right | 0 | 0.0 |

## Mapped features

- highway=crossing: 3
- highway=bus_stop: 97
- footway=sidewalk: 5
- footway=crossing: 0
- amenity=school: 16
- amenity=college: 6
- amenity=hospital: 64
- amenity=bus_station: 5
- railway=station: 1
- railway=halt: 0

## Caveats

- A missing tag means unknown, not absent in the real world.
- A count of 0 means nothing is mapped, not that nothing exists.
- OSMnx's oneway=False can include roads with no oneway tag.
