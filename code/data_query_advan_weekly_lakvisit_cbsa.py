import pandas as pd
import requests
import os
import pyarrow
import deweydatapy as ddp
from datetime import datetime, timedelta
from safegraph_py_functions import safegraph_py_functions as sgpy
import calendar
import json

## extract monthly visits pattern from list of poi  ##  
### For AAEA limiting it to 100 cbsa's

### SGPY updated functions
def load_json_nan(df, json_col):
    def parse(x):
        try:
            # First parse removes outer quotes and escapes
            # Second parse converts to dict
            return json.loads(json.loads(x)) if isinstance(x, str) else {}
        except Exception:
            return {}
    return df[json_col].apply(parse)

def unpack_json(df, json_column='visitor_home_cbgs', index_name= None, key_col_name=None,
                         value_col_name=None):
    # these checks are a inefficent for multithreading, but it's not a big deal
    if key_col_name is None:
        key_col_name = json_column + '_key'
    if value_col_name is None:
        value_col_name = json_column + '_value'
    if (df.index.unique().shape[0] < df.shape[0]):
        raise ("ERROR -- non-unique index found")
    df = df.copy()
    df[json_column + '_dict'] = load_json_nan(df,json_column)
    all_sgpid_cbg_data = []  # each cbg data point will be one element in this list
    if index_name is None:
      for index, row in df.iterrows():
          this_sgpid_cbg_data = [{'orig_index': index, key_col_name: key, value_col_name: value} for key, value in
                                row[json_column + '_dict'].items()]
          all_sgpid_cbg_data = all_sgpid_cbg_data + this_sgpid_cbg_data
    else:
      for index, row in df.iterrows():
        temp = row[index_name]
        this_sgpid_cbg_data = [{'orig_index': index, index_name:temp, key_col_name: key, value_col_name: value} for key, value in
                               row[json_column + '_dict'].items()]
        all_sgpid_cbg_data = all_sgpid_cbg_data + this_sgpid_cbg_data
    
    all_sgpid_cbg_data = pd.DataFrame(all_sgpid_cbg_data)
    all_sgpid_cbg_data.set_index('orig_index', inplace=True)
    return all_sgpid_cbg_data

# date range - excluding last date month
startdate = '2019-01-01'
enddate = '2023-01-01'

overwritevisits=True

visitoutpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/lake_visits"

API_KEY = "akv1_JKNGSzCXYi47lcnVZ-dpSFxqaDJPJS9KbV7"

PRODUCT_API_PATH = "https://api.deweydata.io/api/v1/external/data/fldr_xxu3bvtwi7vneadoc"

### Collecting the CBSA POI directory list
cbsadirectory = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/poi_geom/clean"
files = os.listdir(cbsadirectory)
cbsa_list = [file for file in files if file.startswith('poilake_match_cbsa_') and file.endswith('.parquet')]
housecbsa = "Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/us/clean"
files = os.listdir(housecbsa)
files = [s[6:11] for s in files]
cbsa_list = [s for s in cbsa_list if s[19:24] in files]

### Create a list of the first of every month between a start and end date
# Convert the start and end dates to datetime objects
start_date = datetime.strptime(startdate, '%Y-%m-%d')
end_date = datetime.strptime(enddate, '%Y-%m-%d')
# Create an empty list to store the dates
date_range = []
# Initialize the current date to the start date
current_date = start_date.replace(day=1)
# Loop until the current date is greater than the end date
while current_date <= end_date:
    date_range.append(current_date)
    # Move to the first day of the next month
    if current_date.month == 12:
        current_date = current_date.replace(year=current_date.year + 1, month=1)
    else:
        current_date = current_date.replace(month=current_date.month + 1)
# Convert datetime objects to strings in the desired format
date_range = [date.strftime('%Y-%m-%d') for date in date_range]

# Download the data
monthcount = 0
for date in date_range:
    monthcount +=1
    ### End date of the month
    given_date = datetime.strptime(date, '%Y-%m-%d')
    # Find the last day of the month
    last_day = calendar.monthrange(given_date.year, given_date.month)[1]
    # Create a new date object for the last day of the month
    enddate = given_date.replace(day=last_day)
    enddate = enddate.strftime('%Y-%m-%d')
    print(date, enddate)
                             
    files_df = ddp.get_file_list(API_KEY, PRODUCT_API_PATH, start_date = date, end_date = date, print_info = False)
    dwnld_list = files_df['download_link'].tolist()

    download_count = 0

    for link in dwnld_list:
        download_count += 1
        # The following line downloads the data
        data = pd.read_csv(link, compression='gzip', low_memory=False)
        data.columns = map(str.lower, data.columns)
        data = data[['placekey','date_range_start', 'date_range_end',
                    'raw_visit_counts', 'raw_visitor_counts',
                    'poi_cbg', 'visitor_home_cbgs',
                    'visitor_home_aggregation']]
        print("Merging weekly data to selected POI's.")

        cbsa_count = 0
        for cbsa in cbsa_list:
            cbsa_count += 1
            print(f"Month {monthcount} of {len(date_range)}")
            print(f"Dwnld file {download_count} of {len(dwnld_list)}")
            print(f"CBSA {cbsa_count} of {len(cbsa_list)}")
            path = visitoutpath + '/' + 'lakevisits_cbsa_' + cbsa[-13:-8] + date + '.parquet'
            cbsa_poi = pd.read_parquet(cbsadirectory + "/" + cbsa)
            cbsa_poi = cbsa_poi.drop_duplicates(subset=['placekey','region','parent_pla','synthetic','naics_code','sub_catego','loc_name'])
            cbsa_poi = cbsa_poi[['placekey','region','parent_pla','synthetic','naics_code','sub_catego','loc_name']]
            tempdata = data.merge(cbsa_poi, how= 'inner', on = 'placekey')
            tempdata = tempdata.dropna(subset=['visitor_home_cbgs'])
            if not tempdata.empty:
                # unpacks into a cbg level df with cbg and visits but no poi

                tempvisits = unpack_json(tempdata, value_col_name='cgb_visitor_count', key_col_name='visitor_home_cbg')
                # merges cbg level back to get poi data back in
                tempvisits = tempvisits.merge(tempdata, how = 'left', left_index=True, right_index=True)
                # check if cbsa-data parquet already exists
                if os.path.exists(path):
                    final = pd.read_parquet(path)
                    tempvisits.drop(['visitor_home_cbgs'], axis=1)
                    final = pd.concat([final,tempvisits], axis=0, ignore_index=True)
                    final.drop_duplicates(inplace=True)
                    final.to_parquet(path)
                else:
                    tempvisits.to_parquet(path)

os.system("shutdown -l")