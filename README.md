# Boston Urban Heat and Tree Canopy

**Where in Boston do low tree canopy and high summer heat overlap, and how many people live there?**

This project screens 682 hexagonal areas of Boston for places that combine thin tree canopy with high July heat, then estimates the residents in each. It is a decision-support tool for prioritizing field assessment of tree planting. It does not claim that trees cause cooling, and it does not name confirmed planting sites.

**[Open the live dashboard](https://boston-heat-canopy-dashboard-52mwc6xac92hmpg48vfsnq.streamlit.app/)**

Group 1 capstone, ALY 6980, Northeastern University College of Professional Studies, December 2026.

<!-- Add a dashboard screenshot here: ![Dashboard](docs/dashboard_overview.png) -->

## Headline results

| Result | Value |
|---|---|
| Priority areas (lowest quarter of 2024 canopy and highest quarter of July 2019 heat) | **93** of 617 |
| Estimated residents in those areas | **68,849** |
| Priority areas with at least 50 residents | 63 (68,637 residents) |
| Overlap with the separate model-based screen (116 areas) | 81 |
| Hexagons that lost canopy in both 2014 to 2019 and 2019 to 2024 | 108 of 682 |
| Areas flagged in at least 8 of 11 weightings of the persistence screen | 13 |

Five neighborhoods hold 66% of the residents in priority areas: South Boston, East Boston, North End, Chinatown and Downtown.

## What the evidence supports, and what it does not

- Canopy and modeled heat are strongly associated. This is not evidence that canopy causes cooling, because the heat layer was built from land cover.
- The models explain heat well inside the data they were fit on, but every model scored below a regional-average baseline when whole parts of the city were held out (mean held-out R²: OLS -0.29, spatial error -1.02, GWR -0.92, XGBoost -0.73). For that reason the primary screen uses the published heat values, not model predictions.
- Heat is one modeled July 2019 snapshot, so the project cannot say how heat has changed.
- Population is allocated from census block groups by area overlap and assumes residents are spread evenly within each block group.
- Flagged areas need field checks. Some low-population flagged areas are road-dominated, where little can be planted.

## Repository contents

| Path | Contents | Author |
|---|---|---|
| `app.py`, `requirements.txt`, `data/processed/`, `*.html` | Five-page Streamlit dashboard, processed data and pre-built maps | Kai-Hsiang Lin |
| `Part_A_Data_Provenance_and_Audit/` | Notebook, source data, data audit | Andre Shirevani Harandi |
| `Part_B_Spatial_Modeling_and_Validation/` | Modeling and validation script, inputs, outputs, figures | Abhijit Bajrang More |
| `Part_C_Canopy_Change_and_Screening/` | Canopy change, clustering test, weighted screening | Sayuja Appasaheb Kute |
| `docs/` | Final sponsor report and presentation | Team |

Each part folder has its own README with versions, run steps and expected results.

## Environment

Python 3.13 is recommended. Each part has its own `requirements.txt`, so use a separate virtual environment per part to avoid version conflicts.

## Run the dashboard

```bash
git clone https://github.com/Kai-neu/boston-heat-canopy-dashboard.git
cd boston-heat-canopy-dashboard
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Open http://localhost:8501 if it does not open automatically. The dashboard reads only local files, and all paths are relative to `app.py`. It has five pages: Overview, Heat Exposure, Canopy Change, Screening and Decision Support, and Model Results.

On startup the app checks its flags against the reported figures (93 areas, 68,849 residents, 63 areas, 68,637 residents, 81 overlap).

## Reproduce the analysis

Run the parts in this order. Parts A, B and C each work on their own included data, and the dashboard runs without re-running any of them.

| Step | Folder | Command | Notes |
|---|---|---|---|
| 1 | `Part_A_Data_Provenance_and_Audit/` | Open `Part_A_Data_Audit_and_Preparation.ipynb` and run all cells | Data audit, 37 hexagons with missing heat data |
| 2 | `Part_B_Spatial_Modeling_and_Validation/` | `python run_part_b.py` | Slowest step. Writes `outputs/hexagon_results.csv`, which the dashboard reads |
| 3 | `Part_C_Canopy_Change_and_Screening/` | `python run_part_c.py` | Prints results to the terminal |
| 4 | repo root | `streamlit run app.py` | Dashboard |

To update the dashboard with a fresh Part B run, copy `Part_B_Spatial_Modeling_and_Validation/outputs/hexagon_results.csv` to `data/processed/hexagon_results.csv`.

## Methods in brief

**Part A, data provenance.** All 682 hexagons match across the three source layers. 37 have zero values in every heat variable and are treated as missing, which leaves 645 with valid heat.

**Part B, spatial modeling and validation.** The outcome is full-day average heat index (July 2019). Predictors are six 2024 land-cover shares, with paved surface as the reference class. OLS, spatial error, GWR and XGBoost with SHAP are compared using Moran's I on residuals and five geographic blocks held out in turn. The modeling sample is 617 hexagons. Population comes from ACS 2018 to 2022 5-year block-group counts. Seed is fixed at 42.

**Part C, canopy change and screening.** Any negative net canopy change counts as a decline. Persistent decliners are tested for clustering against random placement (3 of 500 simulations were as clustered, seed 42). A weighted screen combines heat, canopy and persistence across 11 weightings.

**Part D, dashboard.** Presents the results, with a screening page that filters flagged areas by neighborhood.

The published-heat screen (primary), the model-based screen (sensitivity) and the weighted persistence screen are separate approaches and are not interchangeable.

## Data sources

| Data | Source |
|---|---|
| Canopy change and land cover (682 hexagons) | Analyze Boston, Canopy Change Assessment |
| Modeled heat index, July 2019 | Analyze Boston, hexagon heat layer |
| Neighborhood boundaries | Boston Planning and Development Agency |
| Population | U.S. Census Bureau, ACS 2018 to 2022 5-year estimates, table B01003 |
| Block group boundaries | U.S. Census Bureau, 2022 TIGER/Line |

## Team and contact

| Name | Part | Email |
|---|---|---|
| Andre Shirevani Harandi | A: data provenance | shirevaniharandi.a@northeastern.edu |
| Abhijit Bajrang More | B: spatial modeling | more.ab@northeastern.edu |
| Sayuja Appasaheb Kute | C: canopy change and screening | kute.sa@northeastern.edu |
| Kai-Hsiang Lin | D: dashboard | lin.ka@northeastern.edu |

## License

Code is released under the MIT License (see `LICENSE`). Source datasets keep their original terms; please credit Analyze Boston and the U.S. Census Bureau when reusing them.
