import geopandas as gpd
import pandas as pd
import os

# file bases
cbgdirectory = "Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/poi_week_extract"

# cbg's
files = os.listdir(cbgdirectory)

# Filter files that start with 'poilake_match_cbsa_' and end with '.parquet'
cbg_files = [file for file in files if file.startswith('cbsa_poi_summary_wk_') and file.endswith('.parquet')]

loopcount = 0
for file in cbg_files:
    loopcount += 1
    print(f"{loopcount} of {len(cbg_files)}")
    filepath = cbgdirectory + "/" + file
    cbg_sum = pd.read_parquet(filepath)
    if 'gnis_nam_1.x' in cbg_sum.columns:
        cbg_sum = cbg_sum.drop(columns=['comid_1.x','gnis_nam_1.x','gnis_nam_1.y','comid_1.y'])
        cbg_sum.to_parquet(filepath, index=False)