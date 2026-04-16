import pandas as pd
import geopandas as gpd
import os


### Collecting the CBSA poi geometry files by 
# intersecting the list of all poi geometry files
# with the list of cbsa's that have houses in them
raw_dir = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/New_Shapefiles_Long_Weather/New_Shapefiles_Long_Weather"
files = os.listdir(raw_dir)
cbsa_list = [file for file in files if file.startswith('poilake_match_cbsa') and file.endswith('weather.shp')]

i=0
for cbsa_poi_geom in cbsa_list:
    i += 1
    print(f"{i} of {len(cbsa_list)}")
    print(cbsa_poi_geom)
    temp = gpd.read_file(raw_dir+'/'+cbsa_poi_geom, engine='fiona')
    temp = pd.DataFrame(temp)
    temp = temp.drop(columns=['geometry', 'region', 'parent_pla', 'synthetic', 'sub_catego', 'loc_name', 'gnis_nam_1', 'comid_1', 'csafp', 'cbsafp',
       'geoid', 'name', 'namelsad', 'lsad', 'memi', 'mtfcc', 'aland', 'awater',
       'intptlat', 'intptlon', 'lat', 'lon'])
    outpath = raw_dir + '/' + cbsa_poi_geom[:-4] + '.parquet'
    temp.to_parquet(outpath, index=False)
os.system("shutdown -l")
