import pandas as pd
import numpy as np       
import geopandas as gpd

matchpoi = pd.read_csv(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\advan\poi_geom\clean\poilake_match.csv")
uniquelake = pd.unique(matchpoi['gnis_nam_1'])
uniquelake = pd.DataFrame(uniquelake)
uniquelake['poimatchlake'] = 1
uniquelake = uniquelake.rename(columns={0:'gnis_nam_1'})
lakepoly = "Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp"
lakedat = gpd.read_file(lakepoly)
lakedatdf = pd.DataFrame(lakedat)
lakedatdf.columns = lakedatdf.columns.str.lower()

lakecharac = lakedatdf.merge(uniquelake, on = 'gnis_nam_1', how='left')
lakecharac.fillna(0, inplace=True)
lakecharac['poimatchlake'] = lakecharac['poimatchlake'].astype(int)

matchsum = lakecharac.groupby('poimatchlake').agg({'fcode': 'count', 'areasqkm': 'mean'})
matchsum = matchsum.rename(columns={'fcode':'Count', 'areasqkm':'Mean_lake_sqkm'})
matchsum['Max_lake_sqkm'] = lakecharac.groupby('poimatchlake').agg({'areasqkm': 'max'})