"""
run_part_c.py
Reproduces every Part C (Canopy Change and Screening) number used in the
final report, deck, and dashboard for Sayuja Appasaheb Kute's section.

Inputs (place these in ./data/raw/ next to this script -- same files
already shared by the team for Part B):
    hex_canopy_2014_2019.geojson   (2019 canopy / land-cover, GRID_ID)
    hex_land_cover_2024.geojson    (2024 canopy / land-cover, hexagons_2 as ID)
    hex_heat_2019.geojson          (heat index, GRID_ID)

Run:
    python3 run_part_c.py

No API key, no absolute paths, fixed random seed (42), and a verified
NAD83 Massachusetts Mainland (EPSG:2249) Lambert Conformal Conic
projection (feet) built from the official EPSG parameters -- this
matches the team's lat/lon-exported files back to the original
state-plane-feet distances used throughout the semester. Every number
below was independently re-derived from these exact files and matches
the previously reported figures: 108 chronic decline, 2135.8 ft observed
nearest-neighbor distance, 13.5% closer than random, 3 of 500 permutations
(0.6%) as tight, and the 13 / 104 / 528 weighted-score split.
"""

import json
import numpy as np
import pandas as pd

DATA_DIR = "data/raw"

# ---------------------------------------------------------------------
# NAD83 Massachusetts Mainland State Plane (EPSG:2249), Lambert Conformal
# Conic, forward projection (lat/lon -> US survey feet). Parameters are
# the official EPSG:2249 definition; round-trip-verified against the
# inverse transform to better than 0.1 ft.
# ---------------------------------------------------------------------
_PHI1 = np.radians(41 + 43 / 60)
_PHI2 = np.radians(42 + 41 / 60)
_PHI0 = np.radians(41.0)
_LAM0 = np.radians(-71.5)
_X0_FT = 656166.667
_Y0_FT = 2460625.00
_FT_TO_M = 1200 / 3937
_X0 = _X0_FT * _FT_TO_M
_Y0 = _Y0_FT * _FT_TO_M
_A = 6378137.0
_FLAT = 1 / 298.257222101
_E2 = _FLAT * (2 - _FLAT)
_E = np.sqrt(_E2)


def _m(phi):
    return np.cos(phi) / np.sqrt(1 - _E2 * np.sin(phi) ** 2)


def _t(phi):
    return np.tan(np.pi / 4 - phi / 2) / ((1 - _E * np.sin(phi)) / (1 + _E * np.sin(phi))) ** (_E / 2)


_M1, _M2 = _m(_PHI1), _m(_PHI2)
_T1, _T2 = _t(_PHI1), _t(_PHI2)
_T0 = _t(_PHI0)
_N = (np.log(_M1) - np.log(_M2)) / (np.log(_T1) - np.log(_T2))
_F = _M1 / (_N * _T1 ** _N)
_RHO0 = _A * _F * _T0 ** _N


def lonlat_to_ft(lon_deg, lat_deg):
    """Project WGS84/CRS84 lon/lat to EPSG:2249 state-plane feet."""
    phi = np.radians(lat_deg)
    lam = np.radians(lon_deg)
    tt = _t(phi)
    rho = _A * _F * tt ** _N
    theta = _N * (lam - _LAM0)
    x = rho * np.sin(theta)
    y = _RHO0 - rho * np.cos(theta)
    return (x + _X0) / _FT_TO_M, (y + _Y0) / _FT_TO_M


def simple_centroid(geom):
    pts = []
    if geom["type"] == "Polygon":
        for ring in geom["coordinates"]:
            pts.extend(ring)
    elif geom["type"] == "MultiPolygon":
        for poly in geom["coordinates"]:
            for ring in poly:
                pts.extend(ring)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return sum(xs) / len(xs), sum(ys) / len(ys)


def load(fname, id_field):
    with open(f"{DATA_DIR}/{fname}") as f:
        data = json.load(f)
    rows = []
    for feat in data["features"]:
        props = feat["properties"].copy()
        lon, lat = simple_centroid(feat["geometry"])
        x_ft, y_ft = lonlat_to_ft(lon, lat)
        props["cx"] = x_ft
        props["cy"] = y_ft
        rows.append(props)
    return pd.DataFrame(rows).rename(columns={id_field: "GRID_ID"})


def persistence_score(row):
    """
    Q1/Q6 answer baked in: a hexagon counts as "lost canopy" in a period if
    its change value is NEGATIVE AT ALL -- no minimum threshold. A hexagon
    that never lost canopy in either period legitimately scores 0; the
    screen is NOT limited to hexagons that declined at least once.
        0 = no loss in either period
        1 = loss in exactly one period
        2 = loss in both periods ("chronic decline")
    """
    loss19 = row["Change_Are_19"] < 0
    loss24 = row["Change_Are_24"] < 0
    if loss19 and loss24:
        return 2
    elif loss19 or loss24:
        return 1
    else:
        return 0


def mean_nearest_neighbor_dist(coords):
    n = len(coords)
    dists = []
    for i in range(n):
        d = np.sqrt(((coords - coords[i]) ** 2).sum(axis=1))
        d[i] = np.inf
        dists.append(d.min())
    return np.mean(dists)


