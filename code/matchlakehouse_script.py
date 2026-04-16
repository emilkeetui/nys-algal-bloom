#############################
# matchlakehousebystate matches houses to lakes and calculates the distance from lake to house
# It does so one state at a time
# ptsdat is the path to house shp data
# polydat is the path to the lake shp data
# buffdist is the max distance in meters to lakes to consider
# outpath is a path to save the house data matched to lakes with distance calculated
# overwrite checks if the file exists and if overwrite = False it skips files that already exist
#############################

# load required packages
import shapely as shp
import geopandas as gpd
from pathlib import Path
import numpy as np
import pandas as pd
import pyarrow
import glob
import re

outpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/output"
overwrite = True
max_distance = 40000  # maximum buffer distance
buffer_step = 10000  # step distance for each buffer

# read house and lake shapefiles
housepts = gpd.read_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/Data/housing_short_unique_us.shp")
lakedat = gpd.read_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp")

# remove lake duplicates
lakedat.drop_duplicates(subset=["GNIS_NAM_1", "geometry"])

print("Number of houses in total dataset:", len(housepts))
print("Number of lakes in total dataset:", len(lakedat))

# make a unique id for each lake
lakedat.reset_index(inplace=True)
lakedat.rename(columns={'index':'lakeid'}, inplace = True)

# reproject houses and lakes
housepts.to_crs('ESRI:102008', inplace = True)
lakedat.to_crs('ESRI:102008', inplace = True)

# Original data
lakebuff = lakedat.copy()
i = 0
iterationsofbuff = max_distance/buffer_step + 1
for distance in range(buffer_step, max_distance + buffer_step, buffer_step):
    outer_buffer = lakedat['geometry'].buffer(distance)
    inner_buffer = lakedat['geometry'].buffer(distance - buffer_step)
    donut_buffer = outer_buffer.difference(inner_buffer)
    buffdist = str(distance) + 'to' + str(distance - buffer_step)
    i += 1
    ifile = str(i)
    print('buff ',i, ' of ',iterationsofbuff)

    # Replace lakebuff with the current donut buffer
    lakebuff['geometry'] = donut_buffer

    # filter by state:
    states = housepts.state.unique()

    print(states)
    num = 0
    for s in states:

        file_path = outpath + "/" + "houselakematch" + "_" + s + ifile + ".parquet"
        file_path = Path(file_path) 
        if file_path.is_file() and not overwrite:
            print('File exists')
            num += 1
        else:
            print('Calculating for ',s, ' ', buffdist)
            num += 1
            print(num, ' of ', len(states))
            housest = housepts[housepts['state']== s]
            # join housepts to lakes
            join = housest.sjoin(lakebuff, predicate="intersects")

            print("Number of houses matched within ", buffdist, '-', distance, "m of lakes:", len(join))
        
            # make a dataframe where house geometry is replaced with geometry of the house is near
            # first remove the pts geometry
            joinnogeom = join.drop('geometry', axis = 1)
            # keep only a few colums
            joinnogeom = joinnogeom[['attomid', 'propertyla', 'propertylo', 'index_right', 'lakeid', 'GNIS_NAM_1', 'COMID_1', 'GEOID10', 'state']]
            
            # merge the houses to the lake geometry 
            hhlakegeom = joinnogeom.merge(lakedat, how='left', on = 'lakeid')
            del joinnogeom

            # set indexes of the house data with pt geometry and lake geometry to the attomid
            hhlakegeom.set_index('attomid', inplace = True)
            join.set_index('attomid', inplace = True)

            print("length of house data: ", len(join[['propertyla']]))
            print("length of lake data: ",len(hhlakegeom[['propertyla']]))
            
            # now make the index based on row number
            hhlakegeom.reset_index(inplace=True)
            hhlakegeom.rename(columns={'index':'houseindex'}, inplace = True)
            join.reset_index(inplace=True)
            join.rename(columns={'index':'houseindex'}, inplace = True)

            # convert hhlakegeom to a geopanda
            print("Converting Hhlakegeom to a geopanda")
            hhlakegeom = gpd.GeoDataFrame(hhlakegeom, geometry = hhlakegeom["geometry"], crs = lakedat.crs)
            hhlakegeom = hhlakegeom.to_crs('ESRI:102008')

            # calculate distance between houses and lakes
            print("Calculating distances from houses to lakes")
            dist = join.distance(hhlakegeom, align=True)
            if len(join) != len(dist):
                print("Error! Number of distance calculations are not correct number.")
            
            #dist summary stats
            print(dist.describe())
            # add the distance to lake variable
            join['meters2lake'] = dist.astype('int')
            join['buffdist'] = buffdist
            print('Join columns: ', join.columns)

            print("removing unnecesary columns")
            # Remove unnecesary columns
            join = join[['attomid', 'propertyla', 'propertylo', 'buffdist','geometry','AREASQKM','meters2lake','GNIS_NAM_1', 'COMID_1', 'GEOID10', 'state']]

            join = join.to_wkt()

            # convert to dataframe and save
            joindf = pd.DataFrame(join)
            joindf.columns = map(str.lower, joindf.columns)
            outfile = outpath + "/" + "houselakematch" + "_" + s + ifile + ".parquet"
            print("Saving ", outfile)
            joindf.to_parquet(outfile, index=False)
            print("Done!")
            del joindf


##
# Merging the files from state and buffer matches
##
print('Merging files')

# Path to your folder containing the .parquet files
folder_path = "Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/output"

# Get a list of all .parquet files in the folder
all_parquet_files = glob.glob(f"{folder_path}/*.parquet")

# Filter files that have a number before the .parquet extension
pattern = re.compile(r'.*\d+\.parquet$')
numbered_parquet_files = [file for file in all_parquet_files if pattern.match(file)]

#combine the files
combinedf = pd.read_parquet(numbered_parquet_files[0])
num = 0
for f in numbered_parquet_files[1:]:
    num += 1
    print('Reading and combining ', num, ' of ', len(numbered_parquet_files))
    tempdf = pd.read_parquet(f)
    combinedf = pd.concat([combinedf,tempdf])

### drop duplicates
combinedf.drop_duplicates(subset=['attomid', 'gnis_nam_1', 'comid_1', 'year', 'week'], keep = 'last')

### saving
outpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch"
outpath = outpath + '/' + 'matchlakehouse_us' + '.parquet'
print("Saving ", outpath)
combinedf.to_parquet(outpath, index=False)
print('Done!')