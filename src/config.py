"""Project-wide settings."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"

STUDY_AREAS = ["Thane Railway Station", "Naupada", "Majiwada", "Wagle Estate", "Ghodbunder Road"]
DISCLAIMER = (
    "Preliminary infrastructure screening only. It does not predict accidents "
    "or give validated accident probabilities."
)

# Approximate centre of Thane Railway Station (lat, lon).
CENTRE = (19.1860, 72.9758)
RADIUS_M = 1500  # half-width of the square download area, not a circular radius
AREA_LABEL = f"a square about {2 * RADIUS_M / 1000:g} km wide centred on Thane station"
METRIC_CRS = "EPSG:32643"  # UTM 43N, for distances in metres

# Screening weights (judgement-based, not fitted to accident data). Each set sums to 1.
PED_WEIGHTS = {"road_class": .35, "schools": .25, "bus_stops": .20, "junction_density": .15, "hospitals": .05}
TW_WEIGHTS = {"road_class": .45, "junction_density": .25, "complexity": .20, "roundabout": .10}
# Value at which a count reaches its maximum contribution.
CAPS = {"schools": 3, "bus_stops": 4, "hospitals": 5, "junction_density": 10}
CLASS_LEVEL = {"motorway": 1.0, "trunk": 1.0, "primary": .9, "secondary": .75, "tertiary": .6,
               "unclassified": .4, "residential": .3, "living_street": .15, "service": .15}
