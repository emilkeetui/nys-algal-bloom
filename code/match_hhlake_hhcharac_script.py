# Lakehhpath is the dataset that has the distance from the house to a lake within a certain buff
# cleanhhpath is the dataset that has removed the outliers of the house data
# This merges the houses that were matched to the lakes with the filtered house data.
# lakeclean is the cleaned cyan lake data from lakeclean.py

import pandas as pd
import numpy as np
import pyarrow
from datetime import datetime
import geopandas as gpd

outpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch"

print('Loading data')
cleanhh = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/attom_yz2834/housing_filter.parquet")
lakehh = pd.read_parquet(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\Housing data\houselakematch\matchlakehouse_us.parquet")

print('cleanhh', cleanhh)
print('lakehh', lakehh)

print('Merging hh lake and hh filter')
mergehh = lakehh.merge(cleanhh, how='left', on = 'attomid')
print('mergehh', mergehh)

#rename geoid10
mergehh.rename(columns={'geoid10': 'blkgpid'}, inplace=True)

mergehh = mergehh[['attomid', 'propertyla', 'propertylo', 'buffdist','areasqkm', 'meters2lake', 'gnis_nam_1','comid_1', 'blkgpid','documentrecordingstatecode','yearbuilt','areabuilding','areagross', 'arealotacres', 'bathcount','bedroomscount', 'roomscount','storiescount', 'unitscount', 'saledate','saleamountcpiadjust']]

fl64 = ['areasqkm', 'meters2lake','yearbuilt','areabuilding','areagross', 'arealotacres', 'bathcount','bedroomscount', 'roomscount','storiescount', 'unitscount']

for c in fl64:
    mergehh[c] = mergehh[c].astype(np.float16)

cbg = gpd.read_file(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\census_data\census_cbg\nat_cbg.shp")
cbg = pd.DataFrame(cbg)
cbg['blkgpid'] = cbg.STATEFP10 + cbg.COUNTYFP10 + cbg.TRACTCE10 +cbg.BLKGRPCE10

cbg = cbg[['STATEFP10', 'COUNTYFP10', 'BLKGRPCE10', 'GEOID10', 'blkgpid']]
cbg.columns = map(str.lower, cbg.columns)

del cleanhh
del lakehh

print('Merging cbg and lake+filtered hh')
mergehh = mergehh.merge(cbg, how = 'left', on = 'blkgpid')
mergehh.columns = map(str.lower, mergehh.columns)
print('merge after cbg match', mergehh)

# make iso week and year variable
mergehh['month'] = mergehh['saledate'].dt.month

mergehh['saledate'] = mergehh['saledate'].map(lambda x: x.isoformat())

mergehh['week'] = mergehh['saledate'].map(lambda x: np.nan if x == 'NaT' else datetime.fromisoformat(x).isocalendar()[1])
mergehh['year'] = mergehh['saledate'].map(lambda x: np.nan if x == 'NaT' else datetime.fromisoformat(x).isocalendar()[0])

mergehh.dropna(subset=['week'], inplace=True)

mergehh.week = mergehh.week.astype(int)
mergehh.month = mergehh.month.astype(int)
mergehh.year = mergehh.year.astype(int)

# merging to clean lake
lake = pd.read_parquet(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\Algal bloom data\algal bloom data\cyan_us_weekly_csv\lakeclean.parquet")
mergehh = mergehh.merge(lake, how = 'left', on = ['gnis_nam_1','comid_1','year','week'])
print('merge after lake match', mergehh)

# state codes
statecodes = pd.read_csv(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\census_data\state-geocodes-v2020 - CODES14.csv")
statecodes.columns = map(str.lower, statecodes.columns) 
statecodes.rename(columns={'state (fips)':'statefp10','name':'statename', 'division':'stdivision'},inplace=True)
mergehh.statefp10 = mergehh.statefp10.astype(int)
mergehh = mergehh.merge(statecodes, how='left', left_on='statefp10', right_on='statefp10')
    
usoutpath = outpath + '/' + 'houselakematchtest.parquet'
print('Saving final file')
mergehh.to_parquet(usoutpath, index=False)

mergehh = mergehh[mergehh['documentrecordingstatecode'] == 'NY']
nyoutpath = outpath + '/' + 'houselakematchnytest.parquet'
print('Saving NY file')
mergehh.to_parquet(nyoutpath, index=False) 
