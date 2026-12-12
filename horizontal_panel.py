import argparse
import math
from os import environ
from pathlib import Path
from dotenv import load_dotenv

# --- 0. PARSE COMMAND-LINE ARGUMENT ---
parser = argparse.ArgumentParser(description="Generate a solar array KML from a specific .env file.")
parser.add_argument(
    "--env",
    default=".env",
    help="Name of the .env file to load (e.g., .env.vertical or .env.horizontal)"
)
args = parser.parse_args()

env_path = Path(__file__).resolve().parent / args.env
loaded = load_dotenv(dotenv_path=env_path, override=True)

if not loaded:
    raise FileNotFoundError(f"Could not find env file at: {env_path}")

# --- 1. SITE & ARRAY CONFIGURATION ---
START_LAT = float(environ["START_LAT"])
START_LON = float(environ["START_LON"])
PANEL_W = float(environ["PANEL_W"])
PANEL_L = float(environ["PANEL_L"])
ROWS = int(environ["ROWS"])
COLS = int(environ["COLS"])
PANELS_PER_STACK = int(environ.get("PANELS_PER_STACK", 1))
MAX_PANELS = int(environ.get("MAX_PANELS", ROWS * COLS * PANELS_PER_STACK))
COL_GAP = float(environ["COL_GAP"])
PANEL_STACK_GAP = float(environ.get("PANEL_STACK_GAP", 0.0))
ROW_GAP = float(environ["ROW_GAP"])
AZIMUTH_DEG = float(environ["AZIMUTH_DEG"])
OUTPUT_FILE = environ["OUTPUT_FILE"]

# --- 2. MATH & COORDINATE CONVERSION ---
rot_rad = math.radians(180.0 - AZIMUTH_DEG)

def meters_to_latlon(dx_m, dy_m, base_lat, base_lon):
    rx = dx_m * math.cos(rot_rad) - dy_m * math.sin(rot_rad)
    ry = dx_m * math.sin(rot_rad) + dy_m * math.cos(rot_rad)
    
    d_lat = ry / 111320.0
    d_lon = rx / (111320.0 * math.cos(math.radians(base_lat)))
    return base_lat + d_lat, base_lon + d_lon

# --- 3. GENERATE KML ---
kml_polygons = []
stack_height = (PANELS_PER_STACK * PANEL_L) + ((PANELS_PER_STACK - 1) * PANEL_STACK_GAP)
row_step = stack_height + ROW_GAP

for r in range(ROWS):
    for c in range(COLS):
        x0 = c * (PANEL_W + COL_GAP)
        
        for s in range(PANELS_PER_STACK):
            if len(kml_polygons) >= MAX_PANELS:
                break
                
            y0 = (r * row_step) + s * (PANEL_L + PANEL_STACK_GAP)
            
            corners_local = [
                (x0,           y0),
                (x0 + PANEL_W, y0),
                (x0 + PANEL_W, y0 + PANEL_L),
                (x0,           y0 + PANEL_L),
                (x0,           y0)
            ]
            
            coord_strings = []
            for dx, dy in corners_local:
                lat, lon = meters_to_latlon(dx, dy, START_LAT, START_LON)
                coord_strings.append(f"{lon:.8f},{lat:.8f},0")
                
            label = f"R{r+1}-C{c+1}-S{s+1}" if PANELS_PER_STACK > 1 else f"R{r+1}-P{c+1}"
            poly = f"""
            <Placemark>
                <name>{label}</name>
                <styleUrl>#panelStyle</styleUrl>
                <Polygon>
                    <altitudeMode>clampToGround</altitudeMode>
                    <outerBoundaryIs>
                        <LinearRing>
                            <coordinates>{" ".join(coord_strings)}</coordinates>
                        </LinearRing>
                    </outerBoundaryIs>
                </Polygon>
            </Placemark>"""
            kml_polygons.append(poly)

kml_ns = "http://" + "www.opengis.net/kml/2.2"

kml_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="{kml_ns}">
<Document>
    <name>{Path(OUTPUT_FILE).stem}</name>
    <Style id="panelStyle">
        <LineStyle><color>ffcccccc</color><width>1</width></LineStyle>
        <PolyStyle><color>cc883300</color></PolyStyle>
    </Style>
    {"".join(kml_polygons)}
</Document>
</kml>"""

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    f.write(kml_content)

print(f"[{args.env}] Saved {len(kml_polygons)} panels across {ROWS} rows to {OUTPUT_FILE}")
