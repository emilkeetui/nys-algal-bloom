import pandas as pd
import os
import glob
from datetime import datetime

# Specify the directory path
lake_path = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/weekly"

# Use glob to find all files that start with 'ky'
lake_files = glob.glob(os.path.join(lake_path, 'lakevisits_ny_2021*.parquet'))

# Print the list of files

finallake = pd.DataFrame()
for file in lake_files:
    print(file)
    lakecbg = pd.read_parquet(file)
    print(lakecbg.head())
    print(lakecbg.columns)
    print('Collapsing')
    lakecbg = lakecbg.groupby(['visitor_home_cbg', 'gnis_nam_1', 'comid_1']).agg({'cgb_visitor_count': 'sum', 'date_range_start': 'max', 'date_range_end': 'max'})
    lakecbg = lakecbg.reset_index()
    lakecbg['date_object'] = lakecbg['date_range_start'].apply(datetime.fromisoformat)
    # Function to extract week number
    def extract_week_number(timestamp):
        return timestamp.isocalendar().week

    # Apply the function to the timestamp column and create a new column for week number
    lakecbg['week'] = lakecbg['date_object'].apply(extract_week_number)
    print(lakecbg.iloc[0,-1])
    # Function to extract year number
    def extract_year_number(timestamp):
        return timestamp.isocalendar().year
    lakecbg['year'] = lakecbg['date_object'].apply(extract_year_number)
    print(lakecbg.iloc[0,-1])
    def extract_month_number(timestamp):
        return timestamp.month
    lakecbg['month'] = lakecbg['date_object'].apply(extract_month_number)
    
    lakecbg.rename(columns={'cgb_visitor_count': 'lake_visit_count'}, inplace=True)
    print(lakecbg)
    finallake = pd.concat([finallake,lakecbg], axis=0, ignore_index=True)
    print('Shape of final df')
    print(finallake.shape)

# merge cyan
lakecyan = pd.read_parquet(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\Algal bloom data\algal bloom data\cyan_ny_weekly_csv\lake_summary_wk_ny.parquet")
lakecyan.columns = map(str.lower, lakecyan.columns)
lakecyan['year'] = lakecyan['year'].astype(int)
lakecyan['week'] = lakecyan['week'].astype(int)
mergelake = finallake.merge(lakecyan, how='left', on = ['gnis_nam_1','comid_1','year','week'])

print('Saving final file')
finallake.to_parquet(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\advan\mergedlake\lakevisits2021.parquet")








