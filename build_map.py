"""Step 3: self-contained interactive map (a single HTML file, Leaflet embedded).

Each station is a dot coloured by its price; a second layer colours the départements by
mean price. The fuel and the station types are chosen in the side panel.
Run after fuel_prices.py.
"""
import base64
import json

import pandas as pd

from fuel_prices import FUELS, load

TYPES = ["Supermarket", "Oil company", "Independent", "Motorway"]


def round_coords(coords):
    if isinstance(coords[0], (int, float)):
        return [round(coords[0], 3), round(coords[1], 3)]
    return [round_coords(c) for c in coords]


def style_css():
    """Shared web style of the maps, with the Inter font embedded in base64 (no network call)."""
    font = base64.b64encode(open("style/inter-latin-wght-normal.woff2", "rb").read()).decode()
    return open("style/map-ash.css", encoding="utf-8").read().replace("__INTER_WOFF2__", font)


def main():
    df = load()
    res = json.load(open("results.json"))
    stations = [[round(s.lat, 4), round(s.lon, 4), TYPES.index(s.type), s.brand or "No brand",
                 s.town.title(), s.address, s.dept] + [None if pd.isna(s[c]) else s[c] for c in FUELS]
                for _, s in df.iterrows()]
    geo = json.load(open("data/departements.geojson"))
    for f in geo["features"]:
        f["geometry"]["coordinates"] = round_coords(f["geometry"]["coordinates"])
    page = (open("map_template.html", encoding="utf-8").read()
            .replace("__STATIONS__", json.dumps(stations, ensure_ascii=False, separators=(",", ":")))
            .replace("__DEPTS__", json.dumps(geo, ensure_ascii=False, separators=(",", ":")))
            .replace("__FUELS__", json.dumps(FUELS))
            .replace("__TYPES__", json.dumps(TYPES, ensure_ascii=False))
            .replace("__DATE__", res["reading_date"])
            .replace("__STYLE_CSS__", style_css())
            .replace("__STYLE_JS__", open("style/map-ash.js", encoding="utf-8").read())
            .replace("__LEAFLET_CSS__", open("vendor/leaflet.css").read())     # Leaflet 1.9.4 embedded:
            .replace("__LEAFLET_JS__", open("vendor/leaflet.js").read()))      # the page works offline
    open("fuel_prices_map.html", "w", encoding="utf-8").write(page)
    print(f"fuel_prices_map.html: {len(stations)} stations, {len(page) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
