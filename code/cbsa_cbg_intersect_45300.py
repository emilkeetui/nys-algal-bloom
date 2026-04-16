## CBGSA CBG Intersect
## Intersecting CBSA and CBG and saving shp and parquet file by CBSA

import pandas as pd
import geopandas as gpd
import os

outpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbg/"

cbsa = gpd.read_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbsa/nat_cbsa.shp")
cbsa.columns = map(str.lower, cbsa.columns)

cbg = gpd.read_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbg/nat_cbg.shp")
cbg = cbg.to_crs("ESRI:102008")
cbg.columns = map(str.lower, cbg.columns)


lakepath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/poi_geom/clean"
cleanpath = lakepath + '/' + "poilake_match_cbsa" + "45300" + ".shp"

# by cbsa in poilake match
lakelist = os.listdir(lakepath)
lakelist = [k for k in lakelist if 'poilake_match_cbsa' in k]
lakelist = [k for k in lakelist if '.shp' in k]

count = 0
for l in lakelist:
    count += 1
    print(f"CBSA {count} of {len(lakelist)}")
    laketemp = gpd.read_file(lakepath + "/" + l)
    lakebuff = laketemp.buffer(160934)
    lakecrs = laketemp.crs
    laketemp = pd.DataFrame(laketemp)
    laketemp.geometry = lakebuff
    laketemp = gpd.GeoDataFrame(laketemp, geometry = laketemp.geometry, crs = lakecrs)
    laketemp = laketemp[['geoid','geometry']]

    cbsatemp = cbsa[cbsa['geoid'] == l[18:23]]
    cbsatemp = cbsatemp[['geoid','geometry']]
    cbsatemp = cbsatemp.to_crs(lakecrs)
    cbsatemp = pd.concat([cbsatemp, laketemp])
    cbsatemp.reset_index(inplace=True, drop=True)

    joincbg = gpd.sjoin(cbg, cbsatemp, predicate = 'within')

    joincbg = joincbg[['statefp10', 'geoid10', 'geoid', 'geometry']]
    joincbg = joincbg.drop_duplicates(['statefp10', 'geoid10', 'geoid', 'geometry'])
    joincbg.reset_index(inplace=True, drop=True)

    cleanpath = outpath + '/' + "cbg_cbsa_" + l[18:23] + ".shp"
    joincbg.to_file(cleanpath, index=False) 

    joincbg = pd.DataFrame(joincbg)
    joincbg = joincbg.drop(columns=['geometry'])

    cleanpath = outpath + '/' + "cbg_cbsa_" + l[18:23] + ".parquet"
    joincbg.to_parquet(cleanpath, index=False)

