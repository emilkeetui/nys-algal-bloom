import pandas as pd
import os
from datetime import datetime, timedelta
import numpy as np

# Directories
placesdirectory = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/poi_geom/clean/"
cbgdirectory = "Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbg/"
homepaneldirectory = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/homepanel"
visitdirectory = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/lake_visits"
outpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge"

overwrite = True

# Functions:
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

# cbg_cbsa files
files = os.listdir(cbgdirectory)
filtered_cbg_files = [file for file in files if file.startswith('cbg_cbsa_') and file.endswith('.parquet')]
#filtered_cbg_files = ['cbg_cbsa_45300.parquet']

# Homepanel files
files = os.listdir(homepaneldirectory + '/')
filtered_homepanel_files = [file for file in files if file.startswith('homepanel_cbsa_') and file.endswith('.parquet')]
#filtered_homepanel_files = ['homepanel_cbsa_45300.parquet']

homepanelcount = 0
for homepanel in filtered_homepanel_files:
    if overwrite == False and os.path.exists(outpath + '/' + 'rec_dd_merge_' + homepanel[15:20] + '.parquet'):
        homepanelcount += 1
        continue
    else:
        homepanelcount += 1
        homepaneltemp = pd.read_parquet(homepaneldirectory + '/' + homepanel, columns = ["year", "mon", "census_block_group", "number_devices_residing"])
        homepaneltemp['number_devices_residing'] = homepaneltemp['number_devices_residing'].astype('float32')
        homepaneltemp['year'] = homepaneltemp['year'].astype('int32')
        homepaneltemp['mon'] = homepaneltemp['mon'].astype('int32')
        print(homepaneltemp)
        homepaneltemp.rename(columns={'census_block_group': 'visitor_home_cbg'}, inplace=True)
        homepaneltemp = homepaneltemp[homepaneltemp['year'] <= 2022]
        cbgtemp = pd.DataFrame(homepaneltemp['visitor_home_cbg'].unique(), columns=['visitor_home_cbg'])
        print(f'line 50 {cbgtemp.shape}')

        # Match homepanel cbg to places
        # lake places
        placefiles = pd.read_parquet(placesdirectory + 'poilake_match_cbsa_' + homepanel[15:20] + '.parquet')
        placefiles = placefiles['placekey']
        homepaneltemp = homepaneltemp.merge(placefiles, how = "cross")

        print('before visit match', homepaneltemp.shape)

        # visit files
        files = os.listdir(visitdirectory + '/')
        filtered_visit_files = [file for file in files if file.startswith('lakevisits_cbsa_' + homepanel[15:20]) and file.endswith('.parquet')]

        visitcount = 0

        visittot = pd.DataFrame()
        for visitfile in filtered_visit_files:
            visitcount += 1
            print(f"merging visit {visitcount} of {len(filtered_visit_files)} \n CBSA {homepanelcount} of {len(filtered_homepanel_files)}")    
            visittemp = pd.read_parquet(visitdirectory + '/' + visitfile)
            visittemp.reset_index(inplace = True)
            visittemp['date_range_start'] = pd.to_datetime(visittemp['date_range_start'], format="%Y-%m-%d %H:%M:%S.%f")
            visittemp['year'] = visittemp['date_range_start'].dt.year
            visittemp['mon'] = visittemp['date_range_start'].dt.month
            
            visittemp['avg_visitor_visits'] = np.where(visittemp['raw_visitor_counts'] != 0,
                                                    visittemp['raw_visit_counts'] / visittemp['raw_visitor_counts'],
                                                    0
                                                    )

            visittemp = visittemp[['year','mon', 'visitor_home_cbg',
                                   'cgb_visitor_count', 'avg_visitor_visits', 'placekey',
                                   'synthetic', 'naics_code', 'loc_name']]
            
            visittemp = visittemp.drop_duplicates()

            visittemp['year'] = visittemp['year'].astype('int32')
            visittemp['mon'] = visittemp['mon'].astype('int32')
            visittemp['avg_visitor_visits'] = visittemp['avg_visitor_visits'].astype('int32')
            visittemp['cgb_visitor_count'] = visittemp['cgb_visitor_count'].astype('int32')

            visittemp = visittemp.merge(cbgtemp, how = 'inner', on = ['visitor_home_cbg'])
            if not visittemp.empty:
                visittot = pd.concat([visittot, visittemp], axis = 0, ignore_index = True)

        print(visittot)
        
        if not visittot.empty:
            visittot = visittot[visittot['year']<2023]
            visittot = visittot[visittot['year']>2018]
            homepaneltemp = homepaneltemp.merge(visittot, how = 'left')
            homepaneltemp.to_parquet(outpath + '/' + 'rec_dd_merge_' + homepanel[15:20] + '.parquet')
            print('after visit match', homepaneltemp.shape)


