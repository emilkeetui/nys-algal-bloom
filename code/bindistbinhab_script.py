import pandas as pd
import numpy as np

# Creates bins of distances to the lake. Uses the cleaned data from attom_house_clean.py set of functions

# US 
print('US')
tothh = pd.read_parquet(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\Housing data\houselakematch\matchlakehouse_us.parquet")

tothh['countycode'] = tothh['statefp10'].astype('str')+tothh['countyfp10'].astype('str')

# making lakeid
tothh['gnis_nam_1'] = tothh['gnis_nam_1'].str.replace(' ', '')
tothh['lakeid'] = tothh['gnis_nam_1'] + tothh['comid_1']

lakedum = 0
# create lake dummies
if lakedum == 1:
    dum = pd.get_dummies(tothh['lakeid'], prefix='lk')

    for column in dum.columns:
        if dum[column].dtype == 'bool':
            dum[column] = dum[column].astype('int8')

    tothh = pd.concat([tothh, dum], axis=1)

sts = tothh['documentrecordingstatecode'].drop_duplicates()
sts.reset_index(drop=True,inplace=True)

final = pd.DataFrame()

for s in sts:
    print(s)
    hh = tothh[tothh['documentrecordingstatecode']== s]

    # Create bin edges
    bins = [i for i in range(0, 40001, 400)]

    # Initialize a list to hold new DataFrames for bin indicators and pol bins
    bin_dfs = []

    print('Making bins')
    # Loop through bins and create new columns 
    for i in range(len(bins) - 1):
        bin_col_name = f'bin_{bins[i]}_{bins[i+1]}'
        
        bloom_bin_col_name = f'bloom_bin_{bins[i]}_{bins[i+1]}'
        hab_bin_col_name = f'hab_bin_{bins[i]}_{bins[i+1]}'
        is_in_bin = ((hh['meters2lake'] >= bins[i]) & (hh['meters2lake'] < bins[i + 1])).astype('int8')
 
        hab = hh['mean_6monthmaxlag'].where(is_in_bin == 1, other=0)
        bloom = hh['pxblm_mean_6monthmaxlag'].where(is_in_bin == 1, other=0)
        bin_dfs.append(pd.DataFrame({bin_col_name: is_in_bin, hab_bin_col_name: hab, bloom_bin_col_name: bloom}))

    # Concatenate all new DataFrames along columns
    new_cols_df = pd.concat(bin_dfs, axis=1)

    # Join new columns to the original DataFrame
    hh = pd.concat([hh, new_cols_df], axis=1)

    # collapse the data by attomid,year,month

    # Select 'bin' and 'lname' columns dynamically
    bin_columns = [col for col in hh.columns if col.startswith('bin')]
    hab_columns = [col for col in hh.columns if col.startswith('hab')]
    bloom_columns = [col for col in hh.columns if col.startswith('bloom')]

    #if lakedum == 1:
    #    lname_columns = [col for col in hh.columns if col.startswith('lk')]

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
        'documentrecordingstatecode': 'first',
        'roomscount': 'first',
        'saleamountcpiadjust': 'first',
        'countycode': 'first',
        'statefp10': 'first',
        'statename': 'first',
        "blkgpid" : "first"
    }

    print('collapsing')
    # Add bin and lname columns to aggregation dictionary
    agg_dict.update({col: 'max' for col in bin_columns})
    agg_dict.update({col: 'max' for col in hab_columns})
    agg_dict.update({col: 'max' for col in bloom_columns})
    #if lakedum == 1:
    #    agg_dict.update({col: 'max' for col in lname_columns})

    # Group by 'state' and 'city' and aggregate
    result = hh.groupby(['attomid', 'year', 'week']).agg(agg_dict).reset_index()

    # Create lake and HAB interaction terms
    # Find the unique suffixes after the first 'bin'
    suffixes = set(col.split('bin', 1)[1] for col in result.columns if 'bin' in col)

    interact = pd.DataFrame()
    # Loop through the suffixes and perform elementwise multiplication
    for suffix in suffixes:
        # Identify columns with the same suffix and not bloom
        cols_with_suffix = [col for col in result.columns if 'bin' in col and col.split('bin', 1)[1] == suffix and 'bloom' not in col]  

        if len(cols_with_suffix) == 2:
            # Perform elementwise multiplication
            new_col_name = f'linhabdist{suffix}'
            interact[new_col_name] = result[cols_with_suffix[0]] * result[cols_with_suffix[1]]

    result = pd.concat([result, interact],axis=1)

    print(result.columns)

    # now interact dist and bloom
    suffixes = set(col.split('bin', 1)[1] for col in result.columns if 'bin' in col)

    interact = pd.DataFrame()
    # Loop through the suffixes and perform elementwise multiplication
    for suffix in suffixes:
        # Identify columns with the same suffix and not lin hab
        cols_with_suffix = [col for col in result.columns if 'bin' in col and col.split('bin', 1)[1] == suffix and 'hab' not in col]  

        if len(cols_with_suffix) == 2:
            # Perform elementwise multiplication
            new_col_name = f'bloomdist{suffix}'
            interact[new_col_name] = result[cols_with_suffix[0]] * result[cols_with_suffix[1]]

    result = pd.concat([result, interact],axis=1)

    print(result.columns)

    if s == 'NY':
        print('Saving NY')
        result.to_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/multdistbinclpse_regny.parquet", index=False)  

    final = pd.concat([final,result],ignore_index=True)

print(final)

print('saving')

final.to_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/multdistbinclpse_regus.parquet", index=False)



