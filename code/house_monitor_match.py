import geopandas as gpd
import pandas as pd
import os
import numpy as np
import pyarrow.parquet as pq
import datetime

# Function to check if a string can be converted to float
def is_float(value):
    try:
        float(value)
        return True
    except (ValueError, TypeError):
        return False

overwrite = True
cbsadirectory = "Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/us/raw"
recdddirectory = "Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge"
cleanpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/us/clean"
recdd = os.listdir(recdddirectory)

# test
#cbsadirectory = "Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/us/raw_test"
#recdddirectory = "Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge_test"
#recdd = os.listdir(recdddirectory)

cbsacount = 0
for c in recdd:
    cbsacount += 1
    c = c[13:18]
    print(c)
    print(f'monitor match: cbsa {cbsacount} of {len(recdd)}')
    if os.path.exists(cleanpath + "/" + "house_" + c + ".parquet") and overwrite == False:
        continue
    if not os.path.exists(cbsadirectory + "/" + "house_" + c + ".parquet"):
        continue
    parquet_file = pq.ParquetFile(cbsadirectory + "/" + "house_" + c + ".parquet")
    num_rows = parquet_file.metadata.num_rows
    parquet_file.schema.names
    if num_rows > 0 and 'housebuff5000' in parquet_file.schema.names:
        house = pd.read_parquet(cbsadirectory + "/" + "house_" + c + ".parquet", 
                                columns=['transactionid', 'attomid', 'documenttypecode', 
                                        'transferamount', 'propertylatitude', 'propertylongitude',
                                        'yearbuilt', 'areabuilding', 'areagross', 'arealotacres',
                                        'bathcount', 'bedroomscount', 'roomscount', 'storiescount',
                                        'unitscount', 'year', 'saledate', 'mon', 'geoid10', 
                                        'cbsafp', 'name', 'pwsid', 'method', 'huc12', 'COMID_1', 
                                        'GNIS_NAM_1', 'lakebuff3k', 'housebuff5000', 'ActivityStartDate',
                                        'CharacteristicName', 'ResultMeasureValue', 'ResultMeasure.MeasureUnitCode',
                                        'MonitoringLocationIdentifier'])
        for var in ['bathcount', 'bedroomscount', 'roomscount', 'storiescount', 'unitscount', 'mon', 'year']:
            house[var] = house[var].astype('float16')
        # house buff5000 is the 5km variable made when joining houses to monitors
        house.to_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/us/clean/" + "house_" + c + ".parquet")
        continue
    if num_rows > 0:
        house = pd.read_parquet(cbsadirectory + "/" + "house_" + c + ".parquet", 
                                columns=['attomid', 'transferamount', 'propertylatitude',
                                         'propertylongitude', 'week', 'year', 'saledate', 
                                         'mon', 'cpi', 'geometry', 'geoid10', 'cbsafp', 
                                         'name', 'pwsid', 'pws_name', 'method', 'huc12',
                                         'name_huc','upstreamhuc12'])
        for var in ['unitscount', 'mon', 'year']:
            house[var] = house[var].astype('float32')
        fincbsa = pd.DataFrame()
        huchouse = house.huc12.unique()
        count = 0
        for i in huchouse:
            count += 1
            print(f'huc {count} of {len(huchouse)}')
            if os.path.exists("Z:/ek559/water_instrument/huc_do_data/" + "huc_wq_data_n_" + i + "_do.parquet"):
                huc = pd.read_parquet("Z:/ek559/water_instrument/huc_do_data/" + "huc_wq_data_n_" + i + "_do.parquet")
                huc['ActivityStartDate'] = huc['ActivityStartDate'].astype(str)
                huc['ActivityStartDate'] = huc['ActivityStartDate'].str[:7]
                huc['ActivityStartDate'] = pd.to_datetime(huc['ActivityStartDate'], format='%Y-%m')
                huc = huc[huc['ActivityStartDate'] > '2018-01']
                huc = huc[huc['ResultMeasureValue'].apply(is_float)]
                if len(huc)>0:
                    huc['ResultMeasureValue'] = huc['ResultMeasureValue'].astype('float')                    
                    huc_measurement = huc.groupby([
                    'CharacteristicName',
                    'ResultMeasure.MeasureUnitCode',
                    'MonitoringLocationIdentifier',
                    'ActivityStartDate'
                    ])['ResultMeasureValue'].agg(
                    mean_ResultMeasureValue ='mean',
                    max_ResultMeasureValue ='max',
                    num_monitorreadings ='count'
                    ).reset_index()
                    huc_measurement.columns = ['CharacteristicName',
                                            'ResultMeasure.MeasureUnitCode',
                                            'MonitoringLocationIdentifier',
                                            'ActivityStartDate',
                                            'mean_ResultMeasureValue',
                                            'max_ResultMeasureValue',
                                            'num_monitorreadings']
                    huc = huc[['MonitoringLocationLatitude','MonitoringLocationLongitude', 'MonitoringLocationIdentifier']]
                    huc = huc.drop_duplicates(subset=['MonitoringLocationLatitude','MonitoringLocationLongitude', 'MonitoringLocationIdentifier'])
                    huc.reset_index(inplace = True, drop = True)
                    housepts = house[house['huc12']== i]
                    housepts = gpd.GeoDataFrame(housepts, geometry=gpd.points_from_xy(housepts.propertylongitude, housepts.propertylatitude), crs="EPSG:4326")
                    housepts = housepts.to_crs('ESRI:102008')
                    housebuff5000 = housepts.buffer(5000)
                    housepts['housebuff5000'] = housebuff5000
                    housepts = pd.DataFrame(housepts)
                    housepts = housepts.drop('geometry', axis=1)
                    housepts = gpd.GeoDataFrame(housepts, geometry = housepts.housebuff5000, crs="ESRI:102008")
                    hucpts = gpd.GeoDataFrame(huc, geometry=gpd.points_from_xy(huc.MonitoringLocationLongitude, huc.MonitoringLocationLatitude), crs="EPSG:4326")
                    hucpts = hucpts.to_crs('ESRI:102008')
                    housepts = housepts.sjoin(hucpts, predicate = 'intersects')
                    housepts.housebuff5000 = 1
                    housepts = housepts.drop(['geometry', 'index_right'], axis=1)
                    housepts = housepts.merge(huc_measurement,
                                            on = ['MonitoringLocationIdentifier'],
                                            how = 'left')
                    housepts['saledate'] = housepts['saledate'].astype(str)
                    housepts['saledate'] = housepts['saledate'].str[:7]
                    housepts['saledate'] = pd.to_datetime(housepts['saledate'], format='%Y-%m')
                    housepts['year_b4_sale'] = pd.to_datetime(housepts['saledate'], format='%Y-%m-%d')
                    housepts['year_b4_sale'] = housepts['year_b4_sale'] - pd.DateOffset(years=1)
                    housepts['activitywithinyear'] = np.where((housepts['year_b4_sale'] < housepts['ActivityStartDate']) & (housepts['saledate'] > housepts['ActivityStartDate']),
                                                             1,
                                                             0)
                    housepts = housepts[housepts['activitywithinyear']==1]
                    housepts.reset_index(inplace=True,drop=True)
                    for var in ['GNIS_NAM_1','COMID_1','lakebuff3k']:
                        housepts[var] = housepts[var].astype(str)
                    housepts = housepts.groupby(['attomid', 'transferamount', 'propertylatitude',
                                                 'propertylongitude', 'week', 'year', 'saledate', 'mon', 'cpi', 
                                                 'geometry', 'geoid10', 'cbsafp', 'name', 'pwsid', 'pws_name',
                                                 'method', 'huc12', 'name_huc','upstreamhuc12', 'housebuff5000',
                                                 'CharacteristicName', 'ResultMeasure.MeasureUnitCode', 'activitywithinyear']).agg({'mean_ResultMeasureValue': 'mean',
                                                                                                                              'max_ResultMeasureValue': 'max'}).reset_index()
                    if len(housepts) != 0:
                        housepts = pd.DataFrame(housepts)
                        fincbsa = pd.concat([fincbsa, housepts])
        if len(fincbsa)>0:
            print(fincbsa[["attomid","year","mon","mean_ResultMeasureValue","max_ResultMeasureValue"]].head())
            fincbsa.to_parquet(cleanpath + "/" + "house_" + c + ".parquet")

# Automatically sign out
os.system("shutdown -l")