# Now add distance, gas prices, income, and cyan
cyanpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/poi_week_extract"
distpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/cbsa_data/rec_dd_data/cbg_dist2_poi"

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
gasprice['regular'] = gasprice['regular'].astype('float16')

cbsacount = 0
for cbsa in filtered_homepanel_files:
    cbsacount += 1
    print(f'{cbsacount} of {len(filtered_homepanel_files)}')

    tempcbsa = pd.read_parquet(outpath + '/' + 'rec_dd_merge_' + cbsa[15:20] + '.parquet')
    print(f'line 141 {tempcbsa.shape}')

    # this next conditional is to confirm there were visitors to at least one lake poi
    if {'cgb_visitor_count', 'avg_visitor_visits'}.issubset(tempcbsa.columns):
        for var in ['number_devices_residing', 'cgb_visitor_count', 'avg_visitor_visits']:
            tempcbsa[var] = tempcbsa[var].astype('float32')

        tempcbsa['num_obs'] = tempcbsa.groupby(['visitor_home_cbg', 'placekey', 'year', 'mon']).transform('size')
        print('before cyan',tempcbsa['num_obs'].max())

        # Has cyan been merged already?
        if {'cyan_mean_1000','cyan_mean_5000'}.issubset(tempcbsa.columns):
            for var in ['cyan_mean_1000','cyan_mean_5000']:
                tempcbsa[var] = tempcbsa[var].astype('float32')
            print('cyan already merged')
        else:
            print('merging cyan')
            # Cyan is at the week level, need to aggregate to the month level to match
            tempcbsacyan = pd.read_parquet(cyanpath + '/' + 'cbsa_poi_summary_wk_' + cbsa[15:20] + '.parquet')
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

        tempcbsa['num_obs'] = tempcbsa.groupby(['visitor_home_cbg', 'placekey', 'year', 'mon']).transform('size')
        print('before dist',tempcbsa['num_obs'].max())

        # Has distance to POI been merged already?
        dodist = True
        if {'cbgtime2poimin'}.issubset(tempcbsa.columns) and dodist == False:
            print('cbgtime2poimin exists')
            for var in ['cbgtime2poimin', 'cbgcentmeters2poicent']:
                tempcbsa[var] = tempcbsa[var].astype('int32')
        else:
            print('merge dist')
            #accuratedist2poi = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/tpa_cbg_poi_pairs.parquet")
            #accuratedist2poi = accuratedist2poi[['geoid10', 'placekey','distance','time']]
            #accuratedist2poi = accuratedist2poi.rename(columns={'geoid10': 'visitor_home_cbg'})
            #accuratedist2poi = accuratedist2poi.dropna(subset=['visitor_home_cbg', 'placekey', 'distance', 'time'])
            #print(accuratedist2poi[['visitor_home_cbg', 'placekey']].drop_duplicates().shape)
            #accuratedist2poi = accuratedist2poi.drop_duplicates()
            #print(accuratedist2poi.shape)
            #tempcbsa = tempcbsa.merge(accuratedist2poi, how = 'left',  on = ['visitor_home_cbg','placekey'])
            tempcbsa['num_obs'] = tempcbsa.groupby(['visitor_home_cbg', 'placekey', 'year', 'mon']).transform('size')
            print('after accuratedist2poi merge',tempcbsa['num_obs'].max())
            #tempcbsa['distanceno10k'] = np.where(tempcbsa['distance']>50,
            #                                     tempcbsa['distance'],
            #                                     np.nan)
            #tempcbsa['timeno10k'] = np.where(tempcbsa['distance']>50,
            #                                     tempcbsa['time'],
            #                                     np.nan)
            dist2poi = pd.read_parquet(distpath + '/' + 'cbgdist2poi_' + cbsa[15:20] + ".parquet")
            dist2poi = dist2poi[['geoid10', 'placekey', 'cbgcentmeters2poicent']]
            dist2poi = dist2poi.rename(columns={'geoid10': 'visitor_home_cbg'})
            dist2poi['cbgcentmeters2poicent'] = dist2poi['cbgcentmeters2poicent'].astype('int32')
            tempcbsa = tempcbsa.merge(dist2poi, how = 'left',  on = ['visitor_home_cbg','placekey'])
            tempcbsa['cbgtime2poimin'] = tempcbsa['cbgcentmeters2poicent']/1609.344
            tempcbsa['cbgtime2poimin'] = tempcbsa['cbgtime2poimin'].astype('int32')
            tempcbsa['cbgcentmeters2poicentno80k'] = np.where(tempcbsa['cbgcentmeters2poicent']>80000,
                                                              tempcbsa['cbgcentmeters2poicent'],
                                                              np.nan)
            tempcbsa['cbgtime2poiminno80k'] = tempcbsa['cbgcentmeters2poicentno80k']/1609.344
            del dist2poi

        tempcbsa['num_obs'] = tempcbsa.groupby(['visitor_home_cbg', 'placekey', 'year', 'mon']).transform('size')
        print('after dist',tempcbsa['num_obs'].max())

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
            tempcbsa['regular'] = tempcbsa['regular'].astype('float16')
        else:
            print('merging gas')
            tempcbsa = tempcbsa.merge(gasprice, how = 'left', on = ['year','mon','region'])
        
        #tc = 2*gas*dist + 2 * (1/3) * wage (hourly) * time (hours)
        tc = True
        if {'tc'}.issubset(tempcbsa.columns) and tc == False:
            print('tc already calculated')
        else:
            print('calculating cost')
            tempcbsa['tc_regular_crowfly'] = 2*tempcbsa['regular']*(tempcbsa['cbgcentmeters2poicent']/1609.344) + 2*(1/3)*(tempcbsa['cbgmedinc2019adj']/2080)*(tempcbsa['cbgtime2poimin']/60)
            tempcbsa['tc_regular_crowfly_no80k'] = 2*tempcbsa['regular']*(tempcbsa['cbgcentmeters2poicentno80k']/1609.344) + 2*(1/3)*(tempcbsa['cbgmedinc2019adj']/2080)*(tempcbsa['cbgtime2poiminno80k']/60)
            #tempcbsa['tc_regular_acc'] = 2*tempcbsa['regular']*(tempcbsa['distance']) + 2*(1/3)*(tempcbsa['cbgmedinc2019adj']/2080)*(tempcbsa['time'])
            #tempcbsa['tc_regular_acc_no10k'] = 2*tempcbsa['regular']*(tempcbsa['distanceno10k']) + 2*(1/3)*(tempcbsa['cbgmedinc2019adj']/2080)*(tempcbsa['timeno10k'])
            tempcbsa['tc_regular_crowfly'] = tempcbsa['tc_regular_crowfly'].astype('float32')

        #tempcbsa['total_visitors'] = tempcbsa.groupby(['visitor_home_cbg','year','mon'])['cgb_visitor_count'].transform('sum')
        #tempcbsa['total_visitors'] = tempcbsa['total_visitors'].astype('float32')

        # Randomize censored values
        # visitor share (replace 0 visits with 0.00001)
        tempcbsa['visit0or4'] = np.where((tempcbsa['cgb_visitor_count'].isna()) | (tempcbsa['cgb_visitor_count']==4),
                                         1,
                                         0)
        tempcbsa['visit0or4'] = tempcbsa['visit0or4'].astype('float32')
        for tc in ['tc_regular_crowfly', 'tc_regular_crowfly_no80k']:
            tempcbsa['cgb_visitor_count'] = tempcbsa['cgb_visitor_count'].replace(np.nan, 0.00001)
            #tempcbsa['cgb_visitor_count'] = tempcbsa['cgb_visitor_count'].astype('int')
            tempcbsa['cgb_visitor_count'] = tempcbsa['cgb_visitor_count'].apply(replace_cgb_visitor_count)
            tempcbsa[f'cgb_visitor_count_{tc}'] = np.where(tempcbsa[tc].isna(),
                                                     np.nan,
                                                     tempcbsa['cgb_visitor_count'])
            tempcbsa[f'cgb_visitor_count_{tc}'] = tempcbsa[f'cgb_visitor_count_{tc}'].astype('float32') 

            # censored
            #tempcbsa['cgb_visitor_count_cen'] = np.where((tempcbsa['cgb_visitor_count']<2),
            #                                 0.00001,
            #                                 tempcbsa['cgb_visitor_count'])
            #tempcbsa['cgb_visitor_count_cen'] = np.where((tempcbsa['cgb_visitor_count'] == 2) |
            #                                              (tempcbsa['cgb_visitor_count'] == 3),
            #                                              4,
            #                                              tempcbsa['cgb_visitor_count_cen'])

            # Make number of visits
            tempcbsa[f'cgb_visit_count_{tc}'] = np.where(tempcbsa['avg_visitor_visits'] > 0,
                                                tempcbsa[f'cgb_visitor_count_{tc}']*tempcbsa['avg_visitor_visits'],
                                                0.00001)

            tempcbsa[f'cgb_visit_count_{tc}'] = np.where(tempcbsa[f'cgb_visitor_count_{tc}'].isna(),
                                                         np.nan,
                                                         tempcbsa[f'cgb_visit_count_{tc}'])
            
            print(f'cgb_visit_count_{tc}', tempcbsa[f'cgb_visit_count_{tc}'])
            print(f'cgb_visitor_count_{tc}', tempcbsa[f'cgb_visitor_count_{tc}'])
            # Make total number of possible visits 
            # 10 is the number of choice occasions each month
            tempcbsa['tot_potential_visit'] = tempcbsa['number_devices_residing']*10

            # number outside good
            tempcbsa[f'num_outside_{tc}'] = tempcbsa['tot_potential_visit'] - tempcbsa.groupby(['visitor_home_cbg', 'year', 'mon'])[f'cgb_visit_count_{tc}'].transform('sum')
            #tempcbsa[f'visitor_outside_{tc}'] = tempcbsa['number_devices_residing'] - tempcbsa.groupby(['visitor_home_cbg', 'year', 'mon'])[f'cgb_visitor_count_{tc}'].transform('sum')
            #tempcbsa['visitor_outside_cen'] = tempcbsa['number_devices_residing'] - tempcbsa.groupby(['visitor_home_cbg', 'year', 'mon'])['cgb_visitor_count_cen'].transform('sum')
            #visit share
            tempcbsa[f'visit_share_{tc}'] = tempcbsa[f'cgb_visit_count_{tc}']/tempcbsa['tot_potential_visit']
            tempcbsa[f'outside_share_{tc}'] = tempcbsa[f'num_outside_{tc}']/tempcbsa['tot_potential_visit']
            #visitor share
            #tempcbsa['visitor_share'] = tempcbsa['cgb_visitor_count']/tempcbsa['tot_potential_visit']        
            #tempcbsa['outside_visitor_share'] = tempcbsa['visitor_outside']/tempcbsa['number_devices_residing']
            # visitor share censor
            #tempcbsa['visitor_share_cen'] = tempcbsa['cgb_visitor_count_cen']/tempcbsa['tot_potential_visit'] 
            #tempcbsa['outside_visitor_share_cen'] = tempcbsa['visitor_outside_cen']/tempcbsa['tot_potential_visit'] 

            # ln svisitor - ln ovisitor
            #tempcbsa['lnsminuslno_visitor_cen'] = np.log(tempcbsa['visitor_share_cen']/tempcbsa['outside_visitor_share_cen'])

            # ln svisitor - ln ovisitor
            #tempcbsa['lnsminuslno_visitor'] = np.log(tempcbsa['visitor_share']/tempcbsa['outside_visitor_share'])
    
            # ln s - ln o
            tempcbsa[f'lnsminuslno_{tc}'] = np.log(tempcbsa[f'visit_share_{tc}']/tempcbsa[f'outside_share_{tc}'])

            tempcbsa['num_obs'] = tempcbsa.groupby(['visitor_home_cbg', 'placekey', 'year', 'mon']).transform('size')
            print('after shares',tempcbsa['num_obs'].max())

        # clean up
        #tempcbsa['cgb_visit_count'] = tempcbsa['cgb_visit_count'].astype('float32')
        #tempcbsa['tot_potential_visit'] = tempcbsa['tot_potential_visit'].astype('float32')
        #tempcbsa['outside_share'] = tempcbsa['outside_share'].astype('float32')
        #tempcbsa['num_outside'] = tempcbsa['num_outside'].astype('float32')
        #tempcbsa['lnsminuslno'] = tempcbsa['lnsminuslno'].astype('float32')
        #tempcbsa['lnsminuslno_visitor'] = tempcbsa['lnsminuslno_visitor'].astype('float32')
        #tempcbsa['visitor_share'] = tempcbsa['visitor_share'].astype('float32')
        #tempcbsa['outside_visitor_share'] = tempcbsa['outside_visitor_share'].astype('float32')
        #tempcbsa['visitor_outside'] = tempcbsa['visitor_outside'].astype('float32')

        print(tempcbsa.columns)

        #save
        tempcbsa = tempcbsa[['year', 'mon', 'visitor_home_cbg',
       'number_devices_residing', 'placekey', 'synthetic', 'naics_code',
       'cyan_mean_1000', 'cyan_mean_5000',
       'cbgcentmeters2poicent', 'cbgtime2poimin', 'cbgmedinc2019adj',
       'tc_regular_crowfly', 'tc_regular_crowfly_no80k', 'visit0or4',
       'lnsminuslno_tc_regular_crowfly', 'lnsminuslno_tc_regular_crowfly_no80k']]
        tempcbsa.to_parquet(outpath + '/' + 'rec_dd_merge_' + cbsa[15:20] + '.parquet')
        print('tempcbsa',tempcbsa.shape)
    else:
        print('No visits to lake pois')
        continue

os.system("shutdown -l")
    

