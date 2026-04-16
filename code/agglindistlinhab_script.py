import pandas as pd
import numpy as np

# Takes distance weighted avg of HABs and mean dist to lake

# US 
print('US')
tothh = pd.read_parquet(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\Housing data\houselakematch\matchlakehouse_us.parquet")

#drop values missing 6month mean
tothh = tothh.dropna(subset=['mean_6monthmaxlag'])

tothh['totdist'] = tothh.groupby(['attomid', 'year', 'week'])['meters2lake'].transform('sum')
tothh['distwgt'] = tothh['meters2lake']/tothh['totdist']
tothh['wgtmean_6monthmaxlag'] = tothh['mean_6monthmaxlag'] * tothh['distwgt']

tothh['countycode'] = tothh['statefp10'].astype('str')+tothh['countyfp10'].astype('str')

# preparing for the collapse to make renaming easier
tothh['numlake'] = tothh['meters2lake']
tothh['meandist2lake'] = tothh['meters2lake']

# Calculate distance-weighted lake quality, count the total number of lakes, and mean distance
agg_funcs = {
    'areasqkm' : 'mean',
    'wgtmean_6monthmaxlag': 'sum',
    "mean_6monthmaxlag" : 'first',
    "monthmax": 'first',
    "monthmax_1lag": 'first',
    'numlake': 'count',
    'meandist2lake': 'mean',
    'yearbuilt': 'first',
    'areabuilding': 'first',
    'areagross': 'first',
    'arealotacres': 'first',
    'bathcount': 'first',
    'bedroomscount': 'first',
    'roomscount': 'first',
    'storiescount': 'first',
    'roomscount': 'first',
    'documentrecordingstatecode': 'first',
    'roomscount': 'first',
    'saleamountcpiadjust': 'first',
    'countycode': 'first',
    'statename': 'first',
    'blkgpid' : 'first'
}

# Collapse data to the house-year level
collapsed_df = tothh.groupby(['attomid', 'year','week']).agg(agg_funcs).reset_index()

collapsed_df['lnwgtmean_6monthmaxlag'] = np.log(collapsed_df['wgtmean_6monthmaxlag'])
collapsed_df["lnmonthmax"] = np.log(collapsed_df["monthmax"])
collapsed_df["lnmonthmax_1lag"] = np.log(collapsed_df["monthmax_1lag"])
collapsed_df['lnp'] = np.log(collapsed_df["saleamountcpiadjust"])

print(collapsed_df)
collapsed_df.to_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/hhlakeclpse_reg.parquet", index=False)


