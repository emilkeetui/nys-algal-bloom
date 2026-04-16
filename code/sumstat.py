import pandas as pd
import numpy as np
import econtools.metrics as mt
import matplotlib.pyplot as plt
import decimal
import geopandas as gpd

hhlin = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/hhlakeclpse_reg.parquet")

sumvar = [
    'yearbuilt', 'areabuilding', 'areagross', 'arealotacres', 
    'bathcount', 'bedroomscount', 'roomscount', 'storiescount',
    'numlake', 'meandist2lake', 'saleamountcpiadjust'
]

sumstat = pd.DataFrame()

# Create a dictionary to collect the summary statistics
summary_dict = {}

for c in sumvar:
    print(c)
    tempstat = hhlin[c]
    tempstat = tempstat.astype(np.float64)
    tempstat.replace([np.inf, -np.inf], np.nan, inplace=True)
    tempstat.dropna(inplace=True)
    
    # Create summary statistics
    tempstat_summary = pd.Series({
        'count': tempstat.count().astype(int),
        'min': tempstat.min().astype(np.float16),
        'mean': tempstat.mean(),
        'median': tempstat.median(),
        'max': tempstat.max().astype(int)
    })
    
    # Add the summary statistics to the dictionary
    summary_dict[c] = tempstat_summary

# Convert the summary dictionary to a DataFrame
sumstat = pd.DataFrame(summary_dict)

# Rename columns
sumstat.rename(columns={
    'yearbuilt': 'Year built', 'areabuilding': 'Building area (SQFT)', 
    'areagross': 'Gross area (SQFT)', 'arealotacres': 'Lot acres', 
    'bathcount': 'Num bathrooms', 'bedroomscount': 'Num bedrooms', 
    'roomscount': 'Num rooms', 'storiescount': 'Num stories',
    'numlake': 'Num lakes within 40 km', 'meandist2lake': 'Mean dist2lake (m)', 
    'saleamountcpiadjust': 'House sale price'
}, inplace=True)

# Transpose to have variables as rows and statistics as columns
sumstat = sumstat.transpose()

sumstat['count'] = sumstat['count'].astype(int)
sumstat['max'] = sumstat['max'].astype(int)

# Print the final summary statistics DataFrame
print(sumstat)

sumstat_latex = sumstat.to_latex(
    caption = 'Summary Statistics of House Characteristics',
    label='tab:house_sum')

with open("Z:/ek559/nys_algal_bloom/NYS algal bloom/output/sum_tables/hhlindistlinhabsum.tex", 'w') as file: 
    file.write(sumstat_latex)

r

# lin dist and lin hab
hhlin = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/hhlakeclpse_reg.parquet")

# summary stats h charac
sumvar = ['yearbuilt', 'areabuilding', 'areagross', 'arealotacres', 
        'bathcount', 'bedroomscount', 'roomscount', 'storiescount',
        'numlake', 'meandist2lake', 'saleamountcpiadjust']

sumstat = pd.DataFrame()
for c in sumvar:
    print(c)
    tempstat = hhlin[c]
    tempstat = tempstat.astype(np.float64)
    tempstat.replace([np.inf, -np.inf], np.nan, inplace=True)
    tempstat.dropna(inplace=True)
    tempstat = tempstat.describe().astype(int)
    sumstat = pd.concat([sumstat,tempstat],axis=1)
print(sumstat)

sumstat.rename(columns={'yearbuilt':'Year built', 'areabuilding':'Building area (SQFT)', 
                        'areagross':'Gross area (SQFT)', 'arealotacres':'Lot acres', 
                        'bathcount':'Num bathrooms', 'bedroomscount': 'Num bedrooms', 
                        'roomscount':'Num rooms', 'storiescount':'Num stories',
                        'numlake':'Num lakes within 40 km', 'meandist2lake':'Mean dist2lake (m)', 
                        'saleamountcpiadjust': 'House sale price'}, inplace=True)

transposesum = sumstat.transpose()
print(transposesum)

print(transposesum.to_latex(
    caption = 'Summary Statistics of House Characteristics',
    label='tab:house_sum'))

sumstat_latex = transposesum.to_latex(
    caption = 'Summary Statistics of House Characteristics',
    label='tab:house_sum')

with open("Z:/ek559/nys_algal_bloom/NYS algal bloom/output/sum_tables/hhlindistlinhabsum.tex", 'w') as file: 
    file.write(sumstat_latex)

# lake summary at the lake level
lake = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_us_weekly_csv/lakeclean.parquet")
lakedat = gpd.read_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp")
lakedat = pd.DataFrame(lakedat)
lakedat.columns = map(str.lower, lakedat.columns)
lake = lake.merge(lakedat, how = 'left', on = ['gnis_nam_1','comid_1'])

