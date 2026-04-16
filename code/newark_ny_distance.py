import geopandas as gpd
import pandas as pd
import os

# file bases
cbgdirectory = "Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbg"
poidirectory = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/poi_geom/clean"
outpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/cbsa_data/rec_dd_data/cbg_dist2_poi"

# cbg's
files = os.listdir(cbgdirectory)

# Filter files that start with 'poilake_match_cbsa_' and end with '.parquet'
cbg_files = 'cbg_cbsa_35620.shp'

# read cbg, CSA, and lake shapefiles
print('Reading in shapefiles.')
cbg_path = cbgdirectory + '/' + cbg_files
cbg = gpd.read_file(cbg_path)
cbgcbsageoid = cbg_files[-9:-4]
poifile = poidirectory + "/poilake_match_cbsa" + cbgcbsageoid + ".shp"
poi = gpd.read_file(poifile)

# reporject to albers north american
print('Reprojecting shapefiles to Albers North American.')
cbg = cbg.to_crs('ESRI:102008')
poi = poi.to_crs('ESRI:102008')
cbgcrs = cbg.crs
poicrs = poi.crs

#cbg centroid
cbgcentroid = cbg.centroid
cbg['cbgcentroid'] = cbgcentroid
cbg = gpd.GeoDataFrame(cbg, geometry=cbg['cbgcentroid'], crs=cbg.crs)
cbg = cbg.drop(columns=['geometry'])
cbg['geometry'] = cbg['cbgcentroid']
cbg = cbg.to_crs("EPSG:4326")
cbg['lat_y'] = cbg['geometry'].y
cbg['lon_y'] = cbg['geometry'].x
cbg = cbg[['geoid10', 'lat_y', 'lon_y']]

#poi centroid
poicentroid = poi.centroid
poi['poicentroid'] = poicentroid
poi = gpd.GeoDataFrame(poi, geometry=poi['poicentroid'], crs=poi.crs)
poi = poi.drop(columns=['geometry', 'csafp', 'cbsafp', 'geoid',
                        'name', 'namelsad', 'lsad', 'memi',
                        'mtfcc', 'intptlat', 'intptlon'])
poi['geometry'] = poi['poicentroid']
poi = poi.to_crs("EPSG:4326")
poi['lat_x'] = poi['geometry'].y
poi['lon_x'] = poi['geometry'].x
poi = poi[['placekey', 'lat_x', 'lon_x']]

certprod = cbg.merge(poi, how = "cross")

certprod.to_csv("Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/newark_ny_cbg_poi_pairs.csv")