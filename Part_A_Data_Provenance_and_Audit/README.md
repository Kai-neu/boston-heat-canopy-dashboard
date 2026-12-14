# Part A: Data Provenance and Audit

## Project Information

**Project:** Urban Heat Exposure and Tree Canopy in Boston: Spatial Modeling and Decision Support

**Course:** ALY6980 – Analytics Capstone

**Institution:** Northeastern University

**Contributor:** Andre Shirevani Harandi

## 1. Overview

This component examines the quality, consistency, and comparability of the geospatial datasets used in the Boston urban heat and tree canopy project. The notebook documents dataset integration, geographic alignment, missing heat observations, canopy assessment discrepancies, variable consistency, and exploratory spatial analysis.

The findings establish an analytical foundation for subsequent spatial modeling, canopy change analysis, priority screening, and dashboard development.

## 2. Required Files

- `Part_A_Data_Audit_and_Preparation.ipynb`: Jupyter Notebook containing the data audit, preparation, and exploratory analysis.
- `HEX19_Heat.geojson`: Modeled 2019 heat exposure data.
- `HEX19_Land_Tree_Metrics.geojson`: Land-cover and tree canopy data associated with the 2014–2019 assessment.
- `HEX24_Land_Tree_Metrics.geojson`: Land-cover and tree canopy data associated with the 2019–2024 assessment.
- `requirements.txt`: Required analytical Python packages and their versions.
- `README.md`: Documentation and execution instructions.

## 3. Software Environment

The notebook was developed using Jupyter Notebook and Python 3.13.9 through Anaconda.

Package versions:

- pandas: 2.3.3
- NumPy: 2.3.5
- GeoPandas: 1.1.4
- Matplotlib: 3.10.8
- Fiona: 1.10.1

## 4. Installation and Execution Instructions

1. Ensure Python 3.13.9 and Jupyter Notebook are installed.
2. Place all three required GeoJSON datasets in the same directory as the Jupyter Notebook.
3. Open a terminal in the directory containing `requirements.txt`.
4. Install the required packages using:

   ```bash
   python -m pip install -r requirements.txt
   ```

5. Launch Jupyter Notebook.
6. Open `Part_A_Data_Audit_and_Preparation.ipynb`.
7. Restart the kernel and run all cells sequentially from top to bottom.
8. Review the generated tables, summary statistics, maps, and visualizations.

## 5. Analytical Workflow

The notebook follows the following analytical sequence:

1. Import required packages and document software versions.
2. Load and inspect the three geospatial datasets.
3. Examine geographic identifiers and coordinate reference systems.
4. Standardize identifiers and integrate the datasets.
5. Examine canopy-related variables and verify canopy change calculations.
6. Evaluate consistency between canopy measurements.
7. Identify and handle anomalous zero-valued heat observations.
8. Conduct exploratory statistical and spatial analysis.

## 6. Key Findings

- All 682 hexagons were successfully matched across the three primary datasets.
- All three datasets shared the EPSG:2249 coordinate reference system.
- Thirty-seven hexagons contained zero values across all six modeled heat variables and were treated as missing.
- A total of 645 hexagons retained valid heat estimates.
- Nine hexagons exhibited absolute differences exceeding 10 percentage points when comparing the 2019 land-cover canopy percentage with the beginning canopy coverage from the later assessment.
- Three hexagons exhibited absolute differences exceeding 10 percentage points when comparing the dedicated canopy coverage estimates across assessment periods.
- Canopy-related variables demonstrated correlations of approximately 0.99.

## 7. Limitations and Interpretation

The heat dataset represents modeled conditions from 2019 rather than direct measurements of current temperatures. Because land-cover information was incorporated into the original heat model, observed relationships between canopy coverage and modeled heat exposure should not be interpreted as independent evidence of causal cooling effects.

Missing heat observations were concentrated primarily along coastal and geographic boundaries. Areas without valid heat estimates should not be interpreted as having low heat exposure.

Differences between canopy measurements may reflect methodological or classification differences rather than actual changes in canopy coverage.

## 8. Reproducibility

The notebook uses relative file paths and documents the software environment to support reproducibility. All analytical cells should be executed sequentially to regenerate the results. The notebook was successfully executed from start to finish following a kernel restart in the documented software environment.

## 9. Contact

Andre Shirevani Harandi

Northeastern University

Email: shirevaniharandi.a@northeastern.edu
