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
cbg_files = 'cbg_cbsa_45300.shp'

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

def len_latlon(df, add):
    for i in ['lat', 'lon']:
        df[f'{i}_{add}_len'] = df[f'{i}_{add}'].astype(str).str.len()
        
len_latlon(poi, 'x')
len_latlon(cbg, 'y')

def maxmin_latlon(df, add):
    for i in ['lat','lon']:
        print(f'Max {i}_{add}_len', df[f'{i}_{add}_len'].max())
        print(f'Min {i}_{add}_len', df[f'{i}_{add}_len'].min())

maxmin_latlon(poi, 'x')
maxmin_latlon(cbg, 'y')

def latlon_round(df, add, dec):
    for i in ['lat', 'lon']:
        df[f'{i}_{add}'] = df[f'{i}_{add}'].round(dec)
        df[f'{i}_{add}'] = df[f'{i}_{add}'].astype(str)

latlon_round(poi, 'x', 11)
latlon_round(cbg, 'y', 11)

# make cartesian product of poi's and cbg's
certprod = cbg.merge(poi, how = "cross")

# merge yongjie's distance table to the certprod

distancetime = pd.read_excel("Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/tpa_cbg_poi_pairs.xlsx", sheet_name='Sheet1')
def latlon_round_pair(df, dec):
    for i in ['lat', 'lon']:
        for j in ['x', 'y']:
            df[f'{i}_{j}'] = df[f'{i}_{j}'].round(dec)
            df[f'{i}_{j}'] = df[f'{i}_{j}'].astype(str)

latlon_round_pair(distancetime, 11)

certprod = certprod.merge(distancetime, how='left', on=['lat_y', 'lat_x', 'lon_y', 'lon_x'])

numobs = certprod.groupby('geoid10')['geoid10'].count()

print(numobs.max())
print(numobs.min())

certprod.to_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/tpa_cbg_poi_pairs.parquet")