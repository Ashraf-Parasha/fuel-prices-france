"""Step 2: clean the data, classify the stations, compute the means and produce the figures.

Run download.py first. Outputs: results.json, tables/*.csv, report/data/*.dat,
figures/departements_map.pdf/.png.
"""
import json
import os
import re

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd

FUELS = ["Diesel", "E10", "SP95", "SP98", "E85", "LPG"]
MAIN = ["Diesel", "E10"]                # the two best-selling fuels
BOUNDS = {"E85": (0.5, 1.5), "LPG": (0.6, 1.6)}  # other fuels: €1.5 to €3 per litre
TANK = 50                               # litres

REGIONS = {
    "Auvergne-Rhône-Alpes": "01 03 07 15 26 38 42 43 63 69 73 74",
    "Bourgogne-Franche-Comté": "21 25 39 58 70 71 89 90",
    "Bretagne": "22 29 35 56",
    "Centre-Val de Loire": "18 28 36 37 41 45",
    "Corse": "2A 2B",
    "Grand Est": "08 10 51 52 54 55 57 67 68 88",
    "Hauts-de-France": "02 59 60 62 80",
    "Île-de-France": "75 77 78 91 92 93 94 95",
    "Normandie": "14 27 50 61 76",
    "Nouvelle-Aquitaine": "16 17 19 23 24 33 40 47 64 79 86 87",
    "Occitanie": "09 11 12 30 31 32 34 46 48 65 66 81 82",
    "Pays de la Loire": "44 49 53 72 85",
    "Provence-Alpes-Côte d'Azur": "04 05 06 13 83 84",
}
REGION_OF = {d: r for r, ds in REGIONS.items() for d in ds.split()}

SUPERMARKET = r"intermarch|carrefour|leclerc|\bu\b|auchan|netto|mousquetaires|roady|cora|casino|g[ée]ant|match|" \
              r"spar|atac|leader price|monoprix|simply|8 [àa] huit|utile|bi1|colruyt|shopi|aldi|lidl|g20|proxi"
OIL_COMPANY = r"total|esso|bp|shell|eni|agip|avia|dyneff|[eé]lan|gulf"
FILE_TAG = {"Supermarket": "supermarket", "Oil company": "oil", "Independent": "independent",
            "Motorway": "motorway"}
MOTORWAY = r"autoroute|\baut\b|\bA\s?\d{1,3}\b|^aire d"


def station_type(s):
    """Four types, in this order of priority: the motorway location overrides the brand."""
    if re.search(MOTORWAY, s.address, re.I):
        return "Motorway"
    if re.search(SUPERMARKET, s.brand, re.I):
        return "Supermarket"
    if re.search(OIL_COMPANY, s.brand, re.I):
        return "Oil company"
    return "Independent"


def load():
    df = pd.read_csv("data/stations.csv", dtype={"dept": str, "postcode": str})
    df[["address", "brand"]] = df[["address", "brand"]].fillna("")
    for c in FUELS:
        lo, hi = BOUNDS.get(c, (1.5, 3.0))
        df.loc[~df[c].between(lo, hi), c] = None      # outliers (typed in as €1.169, E85 at €2.9...)
    df = df[df[FUELS].notna().any(axis=1)].copy()
    df["region"] = df.dept.map(REGION_OF)
    df["type"] = df.apply(station_type, axis=1)
    return df


def means(df, key):
    t = df.groupby(key)[MAIN].agg(["mean", "count"])
    t.columns = [f"{c}_{s}" for c, s in t.columns]
    return t.round(4)


