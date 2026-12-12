import math
from os import environ
from pathlib import Path
from dotenv import load_dotenv

# Automatically find the .env file in the same folder as this script
env_path = Path(__file__).resolve().parent / ".env"
loaded = load_dotenv(dotenv_path=env_path)

if not loaded:
    raise FileNotFoundError(f"Could not find .env file at: {env_path}")

# --- 1. SITE & ARRAY CONFIGURATION ---
START_LAT = float(environ["START_LAT"])
START_LON = float(environ["START_LON"])
PANEL_W = float(environ["PANEL_W"])
PANEL_L = float(environ["PANEL_L"])
ROWS = int(environ["ROWS"])
COLS = int(environ["COLS"])
COL_GAP = float(environ["COL_GAP"])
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
row_step = PANEL_L + ROW_GAP

for r in range(ROWS):
    for c in range(COLS):
        x0 = c * (PANEL_W + COL_GAP)
        y0 = r * row_step
        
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
            
        poly = f"""
        <Placemark>
            <name>R{r+1}-P{c+1}</name>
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
    <name>Flat Solar PV Array</name>
    <Style id="panelStyle">
        <LineStyle><color>ffcccccc</color><width>1</width></LineStyle>
        <PolyStyle><color>cc883300</color></PolyStyle>
    </Style>
    {"".join(kml_polygons)}
</Document>
</kml>"""

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    f.write(kml_content)

print(f"Saved {ROWS * COLS} flat panels to {OUTPUT_FILE}")
