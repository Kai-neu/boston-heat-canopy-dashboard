# Part C: Canopy Change and Screening

## Project Information

**Project:** Urban Heat Exposure and Tree Canopy in Boston: Spatial Modeling and Decision Support

**Course:** ALY6980 – Analytics Capstone

**Institution:** Northeastern University

**Contributor:** Sayuja Appasaheb Kute

## 1. Overview

This component examines historical tree canopy change across Boston and develops a weighted screening approach to identify geographic areas that may warrant further urban forestry assessment.

The analysis evaluates persistent canopy loss, spatial clustering, modeled heat exposure, existing canopy coverage, and the sensitivity of screening results to alternative weighting scenarios.

## 2. Required Files

- `run_part_c.py`: Python script containing the canopy change analysis, spatial clustering test, and weighted screening methodology.
- `data/raw/hex_canopy_2014_2019.geojson`: Land-cover and tree canopy data associated with the 2014–2019 assessment.
- `data/raw/hex_land_cover_2024.geojson`: Land-cover and tree canopy data associated with the 2019–2024 assessment.
- `data/raw/hex_heat_2019.geojson`: Modeled 2019 heat exposure data.
- `requirements.txt`: Required analytical Python packages.
- `README.md`: Documentation and execution instructions.

## 3. Software Environment

The script was successfully tested using Python 3.13.9 through Anaconda.

Package versions:

- NumPy: 2.3.5
- pandas: 2.3.3

The script also uses Python's built-in JSON module, which does not require separate installation.

## 4. Installation and Execution Instructions

1. Ensure Python is installed.
2. Maintain the existing directory structure, with all three GeoJSON datasets located in `data/raw/`.
3. Open a terminal in the directory containing `run_part_c.py`.
4. Install the required packages using:

   ```bash
   python3 -m pip install -r requirements.txt
   ```

5. Execute the Python script using:

   ```bash
   python3 run_part_c.py
   ```

6. Review the analytical results displayed in the terminal.

## 5. Analytical Workflow

The script follows the following analytical sequence:

1. Import the required packages and load the three geospatial datasets.
2. Standardize geographic identifiers and integrate the datasets.
3. Transform geographic coordinates into the Massachusetts Mainland projected coordinate reference system (EPSG:2249) for distance calculations.
4. Identify hexagons that experienced canopy loss during both assessment periods.
5. Evaluate spatial clustering using nearest-neighbor distances and 500 random simulations.
6. Identify and handle anomalous zero-valued heat index observations.
7. Standardize average heat index, inverted canopy coverage, and canopy loss persistence scores.
8. Construct a weighted priority screening score.
9. Evaluate screening sensitivity across 11 weighting scenarios, varying the persistence weight from 0 to 1 in increments of 0.1.
10. Classify hexagons according to the frequency with which they appear among the 64 highest-scoring areas.

## 6. Key Findings

The expected analytical results are:

- Of the 682 hexagons, 108 experienced canopy loss during both the 2014–2019 and 2019–2024 assessment periods.
- The observed mean nearest-neighbor distance among hexagons experiencing persistent canopy loss was approximately 2,135.8 feet.
- The observed nearest-neighbor distance was approximately 13.5% shorter than the random baseline.
- Three of the 500 random simulations (0.6%) produced clustering at least as strong as the observed pattern.
- A total of 645 hexagons with valid heat data were included in the weighted screening analysis.
- Thirteen hexagons were consistently flagged in 8–11 weighting scenarios.
- A total of 104 hexagons were flagged in 3–7 weighting scenarios.
- The remaining 528 hexagons were rarely or never flagged, appearing in 0–2 weighting scenarios.

## 7. Limitations and Interpretation

Differences in canopy assessment methodologies and classification accuracy may affect the comparability of historical canopy estimates.

The persistence measure identifies any negative canopy change within an assessment period without applying a minimum loss threshold. Consequently, small changes may reflect measurement or classification uncertainty.

The heat dataset represents modeled conditions from 2019 rather than direct measurements of current temperatures. Because land-cover information was incorporated into the original heat model, observed associations should not be interpreted as independent evidence of causal cooling effects.

Screening results are sensitive to the relative weights assigned to environmental conditions and persistent canopy loss. The results are intended to identify areas warranting further assessment rather than establish definitive tree-planting locations.

## 8. Reproducibility

The script uses relative file paths and a fixed random seed of 42 to support reproducibility. All required datasets are located in the `data/raw/` directory.

The script should be executed from the Part C directory to regenerate the analytical results. No API keys or cloud services are required.

The script was successfully executed from start to finish in the documented software environment, reproducing the expected analytical results.

## 9. Contact

Sayuja Appasaheb Kute

Northeastern University
