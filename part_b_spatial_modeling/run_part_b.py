#!/usr/bin/env python3
"""
Part B: Spatial Modeling and Validation
Boston urban heat exposure and tree canopy (ALY 6980 Capstone, Group 1)

Rebuilds every Part B number from the input data in one run:

  1. Builds the 617-hexagon modeling sample (zero-heat and sliver hexagons removed).
  2. Fits OLS, spatial error, XGBoost and geographically weighted regression models.
  3. Validates them with geographically blocked cross-validation (k-means regions).
  4. Allocates block-group population to hexagons by area overlap.
  5. Runs the published-heat screen (primary) and the model-based screen (sensitivity).
  6. Writes tables, figures and results_summary.json to ./outputs.

Usage (from this folder):
    python run_part_b.py                      # full run, including the GWR bandwidth search
    python run_part_b.py --gwr-bandwidth 64   # skip the bandwidth search (faster)
    python run_part_b.py --skip-shap          # skip the SHAP figure

Inputs are read from ./data/raw. Any missing input is downloaded once from its public
source and cached there, so later runs work offline. All paths are relative to this file.
"""

import argparse
import io
import json
import os
import sys
import time
import zipfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import geopandas as gpd
import requests
import statsmodels.api as sm
from sklearn.cluster import KMeans
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score

SEED = 42
N_BLOCKS = 5
MIN_LAND_AREA = 100_000          # square feet (about 2.3 acres); removes slivers and water
PROJECTED_EPSG = 2249            # Massachusetts Mainland, US survey feet
CANOPY_QUANTILE = 0.25           # lowest quarter of canopy
HEAT_QUANTILE = 0.75             # highest quarter of heat

HERE = Path(__file__).resolve().parent
RAW = HERE / "data" / "raw"
OUT = HERE / "outputs"
FIG = OUT / "figures"

# Public sources, used only when a cached copy is not already in data/raw.
SOURCES = {
    "hex_canopy_2014_2019.geojson":
        "https://bostonopendata-boston.opendata.arcgis.com/datasets/boston::hex-tree-canopy-change-metrics.geojson",
    "hex_heat_2019.geojson":
        "https://bostonopendata-boston.opendata.arcgis.com/datasets/boston::hex-mean-heat-index.geojson",
    "hex_land_cover_2024.geojson":
        "https://gisportal.boston.gov/arcgis/rest/services/BPRD/Tree_Canopy_Data_2024/FeatureServer/11/query"
        "?where=1%3D1&outFields=*&f=geojson",
    "bpda_neighborhoods.geojson":
        "https://bostonopendata-boston.opendata.arcgis.com/datasets/boston::bpda-neighborhood-boundaries.geojson",
    "tl_2022_25_bg.zip":
        "https://www2.census.gov/geo/tiger/TIGER2022/BG/tl_2022_25_bg.zip",
}
POP_FILE = "acs_2022_5yr_bg_population.csv"
CENSUS_URL = "https://api.census.gov/data/2022/acs/acs5"

LAND_COVER_BASE = ["can_p", "grass_p", "soil_p", "water_p", "build_p", "road_p", "paved_p"]
REFERENCE_CLASS = "paved_p"
PREDICTORS = [c for c in LAND_COVER_BASE if c != REFERENCE_CLASS]
OUTCOME = "Mean_HeatIndex_AllDayAvg"

RENAME = {
    "TreeCanopy": "TC_2014", "TreeCano_1": "TC_2019",
    "Change_Are": "Change_Area", "Change_Per": "Rel_Change",
    "TreeCano_2": "CC_2014", "TreeCano_3": "CC_2019", "Change_P_1": "Abs_Change",
    "Mean_am_T_": "Mean_Temp_AM", "Mean_am_HI": "Mean_HeatIndex_AM",
    "Mean_p2_T_": "Mean_Temp_3PM", "Mean_p2_HI": "Mean_HeatIndex_3PM",
    "Mean_ev_T_": "Mean_Temp_PM", "Mean_ev_HI": "Mean_HeatIndex_PM",
}

