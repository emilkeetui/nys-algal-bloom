## CBGSA CBG Intersect
## Intersecting CBSA and CBG and saving shp and parquet file by CBSA

import pandas as pd
import geopandas as gpd
import os

outpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbg/"

cbsa = gpd.read_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbsa/nat_cbsa.shp")
cbg = gpd.read_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbg/nat_cbg.shp")

# Keep CBG geometry

cbsa = cbsa.to_crs(cbg.crs)

print("joining cbsa and cbg")
joincbg = cbg.sjoin(cbsa, predicate = 'within')

joincbg.columns = map(str.lower, joincbg.columns)

cbsaid = joincbg.geoid.unique()

# cbsa's with poi's

directory = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/poi_geom/clean/"
files = os.listdir(directory)

# Filter files that start with 'poilake_match_cbsa_' and end with '.parquet'
filtered_files = [file for file in files if file.startswith('poilake_match_cbsa_') and file.endswith('.parquet')]

# Extract the 5-character strings before '.parquet'
cbsaid = [file[-13:-8] for file in filtered_files]

elemcount = 0
for elem in cbsaid:
    elemcount += 1 
    print(f'Saving geoid {elemcount} of {len(cbsaid)}')
    tempcbsa = joincbg[joincbg['geoid'] == elem]

    tempcbsa = tempcbsa.drop(columns=['aland', 'awater'])

    cleanpath = outpath + '/' + "cbg_cbsa_" + elem + ".shp"
    tempcbsa.to_file(cleanpath, index=False)  

    tempcbsa = pd.DataFrame(tempcbsa)
    tempcbsa = tempcbsa.drop(columns=['geometry'])

    cleanpath = outpath + '/' + "cbg_cbsa_" + elem + ".parquet"
    tempcbsa.to_parquet(cleanpath, index=False)