# aggregate lake data
lake['lakeid'] = lake['gnis_nam_1'] + lake['comid_1']
uniquelake = lake.groupby('lakeid').agg({'pxblm_monthmax': 'sum', 'pxblm_monthmax_1lag': 'sum', 'pxblm_mean_6monthmaxlag': 'sum'}).reset_index()

# total weeks bloom by lake hist
plt.hist(uniquelake.pxblm_monthmax, label = 'CIcyano Monthly Max', histtype='step')
plt.hist(uniquelake.pxblm_mean_6monthmaxlag, label = 'CIcyano Lag 6 Monthly Max', histtype='step')
plt.title('Number of Lakes Experiencing a Total Number of Weeks in Bloom')
plt.xlabel('Total out of 313 weeks with bloom (2018-2023)')
plt.ylabel('Number of lakes')
plt.legend()
plt.savefig('Z:/ek559/nys_algal_bloom/NYS algal bloom/output/figures/numbloomsbylakehist.png')

# lake summary statistics
lakesum = lake.groupby('lakeid').agg({'pxblm_monthmax':'mean','monthmax':'max','mean_6monthmaxlag':'mean', 'areasqkm': 'max'}).reset_index()
lakesumcol = lakesum.columns[1:].to_list()
lakesumdf = pd.DataFrame()
for c in lakesumcol:
    print(c)
    tempstat = lakesum[c]
    tempstat = tempstat.astype(np.float64)
    tempstat.replace([np.inf, -np.inf], np.nan, inplace=True)
    tempstat.dropna(inplace=True)
    tempstat = tempstat.describe()
    lakesumdf = pd.concat([lakesumdf,tempstat],axis=1)
print(lakesumdf)

lakesumdf.rename(columns={'pxblm_monthmax':'Share of weeks with cyanoHAB', 'monthmax':'Max monthly CIcyano value', 
                        'mean_6monthmaxlag':'Mean Max CIcyano last 6 month', 'areasqkm':'Lake area (SQKM)'}, inplace=True)

lakesumdf = lakesumdf.transpose()
print(lakesumdf.columns)
lakesumdf['count'] = lakesumdf['count'].astype('int32')
lakesumdf = lakesumdf.to_latex(
    caption = 'Summary Statistics of Lake CIcyano and Characteristics',
    label='tab:lake_sum')

with open("Z:/ek559/nys_algal_bloom/NYS algal bloom/output/sum_tables/lakesum.tex", 'w') as file: 
    file.write(lakesumdf)


lakesum = lake.groupby('lakeid').agg({'pxblm_monthmax':'mean','monthmax':'max','mean_6monthmaxlag':'mean', 'areasqkm': 'max'}).reset_index()
lakesumcol = lakesum.columns[1:].to_list()

# Initialize empty DataFrame for summary statistics
lakesumdf = pd.DataFrame()

for c in lakesumcol:
    print(c)
    tempstat = lakesum[c]
    tempstat = tempstat.astype(np.float64)
    tempstat.replace([np.inf, -np.inf], np.nan, inplace=True)
    tempstat.dropna(inplace=True)
    
    # Create summary statistics
    tempstat_summary = pd.Series({
        'count': tempstat.count(),
        'mean': tempstat.mean(),
        'min': tempstat.min(),
        'median': tempstat.median(),
        'max': tempstat.max()
    })
    
    # Combine into a summary DataFrame
    lakesumdf = pd.concat([lakesumdf, tempstat_summary], axis=1)

# Transpose to have variables as rows and statistics as columns
lakesumdf = lakesumdf.transpose()

# Rename columns
lakesumdf.rename(columns={
    'pxblm_monthmax': 'Share of weeks with cyanoHAB', 
    'monthmax': 'Max monthly CIcyano value', 
    'mean_6monthmaxlag': 'Mean Max CIcyano last 6 month', 
    'areasqkm': 'Lake area (SQKM)'
}, inplace=True)

# Print the final summary statistics DataFrame
print(lakesumdf)

r

# lake sum at the house level
sumstat = pd.DataFrame()
sumvar = ['monthmax', 'monthmax_1lag', 'mean_6monthmaxlag']
for c in sumvar:
    print(c)
    tempstat = hhlin[c]
    tempstat = tempstat.astype(np.float64)
    tempstat.replace([np.inf, -np.inf], np.nan, inplace=True)
    tempstat.dropna(inplace=True)
    tempstat = tempstat.describe()
    sumstat = pd.concat([sumstat,tempstat],axis=1)