# Values from the first full run in Colab, used only to flag differences after a rerun.
# (name, expected value, tolerance)
REFERENCE = [
    ("n_hexagons_total", 682, 0), ("n_zero_heat_hexagons", 37, 0),
    ("n_valid_heat_hexagons", 645, 0), ("n_modeling_sample", 617, 0),
    ("ols_r2", 0.629, 0.0006), ("ols_canopy_coef", -0.0417, 0.00006),
    ("ols_aic", 1394, 1), ("moran_i_outcome", 0.872, 0.0006),
    ("moran_i_ols_residuals", 0.5445, 0.0006),
    ("sem_lambda", 0.934, 0.0006), ("sem_canopy_coef", -0.0133, 0.00006),
    ("sem_pseudo_r2", 0.5917, 0.0006), ("sem_aic", 675.6, 0.6),
    ("xgb_train_r2", 0.998, 0.001), ("moran_i_xgb_residuals", 0.1423, 0.002),
    ("gwr_bandwidth", 64, 0), ("moran_i_gwr_residuals", 0.1909, 0.002),
    ("gwr_local_r2_min", 0.176, 0.002), ("gwr_local_r2_max", 0.948, 0.002),
    ("mean_held_out_r2.OLS", -0.294, 0.001), ("mean_held_out_r2.XGBoost", -0.725, 0.001),
    ("mean_held_out_r2.GWR", -0.916, 0.001), ("mean_held_out_r2.SpatialError", -1.024, 0.001),
    ("total_population_617", 653366, 1),
    ("published_screen.n_flagged", 93, 0), ("published_screen.residents", 68849, 1),
    ("published_screen.n_with_50_plus_residents", 63, 0),
    ("published_screen.residents_in_50_plus_areas", 68637, 1),
    ("model_screen.n_flagged", 116, 0), ("model_screen.residents", 91873, 1),
    ("screen_overlap.published_in_model", 81, 0),
    ("check_645_base.n_flagged", 90, 0), ("check_645_base.in_both", 87, 0),
    ("canopy_2019_check.r2", 0.654, 0.0006), ("canopy_2019_check.coef", -0.0431, 0.00006),
    ("heat_choice.r_canopy_allday", -0.742, 0.0006), ("heat_choice.r_canopy_3pm", -0.428, 0.0006),
]


# ----------------------------------------------------------------------------- helpers
def log(msg=""):
    print(msg, flush=True)


def dget(d, dotted):
    for part in dotted.split("."):
        d = d[part]
    return d


