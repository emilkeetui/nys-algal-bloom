import pandas as pd
import os
import deweydatapy as ddp

## extract homepanel ##  
## CURRENTLY downloads and saves all the panel data

overwritevisits=True
advan_panel_dwnld = False

homepanelpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/homepanel"
cbg_cbsa_path = "Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbg"

API_KEY = "0WwAdi5t.IQlcJ3JEN0p43BROjrcvTahnSJAG0d3mCc53HuL5wK0q3VbCdElRuITO"
PRODUCT_API_PATH = "https://app.deweydata.io/external-api/v3/products/8546740c-b0e9-4556-abb9-4bea2cca9ac9/files"

# Download the data
if advan_panel_dwnld == True:

    files_df = ddp.get_file_list(API_KEY, PRODUCT_API_PATH)
    dwnld_list = files_df['download_link'].tolist()

    download_count = 0

    for link in dwnld_list:
        # The following line downloads the data
        download_count += 1
        print(f'Downloading {download_count} of {len(dwnld_list)}')
        data = pd.read_csv(link, compression='gzip', low_memory=False)
        data.columns = map(str.lower, data.columns)
        data = data[['year', 'mon', 'region', 'iso_country_code', 'census_block_group', 'number_devices_residing']]
        data = data[data['iso_country_code'] == 'US']
        path = homepanelpath + '/' + 'homepanel_full_' + str(download_count) + '_us' + '.parquet'
        data.to_parquet(path)

# CBG's in CBSA's
cbgdirectory = "Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbg/"
files = os.listdir(cbgdirectory)
# Filter files that start with 'cbg_cbsa_' and end with '.parquet'
filtered_cbg_files = [file for file in files if file.startswith('cbg_cbsa_') and file.endswith('.parquet')]

# Homepanel files
files = os.listdir(homepanelpath + '/')
filtered_homepanel_files = [file for file in files if file.startswith('homepanel_full_') and file.endswith('_us.parquet')]

cbgcount = 0
for cbg in filtered_cbg_files:
    cbgcount += 1
    print(f"filtering cbsa {cbgcount} of {len(filtered_cbg_files)}")
    cbgtemp = pd.read_parquet(cbgdirectory + cbg)
    cbgtemp.rename(columns={'geoid10': 'census_block_group'}, inplace=True)
    cbgtemp = cbgtemp['census_block_group']
    print(cbgtemp)
    cbgout = pd.DataFrame()
    panelcount = 0
    for homepanelfile in filtered_homepanel_files:
        panelcount += 1
        print(f"merging homepanel {panelcount} of {len(filtered_homepanel_files)}")    
        temphomepanel = pd.read_parquet(homepanelpath + '/' + homepanelfile)
        temphomepanel = temphomepanel.merge(cbgtemp, how = 'inner', on = 'census_block_group')
        if not temphomepanel.empty:
            cbgout = pd.concat([cbgout, temphomepanel], axis = 0, ignore_index = True)
            continue
    cbgout = cbgout[cbgout['year']>=2019]
    cbgout = cbgout[cbgout['year']<2023]
    # count the number of observations each cbg appears. 
    # between 2019 and 2022 there are 48 unique year month combos
    # keep only those cbgs that have 48 unique obs
    cbgout['obs'] = cbgout.groupby('census_block_group')['census_block_group'].transform('count')
    cbgout = cbgout[cbgout['obs']==48]
    path = homepanelpath + '/' + 'homepanel_cbsa_' + cbg[9:14] + '.parquet'
    cbgout.reset_index(inplace=True, drop=True)
    cbgout.to_parquet(path)