import pandas as pd
import geopandas as gpd
from matplotlib import pyplot as plt

tothh = pd.read_parquet(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\Housing data\houselakematch\houselakecbgmatch.parquet")

hhlin = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/hhlakeclpse_reg.parquet")

highnumlake = hhlin[hhlin['numlake']>100]

highestnumlake = hhlin[hhlin['numlake']>2000]
# highestnumlake is attomid 152605887

thh = tothh[tothh['attomid']==91879]

thh.gnis_nam_1

thh.dist2lake

lk = gpd.read_file(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\MERIS_OLCI_Lakes\lake_meris.shp")

thhgpd = thh.iloc[:1]
thhgpd = gpd.GeoDataFrame(thhgpd, geometry=gpd.points_from_xy(thhgpd.propertylo, thhgpd.propertyla), crs="EPSG:4326")

housept = thhgpd.to_crs('ESRI:102008')
housebuff = housept.copy()
housebuff['geometry'] = housept['geometry'].buffer(40000)
lake = lk.to_crs('ESRI:102008')

join = lake.sjoin(housebuff, predicate="intersects")

base = join.plot(color='white', edgecolor ='black')
housept.plot(ax=base, marker='o', color= 'red', markersize=5)

cbg = gpd.read_file(r"Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbg/nat_cbg.shp")
cbg = cbg[['GEOID10','geometry']]

thhcbg = thhgpd.to_crs(cbg.crs)

thhcbg = thhcbg.sjoin(cbg, predicate="intersects")
cbgthh = cbg[cbg['GEOID10']=='120950169031']
cbgthh = cbgthh.to_crs('ESRI:102008')
cbgthh['geometry'] = cbgthh['geometry'].buffer(40000)
lakecbg = lake.sjoin(cbgthh, predicate="intersects")


filt = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/attom_yz2834/housing_filter.parquet")
filt = filt[filt['attomid']==152605887] 
filt.to_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/toomanylakes/housing_filt_2manylakes.parquet")

matchlakehouse = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/matchlakehouse_us.parquet")
matchlakehouse.columns
matchlakehouse[matchlakehouse['attomid']==152605887]
matchlakehouse = matchlakehouse[matchlakehouse['attomid']==152605887] 
matchlakehouse.to_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/toomanylakes/matchlakehouse_2manylakes.parquet")


hshort = gpd.read_file(r"Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/Data/housing_short_unique_us.shp")

hsyr = pd.read_csv(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\attom_yz2834\housing_bind.csv", low_memory=False)