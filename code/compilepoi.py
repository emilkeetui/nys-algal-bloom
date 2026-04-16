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


def compilepoi_save(rawpath, outpath):
    '''
    Compiles global places POI geometries within the lower 48 US states. 
    In particular downloads and compiles the files from the advan global 
    places POI dataset. Outputs a pandas dataframe.
    '''
    import pandas as pd
    import geopandas as gpd
    import shapely as shp
    import os

    
    folder_path = rawpath
    file_list = os.listdir(folder_path)


    # create an empty batch to store the needed data
    allpoi = pd.DataFrame()
    
    # load data
    count = 0
    for i in file_list:
        count += 1
        print('compiling POI geom data: '  + str(count) + ' of ' + str(len(file_list)))

        #load the temp files
        file_path = rawpath + '/'+ i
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

        # All the relevant sub-categories that are associated with natural amenities and green places
        subcatrelevant = ['Nature Parks and Other Similar Institutions','Historical Sites','RV (Recreational Vehicle) Parks and Campgrounds','Scenic and Sightseeing Transportation, Land']

        naics_code_lake = [721211, 487110, 114210, 71393, 4831, 4883, 483, 487210, 487,721214, 712120, 721110, 712190]

        print("Keeping relevant categories")
        temp = temp[temp["naics_code"].isin(naics_code_lake) | (temp["sub_category"].isin(subcatrelevant))]

        allpoi = pd.concat([allpoi, temp], axis = 0)

    allpoi = allpoi.drop_duplicates(subset="placekey", keep="last")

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
    allpoigdp.to_file(outpath + "/poiplaces.shp", index=False) 
    return allpoigdp