def jsonable(o):
    if isinstance(o, dict):
        return {str(k): jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [jsonable(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if np.isnan(o) else float(o)
    if isinstance(o, float) and np.isnan(o):
        return None
    return o


def download(url, dest, params=None):
    log(f"  downloading {dest.name} ...")
    r = requests.get(url, params=params, timeout=120)
    r.raise_for_status()
    dest.write_bytes(r.content)


def ensure_raw_files():
    RAW.mkdir(parents=True, exist_ok=True)
    for name, url in SOURCES.items():
        if not (RAW / name).exists():
            download(url, RAW / name)


def load_population_table():
    """Block-group population (ACS 2018-2022 5-year, table B01003). Cached as a CSV."""
    path = RAW / POP_FILE
    if path.exists():
        return pd.read_csv(path, dtype={"GEOID": str})
    key = os.environ.get("CENSUS_API_KEY")
    if not key:
        sys.exit(
            f"Missing {path}.\n"
            "Place the cached population file there, or set the CENSUS_API_KEY environment "
            "variable to download it once. (A free key is available from api.census.gov.)"
        )
    log("  downloading block-group population from the Census API ...")
    params = {"get": "NAME,B01003_001E", "for": "block group:*",
              "in": "state:25 county:025", "key": key}
    r = requests.get(CENSUS_URL, params=params, timeout=60)
    r.raise_for_status()
    rows = r.json()
    df = pd.DataFrame(rows[1:], columns=rows[0])
    df["population"] = df["B01003_001E"].astype(int)
    df["GEOID"] = df["state"] + df["county"] + df["tract"] + df["block group"]
    df[["GEOID", "population"]].to_csv(path, index=False)
    return df[["GEOID", "population"]]


def queen_weights(gdf):
    from libpysal.weights import Queen
    try:
        w = Queen.from_dataframe(gdf, use_index=False)
    except TypeError:
        w = Queen.from_dataframe(gdf)
    w.transform = "r"
    return w


def moran(values, w):
    from esda.moran import Moran
    np.random.seed(SEED)            # fixes the permutation p-value
    m = Moran(np.asarray(values, dtype=float), w)
    return float(m.I), float(m.p_sim)


# ----------------------------------------------------------------------------- steps
def build_samples():
    """Load the three hexagon layers and build the 682 -> 645 -> 617 samples."""
    canopy = gpd.read_file(RAW / "hex_canopy_2014_2019.geojson")
    heat = gpd.read_file(RAW / "hex_heat_2019.geojson")
    landcover = gpd.read_file(RAW / "hex_land_cover_2024.geojson")

    hexdata = canopy.merge(heat.drop(columns="geometry"), on="GRID_ID", how="left",
                           suffixes=("", "_heat"))
    if hexdata.crs is None:
        hexdata = hexdata.set_crs(epsg=4326)
    hexdata = hexdata.to_crs(epsg=4326).rename(columns=RENAME)

    valid = hexdata[hexdata["Mean_HeatIndex_3PM"] > 0].copy()          # drops zero-heat sentinels
    ranked = valid[valid["LandArea"] >= MIN_LAND_AREA].copy()          # drops slivers and water

    hi = ["Mean_HeatIndex_AM", "Mean_HeatIndex_3PM", "Mean_HeatIndex_PM"]
    ranked[OUTCOME] = ranked[hi].mean(axis=1)

    lc = landcover.rename(columns={"hexagons_2": "GRID_ID"})
    pct = ["can_p", "grass_p", "soil_p", "water_p", "build_p", "road_p", "paved_p", "perv_p", "imperv_p"]
    model = ranked.merge(lc[["GRID_ID"] + pct], on="GRID_ID", how="left")
    return hexdata, valid, ranked, model, lc


def run_all(args):
    t0 = time.time()
    FIG.mkdir(parents=True, exist_ok=True)
    S = {}   # results_summary

    log("1. Loading data")
    ensure_raw_files()
    hexdata, valid, ranked, model, lc = build_samples()
    S["n_hexagons_total"] = len(hexdata)
    S["n_zero_heat_hexagons"] = int(len(hexdata) - len(valid))
    S["n_valid_heat_hexagons"] = len(valid)
    S["n_slivers_removed"] = int(len(valid) - len(ranked))
    S["n_modeling_sample"] = len(model)
    assert model[pct_cols()].notna().all().all(), "land cover merge left missing values"
    log(f"   {S['n_hexagons_total']} hexagons, {S['n_valid_heat_hexagons']} with valid heat, "
        f"{S['n_modeling_sample']} in the modeling sample")

    # Land cover composition checks
    base_sum = model[LAND_COVER_BASE].sum(axis=1)
    S["land_cover_checks"] = {
        "base_class_sum_min": float(base_sum.min()), "base_class_sum_max": float(base_sum.max()),
        "perv_vs_soft_max_abs_diff": float((model["perv_p"] - model[["can_p", "grass_p", "soil_p", "water_p"]].sum(axis=1)).abs().max()),
        "imperv_vs_hard_max_abs_diff": float((model["imperv_p"] - model[["build_p", "road_p", "paved_p"]].sum(axis=1)).abs().max()),
    }

    proj = model.to_crs(epsg=PROJECTED_EPSG)
    coords = np.column_stack([proj.geometry.centroid.x, proj.geometry.centroid.y])
    w = queen_weights(model)

    # Outcome choice: 3 PM reading versus the full-day average
    hi3 = "Mean_HeatIndex_3PM"
    mi_all, _ = moran(ranked[OUTCOME], queen_weights(ranked))
    mi_3pm, _ = moran(ranked[hi3], queen_weights(ranked))
    S["heat_choice"] = {
        "r_canopy_allday": float(ranked[["CC_2019", OUTCOME]].corr().iloc[0, 1]),
        "r_canopy_3pm": float(ranked[["CC_2019", hi3]].corr().iloc[0, 1]),
        "moran_i_allday": mi_all, "moran_i_3pm": mi_3pm,
        "min_corr_between_periods": float(ranked[["Mean_HeatIndex_AM", hi3, "Mean_HeatIndex_PM"]].corr().values[np.triu_indices(3, 1)].min()),
    }
    S["moran_i_outcome"] = mi_all

    log("2. Baseline OLS and spatial diagnostics")
    X = sm.add_constant(model[PREDICTORS])
    y = model[OUTCOME]
    ols = sm.OLS(y, X).fit()
    S["ols_r2"] = float(ols.rsquared)
    S["ols_adj_r2"] = float(ols.rsquared_adj)
    S["ols_aic"] = float(ols.aic)
    S["ols_canopy_coef"] = float(ols.params["can_p"])
    S["ols_coefficients"] = {k: float(v) for k, v in ols.params.items()}
    S["ols_p_values"] = {k: float(v) for k, v in ols.pvalues.items()}
    model["ols_residuals"] = ols.resid
    S["moran_i_ols_residuals"], S["moran_p_ols_residuals"] = moran(model["ols_residuals"], w)

    log("3. Spatial error model")
    from spreg import ML_Error
    sem = ML_Error(y.values.reshape(-1, 1), model[PREDICTORS].values, w=w, name_x=PREDICTORS)
    betas = sem.betas.flatten()
    S["sem_lambda"] = float(betas[-1])
    S["sem_canopy_coef"] = float(betas[1])
    S["sem_coefficients"] = dict(zip(["const"] + PREDICTORS, [float(b) for b in betas[:-1]]))
    S["sem_p_values"] = {n: float(p[1]) for n, p in zip(["const"] + PREDICTORS + ["lambda"], sem.z_stat)}
    S["sem_pseudo_r2"] = float(np.squeeze(sem.pr2))
    S["sem_aic"] = float(np.squeeze(sem.aic)) if hasattr(sem, "aic") else float(2 * 8 - 2 * sem.logll)

    log("4. XGBoost")
    import xgboost as xgb
    xgb_model = xgb.XGBRegressor(n_estimators=200, max_depth=4, random_state=SEED)
    xgb_model.fit(model[PREDICTORS], y)
    S["xgb_train_r2"] = float(xgb_model.score(model[PREDICTORS], y))
    S["moran_i_xgb_residuals"], _ = moran(y - xgb_model.predict(model[PREDICTORS]), w)

    log("5. Geographically weighted regression")
    from mgwr.gwr import GWR
    from mgwr.sel_bw import Sel_BW
    Xg, yg = model[PREDICTORS].values, y.values.reshape(-1, 1)
    bw = args.gwr_bandwidth if args.gwr_bandwidth else Sel_BW(coords, yg, Xg).search()
    S["gwr_bandwidth"] = float(bw)
    gwr_fit = GWR(coords, yg, Xg, bw).fit()
    S["gwr_r2"] = float(gwr_fit.R2)
    S["gwr_local_r2_min"] = float(gwr_fit.localR2.min())
    S["gwr_local_r2_max"] = float(gwr_fit.localR2.max())
    S["moran_i_gwr_residuals"], _ = moran(gwr_fit.resid_response, w)

    log("6. Geographically blocked validation")
    model["spatial_block"] = KMeans(n_clusters=N_BLOCKS, random_state=SEED, n_init=10).fit_predict(coords)
    S["block_sizes"] = {int(k): int(v) for k, v in model["spatial_block"].value_counts().sort_index().items()}

    rows = []
    for b in range(N_BLOCKS):
        tr = (model["spatial_block"] != b).values
        te = ~tr
        Xtr, Xte = model.loc[tr, PREDICTORS], model.loc[te, PREDICTORS]
        ytr, yte = model.loc[tr, OUTCOME], model.loc[te, OUTCOME]
        row = {"test_block": b, "n_test": int(te.sum())}

        o = sm.OLS(ytr, sm.add_constant(Xtr)).fit()
        row["OLS"] = r2_score(yte, o.predict(sm.add_constant(Xte, has_constant="add")))

        xg = xgb.XGBRegressor(n_estimators=200, max_depth=4, random_state=SEED).fit(Xtr, ytr)
        row["XGBoost"] = r2_score(yte, xg.predict(Xte))

        w_tr = queen_weights(model[tr].reset_index(drop=True))
        e = ML_Error(ytr.values.reshape(-1, 1), Xtr.values, w=w_tr, name_x=PREDICTORS)
        beta = e.betas.flatten()[:-1]                       # drop lambda
        row["SpatialError"] = r2_score(yte, np.column_stack([np.ones(te.sum()), Xte.values]) @ beta)

        g = GWR(coords[tr], ytr.values.reshape(-1, 1), Xtr.values, bw)
        g.fit()
        row["GWR"] = r2_score(yte, g.predict(coords[te], Xte.values).predictions.flatten())
        rows.append(row)
        log(f"   block {b}: " + ", ".join(f"{m}={row[m]:.3f}" for m in ["OLS", "XGBoost", "SpatialError", "GWR"]))

    blocks = pd.DataFrame(rows)
    S["mean_held_out_r2"] = {m: float(blocks[m].mean()) for m in ["OLS", "XGBoost", "GWR", "SpatialError"]}
    S["ols_held_out_r2_by_block"] = {int(r.test_block): float(r.OLS) for r in blocks.itertuples()}
    blocks.to_csv(OUT / "blocked_validation_by_block.csv", index=False)

    perf = pd.DataFrame([
        {"model": "Baseline OLS", "in_sample_R2": S["ols_r2"], "residual_morans_i": S["moran_i_ols_residuals"], "mean_held_out_R2": S["mean_held_out_r2"]["OLS"]},
        {"model": "Spatial Error (pseudo R2)", "in_sample_R2": S["sem_pseudo_r2"], "residual_morans_i": np.nan, "mean_held_out_R2": S["mean_held_out_r2"]["SpatialError"]},
        {"model": "XGBoost", "in_sample_R2": S["xgb_train_r2"], "residual_morans_i": S["moran_i_xgb_residuals"], "mean_held_out_R2": S["mean_held_out_r2"]["XGBoost"]},
        {"model": "Geographically Weighted Regression", "in_sample_R2": S["gwr_r2"], "residual_morans_i": S["moran_i_gwr_residuals"], "mean_held_out_R2": S["mean_held_out_r2"]["GWR"]},
    ])
    perf.to_csv(OUT / "model_performance_summary.csv", index=False)

    log("7. Neighborhoods and population")
    nbhd = gpd.read_file(RAW / "bpda_neighborhoods.geojson").to_crs(proj.crs)
    pts = proj[["GRID_ID", "geometry"]].copy()
    pts["geometry"] = pts.geometry.centroid
    joined = gpd.sjoin(pts, nbhd[["name", "geometry"]], how="left", predicate="within")
    model = model.merge(joined[["GRID_ID", "name"]].drop_duplicates("GRID_ID").rename(columns={"name": "neighborhood"}),
                        on="GRID_ID", how="left")
    model["neighborhood"] = model["neighborhood"].fillna("Unassigned")

    bg = gpd.read_file(f"zip://{RAW / 'tl_2022_25_bg.zip'}")
    bg = bg[bg["COUNTYFP"] == "025"].merge(load_population_table()[["GEOID", "population"]], on="GEOID", how="left")
    bg = bg.to_crs(proj.crs)
    bg["bg_total_area"] = bg.geometry.area
    ov = gpd.overlay(bg[["GEOID", "population", "bg_total_area", "geometry"]],
                     proj[["GRID_ID", "geometry"]], how="intersection")
    ov["pop_share"] = ov["population"] * (ov.geometry.area / ov["bg_total_area"])
    pop = ov.groupby("GRID_ID")["pop_share"].sum().rename("estimated_population").reset_index()
    model = model.merge(pop, on="GRID_ID", how="left")
    S["total_population_617"] = float(model["estimated_population"].sum())

    # Dominant neighborhoods per validation block (labels can differ by library version)
    S["block_neighborhoods"] = {
        int(b): model[model["spatial_block"] == b]["neighborhood"].value_counts().head(5).to_dict()
        for b in range(N_BLOCKS)
    }

    log("8. Screens")
    sk = LinearRegression().fit(model[PREDICTORS], model[OUTCOME])
    model["predicted_heat"] = sk.predict(model[PREDICTORS])

    can_cut = model["can_p"].quantile(CANOPY_QUANTILE)
    pub_cut = model[OUTCOME].quantile(HEAT_QUANTILE)
    mod_cut = model["predicted_heat"].quantile(HEAT_QUANTILE)
    model["flag_published_heat"] = (model["can_p"] <= can_cut) & (model[OUTCOME] >= pub_cut)
    model["flag_model_based"] = (model["can_p"] <= can_cut) & (model["predicted_heat"] >= mod_cut)
    pub = model[model["flag_published_heat"]]
    mdl = model[model["flag_model_based"]]
    total_pop = model["estimated_population"].sum()

    big = pub[pub["estimated_population"] >= 50]
    top6 = pub.nlargest(6, "estimated_population")
    by_n = (pub.groupby("neighborhood").agg(areas=("GRID_ID", "count"), residents=("estimated_population", "sum"))
            .sort_values("residents", ascending=False))
    top5 = by_n.head(5)
    block_res = pub.groupby("spatial_block")["estimated_population"].sum().reindex(range(N_BLOCKS), fill_value=0)
    mblock_res = mdl.groupby("spatial_block")["estimated_population"].sum().reindex(range(N_BLOCKS), fill_value=0)
    worst2 = (blocks.set_index("test_block")["OLS"].nsmallest(2).index.tolist())
    best2 = (blocks.set_index("test_block")["OLS"].nlargest(2).index.tolist())

    S["quartile_cutoffs"] = {"canopy_p25": float(can_cut), "published_heat_p75": float(pub_cut), "predicted_heat_p75": float(mod_cut)}
    S["published_screen"] = {
        "n_flagged": len(pub), "residents": float(pub["estimated_population"].sum()),
        "share_of_all_residents": float(pub["estimated_population"].sum() / total_pop),
        "n_with_50_plus_residents": len(big), "residents_in_50_plus_areas": float(big["estimated_population"].sum()),
        "n_under_50_residents": int(len(pub) - len(big)),
        "residents_in_under_50_areas": float(pub["estimated_population"].sum() - big["estimated_population"].sum()),
        "top5_neighborhoods": {k: {"areas": int(v.areas), "residents": float(v.residents)} for k, v in top5.iterrows()},
        "top5_residents": float(top5["residents"].sum()),
        "top5_share": float(top5["residents"].sum() / pub["estimated_population"].sum()),
        "top6_areas": [{"GRID_ID": r.GRID_ID, "neighborhood": r.neighborhood, "residents": float(r.estimated_population)} for r in top6.itertuples()],
        "top6_residents": float(top6["estimated_population"].sum()),
        "top6_share": float(top6["estimated_population"].sum() / pub["estimated_population"].sum()),
        "residents_by_block": {int(k): float(v) for k, v in block_res.items()},
        "worst_two_blocks_by_ols": [int(b) for b in worst2],
        "best_two_blocks_by_ols": [int(b) for b in best2],
        "residents_in_worst_two_blocks": float(block_res[worst2].sum()),
        "share_in_worst_two_blocks": float(block_res[worst2].sum() / block_res.sum()),
        "share_in_best_two_blocks": float(block_res[best2].sum() / block_res.sum()),
    }
    S["model_screen"] = {
        "n_flagged": len(mdl), "residents": float(mdl["estimated_population"].sum()),
        "residents_by_block": {int(k): float(v) for k, v in mblock_res.items()},
        "share_in_best_two_blocks": float(mblock_res[best2].sum() / mblock_res.sum()),
    }
    S["screen_overlap"] = {"published_in_model": len(set(pub["GRID_ID"]) & set(mdl["GRID_ID"]))}

    low = pub[pub["estimated_population"] < 1]
    road_hi = low["road_p"][low["road_p"] >= 20]
    S["low_population_flagged_areas"] = {
        "n": len(low), "neighborhoods": low["neighborhood"].value_counts().to_dict(),
        "n_canopy_under_1pct": int((low["can_p"] < 1).sum()),
        "n_road_cover_20pct_or_more": len(road_hi),
        "road_cover_range_among_those": [float(road_hi.min()), float(road_hi.max())] if len(road_hi) else None,
        "median_canopy": float(low["can_p"].median()), "median_road_cover": float(low["road_p"].median()),
        "citywide_median_canopy": float(model["can_p"].median()), "citywide_median_road_cover": float(model["road_p"].median()),
    }

    # Does the published screen survive on the full 645-hexagon base?
    b645 = valid.merge(lc[["GRID_ID", "can_p"]], on="GRID_ID", how="left")
    b645["heat_avg"] = b645[["Mean_HeatIndex_AM", "Mean_HeatIndex_3PM", "Mean_HeatIndex_PM"]].mean(axis=1)
    f645 = b645[(b645["can_p"] <= b645["can_p"].quantile(CANOPY_QUANTILE)) & (b645["heat_avg"] >= b645["heat_avg"].quantile(HEAT_QUANTILE))]
    ids93, ids645 = set(pub["GRID_ID"]), set(f645["GRID_ID"])
    S["check_645_base"] = {"base": len(b645), "n_flagged": len(f645), "in_both": len(ids93 & ids645),
                           "only_on_645": len(ids645 - ids93), "only_in_617_list": len(ids93 - ids645)}

    # Does using 2019 canopy instead of 2024 canopy change the model?
    lc19 = lc[["GRID_ID", "treecano_2"]].rename(columns={"treecano_2": "can_p_2019"})
    chk = model.merge(lc19, on="GRID_ID")
    fit19 = sm.OLS(chk[OUTCOME], sm.add_constant(chk[["can_p_2019"] + PREDICTORS[1:]])).fit()
    S["canopy_2019_check"] = {"r2": float(fit19.rsquared), "coef": float(fit19.params["can_p_2019"])}

    log("9. Canopy change descriptives (all 682 hexagons)")
    a, b = hexdata, lc
    chg2 = b["treecano_3"] - b["treecano_2"]
    merged = a[["GRID_ID", "CC_2019", "Abs_Change"]].merge(b[["GRID_ID", "treecano_2", "change_p_1"]], on="GRID_ID")
    S["canopy_change"] = {
        "period_2014_2019": {
            "mean_canopy_start": float(a["CC_2014"].mean()), "mean_canopy_end": float(a["CC_2019"].mean()),
            "change_p25": float(a["Abs_Change"].quantile(0.25)), "change_median": float(a["Abs_Change"].median()),
            "change_p75": float(a["Abs_Change"].quantile(0.75)),
            "change_min": float(a["Abs_Change"].min()), "change_max": float(a["Abs_Change"].max()),
            "relative_change_max_pct": float(a["Rel_Change"].max()),
        },
        "period_2019_2024": {
            "mean_canopy_start": float(b["treecano_2"].mean()), "mean_canopy_end": float(b["treecano_3"].mean()),
            "change_p25": float(chg2.quantile(0.25)), "change_median": float(chg2.median()), "change_p75": float(chg2.quantile(0.75)),
            "max_abs_diff_vs_file_change_field": float((chg2 - b["change_p_1"]).abs().max()),
        },
        "canopy_2019_discrepancy_definition": "2019 canopy % in the 2014-2019 canopy file (CC_2019) versus the start-of-period canopy % in the 2019-2024 land cover file (treecano_2)",
        "n_canopy_2019_discrepancy_over_10pp": int(((merged["CC_2019"] - merged["treecano_2"]).abs() > 10).sum()),
        "n_declined_in_both_periods_any_negative_change": int(((merged["Abs_Change"] < 0) & (merged["change_p_1"] < 0)).sum()),
    }

    log("10. Writing outputs")
    export = model[["GRID_ID", "neighborhood", "spatial_block", "can_p", "grass_p", "soil_p", "water_p", "build_p", "road_p",
                    OUTCOME, "predicted_heat", "estimated_population", "flag_published_heat", "flag_model_based"]].copy()
    export["has_residents"] = export["estimated_population"].fillna(0) >= 1
    export.to_csv(OUT / "hexagon_results.csv", index=False)
    export[export["flag_published_heat"]].sort_values("estimated_population", ascending=False).to_csv(
        OUT / "flagged_published_heat.csv", index=False)
    by_n.reset_index().to_csv(OUT / "published_screen_by_neighborhood.csv", index=False)

    figures(proj, model, nbhd, sk, args)

    # Compare with the reference run
    S["verification"] = verify(S)
    S["run"] = {"seconds": round(time.time() - t0, 1), "seed": SEED,
                "python": sys.version.split()[0], "packages": package_versions()}
    (OUT / "results_summary.json").write_text(json.dumps(jsonable(S), indent=2))
    log(f"\nDone in {S['run']['seconds']} s. Outputs are in {OUT}")
    return S


def pct_cols():
    return ["can_p", "grass_p", "soil_p", "water_p", "build_p", "road_p", "paved_p", "perv_p", "imperv_p"]


def package_versions():
    import importlib
    out = {}
    for m in ["geopandas", "libpysal", "esda", "spreg", "mgwr", "xgboost", "shap", "statsmodels", "sklearn", "pandas", "numpy"]:
        try:
            out[m] = importlib.import_module(m).__version__
        except Exception:
            out[m] = None
    return out


def verify(S):
    res = []
    for name, expected, tol in REFERENCE:
        try:
            got = float(dget(S, name))
        except KeyError:
            res.append({"check": name, "expected": expected, "got": None, "status": "MISSING"})
            continue
        ok = abs(got - expected) <= tol
        res.append({"check": name, "expected": expected, "got": round(got, 4), "status": "OK" if ok else "DIFFERENT"})
    bad = [r for r in res if r["status"] != "OK"]
    log(f"\nReference check: {len(res) - len(bad)} of {len(res)} values match the first Colab run.")
    for r in bad:
        log(f"   {r['status']}: {r['check']} expected {r['expected']}, got {r['got']}")
    return res


def figures(proj, model, nbhd, sk, args):
    # Validation regions
    fig, ax = plt.subplots(figsize=(9, 9))
    proj.plot(column=model["spatial_block"].astype(str), categorical=True, legend=True, ax=ax,
              edgecolor="white", linewidth=0.3, cmap="Set2", alpha=0.85)
    nbhd.boundary.plot(ax=ax, color="black", linewidth=0.6)
    ax.set_title("Geographic regions used for blocked validation")
    ax.axis("off")
    fig.savefig(FIG / "validation_regions.png", dpi=170, bbox_inches="tight")
    plt.close(fig)

    # Published-heat flagged areas
    flag_geo = proj[["GRID_ID", "geometry"]].merge(
        model.loc[model["flag_published_heat"], ["GRID_ID", "estimated_population"]], on="GRID_ID")
    fig, ax = plt.subplots(figsize=(8, 8))
    proj.plot(ax=ax, color="#e6eee8", edgecolor="white", linewidth=0.3)
    flag_geo.plot(column="estimated_population", cmap="YlOrRd", vmin=0, legend=True, ax=ax, edgecolor="#444444",
                  linewidth=0.4, legend_kwds={"label": "Estimated residents per flagged area", "shrink": 0.6})
    nbhd.boundary.plot(ax=ax, color="#777777", linewidth=0.4)
    for _, row in nbhd[nbhd["name"].isin(["East Boston", "South Boston", "North End", "Chinatown", "Allston"])].iterrows():
        c = row.geometry.representative_point()
        ax.annotate(row["name"], xy=(c.x, c.y), fontsize=8, ha="center",
                    path_effects=[pe.withStroke(linewidth=2, foreground="white")])
    ax.set_title(f"{len(flag_geo)} flagged areas, shaded by estimated residents")
    ax.axis("off")
    fig.savefig(FIG / "flagged_map.png", dpi=200, bbox_inches="tight", transparent=True)
    plt.close(fig)

    # SHAP summary for the linear model (optional)
    if args.skip_shap:
        return
    try:
        import shap
        sv = shap.LinearExplainer(sk, model[PREDICTORS])(model[PREDICTORS])
        shap.summary_plot(sv, model[PREDICTORS], show=False)
        plt.tight_layout()
        plt.savefig(FIG / "shap_summary.png", dpi=150, bbox_inches="tight")
        plt.close()
    except Exception as e:
        log(f"   SHAP figure skipped: {e}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--gwr-bandwidth", type=float, default=None,
                   help="use this bandwidth (nearest neighbors) instead of searching")
    p.add_argument("--skip-shap", action="store_true", help="skip the SHAP figure")
    args = p.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    run_all(args)


if __name__ == "__main__":
    main()
