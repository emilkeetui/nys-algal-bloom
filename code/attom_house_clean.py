
import pandas as pd
from scipy import stats
import numpy as np
import pyarrow
import geopandas as gpd

def housingshort():
    # first run the filter attom function to get housing_filter.parquet
    import pandas as pd
    import geopandas as gpd
    import shapely as shp

    # raw house data
    print('Loading housing bind')
    hsyr = pd.read_parquet(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\attom_yz2834\housing_filter.parquet")

    hsyr = hsyr[['attomid','documentrecordingstatecode','propertylatitude', 'propertylongitude', 'recordingdate']]

    hsyr.rename(columns={'documentrecordingstatecode':'state'}, inplace=True)

    hsyr = hsyr.drop_duplicates(subset=['attomid'])

    hsyr['saledate']=pd.to_datetime(hsyr['recordingdate'])

    hsyr = hsyr[hsyr['saledate']>='2017-01-01']

    # intersect hh with cbg to get the cbg id
    print('Loading CBG')
    cbg = gpd.read_file(r"Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbg/nat_cbg.shp")
    cbg = cbg[['GEOID10','geometry']]

    # ny
    hsyrny = hsyr[hsyr['state']=='NY']
    hsyrny = hsyrny[['attomid','propertylatitude','propertylongitude','state']]
    print('Converting NY df to geodata')
    hsyrny = gpd.GeoDataFrame(hsyrny, geometry=gpd.points_from_xy(hsyrny.propertylongitude, hsyrny.propertylatitude), crs="EPSG:4326")
    hsyrny = hsyrny.to_crs(cbg.crs)
    print('Intesecting house with CBG')
    hsyrny = hsyrny.sjoin(cbg, predicate="intersects")
    print('Saving NY shapefile')
    print(hsyrny.columns)
    hsyrny = hsyrny[['attomid','propertylatitude','propertylongitude','geometry','GEOID10','state']]
    hsyrny.to_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/Data/housing_short_unique_ny.shp")
    print(hsyrny.head())

    # us
    hsyr = hsyr[['attomid','propertylatitude','propertylongitude','state']]
    print('Converting US df to geodata')
    hsyr = gpd.GeoDataFrame(hsyr, geometry=gpd.points_from_xy(hsyr.propertylongitude, hsyr.propertylatitude), crs="EPSG:4326")
    hsyr = hsyr.to_crs(cbg.crs)
    print('Intesecting house with CBG')
    hsyr = hsyr.sjoin(cbg, predicate="intersects")
    print('Saving US data')
    hsyr = hsyr[['attomid','propertylatitude','propertylongitude','geometry','GEOID10','state']]
    hsyr.to_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/Data/housing_short_unique_us.shp")
    print(hsyr.head())


def inflationdeflator():
    import pandas as pd
    from scipy import stats
    import numpy as np
    '''
    Inflation deflator data
    '''

    print('Loading CPI raw')
    cpi = pd.read_csv(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\cpi_bls\SeriesReport-20241025175559_d097dc - BLS Data Series.csv")
    #convert from wide to long
    cpi.columns = map(str.lower, cpi.columns)
    cpi.drop(['half1','half2'], axis=1, inplace=True)

    cpi = pd.melt(cpi, id_vars=['year'], value_vars=['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'])
    cpi.rename(columns={'value':'cpi', 'variable':'month'}, inplace=True)
    cpi.year = cpi.year.astype('string')
    cpi['date'] = cpi.month + ' ' + cpi.year
    cpi['cpidate'] = pd.to_datetime(cpi['date'], format='%b %Y')
    cpi.drop(['year','month','date'], axis=1, inplace=True)
    cpi['month'] = cpi['cpidate'].dt.month
    cpi['year'] = cpi['cpidate'].dt.year
    print('Done cleaning CPI raw')

    cpi = cpi.sort_values(by='cpidate')
    cpi = cpi.reset_index(drop=True)

    # rebasing CPI
    print('Making relative value')
    cpi['relativevalue'] = np.nan
    cpi.loc[0, 'relativevalue'] = 1
    for x in range(1, len(cpi.relativevalue)):
        cpi.loc[x,'relativevalue']=cpi.loc[x,'cpi']/cpi.loc[x-1,'cpi']

    print('Rebasing')
    cpi['rebase'] = np.nan
    cpi.loc[0,'rebase'] = 100
    for x in range(1, len(cpi.rebase)):
        cpi.loc[x,'rebase']=cpi.loc[x-1,'rebase']*cpi.loc[x,'relativevalue']

    cpi.to_csv(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\cpi_bls\cpi_201723_base201701.csv")
    return cpi


def filterattom(zscore, returndf = False):
    '''
    Filtering attom data to remove outliers and deflate the price data
    zscore is the zscore to use when removing outliers
    returndf = True if you want to return the final dataframe
    '''
    print('Zscore: ', zscore)
    import pandas as pd
    from scipy import stats
    import numpy as np
    import pyarrow
    import datetime

    cpi = inflationdeflator()

    # filter house data from yuhui's bind
    print('Reading house data raw')
    hsyr = pd.read_csv(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\attom_yz2834\housing_bind.csv", low_memory=False)
    hsyr.columns = map(str.lower, hsyr.columns)

    hsyr['saledate']=pd.to_datetime(hsyr['recordingdate'])

    hsyr = hsyr[hsyr['saledate']>='2017-01-01']

    hsyr['month'] = hsyr['saledate'].dt.month
    hsyr['year'] = hsyr['saledate'].dt.year

    # filter missing sale amounts or date of sale
    hsyr = hsyr.dropna(subset=['transferamount'])
    hsyr = hsyr.dropna(subset=['recordingdate'])

    # rename column
    hsyr.rename(columns={'x.attom.id.':'attomid'}, inplace=True)

    # drop duplicate observations
    print('Dropping duplicates')
    hsyr = hsyr.drop_duplicates(subset=['attomid','saledate'])

    #drop first two columns ('unnamed: 0', 'x')
    cols = [0,1]
    hsyr.drop(hsyr.columns[cols], axis=1, inplace=True)

    print('Deflating sale price')
    hsyr = hsyr.merge(cpi, how='left',on =['year','month'])

    hsyr['saleamountcpiadjust'] = hsyr['transferamount']/(hsyr['rebase']/100)

    print('Removing outliers')

    for c in ['saleamountcpiadjust','roomscount','bedroomscount','bathcount','arealotacres','areabuilding','areagross','storiescount', 'unitscount']:

        print(c)
        tempstat = hsyr[c]
        tempstat = tempstat.describe().astype(int)
        print(tempstat)
        hsyr.replace([np.inf, -np.inf], np.nan, inplace=True)
        hsyr.dropna(inplace=True)
        hsyr.reset_index(inplace=True, drop = True)
        threshold_z = zscore
        z = np.abs(stats.zscore(hsyr[c]))
        outlier_indices = np.where(z > threshold_z)[0]
        hsyr.drop(outlier_indices, inplace = True)
        hsyr.reset_index(inplace=True, drop = True)
        print('after drop')
        tempstat = hsyr[c]
        tempstat = tempstat.describe().astype(int)
        print(tempstat)

    print('Removing zeroes')
    hsyr_nozero = hsyr[hsyr['saleamountcpiadjust']>10000]

    print('Removing zeroes from area building, yearbuilt, bathcount, bedroomscount,stories count')
    for c in ["areabuilding", "bathcount", "bedroomscount", "storiescount"]:
        hsyr_nozero = hsyr_nozero[hsyr_nozero[c]>0]

    print('Saving filtered file')
    hsyr_nozero.to_parquet(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\attom_yz2834\housing_filter.parquet", index=False)
    
    if returndf == True:
        return hsyr_nozero

#filterattom(3)

def mergecleanhhtolakehh(cleanhhpath,lakehhpath,cbglakepath,outpath,lakeclean,maxdist):
    '''
    Lakehhpath is the dataset that has the distance from the house to a lake within a certain buff
    cleanhhpath is the dataset that has removed the outliers of the house data
    This merges the houses that were matched to the lakes with the filtered house data. It then
    merges the distance to lakes from cbg centroids to houses in the centroids. So that every house
    in the data that is in a cbsa with a lake gets a lake distance even if the house is further than
    the buffer set in the lakehhpath function.
    lakeclean is the cleaned cyan lake data from lakeclean.py
    '''
    import pandas as pd
    from scipy import stats
    import numpy as np
    import pyarrow
    from datetime import datetime

    print('Loading data')
    cleanhh = pd.read_parquet(cleanhhpath)
    lakehh = pd.read_parquet(lakehhpath)

    print('Merging hh lake and hh filter')
    mergehh = lakehh.merge(cleanhh, how='left', on = 'attomid')

    #rename geoid10
    mergehh.rename(columns={'geoid10': 'blkgpid'}, inplace=True)

    mergehh = mergehh[['attomid', 'propertyla', 'propertylo', 'buffdist','areasqkm', 'meters2lake', 'gnis_nam_1','comid_1', 'blkgpid','documentrecordingstatecode','yearbuilt','areabuilding','areagross', 'arealotacres', 'bathcount','bedroomscount', 'roomscount','storiescount', 'unitscount', 'saledate','saleamountcpiadjust']]

    fl64 = ['buffdist','areasqkm', 'meters2lake','yearbuilt','areabuilding','areagross', 'arealotacres', 'bathcount','bedroomscount', 'roomscount','storiescount', 'unitscount']

    for c in fl64:
        mergehh[c] = mergehh[c].astype(np.float16)
    
    cbg = pd.read_parquet(cbglakepath)
    cbg['blkgpid'] = cbg.STATEFP10 + cbg.COUNTYFP10 + cbg.TRACTCE10 +cbg.BLKGRPCE10

    cbg = cbg[['STATEFP10', 'COUNTYFP10', 'BLKGRPCE10', 'AREASQKM', 'GNIS_NAM_1','COMID_1', 'CBSAFP', 'GEOID', 'LSAD', 'NAMELSAD', 'centroid', 'cbgmeters2lake', 'blkgpid']]
    cbg.columns = map(str.lower, cbg.columns)

    cbg.drop(['blkgrpce10','centroid','geoid'],inplace = True, axis = 1)

    fl64 = ['cbgmeters2lake','areasqkm']
    for c in fl64:
        cbg[c] = cbg[c].astype(np.float32) 

    del cleanhh
    del lakehh

    print('Merging cbg and lake+filtered hh')
    mergehh = mergehh.merge(cbg, how = 'left', on = 'blkgpid')
    mergehh.columns = map(str.lower, mergehh.columns)

    # make iso week and year variable
    mergehh['month'] = mergehh['saledate'].dt.month
    
    mergehh['saledate'] = mergehh['saledate'].map(lambda x: x.isoformat())

    mergehh['week'] = mergehh['saledate'].map(lambda x: np.nan if x == 'NaT' else datetime.fromisoformat(x).isocalendar()[1])
    mergehh['year'] = mergehh['saledate'].map(lambda x: np.nan if x == 'NaT' else datetime.fromisoformat(x).isocalendar()[0])

    mergehh.dropna(subset=['week'], inplace=True)

    mergehh.week = mergehh.week.astype(int)
    mergehh.month = mergehh.month.astype(int)
    mergehh.year = mergehh.year.astype(int)

    # Theres a variable gnis_nam_1_x and gnis_nam_1_y. I want one gnis_nam_1 variable.
    # For lakes within 10 km of a lake they should have house to lake distances, and for houses more than 10kms
    # they should have the cbg centroid distance.

    mergehh['comid_1'] = mergehh['comid_1_y']
    mergehh['gnis_nam_1'] = mergehh['gnis_nam_1_y']
    mergehh['dist2lake'] = np.where(mergehh['comid_1_x'] == mergehh['comid_1_y'], mergehh['meters2lake'], mergehh['cbgmeters2lake'])
    mergehh['areasqkm'] = np.where(mergehh['comid_1_x'] == mergehh['comid_1_y'], mergehh['areasqkm_x'], mergehh['areasqkm_y'])

    mergehh.drop(['areasqkm_x', 'gnis_nam_1_x','areasqkm_y', 'gnis_nam_1_y', 'comid_1_x','comid_1_y'], axis=1,inplace=True)

    #drop houses more than 50km
    mergehh = mergehh[mergehh['dist2lake'] <= maxdist]

    # merging to clean lake
    lake = pd.read_parquet(lakeclean)
    mergehh = mergehh.merge(lake, how = 'left', on = ['gnis_nam_1','comid_1','year','week'])

    # state codes
    statecodes = pd.read_csv(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\census_data\state-geocodes-v2020 - CODES14.csv")
    statecodes.columns = map(str.lower, statecodes.columns) 
    statecodes.rename(columns={'state (fips)':'statefp10','name':'statename', 'division':'stdivision'},inplace=True)
    mergehh.statefp10 = mergehh.statefp10.astype(int)
    mergehh = mergehh.merge(statecodes, how='left', left_on='statefp10', right_on='statefp10')
        
    usoutpath = outpath + '/' + 'houselakecbgmatch.parquet'
    print('Saving final file')
    mergehh.to_parquet(usoutpath, index=False)

    mergehh = mergehh[mergehh['documentrecordingstatecode'] == 'NY']
    nyoutpath = outpath + '/' + 'houselakecbgmatch_NY.parquet'
    print('Saving NY file')
    mergehh.to_parquet(nyoutpath, index=False) 

    return mergehh

    

#attom_house_clean.mergecleanhhtolakehh("Z:/ek559/nys_algal_bloom/NYS algal bloom/attom_yz2834/housing_filter.parquet","Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/matchlakehouse_us.parquet","Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/cbglakematch_us.parquet","Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch","Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_us_weekly_csv/lakeclean.parquet",40000)

def mergehhcbglaketolakeclean(hhpath,lakepath,outpath):
    hh = pd.read_parquet(hhpath)
    lake = pd.read_parquet(lakepath)

    mergehh = hh.merge(lake, how = 'left', on = ['gnis_nam_1','comid_1','year','month'])

    usoutpath = outpath + '/' + 'hhcbglakeclean.parquet'
    mergehh.to_parquet(usoutpath, index=False)

    mergehh = mergehh[mergehh['documentrecordingstatecode'] == 'NY']
    nyoutpath = outpath + '/' + 'houselakecbgmatch_NY.parquet'
    print('Saving NY file')
    mergehh.to_parquet(nyoutpath, index=False)


#mergehhcbglaketolakeclean("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/houselakecbgmatch.parquet","Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_us_weekly_csv/lakeclean.parquet","Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch")

def cleancbg():
    # make a cbg parquet file to match to the mergecleanhhtolakehh
    cbg = gpd.read_file(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\census_data\census_cbg\nat_cbg.shp")



def bugtestmergecleanhhtolakehh():
    '''
    Lakehhpath is the dataset that has the distance from the house to a lake within a certain buff
    cleanhhpath is the dataset that has removed the outliers of the house data
    This merges the houses that were matched to the lakes with the filtered house data.
    lakeclean is the cleaned cyan lake data from lakeclean.py
    '''
    import pandas as pd
    from scipy import stats
    import numpy as np
    import pyarrow
    from datetime import datetime

    outpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch"
    print('Loading data')
    cleanhh = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/attom_yz2834/housing_filter.parquet")
    lakehh = pd.read_parquet(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\Housing data\houselakematch\matchlakehouse_us_test.parquet")

    print('cleanhh', cleanhh)
    print('lakehh', lakehh)

    print('Merging hh lake and hh filter')
    mergehh = lakehh.merge(cleanhh, how='left', on = 'attomid')
    print('mergehh', mergehh)

    #rename geoid10
    mergehh.rename(columns={'geoid10': 'blkgpid'}, inplace=True)

    mergehh = mergehh[['attomid', 'propertyla', 'propertylo', 'buffdist','areasqkm', 'meters2lake', 'gnis_nam_1','comid_1', 'blkgpid','documentrecordingstatecode','yearbuilt','areabuilding','areagross', 'arealotacres', 'bathcount','bedroomscount', 'roomscount','storiescount', 'unitscount', 'saledate','saleamountcpiadjust']]

    fl64 = ['buffdist','areasqkm', 'meters2lake','yearbuilt','areabuilding','areagross', 'arealotacres', 'bathcount','bedroomscount', 'roomscount','storiescount', 'unitscount']

    for c in fl64:
        mergehh[c] = mergehh[c].astype(np.float16)
    
    cbg = gpd.read_file(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\census_data\census_cbg\nat_cbg.shp")
    cbg = pd.DataFrame(cbg)
    cbg['blkgpid'] = cbg.STATEFP10 + cbg.COUNTYFP10 + cbg.TRACTCE10 +cbg.BLKGRPCE10

    cbg = cbg[['STATEFP10', 'COUNTYFP10', 'BLKGRPCE10', 'CBSAFP', 'GEOID', 'LSAD', 'NAMELSAD', 'blkgpid']]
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


#bugtestmergecleanhhtolakehh("Z:/ek559/nys_algal_bloom/NYS algal bloom/toomanylakes/housing_filt_2manylakes.parquet","Z:/ek559/nys_algal_bloom/NYS algal bloom/toomanylakes/matchlakehouse_2manylakes.parquet", "Z:/ek559/nys_algal_bloom/NYS algal bloom/toomanylakes","Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_us_weekly_csv/lakeclean.parquet",40000)


########################
# Cleaning housing data
########################

import cpi_rebase_deflator
import pandas as pd
import geopandas as gpd


########################
# Load house data
########################

hfull = pd.read_parquet(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\attom_yz2834\housing_bind.parquet")

########################
# Normalize sales price data
########################

########################
# Removing sale price above 99 and below 1 percentile and below $10001
#######################