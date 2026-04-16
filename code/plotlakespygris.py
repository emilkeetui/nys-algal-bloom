import geopandas as gpd
import pandas as pd
from matplotlib import pyplot as plt
import pygris
from shapely import wkt
import matplotlib.patches as mpatches

# Nat Lake map
lakedat = gpd.read_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp")
lakedf = pd.DataFrame(lakedat)
lakedf.columns = map(str.lower, lakedf.columns)

house = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/matchlakehouse_us.parquet")
statesname = house.drop_duplicates(subset=['statename'])
statesname = statesname[['statename']]
statesname.loc[len(statesname)] = 'North Dakota'
statesname.loc[len(statesname)] = 'Maryland'
houselake = house.drop_duplicates(subset=['comid_1','gnis_nam_1'])
houselake = houselake[['comid_1','gnis_nam_1']]

matchedlakes = houselake.merge(lakedf, how='left', on = ['gnis_nam_1','comid_1'])

matchedlakes = gpd.GeoDataFrame(matchedlakes, geometry = matchedlakes["geometry"], crs = lakedat.crs)

# state boundaries
us = pygris.states(cb=True)
usdf = pd.DataFrame(us)
usdf['statename'] = usdf['NAME']
matchedstate = statesname.merge(usdf, how='left', on = ['statename'])
matchedstate = gpd.GeoDataFrame(matchedstate, geometry = matchedstate["geometry"], crs = us.crs)
matchedstate.to_crs(lakedat.crs, inplace = True)

# plotting
base = matchedstate.plot(color='white', edgecolor = 'black')
matchedlakes.plot(ax=base, color='blue', edgecolor='blue')
plt.title('Satellite Resolvable Lakes with at Least One House Sale within 40 km')
plt.savefig(r'Z:\ek559\nys_algal_bloom\NYS algal bloom\output\figures\natlakemap.png')

# Advan Poi and lakes

poi = pd.read_csv(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\advan\poi_geom\clean\poilake_match.csv")
cayuga = poi[poi['gnis_nam_1']=='Cayuga Lake']
cayugalakegpd = cayuga[['gnis_nam_1', 'lakegeom']].drop_duplicates()
cayugapoigpd = cayuga[['placekey', 'parent_placekey', 'naics_code', 'sub_category', 'location_name', 'advangeom']]

# plot lake and poi
cayugalakegpd['lakegeomwkt'] = cayugalakegpd['lakegeom'].apply(wkt.loads)
cwkt = gpd.GeoDataFrame(cayugalakegpd, geometry = cayugalakegpd["lakegeomwkt"], crs = 'ESRI:102008')
cayugapoigpd['advangeomwkt'] = cayugapoigpd['advangeom'].apply(wkt.loads)
cpoiwkt = gpd.GeoDataFrame(cayugapoigpd, geometry = cayugapoigpd["advangeomwkt"], crs = 'ESRI:102008')
cpoiwkt['sub_category'] = cpoiwkt['sub_category'].fillna(cpoiwkt['naics_code'])

cpoiwkt['category'] = cpoiwkt['sub_category']
cpoiwkt.loc[cpoiwkt['sub_category'] == 'Nature Parks and Other Similar Institutions', 'category'] = 'Nature Parks'
cpoiwkt.loc[cpoiwkt['sub_category'] == cpoiwkt.sub_category.iloc[1], 'category'] = 'Rec Campgrounds'
cpoiwkt.loc[cpoiwkt['sub_category'] == 'Hotels (except Casino Hotels) and Motels', 'category'] = 'Hotels and Motels'
cpoiwkt.loc[cpoiwkt['sub_category'] == 'Amusement and Theme Parks', 'category'] = 'Amusement/Theme Parks'
cpoiwkt.loc[cpoiwkt['sub_category'] == 'Fitness and Recreational Sports Centers', 'category'] = 'Fit/Rec Centers'

base = cpoiwkt.plot(column = 'category', categorical=True, cmap='Spectral', linewidth = 3, edgecolor='red')
cwkt.plot(ax = base, color = 'blue', edgecolor = 'blue')
plt.title('Cayuga Lake and POIs')
plt.savefig(r'Z:\ek559\nys_algal_bloom\NYS algal bloom\output\figures\cayugapoi.png', dpi=300)
