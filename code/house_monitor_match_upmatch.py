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
                                columns=['attomid', 'transferamount', 'propertylatitude',
                                         'propertylongitude', 'week', 'year', 'saledate', 
                                         'mon', 'cpi', 'geometry', 'geoid10', 'cbsafp', 
                                         'name', 'pwsid', 'pws_name', 'method', 'huc12', 'housebuff5000',
                                         'ResultMeasureValue', 'ResultMeasure.MeasureUnitCode'])
        for var in ['mon', 'year']:
            house[var] = house[var].astype('float32')
        # house buff5000 is the 5km variable made when joining houses to monitors
        house.to_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/us/clean/" + "house_" + c + ".parquet")
        continue
    if num_rows > 0:
        house = pd.read_parquet(cbsadirectory + "/" + "house_" + c + ".parquet", 
                                columns=['attomid', 'transferamount', 'propertylatitude',
                                         'propertylongitude', 'week', 'year', 'saledate', 
                                         'mon', 'cpi', 'geometry', 'geoid10', 'cbsafp', 
                                         'name', 'pwsid', 'pws_name', 'method', 'huc12',
                                         'upstreamhuc12'])
        for var in ['mon', 'year']:
            house[var] = house[var].astype('float32')
        # make a variable with the date a year before the sale
        house['saledate'] = house['saledate'].astype(str)
        house['saledate'] = house['saledate'].str[:7]
        house['saledate'] = pd.to_datetime(house['saledate'], format='%Y-%m')
        house['year_b4_sale'] = pd.to_datetime(house['saledate'], format='%Y-%m-%d')
        house['year_b4_sale'] = house['year_b4_sale'] - pd.DateOffset(years=1)
        # Make unique df of houses to match finuphuc to later
        finhouse = house[['attomid', 'transferamount', 'propertylatitude',
                          'propertylongitude', 'week', 'year', 'saledate', 
                          'mon', 'cpi', 'geometry', 'geoid10', 'cbsafp', 
                          'name', 'pwsid', 'pws_name', 'method', 'huc12',
                          'year_b4_sale']]
        finhouse = house.drop_duplicates(['attomid', 'transferamount', 'propertylatitude',
                                         'propertylongitude', 'week', 'year', 'saledate', 
                                         'mon', 'cpi', 'geometry', 'geoid10', 'cbsafp', 
                                         'name', 'pwsid', 'pws_name', 'method', 'huc12',
                                         'year_b4_sale'])
        # UPHUC
        # Finuphuc where the final uphuc data will go after looping through each uphuc-house
        finuphuc = pd.DataFrame()
        uphuc = house.upstreamhuc12.dropna().unique()
        count = 0
        for up in uphuc:
            count += 1
            print(f'uphuc {count} of {len(uphuc)}')
            if os.path.exists("Z:/ek559/water_instrument/huc_do_data/" + "huc_wq_data_n_" + up + "_do.parquet"):
                huc = pd.read_parquet("Z:/ek559/water_instrument/huc_do_data/" + "huc_wq_data_n_" + up + "_do.parquet")
                huc['ActivityStartDate'] = huc['ActivityStartDate'].astype(str)
                huc['ActivityStartDate'] = huc['ActivityStartDate'].str[:7]
                huc['ActivityStartDate'] = pd.to_datetime(huc['ActivityStartDate'], format='%Y-%m')
                huc = huc[huc['ActivityStartDate'] > '2018-01']
                huc = huc[huc['ResultMeasureValue'].apply(is_float)]
                if len(huc)>0:
                    huc['ResultMeasureValue'] = huc['ResultMeasureValue'].astype('float')                    
                    huc = huc.groupby([
                    'CharacteristicName',
                    'ResultMeasure.MeasureUnitCode',
                    'MonitoringLocationIdentifier',
                    'ActivityStartDate'
                    ])['ResultMeasureValue'].agg(
                    mean_ResultMeasureValue_up ='mean',
                    max_ResultMeasureValue_up ='max',
                    num_monitorreadings_up ='count'
                    ).reset_index()
                    huc.columns = ['CharacteristicName',
                                   'ResultMeasure.MeasureUnitCode',
                                   'MonitoringLocationIdentifier',
                                   'ActivityStartDate',
                                   'mean_ResultMeasureValue_up',
                                   'max_ResultMeasureValue_up',
                                   'num_monitorreadings_up']
                    huc['upstreamhuc12'] = up
                    # merge to house pts with that uphuc
                    # Each house may have multiple uphucs so we need to aggregate the data at the end of collecting and matching uphuc
                    temphouse = house[house['upstreamhuc12'] == up]
                    temphouse = temphouse.merge(huc, how = 'left', on = 'upstreamhuc12')
                    temphouse['activitywithinyear'] = np.where((temphouse['year_b4_sale'] < temphouse['ActivityStartDate']) & (temphouse['saledate'] > temphouse['ActivityStartDate']),
                                                             1,
                                                             0)
                    temphouse = temphouse[temphouse['activitywithinyear']==1]
                    temphouse.reset_index(inplace=True, drop=True)
                    # collapse by house and unit measurement code (all readings are DO so just collapse by unit code)
                    temphouse = temphouse.groupby(['attomid', 'transferamount', 'propertylatitude',
                                                 'propertylongitude', 'week', 'year', 'saledate',
                                                 'mon', 'cpi', 'geoid10', 'cbsafp', 'name', 'pwsid', 
                                                 'pws_name', 'method', 'huc12', 'ResultMeasure.MeasureUnitCode']).agg({'mean_ResultMeasureValue_up': 'mean',
                                                                                                                      'max_ResultMeasureValue_up': 'max',
                                                                                                                      'num_monitorreadings_up': 'sum'}).reset_index()
                    finuphuc = pd.concat([finuphuc, temphouse])
        # collapse all the uphuc data
        if len(finuphuc) > 0:
            finuphuc = finuphuc.groupby(['attomid', 'transferamount', 'propertylatitude',
                                         'propertylongitude', 'week', 'year', 'saledate',
                                         'mon', 'cpi', 'geoid10', 'cbsafp', 'name', 'pwsid', 
                                         'pws_name', 'method', 'huc12', 'ResultMeasure.MeasureUnitCode']).agg({'mean_ResultMeasureValue_up': 'mean',
                                                                                                               'max_ResultMeasureValue_up': 'max',
                                                                                                               'num_monitorreadings_up': 'sum'}).reset_index()
        print('finuphuc')
        print(finuphuc)
        print(finuphuc.columns)
        # HUC
        ### aggregate and match huc wq data
        ### Each house is in a unique huc so we can subset the data by house
        finhuc = pd.DataFrame()
        huchouse = finhouse.huc12.dropna().unique()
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
                    housepts = finhouse[finhouse['huc12']== i]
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
                    housepts['activitywithinyear'] = np.where((housepts['year_b4_sale'] < housepts['ActivityStartDate']) & (housepts['saledate'] > housepts['ActivityStartDate']),
                                                             1,
                                                             0)
                    housepts = housepts[housepts['activitywithinyear']==1]
                    housepts.reset_index(inplace=True,drop=True)
                    housepts = housepts.groupby(['attomid', 'transferamount', 'propertylatitude',
                                                 'propertylongitude', 'week', 'year', 'saledate', 'mon', 
                                                 'cpi', 'geoid10', 'cbsafp', 'name', 'pwsid', 'pws_name',
                                                 'method', 'huc12','housebuff5000', 'ResultMeasure.MeasureUnitCode']).agg({'mean_ResultMeasureValue': 'mean',
                                                                                                                           'max_ResultMeasureValue': 'max',
                                                                                                                           'num_monitorreadings': 'sum'}).reset_index()
                    if len(housepts) != 0:
                        housepts = pd.DataFrame(housepts)
                        finhuc = pd.concat([finhuc, housepts])
        print('finhuc')
        print(finhuc)
        print(finhuc.columns)
        if len(finhuc)>0 and len(finuphuc)>0:
            print('got to line 213')
            finhuc = finhuc.merge(finuphuc, how = 'left', on = ['attomid', 'transferamount', 'propertylatitude',
                                                                'propertylongitude', 'week', 'year', 'saledate', 'mon', 
                                                                'cpi', 'geoid10', 'cbsafp', 'name', 'pwsid', 'pws_name',
                                                                'method', 'huc12', 'ResultMeasure.MeasureUnitCode'])
            finhuc.to_parquet(cleanpath + "/" + "house_" + c + ".parquet")
        elif len(finhuc)>0 and len(finuphuc)==0:
            print('got to line 220')
            finhuc.to_parquet(cleanpath + "/" + "house_" + c + ".parquet")

# Automatically sign out
os.system("shutdown -l")