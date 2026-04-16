## state-level gas prices ##
# This code was created by Xibo Wan to gather gas prices to use in 
# travel cost calculation for his paper with Wendong on water recreation use.
# It uses the wayback machine to scrape daily state level gas prices
# from 2019 to 2023 from the AAA website: https://gasprices.aaa.com
# Date created: Oct 15, 2024
# Date last edited: May 11, 2025

# if need to install any modules, use "python -m pip install packagename"
import sys
import requests as rq
from bs4 import BeautifulSoup as bs
from time import sleep
from time import time
from random import randint
from warnings import warn
import json
import pandas as pd
import urllib
import re
import numpy as np

scrape = False

def make_soup(url):
    success = False
    for attempt in range(1, 5):
        try:
            pg = rq.get(url, headers=req_headers, timeout=60).text
            success = True
            break
        except rq.exceptions.ConnectionError as req_ce:
            print('Error: {}'.format(req_ce))
            print(" Attempt %s of %s" % (attempt, 5))
            sleep(2 ** attempt)  # Exponential backoff
        except rq.exceptions.ReadTimeout as req_rt:
            print('Read Timeout Error: {}'.format(req_rt))
            print(" Attempt %s of %s" % (attempt, 5))
            sleep(2 ** attempt) # Exponential backoff

    if not success:
        print("Couldn't get it after retrying many times")
        return None
    
    return pg

if scrape == True:
    ## Creating a loop to scrape summary from links
    req_headers = {
        'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
        'accept-encoding': 'gzip, deflate, br',
        'accept-language': 'en-US,en;q=0.8',
        'upgrade-insecure-requests': '1',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/61.0.3163.100 Safari/537.36'
    }

    url_list_uszip = []

    url = 'http://web.archive.org/cdx/search/cdx?url=https://gasprices.aaa.com/state-gas-price-averages/&collapse=digest&from=20190101&to=20221231&output=json' # changed this to line up with the monthly data used with national WQ
    #url = 'http://web.archive.org/cdx/search/cdx?url=https://gasprices.aaa.com/state-gas-price-averages/&collapse=digest&from=20190101&to=20200101&output=json'
    for attempt in range(1, 5):
        try:
            urls = rq.get(url).text
            parse_url = json.loads(urls) #parses the JSON from urls.
            break
        except Exception:
            print(" Attempt %s of %s" % (attempt, 5))
            sleep(randint(1,2))
    ## Extracts timestamp and original columns from urls and compiles a url list.
    url_list = []
    for i in range(1,len(parse_url)):
        orig_url = parse_url[i][2]
        tstamp = parse_url[i][1]
        waylink = tstamp+'/'+orig_url
        url_list.append(waylink)

    df = pd.DataFrame({'Link': url_list})
    df.to_csv(r"Z:/ek559/nys_algal_bloom/NYS algal bloom/gas_prices/gas_cost_link_2019_2023.csv", index=False, encoding='utf-8')
    #df.to_csv(r'/local/storage/parks-valuation/luc_ra/data/temp/gas_cost_link_2019.csv', index=False, encoding='utf-8')
    #df.to_csv(r'C:\Users\xiw23014\Dropbox (MIT)\data_realtorcom\Recreation\DataClean\gas_cost_link_2018_2022.csv', index=False, encoding='utf-8')


    # import url
    df = pd.read_csv(r"Z:/ek559/nys_algal_bloom/NYS algal bloom/gas_prices/gas_cost_link_2019_2023.csv")
    #df = pd.read_csv(r'/local/storage/parks-valuation/luc_ra/data/temp/gas_cost_link_2019.csv')
    #df = pd.read_csv(r'C:\Users\xiw23014\Dropbox (MIT)\data_realtorcom\Recreation\DataClean\gas_cost_link_2018_2022.csv')
    url_list = df[['Link']].values.tolist()
    url_list = list(map(''.join, url_list))
                
    ## Creating a loop to scrape from all pages
    states = []
    regs = []
    mgs = []
    pres = []
    dies = []
    dates = []

    reqs = 0
    Data = pd.DataFrame()
    start_time = time()


    for url in url_list:
        full_url = 'https://web.archive.org/web/'+url
        dt = re.compile(r'web/(.*)/http')
        print(full_url)
        pg = make_soup(full_url)
        
        sleep(randint(1,2))
        reqs +=1
        
        elapsed_time = time() - start_time
        print('Gas price Info Request: {}; Frequency: {} requests/s'.format(reqs,reqs/elapsed_time))
        
        if pg is not None:
            soup = bs(pg,'html.parser')

            # basic information about product 
            table = soup.find('table', attrs = {'class':'sortable-table'})
            if table:
                state = table.find_all('a')
                state = [i.text.lstrip() for i in state]
                regular = table.find_all('td', attrs = {'class':'regular'})
                regular = [i.text for i in regular]
                mid_grade = table.find_all('td', attrs = {'class':'mid_grade'})
                mid_grade = [i.text for i in mid_grade]
                premium = table.find_all('td', attrs = {'class':'premium'})
                premium = [i.text for i in premium]
                diesel = table.find_all('td', attrs = {'class':'diesel'})
                diesel = [i.text for i in diesel]
                
                datee = []
                date = dt.search(full_url).group(1)
                for i in range(len(state)):
                    datee.append(date)
            else:
                pass
            
            states.extend(state)
            regs.extend(regular)
            mgs.extend(mid_grade)
            pres.extend(premium)
            dies.extend(diesel)
            dates.extend(datee)
        
    df2 = pd.DataFrame({'date': dates, 'state': states, 'regular': regs, 'midgrade':mgs, 'premium': pres, 'diesel': dies})
    df2.to_csv(r"Z:/ek559/nys_algal_bloom/NYS algal bloom/gas_prices/aaa_gas_cost_final.csv", index=False, encoding='utf-8')


