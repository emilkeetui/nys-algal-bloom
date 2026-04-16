
def inflationdeflator():
    '''
    Inflation deflator data
    Base is 2017 USD
    '''
    import pandas as pd
    from scipy import stats
    import numpy as np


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
