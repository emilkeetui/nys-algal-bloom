import pandas as pd
import pyreadr as pyr
import os

def donames():
    huc = pyr.read_r(r"Z:\ek559\water_instrument\huc_wq_data\huc_wq_data_n_010100020101_raw_data.rds")
    huc = huc[None]

    house = pd.read_parquet(r"Z:/ek559/nys_algal_bloom/NYS algal bloom/attom_yz2834/housing_cbghuccbsa.parquet")
    huchouse = house.huc12.unique()

    # finding all wq data files that contain one of the hucs matched to a house
    all_files = os.listdir("Z:/ek559/water_instrument/huc_wq_data")
    matching_files = [file for file in all_files if any(s in file for s in huchouse)]

    # Pollutant names
    pollutant_names = []
    count = 0
    for i in matching_files:
        count += 1
        print(count)
        huc = pyr.read_r("Z:/ek559/water_instrument/huc_wq_data/" + i)
        huc = list(huc.values())[0]
        # Extract the 'CharacteristicName' column as a list
        if 'CharacteristicName' in huc.columns:
            pollutant_names.extend(huc['CharacteristicName'].dropna().unique().tolist())
        pollutant_names = list(set(pollutant_names))
    return pollutant_names


 
