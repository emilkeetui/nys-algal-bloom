import pandas as pd
import numpy as np
from scipy import stats

# remove outliers within each cbsa and save
# all files in their own cbsa's

outpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/us/clean"
rawhouse = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/attom_yz2834/housing_cbghuccbsa.parquet")

# Make year and month columns
rawhouse['year'] = rawhouse['saledate'].dt.year
rawhouse['mon'] = rawhouse['saledate'].dt.month

### Deflate the sale price data
# CPI base jan 2019 dollars
cpi = pd.read_excel("Z:/ek559/nys_algal_bloom/NYS algal bloom/cpi_bls/SeriesReport-20250520143329_4b1164.xlsx",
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

rawhouse = rawhouse.merge(cpi, how = 'left', on = ['year', 'mon'])
rawhouse['transferamount'] = rawhouse['transferamount']/rawhouse['cpi']

### Removing outliers
rawhouse.yearbuilt = rawhouse.yearbuilt.astype('float32')
# less than 200 million
rawhouse = rawhouse[rawhouse['transferamount']<200000000]
# at most 1 unit
rawhouse = rawhouse[rawhouse['unitscount'] <2]
# at most 7 stories
rawhouse = rawhouse[rawhouse['storiescount'] < 8]
# at most 32 bedrooms and bathrooms
rawhouse = rawhouse[rawhouse['bedroomscount'] < 33]
# at most 32 bathrooms
rawhouse = rawhouse[rawhouse['bathcount'] < 33]

rawhouse = rawhouse[rawhouse['roomscount'] < 80]

for c in ['saleamountcpiadjust','roomscount','bedroomscount','bathcount','arealotacres','areabuilding','areagross','storiescount', 'unitscount']:
    tempstat = rawhouse[c]
    tempstat = tempstat.describe()
    print(tempstat)
    #rawhouse.replace([np.inf, -np.inf], np.nan, inplace=True)
    #hsyr.dropna(inplace=True)
    #hsyr.reset_index(inplace=True, drop = True)
    threshold_z = 3
    z = np.abs(stats.zscore(rawhouse[c]))
    outlier_indices = np.where(z > threshold_z)[0]
    rawhouse.drop(outlier_indices, inplace = True)
    rawhouse.reset_index(inplace=True, drop = True)
    print('after drop')
    tempstat = rawhouse[c]
    tempstat = tempstat.describe().astype(int)
    print(tempstat)

cbsalist = rawhouse.cbsafp.unique()
cbsacount = 0
for cbsa in cbsalist:
    cbsacount += 1
    print(f'{cbsacount} of {len(cbsalist)}')
    temphouse = rawhouse[rawhouse['cbsafp'] == cbsa]
    temphouse.to_parquet(outpath + '/' + 'house_' + str(cbsa) + '.parquet')