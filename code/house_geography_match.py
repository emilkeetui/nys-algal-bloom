import pandas as pd
import geopandas as gpd
import numpy as np
from scipy import stats
import os

outpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/us/raw"
rawhouse = pd.read_parquet(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\attom_yz2834\housing_bind.parquet")
print(rawhouse.shape)

### Basic variable cleaning
rawhouse.columns = rawhouse.columns.str.lower()
rawhouse = rawhouse.drop(columns=['v1', 'x'])
rawhouse['saledate']= pd.to_datetime(rawhouse['recordingdate'])
rawhouse = rawhouse[rawhouse['saledate'] > pd.Timestamp('2017-12-31')]
rawhouse = rawhouse[rawhouse['propertylatitude'].notna() & rawhouse['propertylongitude'].notna()]
rawhouse['year'] = rawhouse['saledate'].dt.year
rawhouse['mon'] = rawhouse['saledate'].dt.month

### Rebase transferamount
### Deflate the sale price data
# CPI base jan 2019 dollars
cpi = pd.read_excel("Z:/ek559/nys_algal_bloom/NYS algal bloom/cpi_bls/SeriesReport-20250520143329_4b1164.xlsx",
                    skiprows=[0,8],
                    header = 9)
cpi = cpi.drop(['HALF1','HALF2'], axis = 1)
cpi.columns = map(str.lower, cpi.columns)
cpi = pd.melt(cpi, id_vars=['year'], value_vars=['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'])
cpi.rename(columns={'value':'cpi', 'variable':'month'}, inplace=True)
cpi.cpi = cpi.cpi/cpi.cpi.iloc[0]
month_mapping = {'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'jun': 6,
                 'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12
}
cpi['mon'] = cpi['month'].map(month_mapping)
cpi = cpi.drop('month', axis = 1)

rawhouse = rawhouse.merge(cpi, how = 'left', on = ['year', 'mon'])
rawhouse['transferamount'] = rawhouse['transferamount']/rawhouse['cpi']

### repeat sales

rawhouse.num_times_sold = rawhouse.groupby(['attomid']).agg({'attomid': 'count'})

### Removing outliers
rawhouse.yearbuilt = rawhouse.yearbuilt.astype('float32')
# less than 200 million
rawhouse = rawhouse[rawhouse['transferamount']<200000000]
rawhouse = rawhouse[rawhouse['transferamount']>1000] 
# at most 1 unit
rawhouse = rawhouse[rawhouse['unitscount'] <2]
# at most 7 stories
rawhouse = rawhouse[rawhouse['storiescount'] < 8]
# at most 32 bedrooms and bathrooms
rawhouse = rawhouse[rawhouse['bedroomscount'] < 33]
# at most 32 bathrooms
rawhouse = rawhouse[rawhouse['bathcount'] < 33]

rawhouse = rawhouse[rawhouse['roomscount'] < 80]

rawhouse = rawhouse[(rawhouse['saledate'].dt.year > rawhouse['yearbuilt']) | (rawhouse['yearbuilt'].isna())]
rawhouse = rawhouse.drop(['recordingdate', 'instrumentdate', 'cbsacode',
                          'msacode', 'censustract', 'censusblockgroup', 
                          'censusblock', 'legallotnumber1', 'converted_date'], axis = 1)

rawhouse.reset_index(inplace = True, drop = True)

## Remove outliers more than 3 zscore
for c in ['transferamount','roomscount','bedroomscount','bathcount','arealotacres','areabuilding','areagross','storiescount']:
    tempstat = rawhouse[c]
    tempstat = tempstat.describe()
    print(tempstat)
    #rawhouse.replace([np.inf, -np.inf], np.nan, inplace=True)
    #hsyr.dropna(inplace=True)
    #hsyr.reset_index(inplace=True, drop = True)
    threshold_z = 3
    z = np.abs(stats.zscore(rawhouse[c]))
    outlier_indices = np.where(z > threshold_z)[0]
    rawhouse.drop(outlier_indices, inplace = True)
    rawhouse.reset_index(inplace = True, drop = True)
    print('after drop')
    tempstat = rawhouse[c]
    tempstat = tempstat.describe().astype(int)
    print(tempstat)
    rawhouse[c] = rawhouse[c].astype('float32')

### Geospatial joins
# match house to cbg
rawhouse = gpd.GeoDataFrame(rawhouse, geometry=gpd.points_from_xy(rawhouse.propertylongitude, rawhouse.propertylatitude), crs="EPSG:4326")
cbg = gpd.read_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbg/nat_cbg.shp")
print("joining cbsa and cbg")
cbg = cbg.drop(['STATEFP10', 'COUNTYFP10',
       'TRACTCE10', 'BLKGRPCE10','NAMELSAD10', 'MTFCC10',
       'FUNCSTAT10', 'ALAND10', 'AWATER10', 'INTPTLAT10', 'INTPTLON10',
       'COUNTYFP', 'STATEFP'], axis = 1)
rawhouse = rawhouse.to_crs(cbg.crs)
rawhouse = rawhouse.sjoin(cbg, predicate = 'within')
rawhouse = rawhouse.drop('index_right', axis = 1)
print(f'line 33 {rawhouse.columns}')

# match house to cbsa
print("Matching cbsa")
cbsa = gpd.read_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbsa/nat_cbsa.shp")
cbsa = cbsa.drop(['GEOID', 'NAMELSAD', 'LSAD',
                          'MEMI', 'MTFCC', 'ALAND', 'AWATER',
                          'INTPTLAT', 'INTPTLON'], axis = 1)
rawhouse = rawhouse.sjoin(cbsa, predicate = 'within')
rawhouse.columns = rawhouse.columns.str.lower()
print(f'line 41 {rawhouse.columns}')
rawhouse = rawhouse.drop('index_right', axis = 1)

# Match house to cws service area boundaries (sab)
sab = gpd.read_file(r"Z:\ek559\sdwa_violations\CWS_Boundaries_Latest\EPA_CWS_V1\EPA_CWS_V1.shp")
sab.columns = sab.columns.str.lower()
sab = sab.drop(['state', 'primacy_ag', 'pop_cat_5',
       'population', 'service_co', 'service_ar', 'symbology_',
       'original_d', 'data_provi', 'boundary_m', 'method_bas', 'method_det',
       'system_typ', 'verificati', 'verifica_1', 'verifier_t', 'publisher_',
       'data_sourc', 'secondary_', 'secondary1', 'detailed_f', 'date_creat',
       'date_modif', 'verifica_2', 'shape__are', 'shape__len'], axis = 1)
rawhouse = rawhouse.to_crs(sab.crs)
rawhouse = rawhouse.sjoin(sab, predicate = 'within')
rawhouse = rawhouse.drop('index_right', axis = 1)
print(f'line 56 {rawhouse.columns}')

# Match house to huc
huc = gpd.read_file(r"Z:\ek559\sdwa_violations\WBD_HUC12_CONUS_pulled10262020\WBD_HUC12_CONUS_pulled10262020.shp")
huc = huc.rename(columns={'name': 'name_huc'})
huc = huc.drop(['objectid', 'tnmid', 'loaddate',
                'areaacres', 'areasqkm', 'states',
                'hutype', 'humod', 'tohuc', 'noncontrib',
                'noncontr_1'], axis = 1)
rawhouse = rawhouse.to_crs(huc.crs)
rawhouse = rawhouse.sjoin(huc, predicate = 'within')
rawhouse = rawhouse.drop(['index_right'], axis = 1)
print(f'line 68 {rawhouse.columns}')

# Match house to lakes
# 3km to be near a lake
print("Merging lakes")
lakepoly = "Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp"
lakedat = gpd.read_file(lakepoly)
rawhouse = rawhouse.to_crs(lakedat.crs)
lakebf = lakedat.buffer(3000)
lakedat = pd.DataFrame(lakedat)
lakedat['lakebuff3k'] = lakebf
lakedat = lakedat.drop(columns=['geometry','AREASQKM', 'FCODE'])
lakedat = gpd.GeoDataFrame(lakedat, geometry = lakedat.lakebuff3k, crs = rawhouse.crs)
rawhouse = rawhouse.sjoin(lakedat, predicate = 'within', how='left')
rawhouse = rawhouse.drop(['index_right'], axis = 1)
rawhouse['lakebuff3k'] = rawhouse['GNIS_NAM_1'].notna().astype(int)


# remove outliers within each cbsa and save
# all files in their own cbsa's
#cbsalist = rawhouse.cbsafp.unique()
#cbsacount = 0
#for cbsa in cbsalist:
#    cbsacount += 1
#    print(f'{cbsacount} of {len(cbsalist)}')
#    temphouse = rawhouse[rawhouse['cbsafp'] == cbsa]
#    temphouse.to_parquet(outpath + '/' + 'rawhouse_' + str(cbsa) + '.parquet')

tohuc = pd.read_parquet("Z:/ek559/water_instrument/huc12tohuc.parquet")
# tohuc is a variable showing which huc12 in huc12tohuc.parquet a huc12 flows into
tohuc['upstreamhuc12'] = tohuc.huc12
tohuc= tohuc[['upstreamhuc12', 'tohuc']]
tohuc['huc12'] = tohuc['tohuc']
tohuc= tohuc[['upstreamhuc12', 'huc12']]

rawhouse = rawhouse.merge(tohuc, how = 'left', on='huc12')

rawhouse = rawhouse[['attomid', 'transferamount', 'propertylatitude',
       'propertylongitude', 'week', 'year', 'saledate', 'mon', 'cpi', 'geometry',
       'geoid10', 'cbsafp', 'name', 'pwsid', 'pws_name', 'method',
       'huc12', 'name_huc','upstreamhuc12']]

rawhouse.transferamount = rawhouse['transferamount'].astype('int')

rawhouse.to_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/attom_yz2834/housing_cbghuccbsa.parquet")
print(rawhouse.shape)

# save each cbsa to unique file

#for c in ['transferamount','roomscount','bedroomscount','bathcount','arealotacres','areabuilding','areagross','storiescount']:
#    rawhouse[c] = rawhouse[c].astype('int')

cbsalist = rawhouse.cbsafp.unique()
cbsacount = 0
for cbsa in cbsalist:
    cbsacount += 1
    print(f'{cbsacount} of {len(cbsalist)}')
    temphouse = rawhouse[rawhouse['cbsafp'] == cbsa]
    temphouse.to_parquet(outpath + '/' + 'house_' + str(cbsa) + '.parquet')

# Automatically sign out
#os.system("shutdown -l")
