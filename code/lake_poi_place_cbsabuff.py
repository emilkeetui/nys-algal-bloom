# Downloads all POI places associated with lakes

import geopandas as gpd
import pandas as pd
import shapely as shp
import os

# Paths
outpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/poi_geom/clean"
rawpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/poi_geom/raw"

def compilepoi(rawpath, downloaddata):
    '''
    Compiles global places POI geometries within the lower 48 US states. 
    In particular downloads and compiles the files from the advan global 
    places POI dataset. Outputs a pandas dataframe.
    '''
    import deweydatapy as ddp
    import pandas as pd
    import os

    apikey_ = "0WwAdi5t.IQlcJ3JEN0p43BROjrcvTahnSJAG0d3mCc53HuL5wK0q3VbCdElRuITO"
    dataendpoint = "https://app.deweydata.io/external-api/v3/products/f8b3db87-71a0-4c67-840b-82acb088bc0a/files"

    if downloaddata is True:
        files_df = ddp.get_file_list(apikey_, dataendpoint, print_info = True)
        num = len(files_df)

        # download the data
        ddp.download_files1(apikey_, dataendpoint, rawpath, skip_exists = True)

    # create an empty batch to store the needed data
    batch = pd.DataFrame()

    files = os.listdir(rawpath)
    filtered_poi_files = [file for file in files if file.startswith('Global_Places_POI_Geometry') and file.endswith('.csv.gz')]
    num = len(filtered_poi_files)
    # load data
    for i in range(0, (num-1)):
        print('compiling POI geom data: '  + str(i+1) + ' of ' + str(num-1))

        #load the temp files
        file_name = 'Global_Places_POI_Geometry-' + str(i) + '.csv.gz'
        file_path = rawpath + '/'+ file_name
        temp = pd.read_csv(file_path, compression = 'gzip', low_memory = False)

        #lower case columns
        temp.columns = map(str.lower, temp.columns)

        # All the relevant sub-categories that are associated with natural amenities and green places
        #subcatrelevant = ['Nature Parks and Other Similar Institutions',
        #              'Zoos and Botanic Gardens',
        #              'Historical Sites',
        #              'RV (Recreational Vehicle) Parks and Campgrounds',
        #              'Scenic and Sightseeing Transportation, Land']

        inus = ['US']

        outsideregion = ['HI', 'PR', 'AK']

        # Remove outside region
        temp = temp[~temp["region"].isin(outsideregion)]

        # Keep relevant sub_categories (if multiple categories needed)
        #temp = temp[temp["sub_category"].isin(subcatrelevant) | (temp["naics_code"] == 712190)]

        # keep only in US
        temp = temp[temp["iso_country_code"].isin(inus)]

        batch = pd.concat([batch, temp], axis = 0)
    
    return batch

print("Compiling POI data")
allpoi = compilepoi(rawpath, False)

allpoi = allpoi.drop_duplicates(subset="placekey", keep="last")

# All the relevant sub-categories that are associated with natural amenities and green places
subcatrelevant = ['Nature Parks and Other Similar Institutions','Historical Sites']

naics_code_lake = [114210, 713930, 487210, 712120, 712190]

print("Keeping relevant categories")
allpoi = allpoi[allpoi["naics_code"].isin(naics_code_lake) | (allpoi["sub_category"].isin(subcatrelevant))]

# make a df and gdp for poi with missing polygon_wkt
allpoina = allpoi[allpoi['polygon_wkt'].isna()]
allpoinagpd = gpd.GeoDataFrame(allpoina, geometry= gpd.points_from_xy(allpoina.latitude, allpoina.longitude), crs="EPSG:4326")
allpoinagpddf = pd.DataFrame(allpoinagpd)
allpoinagpddf = allpoinagpddf.drop_duplicates()

# make a df and gdp for poi without missing polygon_wkt
allpoinona = allpoi[~allpoi['polygon_wkt'].isna()]
allpoinona['geometry'] = shp.from_wkt(allpoinona['polygon_wkt'])
allpoinonagpd = gpd.GeoDataFrame(allpoinona, geometry = allpoinona.geometry, crs="EPSG:4326")
allpoinonadf = pd.DataFrame(allpoinonagpd)

allpoidf = pd.concat([allpoinonadf,allpoinagpddf], axis = 0)
allpoigdp = gpd.GeoDataFrame(allpoidf, geometry= allpoidf['geometry'], crs="EPSG:4326")
allpoigdp = allpoigdp.to_crs('ESRI:102008')

lakepoly = "Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp"
lakedat = gpd.read_file(lakepoly)
lakedat = lakedat.to_crs('ESRI:102008')

# keep lakes within a 100 mile of cbsa boundary
cbsapoly = "Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbsa/nat_cbsa.shp"
cbsadat = gpd.read_file(cbsapoly)
cbsadat = cbsadat.to_crs('ESRI:102008')
cbsabuff = cbsadat.buffer(160934)
cbsadat = pd.DataFrame(cbsadat)
cbsadat['geometry'] = cbsabuff
cbsadat = gpd.GeoDataFrame(cbsadat, geometry = cbsadat.geometry, crs ='ESRI:102008')
lakedat = lakedat.sjoin(cbsadat, predicate = "intersects")
lakedat = lakedat.drop(['index_right'], axis=1)

