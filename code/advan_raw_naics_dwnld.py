import pandas as pd
import requests
import os
import pyarrow
import deweydatapy as ddp

### functions
def load_json_nan(df, json_col):
    def parse(x):
        try:
            # First parse removes outer quotes and escapes
            # Second parse converts to dict
            return json.loads(json.loads(x)) if isinstance(x, str) else {}
        except Exception:
            return {}
    return df[json_col].apply(parse)

def unpack_json(df, json_column='visitor_home_cbgs', index_name= None, key_col_name=None,
                         value_col_name=None):
    # these checks are a inefficent for multithreading, but it's not a big deal
    if key_col_name is None:
        key_col_name = json_column + '_key'
    if value_col_name is None:
        value_col_name = json_column + '_value'
    if (df.index.unique().shape[0] < df.shape[0]):
        raise ("ERROR -- non-unique index found")
    df = df.copy()
    df[json_column + '_dict'] = load_json_nan(df,json_column)
    all_sgpid_cbg_data = []  # each cbg data point will be one element in this list
    if index_name is None:
      for index, row in df.iterrows():
          this_sgpid_cbg_data = [{'orig_index': index, key_col_name: key, value_col_name: value} for key, value in
                                row[json_column + '_dict'].items()]
          all_sgpid_cbg_data = all_sgpid_cbg_data + this_sgpid_cbg_data
    else:
      for index, row in df.iterrows():
        temp = row[index_name]
        this_sgpid_cbg_data = [{'orig_index': index, index_name:temp, key_col_name: key, value_col_name: value} for key, value in
                               row[json_column + '_dict'].items()]
        all_sgpid_cbg_data = all_sgpid_cbg_data + this_sgpid_cbg_data
    
    all_sgpid_cbg_data = pd.DataFrame(all_sgpid_cbg_data)
    all_sgpid_cbg_data.set_index('orig_index', inplace=True)
    return all_sgpid_cbg_data

####

## Paths and downloads
overwritevisits = False
download_visits = False
visitoutpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/lake_visits"

# download the monthly data from custom datasets on advan
if download_visits == True:
    API_KEY = "akv1_JKNGSzCXYi47lcnVZ-dpSFxqaDJPJS9KbV7"
    customdataset = ["https://api.deweydata.io/api/v1/external/data/cdst_r7krxxv3rxgyojzr",
                    "https://api.deweydata.io/api/v1/external/data/cdst_ir3bzk374vqwhcvq",
                    "https://api.deweydata.io/api/v1/external/data/cdst_7ozrrpm8oxfyemrj",
                    "https://api.deweydata.io/api/v1/external/data/cdst_nevhbshy6y9y7jda"]
    naics_code = ["712190", "712120", "713930", "487210"]
    datasetapipath_count = 0
    for i in range(len(customdataset)):
        print("i:", i)
        print(f"{range(len(customdataset))}")
        PRODUCT_API_PATH = customdataset[i]
        datasetapipath_count += 1
                                        
        files_df = ddp.get_file_list(API_KEY, PRODUCT_API_PATH, print_info = False)
        dwnld_list = files_df['download_link'].tolist()

        download_count = 0
        for link in dwnld_list:
            download_count += 1
            path = visitoutpath + "/advanmonthvisit_" + str(download_count) + "_" + naics_code[i] + ".parquet"
            if os.path.exists(path) and overwritevisits==False:
                print("file exists, skipping download")
                continue
            else:
                # The following line downloads the data
                data = pd.read_csv(link, compression='gzip', low_memory=False)
                data.columns = map(str.lower, data.columns)
                data = data[['placekey','date_range_start', 'date_range_end',
                            'raw_visit_counts', 'raw_visitor_counts',
                            'visitor_home_cbgs', 'naics_code']]
                print(f"API link {datasetapipath_count} of {len(customdataset)}")
                print(f"Dwnld file {download_count} of {len(dwnld_list)}")        
                data.to_parquet(path)

os.system("shutdown -l")