df2 = pd.read_csv(r"Z:/ek559/nys_algal_bloom/NYS algal bloom/gas_prices/aaa_gas_cost_final.csv")


df2.columns = df2.columns.str.lower()
df2['date'] = df2['date'].astype(str)
df2['year'] = df2['date'].str[:4].astype(int)
df2['mon'] = df2['date'].str[4:6].astype(int)

for gas in ['state','regular','midgrade','premium','diesel']:
    df2[gas] = df2[gas].str.rstrip()
    df2[gas] = df2[gas].str.replace('$', '')

for gas in ['regular','midgrade','premium','diesel']:
    df2[gas] = df2[gas].astype(float)

df2 = df2.groupby(['state','year','mon'])[['regular','midgrade','premium','diesel']].mean()
df2.reset_index(inplace = True)

# Missing fuel data
states = [
    'Alabama', 'Alaska', 'Arizona', 'Arkansas', 'California', 'Colorado', 'Connecticut', 'Delaware', 'District of Columbia', 'Florida', 
    'Georgia', 'Hawaii', 'Idaho', 'Illinois', 'Indiana', 'Iowa', 'Kansas', 'Kentucky', 'Louisiana', 'Maine', 
    'Maryland', 'Massachusetts', 'Michigan', 'Minnesota', 'Mississippi', 'Missouri', 'Montana', 'Nebraska', 
    'Nevada', 'New Hampshire', 'New Jersey', 'New Mexico', 'New York', 'North Carolina', 'North Dakota', 
    'Ohio', 'Oklahoma', 'Oregon', 'Pennsylvania', 'Rhode Island', 'South Carolina', 'South Dakota', 
    'Tennessee', 'Texas', 'Utah', 'Vermont', 'Virginia', 'Washington', 'West Virginia', 'Wisconsin', 
    'Wyoming'
]
years = list(range(2019, 2023))
months = list(range(1, 13))
yearmon = pd.DataFrame([(year, mon, state) for year in years for mon in months for state in states], columns=['year', 'mon', 'state'])
yearmon['year'] = yearmon['year'].astype(int)
yearmon['mon'] = yearmon['mon'].astype(int)
print(yearmon.columns)
print(df2.columns)
df2 = df2.merge(yearmon, how = 'outer')

# Mean missing fuel values
for var in ['regular','midgrade','premium','diesel']:
    # Forward fill to replace NaNs with the closest non-missing value before
    ffill = f'{var}_ffill'
    df2[ffill] = df2.groupby(['state', 'year'])[var].ffill().astype(float)

    # Backward fill to replace NaNs with the closest non-missing value after
    bfill = f'{var}_bfill'
    df2[bfill] = df2.groupby(['state', 'year'])[var].bfill().astype(float)

    # Take the average of forward fill and backward fill
    df2[var] = np.where(df2[var].isna(), df2[[ffill,bfill]].mean(axis=1), df2[var])

    # Drop the temporary columns used for filling
    df2.drop(columns=[ffill, bfill], inplace=True)

df2.to_parquet(r"Z:/ek559/nys_algal_bloom/NYS algal bloom/gas_prices/aaa_gas_cost_final.parquet")



