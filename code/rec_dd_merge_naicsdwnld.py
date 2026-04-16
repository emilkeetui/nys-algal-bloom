import pandas as pd
import geopandas as gpd
import os
from datetime import datetime, timedelta
from safegraph_py_functions import safegraph_py_functions as sgpy
import numpy as np
import json

# Directories
placesdirectory = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/poi_geom/clean/"
cbgdirectory = "Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbg/"
homepaneldirectory = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/homepanel"
visitdirectory = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/lake_visits"
outpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge"
#outpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge_test"
distpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/cbsa_data/rec_dd_data/cbg_dist2_poi"
weatherpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/weather_shapefiles/FINAL_shapefiles"
# old weather path = "Z:\ek559\nys_algal_bloom\NYS algal bloom\advan\poi_geom\share_rouz\"

overwrite = True
makebase = False
replace_tc = True

### Functions:
def get_month_from_year_week(year, week):
    '''Function to determine the month from a year week combo'''
    # Get the Monday of the given ISO week
    date = datetime.strptime(f'{year}-W{week}-1', "%Y-W%W-%w")
    
    # Find the last day of the month
    last_day_of_month = (date.replace(day=1) + timedelta(days=32)).replace(day=1) - timedelta(days=1)
    
    # If Monday is within the last 3 days of the month, assign to next month
    if (last_day_of_month - date).days < 3:
        next_month_date = (date.replace(day=1) + timedelta(days=32)).replace(day=1)
        return next_month_date.month
    else:
        return date.month
    
# Function to replace values based on conditions
def replace_cgb_visitor_count(value):
    if value == 4:
        return np.random.choice([2, 3, 4])
    elif value == 0:
        return np.random.choice([0.00001, 1])
    elif np.isnan(value):
        return np.random.choice([0.00001, 1])
    else:
        return value
    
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

# cbg_cbsa files
files = os.listdir(cbgdirectory)
filtered_cbg_files = [file for file in files if file.startswith('cbg_cbsa_') and file.endswith('.parquet')]
# Homepanel files
files = os.listdir(homepaneldirectory + '/')
filtered_homepanel_files = [file for file in files if file.startswith('homepanel_cbsa_') and file.endswith('.parquet')]

# visit files
files = os.listdir(visitdirectory + '/')
filtered_visit_files = [file for file in files if file.startswith('advan') and file.endswith('.parquet')]

