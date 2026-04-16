import pandas as pd
import requests
import os
import pyarrow
import deweydatapy as ddp
from datetime import datetime, timedelta
from safegraph_py_functions import safegraph_py_functions as sgpy
import geopandas as gpd

## extract weekly visits pattern from list of poi  ##  

# date range - excluding last date month
startdate = '2021-01-01'
enddate = '2021-12-31'

overwritevisits=True

weeklypath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/weekly"

API_KEY = "0WwAdi5t.IQlcJ3JEN0p43BROjrcvTahnSJAG0d3mCc53HuL5wK0q3VbCdElRuITO"

PRODUCT_API_PATH = "https://app.deweydata.io/external-api/v3/products/50f21464-9d1b-4f44-89b5-f633ac31e64f/files"

lakepoi = pd.read_parquet(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\advan\poi_geom\clean\poilake_match_ny.parquet")

### Finds the next nearest monday from the start and end date
def find_nearest_monday(given_date):
    # Check the current day of the week (Monday is 0, Sunday is 6)
    weekday = given_date.weekday()
    
    # Calculate the offset to the nearest Monday
    if weekday == 0:
        nearest_monday = given_date  # It's already Monday
    else:
        nearest_monday = given_date + timedelta(days=(7 - weekday))  # Next Monday

    return nearest_monday.strftime('%Y-%m-%d')
startdate = find_nearest_monday(datetime.strptime(startdate, '%Y-%m-%d'))
enddate = find_nearest_monday(datetime.strptime(enddate, '%Y-%m-%d'))
###

### Creating a list of all weeks between start and end date
# Convert the start and end dates to datetime objects
start_date = datetime.strptime(startdate, '%Y-%m-%d')
end_date = datetime.strptime(enddate, '%Y-%m-%d')
# Create an empty list to store the dates
date_range = []
# Initialize the current date to the start date
current_date = start_date
# Loop until the current date is greater than the end date
while current_date <= end_date:
    date_range.append(current_date)
    # Move to the next week
    current_date += timedelta(weeks=1)
# Convert datetime objects to strings in the desired format
date_range = [date.strftime('%Y-%m-%d') for date in date_range]
###

### Function finds the date six days after any date
def six_days_later(original_date_str):
    # Convert the date string to a datetime object 
    original_date = datetime.strptime(original_date_str, '%Y-%m-%d')
    new_date = original_date + timedelta(6)
    return new_date.strftime('%Y-%m-%d')
###

# Download the data
weekcount = 0
for date in date_range:
    weekcount +=1
    print('Week ', weekcount, ' of ', len(date_range))
    end_date = six_days_later(date)

    files_df = ddp.get_file_list(API_KEY, PRODUCT_API_PATH, start_date = date, end_date = end_date)
    dwnld_list = files_df['download_link'].tolist()

    download_count = 0

    final = pd.DataFrame()

    path = weeklypath + '/' + 'lakevisits_ny_'+date+'.parquet'

    # check if downloaded weekly file exists
    if os.path.exists(path) and overwritevisits==False:
        print('lakevisits_'+date+'.parquet already exists in destination folder. Moving to next download')
        continue
    
    for link in dwnld_list:
        # The following line downloads the data
        data = pd.read_csv(link, compression='gzip', low_memory=False)
        data.columns = map(str.lower, data.columns)
        data = data[['placekey','date_range_start', 'date_range_end',
                    'raw_visit_counts', 'raw_visitor_counts', 'visits_by_day',
                    'visits_by_each_hour', 'poi_cbg', 'visitor_home_cbgs',
                    'visitor_home_aggregation', 'visitor_daytime_cbgs',
                    'visitor_country_of_origin', 'distance_from_home', 'median_dwell',
                    'bucketed_dwell_times', 'related_same_day_brand',
                    'related_same_week_brand', 'device_type',
                    'normalized_visits_by_state_scaling',
                    'normalized_visits_by_region_naics_visits',
                    'normalized_visits_by_region_naics_visitors',
                    'normalized_visits_by_total_visits',
                    'normalized_visits_by_total_visitors']]
        print("Merging weekly data to selected POI's.")
        data = data.merge(lakepoi, how= 'inner', on = 'placekey')
        data = data.dropna(subset=['visitor_home_cbgs'])
        if not data.empty:
            datavisits = sgpy.unpack_json(data, value_col_name='cgb_visitor_count',key_col_name='visitor_home_cbg')
            datavisits = datavisits.merge(data, how = 'left', left_index=True, right_index=True)
            final = pd.concat([final,datavisits], axis=0, ignore_index=True)
            download_count += 1
            print('Dates: ', date_range[0], '-', date_range[-1])
            print('Successfully downloaded file in '+date+ '. Downloaded ' + str(download_count)+' file in ' + str(len(dwnld_list)))
            continue
        download_count += 1
        print('No relevant POIs or enough visits in file '+str(download_count)+ ' of ' + str(len(dwnld_list))+', '+date)
    final.to_parquet(path)