print(sumstat)

sumstat.rename(columns={'monthmax':'Max CIcyano', 'monthmax_1lag':'Max CIcyano last month', 
                        'mean_6monthmaxlag':'Mean max CIcyano Last 6 Months'}, inplace=True)

transposesum = sumstat.transpose()
print(transposesum)

transposesum['count'] = transposesum['count'].astype(int)
sumstat_latex = transposesum.to_latex()
with open("Z:/ek559/nys_algal_bloom/NYS algal bloom/output/sum_tables/lakelindistlinhabsum.tex", 'w') as file: 
    file.write(sumstat_latex)



r

# sum lake
mltlkhh = pd.read_parquet(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\Housing data\houselakematch\houselakecbgmatch.parquet")
mltlkhh['lakeid'] = mltlkhh['gnis_nam_1'] + mltlkhh['comid_1']
lake = mltlkhh.groupby(['lakeid','year','week'])['areasqkm',].agg(['max'])

# Group by 'group' and aggregate
lake = mltlkhh.groupby(['lakeid','year','week']).agg({'areasqkm': 'max','max':'max','monthmax':'max','monthmax_1lag':'max','mean_6monthmaxlag':'max','attomid':'count'}).reset_index()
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

###

hh = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/multdistbinclpse_regus.parquet")
statecodes = pd.read_csv(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\census_data\state-geocodes-v2020 - CODES14.csv")
statecodes.columns = map(str.lower, statecodes.columns) 
statecodes.rename(columns={'state (fips)':'statefp10','name':'statename', 'division':'stdivision'},inplace=True)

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

print(sumstat.to_latex(
    index=False,
    caption = 'Summary Statistics of House Characteristics',
    label='tab:house_sum'))

# sum lake
mltlkhh = pd.read_parquet(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\Housing data\houselakematch\houselakecbgmatch.parquet")
mltlkhh['lakeid'] = mltlkhh['gnis_nam_1'] + mltlkhh['comid_1']
lake = mltlkhh.groupby(['lakeid','year','week'])['areasqkm',].agg(['max'])

# Group by 'group' and aggregate
lake = mltlkhh.groupby(['lakeid','year','week']).agg({'areasqkm': 'max','max':'max','monthmax':'max','mean_6monthmaxlag':'max','attomid':'count'}).reset_index()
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

print(lakesum.to_latex(
    index=False,
    caption = 'Summary Statistics of Lake CIcyano and Characteristics',
    label='tab:lake_sum'))


# aggregate lake data
lake['lakeid'] = lake['gnis_nam_1'] + lake['comid_1']
uniquelake = lake.groupby('lakeid').agg({'pxblm_monthmax': 'sum', 'pxblm_monthmax_1lag': 'sum', 'pxblm_mean_6monthmaxlag': 'sum', 'gnis_nam_1': 'count'}).reset_index()

# total weeks bloom by lake hist
plt.hist(uniquelake.pxblm_monthmax, label = 'CIcyano Monthly Max', histtype='step')
plt.hist(uniquelake.pxblm_monthmax_1lag, label = 'CIcyano Lag Monthly Max', histtype='step')
plt.hist(uniquelake.pxblm_mean_6monthmaxlag, label = 'CIcyano Lag 6 Monthly Max', histtype='step')

plt.title('Number of Lakes Experiencing a Total Number of Weeks in Bloom')
plt.xlabel('Total out of 313 weeks with bloom (2019-2023)')
plt.ylabel('Number of lakes')
plt.legend()
plt.savefig('Z:/ek559/nys_algal_bloom/NYS algal bloom/output/figures/numbloomsbylakehist.png')


# sum of number of lakes, unique houses, and houses appearing more than once
num_unique_lakes = pd.Series(len(pd.unique(mltlkhh['lakeid'])), name = 'num_unique_lakes')
num_unique_hh = pd.Series(len(pd.unique(mltlkhh['attomid'])), name ='num_unique_hh')
num_repeated_hh = pd.Series(np.sum(hh.attomid.value_counts()>2), name='num_repeated_hh')
numsum = pd.concat([num_unique_lakes,num_unique_hh,num_repeated_hh], axis=1)
print(numsum)

# near only one lake within 40 kms

# Group by id and year, then count unique lakes
hhlakecount = mltlkhh.groupby(['attomid','year','week'])['lakeid',].nunique()
hhlakecount.reset_index(inplace=True)
hhlakecount.columns = hhlakecount.columns.droplevel(1) 
value_counts = hhlakecount['lakeid'].value_counts()
value_counts.plot(kind="bar")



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




