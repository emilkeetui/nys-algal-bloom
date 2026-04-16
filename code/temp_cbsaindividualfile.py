import pandas as pd
import os
import subprocess


rawhouse = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/attom_yz2834/housing_cbghuccbsa.parquet")
outpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/us/clean"

cbsalist = rawhouse.cbsafp.unique()
cbsacount = 0
for cbsa in cbsalist:
    cbsacount += 1
    print(f'{cbsacount} of {len(cbsalist)}')
    temphouse = rawhouse[rawhouse['cbsafp'] == cbsa]
    temphouse.to_parquet(outpath + '/' + 'house_' + str(cbsa) + '.parquet')


# Run the external Python script
script_path = r"Z:\ek559\nys_algal_bloom\NYS algal bloom\code\house_monitor_match.py"
subprocess.run(["python", script_path], check=True)

# Automatically sign out
os.system("shutdown -l")