# Make 50 meter buffers around lakes and 50 meter buffers around poi's
lakebf = lakedat.buffer(50)
lakedf = pd.DataFrame(lakedat)
lakedf['lakebuff'] = lakebf
lakebfpoly = gpd.GeoDataFrame(lakedf, geometry = lakedf.lakebuff, crs ='ESRI:102008')

advanpoibf = allpoigdp.buffer(50)
advanpoidf = pd.DataFrame(allpoigdp)
advanpoidf['poibuff'] = advanpoibf
advanbfpoly = gpd.GeoDataFrame(advanpoidf, geometry = advanpoidf.poibuff, crs ='ESRI:102008')

print("Intersecting lake and POI")
joinadvanbfpoly = advanbfpoly.sjoin(lakebfpoly, predicate = 'intersects')
print("Num lakes: ", lakebfpoly.shape)

# matched poi's
matchadvanlake = joinadvanbfpoly[~joinadvanbfpoly['GNIS_NAM_1'].isna()]
print("Num joined POI's: ", matchadvanlake.shape)
matchadvanlake = pd.DataFrame(matchadvanlake)

allpoigdp_df = pd.DataFrame(allpoigdp)
allpoigdp_df = allpoigdp_df.drop(['phone_number'], axis = 1)

share_col = ['placekey', 'parent_placekey', 'safegraph_brand_ids',
    'location_name', 'brands', 'store_id', 'top_category',
    'sub_category', 'naics_code', 'latitude', 'longitude',
    'street_address', 'city', 'region', 'postal_code',
    'open_hours', 'category_tags', 'opened_on', 'closed_on',
    'tracking_closed_since', 'geometry_type', 'polygon_wkt',
    'polygon_class', 'enclosed', 'is_synthetic',
    'includes_parking_lot', 'iso_country_code', 'wkt_area_sq_meters',
    'domains', 'website']

matchadvanlake = matchadvanlake.drop(['geometry', 'lakebuff', 'poibuff', 'phone_number'], axis = 1)
allpoigdp_df = allpoigdp_df.merge(matchadvanlake, how = "right", on = share_col)
allpoigdp_df = allpoigdp_df[~allpoigdp_df['GNIS_NAM_1'].isna()]

allpoigdp_df = allpoigdp_df.drop(['polygon_wkt',
                                'safegraph_brand_ids',
                                'open_hours',
                                'polygon_class',
                                'index_right',
                                'iso_country_code',
                                'domains',
                                'website',
                                'category_tags',
                                'tracking_closed_since'],
                                axis=1)

allpoigdp_df.rename(columns={"wkt_area_sq_meters":"area_sqm",
                             "is_synthetic": "synthetic",
                             "location_name": "loc_name",
                             "parent_placekey": "parent_pla",
                             "sub_category": "sub_catego", 
                             "includes_parking_lot": "parking_lot",
                             "geometry_type": "geom_type"}
                             , inplace=True)

# Making poi parquet for the visit query
poiparquet = allpoigdp_df[["placekey","region","parent_pla", "synthetic", "naics_code","sub_catego","loc_name","GNIS_NAM_1", "COMID_1", 
                            "CSAFP", "CBSAFP", "GEOID", "NAME", "NAMELSAD", "LSAD", "MEMI", "MTFCC",
                            "ALAND", "AWATER", "INTPTLAT", "INTPTLON"]]

allpoigdp_df = allpoigdp_df[["placekey","region","parent_pla", "synthetic", "naics_code","sub_catego","loc_name","GNIS_NAM_1", "COMID_1", 
                            "CSAFP", "CBSAFP", "GEOID", "NAME", "NAMELSAD", "LSAD", "MEMI", "MTFCC", "geometry",
                            "ALAND", "AWATER", "INTPTLAT", "INTPTLON"]]

poiparquet.columns = map(str.lower, poiparquet.columns)
allpoigdp_df.columns = map(str.lower, allpoigdp_df.columns)

# save files by cbsa
cbsaid = poiparquet.geoid.unique()

elemcount = 0
for elem in cbsaid:
    elemcount += 1 
    print(f'Geoid {elemcount} of {len(cbsaid)}')
    tempcbsa = poiparquet[poiparquet['geoid'] == elem]
    tempcbsagpd = allpoigdp_df[allpoigdp_df['geoid'] == elem]
    cleanpath = outpath + '/' + "poilake_match_cbsa_" + elem + ".parquet"
    print("Saving parquets")
    tempcbsa.to_parquet(cleanpath, index=False)

    tempcbsagpd = gpd.GeoDataFrame(tempcbsagpd, geometry = tempcbsagpd['geometry'], crs ='ESRI:102008')
    print("Saving POI's")
    cleanpath = outpath + '/' + "poilake_match_cbsa" + elem + ".shp"
    tempcbsagpd.to_file(cleanpath, index=False)  

os.system("shutdown -l")
