
def lakecyanclean(lakedatpath, outpath):
    '''
    The input is lakedatpath, which is the merged lakecyan parquet data 
    from extract2lake function in merging_lake_house_cyan.R module.
    Outpath is the folder to send the clean data.
    '''
    import pandas as pd
    import geopandas as gpd
    import shapely as shp
    import numpy as np

    lake = pd.read_parquet(lakedatpath)
    
    lake.columns = map(str.lower, lake.columns)

    lake[['week','year']] = lake[['week','year']].apply(lambda x: x.astype(int))
    
    # combine iso week and year into a single string
    lake['iso_year_week'] = lake['year'].astype(str) + '-W' + lake['week'].astype(str)

    # convert to datetime
    lake['date'] = pd.to_datetime(lake['iso_year_week'] + '-1', format='%Y-W%W-%w')

    # extract month
    lake['month'] = lake['date'].dt.month

    lake = lake.drop(['iso_year_week'], axis=1)

    lake['monthmax'] = lake.groupby(['gnis_nam_1', 'comid_1','year','month'])['max'].transform('max')

    # make last month hab value
    lake_month = lake.drop_duplicates(subset=['gnis_nam_1','comid_1','year','month'])
    lake_month = lake_month[['gnis_nam_1','comid_1','year','month','monthmax']]
    lake_month['date'] = pd.to_datetime(lake_month[['year','month']].assign(day=1))
    lake_month = lake_month.sort_values(by=['gnis_nam_1','date'])
    lake_month = lake_month.set_index('date')
    lake_month['monthmax_1lag'] = lake_month.groupby('gnis_nam_1')['monthmax'].shift(1)

    lake = lake.merge(lake_month, how = 'left', on = ['gnis_nam_1','comid_1','year','month', 'monthmax'])

    # make mean hab value in past x months
    lake_month = lake.drop_duplicates(subset=['gnis_nam_1','comid_1','year','month'])
    lake_month = lake_month[['gnis_nam_1','comid_1','year','month','monthmax','date']]
    lake_month = lake_month.sort_values(by=['gnis_nam_1','date'])
    lake_month = lake_month.set_index('date')
    # Group by 'gnis_nam_1' and calculate the rolling mean for the last 6 months 
    lake_month['mean_6monthmaxlag'] = lake_month.groupby('gnis_nam_1')['monthmax'].rolling(window=6,min_periods=2).mean().reset_index(level=0, drop=True)

    lake = lake.merge(lake_month, how = 'left', on = ['gnis_nam_1','comid_1','year','month', 'monthmax'])

    ls = ['max','monthmax','monthmax_1lag','mean_6monthmaxlag']
    for c in ls:
        lake[c] = lake[c].astype(np.float32)
        lake[f'pxblm_{c}'] = np.where(lake[c] > 0.0001, 1, 0) 

    outfile = outpath + '/' + 'lakeclean.parquet'
    lake.to_parquet(outfile, index=False)

    return lake


#lakecyanclean("Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_us_weekly_csv/lake_summary_wk_max_us.parquet","Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_us_weekly_csv")

def bloomvar():
    import numpy as np
    import pandas as pd

    lake = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_us_weekly_csv/lakeclean.parquet")
    ls = ['max','monthmax','monthmax_1lag','mean_6monthmaxlag']
    for c in ls:
        lake[c] = lake[c].astype(np.float32)
        lake[f'pxblm_{c}'] = np.where(lake[c] > 0.0001, 1, 0)
    lake.to_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_us_weekly_csv/lakeclean.parquet", index = False) 