if makebase == True:
    homepanelcount = 0
    for homepanel in filtered_homepanel_files:
        if overwrite == False and os.path.exists(outpath + '/' + 'rec_dd_merge_' + homepanel[15:20] + '100mile' + '.parquet'):
            homepanelcount += 1
            continue
        else:
            homepanelcount += 1
            homepaneltemp = pd.read_parquet(homepaneldirectory + '/' + homepanel)
            homepaneltemp = homepaneltemp.drop(['iso_country_code', 'obs'], axis=1)
            homepaneltemp.rename(columns={'census_block_group': 'visitor_home_cbg'}, inplace=True)
            homepaneltemp = homepaneltemp[homepaneltemp['year'] <= 2022]
            #match to distance and keep if distance is less than 100 miles, isn't a national park, or synthetic site 
            dist2poi = pd.read_parquet(distpath + '/' + 'cbgdist2poi_' + homepanel[15:20] + ".parquet")
            dist2poi = dist2poi[~dist2poi['loc_name'].str.contains("National Park", na=False)]
            dist2poi = dist2poi[dist2poi['synthetic']=='False']
            dist2poi = dist2poi[['geoid10', 'placekey', 'naics_code', 'cbgcentmeters2poicent']]
            dist2poi = dist2poi.rename(columns={'geoid10': 'visitor_home_cbg'})
            dist2poi['cbgcentmeters2poicent'] = dist2poi['cbgcentmeters2poicent'].astype('int32')
            dist2poi['cbgtime2poimin'] = dist2poi['cbgcentmeters2poicent']/1609.344
            dist2poi = dist2poi[dist2poi['cbgtime2poimin']<=100]
            dist2poi.reset_index(inplace=True,drop=True)
            #shape of final dataframe
            homepaneltemp = homepaneltemp.merge(dist2poi, how = 'inner')
            finshape = homepaneltemp.shape
            cbgtemp = pd.DataFrame(homepaneltemp['visitor_home_cbg'].unique(), columns=['visitor_home_cbg'])
            uniqueplaces = homepaneltemp['placekey'].unique()

            visitcount = 0
            visittot = pd.DataFrame()
            # make a dataframe so every placekey receives an avg visit per visitor number not just places where someone visited from that cbg in that time period
            avg_visitor_visits_df = pd.DataFrame()
            for visitfile in filtered_visit_files:
                visitcount += 1
                print(f"merging visit {visitcount} of {len(filtered_visit_files)} \n CBSA {homepanelcount} of {len(filtered_homepanel_files)}")    
                visittemp = pd.read_parquet(visitdirectory + '/' + visitfile)
                visittemp = visittemp[visittemp['placekey'].isin(uniqueplaces)]                
                visittemp['avg_visitor_visits'] = (visittemp['raw_visit_counts'] / visittemp['raw_visitor_counts']).where(visittemp['raw_visitor_counts'].fillna(0) != 0,0)
                visittemp['date_range_start'] = pd.to_datetime(visittemp['date_range_start'], format="%Y-%m-%d %H:%M:%S.%f")
                visittemp['year'] = visittemp['date_range_start'].dt.year
                visittemp['mon'] = visittemp['date_range_start'].dt.month
                avg_visitor_visits_df = pd.concat([avg_visitor_visits_df, visittemp[['placekey','avg_visitor_visits','mon','year']]], axis = 0, ignore_index = True)
                if visittemp.empty or visittemp.visitor_home_cbgs.isna().all():
                    continue
                tempvisits = unpack_json(visittemp, value_col_name='cgb_visitor_count', key_col_name='visitor_home_cbg')
                # merges cbg level back to get poi data back in
                tempvisits = tempvisits.merge(visittemp, how = 'left', left_index=True, right_index=True)
                del visittemp
                tempvisits = tempvisits.drop(['visitor_home_cbgs'], axis=1)
                tempvisits.reset_index(inplace = True)

                tempvisits = tempvisits[['year', 'mon', 'visitor_home_cbg',
                                        'cgb_visitor_count', 'placekey', 
                                        'naics_code']]

                tempvisits = tempvisits.merge(cbgtemp, how = 'inner', on = ['visitor_home_cbg'])
                print('tempvisits')
                print(tempvisits)
                if not tempvisits.empty:
                    print('Visittot')
                    print(visittot)
                    visittot = pd.concat([visittot, tempvisits], axis = 0, ignore_index = True)
            
            if not visittot.empty:
                print('final shape should be ', finshape)
                print('homepaneltemp', homepaneltemp.shape)
                print('visittot', visittot.shape)
                homepaneltemp = homepaneltemp.merge(avg_visitor_visits_df, how='inner', on=['placekey','year','mon'])
                homepaneltemp = homepaneltemp.merge(visittot, how = 'left')
                print(homepaneltemp)
                print(homepaneltemp.columns)
                homepaneltemp.to_parquet(outpath + '/' + 'rec_dd_merge_' + homepanel[15:20] + '100mile' + '.parquet')

# Now add gas prices, income, and cyan
cyanpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/poi_week_extract"

