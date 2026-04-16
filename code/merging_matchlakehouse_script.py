import glob
import re
import pandas as pd

# Path to your folder containing the .parquet files
folder_path = "Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/output"

# Get a list of all .parquet files in the folder
all_parquet_files = glob.glob(f"{folder_path}/*.parquet")

# Filter files that have a number before the .parquet extension
pattern = re.compile(r'.*\d+\.parquet$')
numbered_parquet_files = [file for file in all_parquet_files if pattern.match(file)]

#combine the files
combinedf = pd.read_parquet(numbered_parquet_files[0])
num = 0
for f in numbered_parquet_files[1:]:
    num += 1
    print('Reading and combining ', num, ' of ', len(numbered_parquet_files))
    tempdf = pd.read_parquet(f)
    combinedf = pd.concat([combinedf,tempdf])

outpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch"
outpath = outpath + '/' + 'matchlakehouse_us' + '.parquet'
print("Saving ", outpath)
combinedf.to_parquet(outpath, index=False)
print('Done!')