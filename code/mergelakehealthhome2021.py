import pandas as pd

lakevisit = pd.read_parquet(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\advan\mergedlake\lakevisits2021.parquet")
healthvisit = pd.read_parquet("Z:/ek559/health_algal_blooms/advan_data/merge_lake_health/healthvisits2021.parquet")
homepanel = pd.read_parquet(r"Z:\ek559\health_algal_blooms\advan_data\homepanel\homepanel_ny_mnth_2021-01-01.parquet")