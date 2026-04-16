import pandas as pd
import numpy as np
import econtools.metrics as mt
import matplotlib.pyplot as plt
import decimal

hh = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/multdistbinclpse_regus.parquet")
statecodes = pd.read_csv(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\census_data\state-geocodes-v2020 - CODES14.csv")
statecodes.columns = map(str.lower, statecodes.columns) 
statecodes.rename(columns={'state (fips)':'statefp10','name':'statename'},inplace=True)
hh.statefp10 = hh.statefp10.astype(int)
hh = hh.merge(statecodes, how='left', left_on='statefp10', right_on='statefp10')

# summary stats h charac

sumvar = hh.columns[3:11].tolist() + [hh.columns[12]]
sumstat = pd.DataFrame()
for c in sumvar:
    print(c)
    tempstat = hh[c]
    tempstat = tempstat.astype(np.float64)
    tempstat.replace([np.inf, -np.inf], np.nan, inplace=True)
    tempstat.dropna(inplace=True)
    tempstat = tempstat.describe().astype(int)
    sumstat = pd.concat([sumstat,tempstat],axis=1)
print(sumstat)

# sum lake
mltlkhh = pd.read_parquet(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\Housing data\houselakematch\houselakecbgmatch.parquet")
mltlkhh['lakeid'] = mltlkhh['gnis_nam_1'] + mltlkhh['comid_1']
lake = mltlkhh.groupby(['lakeid','year','week'])['areasqkm',].agg(['max'])

# Group by 'group' and aggregate
lake = mltlkhh.groupby(['lakeid','year','week']).agg({'areasqkm': 'max','max':'max','monthmax':'max','monthmax_1lag':'max','mean_6monthmaxlag':'max'}).reset_index()
lakesumcol = lake.columns[3:].to_list()
lakesum = pd.DataFrame()
for c in lakesumcol:
    print(c)
    tempstat = lake[c]
    tempstat = tempstat.astype(np.float64)
    tempstat.replace([np.inf, -np.inf], np.nan, inplace=True)
    tempstat.dropna(inplace=True)
    tempstat = tempstat.describe()
    lakesum = pd.concat([lakesum,tempstat],axis=1)
print(lakesum)

# panel A linear HAB regression (exclude bin 0-400)

#bin_columns = [col for col in hh.columns if col.startswith('bin')]
#bin_columns = bin_columns[1:]
#hab_columns = [col for col in hh.columns if col.startswith('bin')]
#hhcharac = hh.columns[3:11].tolist()

# panel A linear HAB just distance bins and house charac
#xvar = bin_columns + hhcharac + ['countyfp10'] + ['year']

# Replace infinity values with NaN and drop Nan
#hh[xvar] = hh[xvar].replace([np.inf, -np.inf], np.nan)
#reg_df = hh.dropna(subset=xvar)

#results = mt.reg(reg_df,'saleamountcpiadjust',xvar,fe_name = 'countyfp10')
#,cluster='countyfp10'
# 3km close lakes
#closehh = pd.read_parquet(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\Housing data\houselakematch\houselakecbgmatch.parquet")
#closehh = closehh[closehh['dist2lake']<3001]
#closehh.plot.scatter(x='saleamountcpiadjust',y='mean_6monthmaxlag')

# closest lake




