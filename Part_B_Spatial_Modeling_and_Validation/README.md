# Part B: Spatial Modeling and Validation

Boston urban heat exposure and tree canopy. ALY 6980 Capstone, Group 1.

Author of this component: Abhijit Bajrang More (more.ab@northeastern.edu).

This folder rebuilds every Part B number in the final report from the input data in one run. It also produces the file the dashboard reads, `outputs/hexagon_results.csv`.

## What it does

1. Builds the modeling sample: 682 hexagons, then 645 with valid heat data, then 617 after removing slivers and water.
2. Fits four models of full-day average heat index on land cover: OLS, spatial error, XGBoost and geographically weighted regression (GWR).
3. Validates them with geographically blocked cross-validation (five k-means regions).
4. Allocates American Community Survey block-group population to hexagons by area overlap.
5. Runs the published-heat screen (primary) and the model-based screen (sensitivity check).
6. Summarizes canopy change for both assessment periods.
7. Writes tables, figures and `results_summary.json`.

## Contents

| Path | Contents |
|---|---|
| `run_part_b.py` | The full analysis in one script |
| `requirements.txt` | Python packages needed |
| `requirements.lock.txt` | Exact package versions used by the Docker image and CI |
| `requirements-dev.txt` | Test dependency (pytest) |
| `Dockerfile` | Builds the container that runs the full pipeline |
| `tests/` | Reproducibility tests |
| `colab_save_session_data.py` | Helper used once to save the exact input layers from the original Colab session |
| `data/raw/` | The six input files (see Inputs) |
| `outputs/` | Results written by the script |

## Environment

Python 3.13 (the version used in Google Colab). Install the packages with:

```
pip install -r requirements.txt
```

The package versions used for the submitted results are recorded in `outputs/results_summary.json`, under `run`.

## How to run

From inside this folder:

```
python run_part_b.py
```

The script uses relative paths only and fixed random seeds (seed 42). Options:

- `--gwr-bandwidth 64` skips the GWR bandwidth search and uses the value the search selected.
- `--skip-shap` skips the SHAP figure.

Warnings about disconnected spatial weights, the spatial error optimizer and SHAP sampling are expected and do not affect the results.

When the run finishes, it prints a reference check. Each headline number is compared with the first full Colab run and marked as matching or different. All 37 values matched in the submitted run.

## Run with Docker

Requires Docker. From this folder:

```
docker build -t heat-part-b .
mkdir -p .scratch_outputs
docker run --rm \
  -v "$PWD/data:/app/data" \
  -v "$PWD/.scratch_outputs:/app/outputs" \
  heat-part-b
```

The image uses Python 3.13 and installs the exact package versions pinned in `requirements.lock.txt`. The run ends with `Reference check: 37 of 37 values match the first Colab run.` Pass the options described above after the image name, for example `heat-part-b --gwr-bandwidth 64 --skip-shap`.

Writing to a scratch folder leaves the committed `outputs/` untouched. Regenerated outputs match the committed ones to rounding: values differ only in the last digits because numerical libraries differ between Colab and Linux, so do not commit regenerated outputs.

## Tests

```
pip install -r requirements.lock.txt -r requirements-dev.txt
pytest -q
```

The tests run the full pipeline in a temporary copy of this folder and check that it exits cleanly, that the reference check reports 37 of 37, that the model performance table matches the report to three decimals, that no model beats the regional-average baseline in blocked validation, and that `hexagon_results.csv` has 617 rows and 15 columns. GitHub Actions runs the tests and builds the Docker image on every push that touches this folder. The tests have been run in Docker and in GitHub Actions on Linux.

## Execution order

Part B depends only on the files in `data/raw/`, so it can run on its own at any point. The dashboard reads `outputs/hexagon_results.csv`, so run Part B before the dashboard. That file contains both screen flags, `flag_published_heat` (the primary screen, 93 areas) and `flag_model_based` (the sensitivity check, 116 areas). It replaces the earlier `hexagon_results_final.csv`, which contained only the model-based flag.

