# Downloads all POI places associated with lakes

def compilepoi():
    '''
    Compiles global places POI geometries within the lower 48 US states. 
    In particular downloads and compiles the files from the advan global 
    places POI dataset. Outputs a pandas dataframe.
    '''
    import deweydatapy as ddp
    import pandas as pd

    apikey_ = "0WwAdi5t.IQlcJ3JEN0p43BROjrcvTahnSJAG0d3mCc53HuL5wK0q3VbCdElRuITO"
    dataendpoint = "https://app.deweydata.io/external-api/v3/products/f8b3db87-71a0-4c67-840b-82acb088bc0a/files"
    rawpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/poi_geom/raw"
    outpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/poi_geom/clean"

    files_df = ddp.get_file_list(apikey_, dataendpoint, print_info = True)
    num = len(files_df)

    # download the data
    ddp.download_files1(apikey_, dataendpoint, rawpath, skip_exists = True)

    # create an empty batch to store the needed data
    batch = pd.DataFrame()
    
    # load data
    for i in range(0, num):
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

import geopandas as gpd
import pandas as pd
import shapely as shp

outpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/poi_geom/clean"

print("Compiling POI data")
allpoi = compilepoi()

allpoi = allpoi.drop_duplicates(subset="placekey", keep="last")

# All the relevant sub-categories that are associated with natural amenities and green places
subcatrelevant = ['Nature Parks and Other Similar Institutions','Zoos and Botanic Gardens','Historical Sites','RV (Recreational Vehicle) Parks and Campgrounds','Scenic and Sightseeing Transportation, Land']

naics_code_lake = [487110, 711211, 114210, 722, 711310, 711110, 721310,713, 4831, 4883, 483, 451120, 487210, 561599, 487,721214, 7225, 713940, 722410, 713110, 712120, 721110]

print("Keeping relevant categories")
allpoiny = allpoi[allpoi['region']=='NY']
allpoiny = allpoiny[allpoiny["naics_code"].isin(naics_code_lake) | (allpoiny["sub_category"].isin(subcatrelevant))]

# make a df and gdp for poi with missing polygon_wkt
allpoina = allpoiny[allpoiny['polygon_wkt'].isna()]
allpoinagpd = gpd.GeoDataFrame(allpoina, geometry= gpd.points_from_xy(allpoina.latitude, allpoina.longitude), crs="EPSG:4326")
allpoinagpddf = pd.DataFrame(allpoinagpd)
allpoinagpddf = allpoinagpddf.drop_duplicates()
#allpoinagpddf = allpoinagpddf.rename(columns={'geometry':'latlon'})

# make a df and gdp for poi without missing polygon_wkt
allpoinona = allpoiny[~allpoiny['polygon_wkt'].isna()]
allpoinona['geometry'] = shp.from_wkt(allpoinona['polygon_wkt'])
allpoinonagpd = gpd.GeoDataFrame(allpoinona, geometry = allpoinona.geometry, crs="EPSG:4326")
allpoinonadf = pd.DataFrame(allpoinonagpd)

allpoidf = pd.concat([allpoinonadf,allpoinagpddf], axis = 0)

allpoigdp = gpd.GeoDataFrame(allpoidf, geometry= allpoidf['geometry'], crs="EPSG:4326")
allpoigdp = allpoigdp.to_crs('ESRI:102008')

lakepoly = "Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp"
lakedat = gpd.read_file(lakepoly)
lakedat = lakedat.to_crs('ESRI:102008')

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
joinadvanbfpoly = gpd.sjoin(advanbfpoly, lakebfpoly, how = 'left', predicate = 'intersects')

# matched poi's
matchadvanlake = joinadvanbfpoly[~joinadvanbfpoly['GNIS_NAM_1'].isna()]
matchadvanlake = pd.DataFrame(matchadvanlake)

# advan wkt
#allpoigdp['geometry_wkt'] = allpoigdp['geometry'].to_wkt()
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
    'domains', 'website',]

matchadvanlake = matchadvanlake.drop(['geometry','lakebuff','poibuff', 'phone_number'], axis = 1)
allpoigdp_df = allpoigdp_df.merge(matchadvanlake, how = "right", on = share_col)
allpoigdp_df = allpoigdp_df[~allpoigdp_df['GNIS_NAM_1'].isna()]
allpoigdp_df = allpoigdp_df.drop(['polygon_wkt'], axis=1)
allpoigdp_df = gpd.GeoDataFrame(allpoigdp_df, geometry = allpoigdp_df['geometry'], crs ='ESRI:102008')

print("Saving POI's")
cleanname = "poilake_geom_match"
cleanpath = outpath + '/' + cleanname + ".shp"
allpoigdp_df.to_file(cleanpath, index=False)  