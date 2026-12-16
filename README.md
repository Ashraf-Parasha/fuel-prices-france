# Where is fuel cheapest in France?

**Interactive map of pump prices at 9,261 filling stations, and what explains the gaps between departments.**
Descriptive data science · open data · web mapping · Python, pandas, GeoPandas, Leaflet

[![Preview of the interactive map](docs/map_preview.png)](https://ashraf-parasha.github.io/fuel-prices-france/fuel_prices_map.html)

🗺️ [Open the interactive map](https://ashraf-parasha.github.io/fuel-prices-france/fuel_prices_map.html) · 📄 [PDF report (7 pages)](fuel_prices_report.pdf) · 🇫🇷 [French version of this project](https://github.com/Ashraf-Parasha/prix-carburants)

## Research question

The price of a litre of diesel varies by more than 20 cents from one station to another. **Where can you fill up at the
best price, and what explains these gaps: the region, the type of station, competition?**

## One-line answer

Finistère is the cheapest department (diesel €1.992), Paris the most expensive (€2.226), i.e. **an €11.72 gap on a
50 L tank**. The type of station matters as much as geography: within the same department, a supermarket station is
3.5 c€/L cheaper than the local average, a motorway station 14 c€/L more expensive, and the more supermarket stations a
department has, the cheaper it is (r = −0.80).

## Data and sources

Official reading of **1 December 2026**, 9,261 stations in metropolitan France.

- **Prices**: official daily feed of prix-carburants.gouv.fr (French Ministry of the Economy, open licence),
  retrieved via the public mirror [jlicois/plein-moins-cher-data](https://github.com/jlicois/plein-moins-cher-data),
  covering 29 days from 3 November to 1 December 2026.
- **Coordinates, addresses and brands**: public mirror [Lingelo/fuel-radar](https://github.com/Lingelo/fuel-radar),
  joined on the official station identifier.
- **Department outlines**: [gregoiredavid/france-geojson](https://github.com/gregoiredavid/france-geojson).
- **Leaflet 1.9.4** (BSD-2, `vendor/`), basemap © Esri, © OpenStreetMap, Inter font (SIL OFL 1.1, `style/`).

The [official 1 December file](https://donnees.roulez-eco.fr/opendata/jour/20261201) lists 9,633 stations with a price. All 31,934 prices retained after matching and cleaning agree with that file. Including the 372 unmatched stations using official postcodes gives a Paris–Finistère gap of €11.53 for 50 litres of diesel, compared with €11.72 in the mapped sample.

## Method

1. **Cleaning and join** of prices and stations, outlier checks, classification of stations into four types
   (supermarket, oil company, independent, motorway).
2. **Means** by department, region and type, for the six fuels (diesel, E10, SP95, SP98, E85, LPG).
3. **Effect of station type within the same department**: gap between each station and the mean of its department.
4. **Self-contained interactive map**: a single HTML file, map of stations or departments, choice of fuel and station
   types, ranking recomputed on the fly, town search, detailed popup on click, mobile layout.

## Results

| | Diesel | E10 |
|---|---|---|
| National mean | €2.052 | €1.914 |
| Cheapest department | Finistère, €1.992 | Finistère, €1.860 |
| Most expensive department | Paris, €2.226 | Paris, €1.982 |
| Gap on a 50 L tank | **€11.72** | €6.06 |
| Supermarket / motorway | €2.011 / €2.194 | €1.893 / €2.050 |

Of the 9,261 stations in the snapshot, 9,148 reported a diesel price. The 50 L differences are calculated before rounding the displayed department means to three decimal places.

![Mean diesel price by department](figures/departements_map.png)

## Limitations

- Uneven fuel coverage: diesel 99% of stations, E10 79%, SP98 80%, E85 41%, SP95 29%, LPG 16%.
- Means not weighted by sales volumes (not published): displayed price, not price paid.
- A single day, in a month when diesel fell by 21 c€/L.
- Reconstructed station types: brand missing for 667 stations, motorway identified from the address.
- Overseas departments absent; 372 stations absent from the location join (4% of the network).

## Reproduce

```bash
pip install -r requirements.txt
python download.py         # data -> data/stations.csv, data/national_history.csv
python fuel_prices.py      # means -> results.json, tables/, figures/, report/data/
python build_map.py        # map -> fuel_prices_map.html
cd report && pdflatex report.tex && pdflatex report.tex
```

The map also opens locally: download `fuel_prices_map.html` and open it in a browser.

## Repository structure

| File | Role |
|---|---|
| `download.py` | Download of prices and stations |
| `fuel_prices.py` | Cleaning, means, tables and figures |
| `build_map.py`, `map_template.html` | Generation of the interactive map from the HTML template |
| `fuel_prices_map.html` | The map, self-contained (a single file) |
| `style/`, `vendor/` | Shared design system (CSS, JS, font) and Leaflet |
| `data/`, `tables/` | Prepared data and aggregated results |
| `fuel_prices_report.pdf`, `report/` | 7-page report and its LaTeX source |

---

Bilal Ashraf · Master's Degree in Mathematical Engineering, Université Côte d'Azur
