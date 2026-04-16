import pandas as pd
import geopandas as gpd
import os
from matplotlib import pyplot as plt
from matplotlib.colors import BoundaryNorm
from matplotlib.colors import TwoSlopeNorm
import pygris
import numpy as np
from importlib import reload

cbsa = gpd.read_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbsa/nat_cbsa.shp")
syracuse_cbsa = cbsa[cbsa['NAME']=="Syracuse, NY"]
syracuse_cbsa = syracuse_cbsa.to_crs('ESRI:102008')
poi = gpd.read_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/poi_geom/clean/poilake_match_cbsa45060.shp")
poi = poi.to_crs('ESRI:102008')
base = syracuse_cbsa.plot(color='white', edgecolor = 'black')
poi.plot(ax=base, color='white', edgecolor='red')

buff = syracuse_cbsa.buffer(160934)
syracuse_cbsa_buff = pd.DataFrame(syracuse_cbsa)
syracuse_cbsa_buff = syracuse_cbsa_buff['GEOID']
syracuse_cbsa_buff['geometry'] = buff
syracuse_cbsa_buff = gpd.GeoDataFrame(syracuse_cbsa_buff, geometry=syracuse_cbsa_buff['geometry'], crs='ESRI:102008')

syracuse_cbg = gpd.read_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbg/cbg_cbsa_45060.shp")
syracuse_cbg = syracuse_cbg.to_crs('ESRI:102008')
syracuse_cbg = syracuse_cbg[syracuse_cbg['geoid10'] == '360670169012']
buff = syracuse_cbg.buffer(160934)
syracuse_cbg_buff = pd.DataFrame(syracuse_cbg)
syracuse_cbg_buff = syracuse_cbg_buff['geoid']
syracuse_cbg_buff['geometry'] = buff
syracuse_cbg_buff = gpd.GeoDataFrame(syracuse_cbg_buff, geometry=syracuse_cbg_buff['geometry'], crs='ESRI:102008')

lake = gpd.read_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp")
lake = lake.to_crs('ESRI:102008')
lake = lake.sjoin(syracuse_cbg_buff, how='inner', predicate='intersects')

house = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/matchlakehouse_us.parquet")
house = house[house['attomid'] == 2491541]
house = house[['attomid', 'propertylo', 'propertyla', 'geoid10']]
house = house.drop_duplicates()
house = gpd.GeoDataFrame(house, geometry=gpd.points_from_xy(house.propertylo, house.propertyla), crs="EPSG:4326")
house = house.to_crs('ESRI:102008')

# plot
base = syracuse_cbsa_buff.plot(color='white', edgecolor = 'black')
syracuse_cbsa.plot(ax=base, color='white', edgecolor='red')
syracuse_cbg.plot(ax=base, color='green', linewidths=3, edgecolor='green')
lake.plot(ax=base, color='blue', edgecolor='blue')
plt.title('Satellite Resolvable Lakes with at Least One House Sale within 40 km')

world.plot(ax=ax)
world.apply(lambda x: ax.annotate(text=x['iso_a3'], xy=x.geometry.centroid.coords[0], ha='center'), axis=1)

# Plot base layers
base = syracuse_cbsa_buff.plot(color='white', edgecolor='black', legend=True)
syracuse_cbsa.plot(ax=base, color='white', edgecolor='red')

# Annotate each geometry with a label
for idx, row in syracuse_cbsa.iterrows():
    centroid = row.geometry.centroid
    base.annotate(text='cbsa', xy=(centroid.x, centroid.y), ha='center', fontsize=8, color='blue')

bounds = syracuse_cbsa_buff.total_bounds  # [minx, miny, maxx, maxy]
x1 = (bounds[0] + bounds[2])
y1 = (bounds[1] + bounds[3])



bounds = syracuse_cbsa.total_bounds  # [minx, miny, maxx, maxy]
x2 = (bounds[0] + bounds[2]) / 2
y2 = (bounds[1] + bounds[3]) / 2

bounds = syracuse_cbg.total_bounds  # [minx, miny, maxx, maxy]
x3 = (bounds[0] + bounds[2]) / 2
y3 = (bounds[1] + bounds[3]) / 2

bounds = lake.total_bounds  # [minx, miny, maxx, maxy]
x4 = (bounds[0] + bounds[2]) / 2
y4 = (bounds[1] + bounds[3]) / 2

base = syracuse_cbsa_buff.plot(color='white', edgecolor='black')
syracuse_cbsa.plot(ax=base, color='white', edgecolor='red')
syracuse_cbg.plot(ax=base, color='green', linewidth=3, edgecolor='green')
lake.plot(ax=base, color='blue', edgecolor='blue')

# Add title
plt.title('Example CBG Lake Recreation Area Syracuse-Auburn, NY')

# Add layer labels using fixed coordinates (adjust as needed)
xmin, xmax = syracuse_cbsa_buff.get_xlim()
ymin, ymax = syracuse_cbsa_buff.get_ylim()

# Define top-right corner position with padding
x_text = xmax - (xmax - xmin) * 0.02  # 2% from right edge
y_start = ymax - (ymax - ymin) * 0.10 

base.annotate('CBG 100 mile boundary', xy=(x_text, y_start), ha='right', fontsize=10, color='black')
base.annotate('CBSA', xy=(x2, y2), fontsize=10, color='black')
base.annotate('CBG', xy=(x3, y3), fontsize=10, color='black')

plt.show()