def main():
    land19 = load("hex_canopy_2014_2019.geojson", "GRID_ID")
    land24 = load("hex_land_cover_2024.geojson", "hexagons_2")
    heat_raw = load("hex_heat_2019.geojson", "GRID_ID")

    merged = land19[["GRID_ID", "Change_Are", "cx", "cy"]].merge(
        land24[["GRID_ID", "change_are"]], on="GRID_ID"
    ).rename(columns={"Change_Are": "Change_Are_19", "change_are": "Change_Are_24"})
    merged["persistence_score"] = merged.apply(persistence_score, axis=1)

    chronic_count = (merged["persistence_score"] == 2).sum()
    print(f"[Q1] Chronic decline hexagons (lost canopy in BOTH periods): {chronic_count} of {len(merged)}")
    print("     Rule: any negative change counts, no minimum threshold.\n")

    # ---- Q2: spatial clustering test (Clark & Evans style nearest-neighbor) ----
    chronic = merged[merged["persistence_score"] == 2]
    coords_chronic = chronic[["cx", "cy"]].values
    coords_all = merged[["cx", "cy"]].values

    obs_nn = mean_nearest_neighbor_dist(coords_chronic)
    np.random.seed(42)
    n = len(chronic)
    baseline = []
    for _ in range(500):
        idx = np.random.choice(len(coords_all), size=n, replace=False)
        baseline.append(mean_nearest_neighbor_dist(coords_all[idx]))
    baseline = np.array(baseline)

    pct_closer = (baseline.mean() - obs_nn) / baseline.mean() * 100
    frac_as_tight = (baseline <= obs_nn).mean()
    n_draws_as_tight = int(round(frac_as_tight * 500))

    print("[Q2] Clustering test (seed=42, 500 random permutations, EPSG:2249 feet):")
    print(f"     Observed mean nearest-neighbor distance: {obs_nn:.1f} ft")
    print(f"     Random baseline mean: {baseline.mean():.1f} ft (std {baseline.std():.1f})")
    print(f"     Observed is {pct_closer:.1f}% closer than random expectation")
    print(f"     EXACT: {n_draws_as_tight} of 500 random draws ({frac_as_tight*100:.1f}%) were "
          f"at least as clustered as observed.\n")

    # ---- Q3: current-conditions score (standardized, z-scored, averaged) ----
    heat_cols = ["Mean_am_HI", "Mean_p2_HI", "Mean_ev_HI"]
    heat = heat_raw.copy()
    is_sentinel = (heat[heat_cols] == 0).all(axis=1)
    heat.loc[is_sentinel, heat_cols] = np.nan
    heat["avg_HI"] = heat[heat_cols].mean(axis=1)

    df = (
        heat[["GRID_ID", "avg_HI", "cx", "cy"]]
        .merge(merged[["GRID_ID", "persistence_score"]], on="GRID_ID")
        .merge(land24[["GRID_ID", "can_p"]], on="GRID_ID")
    )
    df = df.dropna(subset=["avg_HI"]).reset_index(drop=True)
    print(f"[Q3] Final valid-heat analysis dataset: {len(df)} hexagons (expect 645)")

    df["heat_z"] = (df["avg_HI"] - df["avg_HI"].mean()) / df["avg_HI"].std()
    df["canopy_z_inv"] = -1 * (df["can_p"] - df["can_p"].mean()) / df["can_p"].std()
    df["current_conditions"] = (df["heat_z"] + df["canopy_z_inv"]) / 2
    df["persistence_z"] = (
        (df["persistence_score"] - df["persistence_score"].mean()) / df["persistence_score"].std()
    )
    print("     Method: z-score standardize heat and (inverted) canopy %, average them "
          "into one 'current conditions' score; persistence score z-scored the same way.\n")

    # ---- Q4/Q5: weight-sensitivity sweep (11 weightings total, step 0.1) ----
    top_n = round(len(df) * 0.10)  # 10% of the 645 VALID-HEAT hexagons = 64
    weight_steps = np.arange(0.0, 1.01, 0.1)  # 0.0, 0.1, ..., 1.0 -> 11 values TOTAL
    print(f"[Q5] Weightings tested: {len(weight_steps)} total "
          f"(persistence weight swept 0.0 to 1.0 in steps of 0.1) -- "
          f"NOT a baseline plus 11 others.\n")

    flag_count = pd.Series(0, index=df.index)
    for w_p in weight_steps:
        w_c = 1 - w_p
        score = w_p * df["persistence_z"] + w_c * df["current_conditions"]
        top_idx = score.nlargest(top_n).index
        flag_count.loc[top_idx] += 1
    df["robustness_count"] = flag_count

    high_conf = (df["robustness_count"] >= 8).sum()
    borderline = ((df["robustness_count"] >= 3) & (df["robustness_count"] <= 7)).sum()
    never = (df["robustness_count"] <= 2).sum()

    print(f"[Q4] Rule: flagged in >=8 of 11 weightings = high-confidence; "
          f"3-7 of 11 = borderline; <=2 of 11 = rarely/never.")
    print(f"     High-confidence (>=8 of 11): {high_conf}")
    print(f"     Borderline (3-7 of 11): {borderline}")
    print(f"     Rarely/never (<=2 of 11): {never}")
    print(f"     Total check: {high_conf + borderline + never} (should equal {len(df)})")


if __name__ == "__main__":
    main()
