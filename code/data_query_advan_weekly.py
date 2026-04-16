import pandas as pd
import requests
import geopandas as gpd
import os

## extract monthly visits pattern from list of poi  ##  

monthlypath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/monthly"

API_KEY = "0WwAdi5t.IQlcJ3JEN0p43BROjrcvTahnSJAG0d3mCc53HuL5wK0q3VbCdElRuITO"

PRODUCT_API_PATH = "https://app.deweydata.io/external-api/v3/products/5acc9f39-1ca6-4535-b3ff-38f6b9baf85e/files"

headers = {'X-API-KEY': API_KEY,'accept': 'application/json'}

lakepoi = pd.read_csv("Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/poi_geom/clean/poilake_match.csv")
#'01','02','03','04','05','06','07','08','09',
years =['2023']
months = ['11','12']

startmonth = months[0]

# last month and year
if months[-1] == '12':
    lastmonth = '01'
    lastyear = int(years[-1])
    lastyear = lastyear + 1
    lastyear = str(lastyear)
else:
    lastmonth = months[-1]
    lastmonth = int(lastmonth)
    lastmonth = lastmonth + 1
    lastmonth = str(lastmonth)
    if len(lastmonth)<=1:
        lastmonth = '0'+lastmonth
    lastyear = years[-1]

for y in years:
    # following line gets the urls to the data for a year t in the years list.
    results = requests.get(url=PRODUCT_API_PATH,
                           params={'partition_key_after': y+'-' + months[0],   # optionally set date value here
                                   'partition_key_before': lastyear+'-' + lastmonth}, # optionally set date value here
                           headers=headers)
    response_json = results.json()
    download_count = 0
    mtotfiles = response_json['total_files']
    for m in months:
        new_list = [s for s in response_json['download_links'] if y+'-'+m in s['partition_key']]
        final = pd.DataFrame()
        path = monthlypath + '/' + 'lakepoi_'+y+m+'.csv'
        # check if downloaded monthly file exists
        if os.path.exists(path):
            print("lakepoi_"+y+m+".csv already exists in destination folder. Moving to next download")
            continue

        for link in new_list:
            # The following line downloads the data
            data = pd.read_csv(link['link'], compression='gzip', low_memory=False)
            data.columns = map(str.lower, data.columns)
            print("Merging monthly data to selected POI's.")
            data = data.merge(lakepoi, how='inner', on = 'placekey')
            data['year'] = str(y)
            data['mon']= str(m)
            final = pd.concat([final,data],axis=0)
            download_count += 1
            print("Successfully downloaded file in "+y+m+ ". Downloaded " + str(download_count)+" file in " + str(mtotfiles))
        final.to_csv(path)
