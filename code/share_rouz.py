import geopandas as gpd
import os
# files to share with rouz are stored here:
rouz_dir = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/poi_geom/share_rouz"

### Collecting the CBSA poi geometry files by 
# intersecting the list of all poi geometry files
# with the list of cbsa's that have houses in them
cbsadirectory = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/poi_geom/clean"
files = os.listdir(cbsadirectory)
cbsa_list = [file for file in files if file.startswith('poilake_match_cbsa') and file.endswith('.shp')]
housecbsa = "Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/us/clean"
files = os.listdir(housecbsa)
files = [s[6:11] for s in files]
cbsa_list = [s for s in cbsa_list if s[18:23] in files]

# open the shapefile and save a duplicate in another file - a file I will share with rouz
i = 0
for cbsa_poi_geom in cbsa_list:
    i += 1
    print(f"{i} of {len(cbsa_list)}")
    print(cbsa_poi_geom)
    temp = gpd.read_file(cbsadirectory + '/' + cbsa_poi_geom)
    temp.to_file(rouz_dir + '/' + cbsa_poi_geom)