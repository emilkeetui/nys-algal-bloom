import pandas as pd
import numpy as np

# US 
print('US')
hh = pd.read_parquet(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\Housing data\houselakematch\houselakecbgmatch_NY.parquet")

# Create bin edges
bins = [i for i in range(0, 40001, 400)]

# Initialize a list to hold new DataFrames for bin indicators and pol bins
bin_dfs = []

print('Making bins')
# Loop through bins and create new columns 
for i in range(len(bins) - 1):
    bin_col_name = f'bin_{bins[i]}_{bins[i+1]}'
    lname_bin_col_name = f'lname_bin_{bins[i]}_{bins[i+1]}'
    hab_bin_col_name = f'hab_bin_{bins[i]}_{bins[i+1]}'
    is_in_bin = ((hh['dist2lake'] >= bins[i]) & (hh['dist2lake'] < bins[i + 1])).astype(int)
    lname = hh['gnis_nam_1'].where(is_in_bin == 1, other='')
    hab = hh['mean_6monthmaxlag'].where(is_in_bin == 1, other=np.nan)
    bin_dfs.append(pd.DataFrame({bin_col_name: is_in_bin, lname_bin_col_name: lname, hab_bin_col_name: hab}))

# Concatenate all new DataFrames along columns
new_cols_df = pd.concat(bin_dfs, axis=1)

# Join new columns to the original DataFrame
hh = pd.concat([hh, new_cols_df], axis=1)

# collapse the data by attomid,year,month
# Define a custom aggregation function for non-empty strings
def first_non_empty_string(series):
    non_empty = series[series != '']
    if not non_empty.empty:
        return non_empty.iloc[0]
    return np.nan  # Return NaN if there are no non-empty strings

# Select 'bin' and 'lname' columns dynamically
bin_columns = [col for col in hh.columns if col.startswith('bin')]
lname_columns = [col for col in hh.columns if col.startswith('lname')]
hab_columns = [col for col in hh.columns if col.startswith('hab')]

# Group by attomid,year,month and aggregate
# Define aggregation dictionary
agg_dict = {
    'yearbuilt': 'first',
    'areabuilding': 'first',
    'areagross': 'first',
    'arealotacres': 'first',
    'bathcount': 'first',
    'bedroomscount': 'first',
    'roomscount': 'first',
    'storiescount': 'first',
    'roomscount': 'first',
    'statefp10': 'first',
    'roomscount': 'first',
    'saleamountcpiadjust': 'first',
    'countyfp10': 'first'
}

print('collapsing')
# Add bin and lname columns to aggregation dictionary
agg_dict.update({col: 'max' for col in bin_columns})
agg_dict.update({col: first_non_empty_string for col in lname_columns})
agg_dict.update({col: 'max' for col in hab_columns})

# Group by 'state' and 'city' and aggregate
result = hh.groupby(['attomid', 'year', 'week']).agg(agg_dict).reset_index()

result.to_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/multdistbinclpse_reg.parquet", index=False)