# cbg median income in 2019 dollars
cbginc = pd.read_csv(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\census_data\census_cbg_demographics\ACSDT5Y2019.B19013_2025-05-16T141357\ACSDT5Y2019.B19013-Data.csv")
cbginc = cbginc.drop(cbginc.index[0])
cbginc['visitor_home_cbg'] = cbginc['GEO_ID'].str[9:]
cbginc['B19013_001E'] = cbginc['B19013_001E'].str.rstrip()
cbginc['B19013_001E'] = cbginc['B19013_001E'].str.replace('-', '')
cbginc['B19013_001E'] = cbginc['B19013_001E'].str.replace(',', '')
cbginc['B19013_001E'] = cbginc['B19013_001E'].str.replace('+', '')
cbginc['B19013_001E'] = cbginc['B19013_001E'].replace('', np.nan)
cbginc['cbgmedinc2019adj'] = cbginc['B19013_001E'].astype(float)
cbginc = cbginc[['visitor_home_cbg','cbgmedinc2019adj']]
cbginc['cbgmedinc2019adj'] = cbginc['cbgmedinc2019adj'].astype('float32')

# gas prices
gasprice = pd.read_parquet(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\gas_prices\aaa_gas_cost_final.parquet")
state_abbreviations = {'Alabama': 'AL', 'Alaska': 'AK', 'Arizona': 'AZ', 'Arkansas': 'AR', 'California': 'CA', 'Colorado': 'CO', 'Connecticut': 'CT', 
    'Delaware': 'DE', 'Florida': 'FL', 'Georgia': 'GA', 'Hawaii': 'HI', 'Idaho': 'ID', 'Illinois': 'IL', 'Indiana': 'IN', 'Iowa': 'IA', 
    'Kansas': 'KS', 'Kentucky': 'KY', 'Louisiana': 'LA', 'Maine': 'ME', 'Maryland': 'MD', 'Massachusetts': 'MA', 'Michigan': 'MI', 
    'Minnesota': 'MN', 'Mississippi': 'MS', 'Missouri': 'MO', 'Montana': 'MT', 'Nebraska': 'NE', 'Nevada': 'NV', 'New Hampshire': 'NH', 
    'New Jersey': 'NJ', 'New Mexico': 'NM', 'New York': 'NY', 'North Carolina': 'NC', 'North Dakota': 'ND', 'Ohio': 'OH', 'Oklahoma': 'OK', 
    'Oregon': 'OR', 'Pennsylvania': 'PA', 'Rhode Island': 'RI', 'South Carolina': 'SC', 'South Dakota': 'SD', 'Tennessee': 'TN', 'Texas': 'TX', 
    'Utah': 'UT', 'Vermont': 'VT', 'Virginia': 'VA', 'Washington': 'WA', 'West Virginia': 'WV', 'Wisconsin': 'WI', 'Wyoming': 'WY', 
    'District of Columbia': 'DC'}
gasprice['region'] = gasprice['state'].map(state_abbreviations)
gasprice = gasprice[['region', 'state', 'regular', 'mon', 'year']]

# CPI base jan 2019 dollars
cpi = pd.read_excel(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\cpi_bls\SeriesReport-20250520143329_4b1164.xlsx",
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

gasprice = gasprice.merge(cpi, how = 'left', on = ['year', 'mon'])
gasprice['regular'] = gasprice['regular']/gasprice['cpi']
gasprice = gasprice.drop(['state','cpi'], axis = 1)
gasprice['regular'] = gasprice['regular'].astype('float32')

# Homepanel files
files = os.listdir(outpath + '/')
filtered_homepanel_files = [file for file in files if file.startswith('rec_dd_merge_') and file.endswith('100mile.parquet')]

cbsacount = 0
for cbsa in filtered_homepanel_files:
    cbsacount += 1
    print(f'{cbsacount} of {len(filtered_homepanel_files)}')

    tempcbsa = pd.read_parquet(outpath + '/' + 'rec_dd_merge_' + cbsa[13:18] + '100mile.parquet')
    print(cbsa[13:18])
    print(f'line 233 {tempcbsa.shape}')
    print(f'line 234 {tempcbsa.columns}')

    if not {'year', 'mon', 'region', 'visitor_home_cbg', 'number_devices_residing',
       'placekey', 'naics_code', 'cbgcentmeters2poicent', 'cbgtime2poimin',
       'avg_visitor_visits', 'cgb_visitor_count'}.issubset(tempcbsa.columns):
        continue

    # this next conditional is to confirm there were visitors to at least one lake poi
    if {'cgb_visitor_count', 'avg_visitor_visits'}.issubset(tempcbsa.columns):
        for var in ['number_devices_residing', 'cgb_visitor_count', 'avg_visitor_visits']:
            tempcbsa[var] = tempcbsa[var].astype('float32')

        # Has cyan been merged already?
        if {'cyan_mean_1000','cyan_mean_5000'}.issubset(tempcbsa.columns):
            for var in ['cyan_mean_1000','cyan_mean_5000']:
                tempcbsa[var] = tempcbsa[var].astype('float32')
            print('cyan already merged')
        else:
            print('merging cyan')
            # Cyan is at the week level, need to aggregate to the month level to match
            tempcbsacyan = pd.read_parquet(cyanpath + '/' + 'cbsa_poi_summary_wk_' + cbsa[13:18] + '.parquet')
            tempcbsacyan['year'] = tempcbsacyan['year'].astype(int)
            tempcbsacyan['week'] = tempcbsacyan['week'].astype(int)
            # Apply the function to each row
            tempcbsacyan['mon'] = tempcbsacyan.apply(
                lambda row: get_month_from_year_week(row['year'], row['week']),
                axis=1
            )
            tempcbsacyan = tempcbsacyan.groupby(['placekey','year','mon'])[['cyan_mean_1000','cyan_mean_5000']].mean()
            tempcbsacyan.reset_index(inplace = True)
            for var in ['cyan_mean_1000','cyan_mean_5000']:
                tempcbsacyan[var] = tempcbsacyan[var].astype('float32')
            tempcbsa = tempcbsa.merge(tempcbsacyan, how = 'left',  on = ['year','mon','placekey'])
            del tempcbsacyan

        # income
        if {'cbgmedinc2019adj'}.issubset(tempcbsa.columns):
            print('income already merged')
            tempcbsa['cbgmedinc2019adj'] = tempcbsa['cbgmedinc2019adj'].astype('float32')
        else:
            print('merging income')
            tempcbsa = tempcbsa.merge(cbginc, how = 'left',  on = ['visitor_home_cbg'])

        # gas
        if {'regular'}.issubset(tempcbsa.columns):
            print('gas already merged')
            tempcbsa['regular'] = tempcbsa['regular'].astype('float32')
        else:
            print('merging gas')
            tempcbsa = tempcbsa.merge(gasprice, how = 'left', on = ['year','mon','region'])
        
        #tc = 2*gas*dist + 2 * (1/3) * wage (hourly) * time (hours)
        if {'tc_regular'}.issubset(tempcbsa.columns) and replace_tc == False:
            print('tc already calculated')
        else:
            print('calculating cost')
            tempcbsa['tc_regular'] = 2*tempcbsa['regular']*(tempcbsa['cbgcentmeters2poicent']/1609.344) + 2*(1/3)*(tempcbsa['cbgmedinc2019adj']/2080)*(tempcbsa['cbgtime2poimin']/60)
            tempcbsa['tc_regular'] = tempcbsa['tc_regular'].astype('float32')
            #tempcbsa['travel'] = 2*tempcbsa['regular']*(tempcbsa['cbgcentmeters2poicent']/1609.344)
            #tempcbsa['income'] = 2*(1/3)*(tempcbsa['cbgmedinc2019adj']/2080)*(tempcbsa['cbgtime2poimin']/60)

        #tempcbsa['total_visitors'] = tempcbsa.groupby(['visitor_home_cbg','year','mon'])['cgb_visitor_count'].transform('sum')
        #tempcbsa['total_visitors'] = tempcbsa['total_visitors'].astype('float32')

        # Randomize censored values
        # visitor share (replace 0 visits with 0.00001)
        tempcbsa['visit0or4'] = np.where((tempcbsa['cgb_visitor_count'].isna()) | (tempcbsa['cgb_visitor_count']==4),
                                         1,
                                         0)
        tempcbsa['visit0or4'] = tempcbsa['visit0or4'].astype('float32')
        tempcbsa['cgb_visitor_count'] = tempcbsa['cgb_visitor_count'].apply(replace_cgb_visitor_count)
        tempcbsa['cgb_visitor_count'] = tempcbsa['cgb_visitor_count'].astype('float32') 

        # Make number of visits
        tempcbsa['cgb_visit_count'] = np.where(tempcbsa['avg_visitor_visits']>0,
                                               tempcbsa['cgb_visitor_count']*tempcbsa['avg_visitor_visits'],
                                               0.00001)

        # Make total number of possible visits 
        # 10 is the number of choice occasions each month
        tempcbsa['tot_potential_visit'] = tempcbsa['number_devices_residing']*10

        #visit share
        # remove cbg-placekeys where visit_share is greater than 1
        tempcbsa['visit_share'] = tempcbsa['cgb_visit_count']/tempcbsa['tot_potential_visit']
        tempcbsa = tempcbsa[tempcbsa['visit_share'] <= 1]

        # number outside good
        tempcbsa['num_outside'] = tempcbsa['tot_potential_visit'] - tempcbsa.groupby(['visitor_home_cbg', 'year', 'mon'])['cgb_visit_count'].transform('sum')
        tempcbsa['num_outside'] = np.where(tempcbsa['num_outside']<0,
                                           0,
                                           tempcbsa['num_outside'])

        tempcbsa['outside_share'] = tempcbsa['num_outside']/tempcbsa['tot_potential_visit']

        # ln s - ln o
        #cbsa 78 has a log error
        tempcbsa = tempcbsa[tempcbsa['num_outside']>0]
        tempcbsa['lnsminuslno'] = np.log(tempcbsa['cgb_visit_count']/tempcbsa['num_outside'])

        # clean up
        tempcbsa['cgb_visit_count'] = tempcbsa['cgb_visit_count'].astype('float32')
        tempcbsa['tot_potential_visit'] = tempcbsa['tot_potential_visit'].astype('float32')
        tempcbsa['outside_share'] = tempcbsa['outside_share'].astype('float32')
        tempcbsa['num_outside'] = tempcbsa['num_outside'].astype('float32')
        tempcbsa['lnsminuslno'] = tempcbsa['lnsminuslno'].astype('float32')
        for col in ['cbgtime2poimin', 'travel', 'income', 'tot_potential_visit', 'regular']:
            if {col}.issubset(tempcbsa.columns):
                tempcbsa = tempcbsa.drop([col], axis=1)

        if os.path.exists(weatherpath + '/' + 'poilake_match_cbsa'+ cbsa[13:18] + '_2019_2023.shp'):
            print('merging weather')
            for oldvar in ['ppt_x', 'tmin_x', 'tmean_x', 'tmax_x', 'ppt_y',
                            'tmin_y', 'tmean_y', 'tmax_y','dayl', 'tmax', 'prcp']:
                if {oldvar}.issubset(tempcbsa.columns):
                    tempcbsa = tempcbsa.drop([oldvar], axis=1)
            
            if {'ppt', 'tmin', 'tmax'}.isdisjoint(tempcbsa.columns):
                tempweather = gpd.read_file(weatherpath + '/poilake_match_cbsa'+ cbsa[13:18] + '_2019_2023.shp',
                                            columns=['placekey','year','month','ppt','tmin','tmax'])
                tempweather = pd.DataFrame(tempweather, columns=['placekey','year','month','ppt','tmin','tmax'])
                tempweather = tempweather.rename(columns={'month': 'mon'})
                tempweather['ppt']=tempweather['ppt'].astype('float32')
                tempweather['tmin']=tempweather['tmin'].astype('float32')
                tempweather['tmax']=tempweather['tmax'].astype('float32')
                tempweather['mon']=tempweather['mon'].astype(int)
                tempweather['year']=tempweather['year'].astype(int)
                tempcbsa['mon']=tempcbsa['mon'].astype(int)
                tempcbsa['year']=tempcbsa['year'].astype(int)
                tempcbsa = tempcbsa.merge(tempweather, how = 'inner', on = ['year','mon','placekey'])

        #save
        print(cbsa[13:18])
        print(tempcbsa.columns)
        tempcbsa.to_parquet(outpath + '/' + 'rec_dd_merge_' + cbsa[13:18] + '100mile.parquet')
    else:
        print('No visits to lake pois')
        continue

os.system("shutdown -l")