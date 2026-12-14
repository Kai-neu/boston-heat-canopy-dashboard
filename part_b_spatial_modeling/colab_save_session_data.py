# Run this once, as a cell in the Colab session that already holds the layers.
# It saves the exact input data used for the results, so run_part_b.py can reproduce
# them offline without depending on the live ArcGIS or Census services.
#
# Needs these objects from the session: hex_canopy, hex_heat, landcover, nbhd, pop_df,
# and the file /content/bg_boundaries.zip.

import os, shutil

RAW = "/content/part_b_spatial_modeling/data/raw"
os.makedirs(RAW, exist_ok=True)

hex_canopy.to_file(f"{RAW}/hex_canopy_2014_2019.geojson", driver="GeoJSON")
hex_heat.to_file(f"{RAW}/hex_heat_2019.geojson", driver="GeoJSON")
landcover.to_file(f"{RAW}/hex_land_cover_2024.geojson", driver="GeoJSON")
nbhd.to_crs(4326).to_file(f"{RAW}/bpda_neighborhoods.geojson", driver="GeoJSON")
pop_df[["GEOID", "population"]].to_csv(f"{RAW}/acs_2022_5yr_bg_population.csv", index=False)
shutil.copy("/content/bg_boundaries.zip", f"{RAW}/tl_2022_25_bg.zip")

print(sorted(os.listdir(RAW)))
print(len(hex_canopy), len(hex_heat), len(landcover), len(pop_df))   # 682 682 682 681
