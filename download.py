"""Step 1: fetch the data and build a clean table, one row per station.

Official source: the daily fuel-price feed (prix-carburants.gouv.fr, published on
data.gouv.fr). The working environment cannot reach data.gouv.fr directly, so the data
are fetched from two public GitHub mirrors that republish this feed:
  - prices: jlicois/plein-moins-cher-data, 30 days of daily readings per station;
  - stations: Lingelo/fuel-radar, coordinates, address and brand of each station.
Both share the official station identifier, which allows the join.
"""
import datetime as dt
import glob
import json
import os
import urllib.request

import pandas as pd

RAW = "https://raw.githubusercontent.com"
PRICES = RAW + "/jlicois/plein-moins-cher-data/main/data/shards/{:02d}.json"
STATIONS = RAW + "/Lingelo/fuel-radar/main/apps/web/public/data/departments/{}.json"
GEOJSON = RAW + "/gregoiredavid/france-geojson/master/departements-version-simplifiee.geojson"
DEPTS = [f"{i:02d}" for i in range(1, 96) if i != 20] + ["2A", "2B"]
# Fuel names in the official feed -> English column names
FUELS = {"Gazole": "Diesel", "E10": "E10", "SP95": "SP95", "SP98": "SP98", "E85": "E85", "GPLc": "LPG"}


def download(url, path):
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        urllib.request.urlretrieve(url, path)


def main():
    for i in range(64):
        download(PRICES.format(i), f"data/raw_prices/{i:02d}.json")
    for d in DEPTS:
        download(STATIONS.format(d), f"data/raw_stations/{d}.json")
    download(GEOJSON, "data/departements.geojson")

    # Prices: history {station: {fuel: [[timestamp, price], ...]}}
    prices = {}
    for f in glob.glob("data/raw_prices/*.json"):
        prices.update(json.load(open(f))["stations"])
    day = max(r[-1][0] for s in prices.values() for r in s.values())  # latest published reading
    print("Latest reading:", dt.datetime.fromtimestamp(day, dt.timezone.utc).date())

    # National 30-day series (simple mean over stations, by fuel and by day)
    series = [(t, c, p) for s in prices.values() for c, r in s.items() for t, p in r]
    series = pd.DataFrame(series, columns=["t", "fuel", "price"])
    series = series[series.fuel.isin(FUELS) & series.price.between(0.3, 4)]
    series["fuel"] = series.fuel.map(FUELS)
    series["date"] = pd.to_datetime(series.t, unit="s").dt.date
    series.groupby(["date", "fuel"]).price.mean().unstack().round(4).to_csv(
        "data/national_history.csv")

    # Stations: one row per station, one price column per fuel (reading of the latest day)
    rows = []
    for f in glob.glob("data/raw_stations/*.json"):
        for s in json.load(open(f)):
            hist = prices.get(str(s["id"]), {})
            row = dict(id=s["id"], lat=s["lat"], lon=s["lng"], address=s["addr"],
                       town=s["city"], postcode=s["cp"], dept=os.path.basename(f)[:-5],
                       brand=s.get("brand") or "")
            for c, name in FUELS.items():
                r = hist.get(c)
                row[name] = r[-1][1] if r and r[-1][0] == day else None
            rows.append(row)
    df = pd.DataFrame(rows)
    df.to_csv("data/stations.csv", index=False)
    print(f"{len(df)} geolocated stations, {df[list(FUELS.values())].notna().any(axis=1).sum()} with a price for the day")


if __name__ == "__main__":
    main()