## Inputs (data/raw)

| File | What it is | Source |
|---|---|---|
| `hex_canopy_2014_2019.geojson` | Canopy and change metrics, 682 hexagons | Analyze Boston, HEX tree canopy change metrics |
| `hex_heat_2019.geojson` | Modeled July 2019 temperature and heat index | Analyze Boston, HEX mean heat index |
| `hex_land_cover_2024.geojson` | Nine-class land cover and 2019 to 2024 canopy change | City of Boston Parks and Recreation, Tree Canopy Data 2024 (layer 11) |
| `bpda_neighborhoods.geojson` | Neighborhood boundaries | Analyze Boston, BPDA neighborhood boundaries |
| `tl_2022_25_bg.zip` | Massachusetts block-group boundaries | US Census Bureau, TIGER/Line 2022 |
| `acs_2022_5yr_bg_population.csv` | Block-group total population (ACS 2018 to 2022 5-year, table B01003), Suffolk County | US Census Bureau API |

The script uses these cached copies. No API key is needed to reproduce the results. If a geographic file is missing, the script downloads it once from the public source and caches it. If the population file is missing, set the `CENSUS_API_KEY` environment variable (a free key is available from api.census.gov) and the script downloads it once. The key is never stored.

## Outputs (outputs)

| File | Contents |
|---|---|
| `results_summary.json` | Every number quoted in the report, plus the reference check |
| `hexagon_results.csv` | One row per hexagon: land cover, heat, predicted heat, population, neighborhood, region, and both screen flags |
| `flagged_published_heat.csv` | The 93 areas from the published-heat screen, largest population first |
| `published_screen_by_neighborhood.csv` | Flagged areas and residents by neighborhood |
| `model_performance_summary.csv` | In-sample fit, residual Moran's I and held-out R2 for each model |
| `blocked_validation_by_block.csv` | Held-out R2 for each model and region |
| `figures/` | Validation regions, flagged-area map, SHAP summary |

## Report numbers and where they come from

| Report quantity | Key in results_summary.json |
|---|---|
| 682, 645, 617 hexagons | `n_hexagons_total`, `n_valid_heat_hexagons`, `n_modeling_sample` |
| OLS R2 0.629, canopy coefficient | `ols_r2`, `ols_canopy_coef` |
| Moran's I: outcome 0.872, OLS residuals 0.545, GWR 0.191 | `moran_i_outcome`, `moran_i_ols_residuals`, `moran_i_gwr_residuals` |
| Spatial error lambda, coefficient, pseudo R2, AIC | `sem_lambda`, `sem_canopy_coef`, `sem_pseudo_r2`, `sem_aic` |
| Held-out R2 by model (Table 1) | `mean_held_out_r2` |
| Held-out R2 by region (Table 2) | `ols_held_out_r2_by_block`, `block_neighborhoods` |
| 2019 canopy check (R2 0.654) | `canopy_2019_check` |
| 93 areas, 68,849 residents, 63 areas with 50 or more residents | `published_screen` |
| 19 low-population East Boston areas | `low_population_flagged_areas` |
| 116 areas, 91,873 residents, overlap of 81 | `model_screen`, `screen_overlap` |
| 645-base check (90 areas, 87 in common) | `check_645_base` |
| Canopy change descriptives, both periods | `canopy_change` |
| 108 hexagons that declined in both periods | `canopy_change.n_declined_in_both_periods_any_negative_change` |

## Notes

- Region numbers (0 to 4) come from k-means and can be ordered differently on another library version. Use `block_neighborhoods` to read each region by name.
- Population is allocated by area, which assumes residents are spread evenly within each block group. Values are estimates, not official counts.
- "Declined" in the 108-hexagon count means any negative net change in canopy percentage in each period.
- The 2019 canopy discrepancy count in `canopy_change` (3 hexagons over 10 percentage points) compares the 2014 to 2019 canopy file with the 2019 to 2024 land cover file. The data audit section of the report uses a different pair of fields, so the two counts are not directly comparable.