def main():
    os.makedirs("tables", exist_ok=True)
    os.makedirs("report/data", exist_ok=True)
    os.makedirs("figures", exist_ok=True)
    df = load()
    n = len(df)
    hist = pd.read_csv("data/national_history.csv", parse_dates=["date"])

    nat = {c: dict(mean=round(df[c].mean(), 4), median=round(df[c].median(), 4),
                   std=round(df[c].std(), 4), n=int(df[c].notna().sum()),
                   coverage=round(df[c].notna().mean(), 4)) for c in FUELS}
    dep, reg, typ = means(df, "dept"), means(df, "region"), means(df, "type")
    names = gpd.read_file("data/departements.geojson").set_index("code")["nom"]
    dep.insert(0, "name", names.reindex(dep.index))
    dep.insert(1, "supermarket_share", df.groupby("dept").type.apply(lambda t: (t == "Supermarket").mean()).round(3))
    for t, name in [(dep, "departements"), (reg, "regions"), (typ, "types")]:
        t.to_csv(f"tables/means_{name}.csv")

    # Gap by station type "within the same département": each type is compared with the mean
    # of its own département, then these gaps are averaged over France.
    for c in MAIN:
        df[f"gap_{c}"] = df[c] - df.groupby("dept")[c].transform("mean")
    gap_type = df.groupby("type")[[f"gap_{c}" for c in MAIN]].mean().round(4)

    hist = hist.sort_values("date")
    assert hist.date.is_unique and not hist.empty
    res = dict(observation_days=len(hist), start_date=str(hist.date.min().date()),
               reading_date=str(hist.date.max().date()), stations=n,
               stations_by_type=df.type.value_counts().to_dict(), national=nat,
               type_gap_same_departement=gap_type.to_dict())
    for c in MAIN:
        d = dep[dep[f"{c}_count"] >= 20].sort_values(f"{c}_mean")
        r = reg.dropna(subset=[f"{c}_mean"]).sort_values(f"{c}_mean")
        res[c] = dict(
            cheapest_dept=[d.index[0], d.name.iloc[0], d[f"{c}_mean"].iloc[0]],
            dearest_dept=[d.index[-1], d.name.iloc[-1], d[f"{c}_mean"].iloc[-1]],
            dept_gap=round(d[f"{c}_mean"].iloc[-1] - d[f"{c}_mean"].iloc[0], 4),
            dept_gap_full_tank=round(TANK * (d[f"{c}_mean"].iloc[-1] - d[f"{c}_mean"].iloc[0]), 2),
            top5=list(zip(d.index[:5], d.name[:5], d[f"{c}_mean"][:5])),
            bottom5=list(zip(d.index[-5:], d.name[-5:], d[f"{c}_mean"][-5:])),
            cheapest_region=[r.index[0], r[f"{c}_mean"].iloc[0]],
            dearest_region=[r.index[-1], r[f"{c}_mean"].iloc[-1]],
            types=typ[f"{c}_mean"].to_dict(),
            station_min=df.loc[df[c].idxmin(), ["brand", "town", "dept", c]].tolist(),
            station_max=df.loc[df[c].idxmax(), ["brand", "town", "dept", c]].tolist(),
            change_over_period=round(hist[c].iloc[-1] - hist[c].iloc[0], 4),
        )

    # .dat files for pgfplots
    hist.assign(day=range(len(hist)))[["day"] + MAIN].to_csv(
        "report/data/history.dat", sep=" ", index=False)
    reg.sort_values("Diesel_mean").reset_index().assign(i=lambda x: range(len(x)))[
        ["i", "region", "Diesel_mean", "E10_mean"]].to_csv(
        "report/data/regions.dat", sep="\t", index=False, na_rep="nan")
    for t in typ.index:  # histograms of diesel prices by station type
        h = pd.cut(df.loc[df.type == t, "Diesel"], bins=[1.85 + 0.02 * k for k in range(36)])
        f = h.value_counts(normalize=True, sort=False)
        pd.DataFrame({"x": [i.left for i in f.index], "y": f.values}).to_csv(
            f"report/data/hist_{FILE_TAG[t]}.dat", sep=" ", index=False)
    dep[dep.Diesel_count >= 20].reset_index()[["dept", "supermarket_share", "Diesel_mean"]].to_csv(
        "report/data/supermarket_price.dat", sep=" ", index=False)
    res["correlation_supermarket_diesel"] = round(
        dep.loc[dep.Diesel_count >= 20, ["supermarket_share", "Diesel_mean"]].corr().iloc[0, 1], 3)
    pd.DataFrame({"fuel": FUELS, "share": [100 * nat[c]["coverage"] for c in FUELS]}
                 ).to_csv("report/data/coverage.dat", sep=" ", index=False)

    json.dump(res, open("results.json", "w"), ensure_ascii=False, indent=1, default=str)

    # Map of départements (colour is allowed in figures)
    geo = gpd.read_file("data/departements.geojson").merge(dep, left_on="code", right_index=True)
    fig, axes = plt.subplots(1, 2, figsize=(10, 5.2))
    for ax, c in zip(axes, MAIN):
        geo.plot(column=f"{c}_mean", cmap="RdYlGn_r", linewidth=0.3, edgecolor="white", ax=ax,
                 legend=True, legend_kwds=dict(shrink=0.6, label="€ per litre", format="%.2f"),
                 missing_kwds=dict(color="#dddddd", label="no price"))
        ax.set_title(f"{c}: mean price by département", fontsize=11)
        ax.set_axis_off()
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(f"figures/departements_map.{ext}", dpi=200, bbox_inches="tight")

    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
