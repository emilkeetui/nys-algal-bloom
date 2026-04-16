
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

def healthcarepois():
    """Outputs all the placekeys from poi's that come from the function 
    compilepoi() and are healthcare facilities"""
    import deweydatapy as ddp
    import pandas as pd
    import shapely as shp
    import matplotlib.pyplot as plt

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

        # keep only in US
        inus = ['US']
        temp = temp[temp["iso_country_code"].isin(inus)]

        # Remove outside region
        outsideregion = ['HI', 'PR', 'AK']
        temp = temp[~temp["region"].isin(outsideregion)]

        # All NAICS codes that are associated with healthcare facilities
        # Ambulatory Healthcare Services – NAICS Codes start with 621
        # Hospitals: NAICS Codes start with 622
        temp = temp[temp["naics_code"].astype(str).str.startswith('621') | (temp["naics_code"].astype(str).str.startswith('622'))]

        batch = pd.concat([batch, temp], axis = 0)

    print("Saving filtered file as csv.")
    cleanname = "poi_healthcare"
    cleanpath = outpath + '/' + cleanname + ".csv"
    batch.to_csv(cleanpath)
    print("Done saving csv.")


def catpoilakeny():
    ''' Returns the NAICS codes and top categories of all the poi's
    that intersect with a lake in NY state. Use NY as a test case on 
    a smaller geography. Use a 50 m boundary between places and lakes.
    Places without a polygon use their lat lon and a circle is drawn
    around them.
    '''

    import geopandas as gpd
    import pandas as pd
    import shapely as shp

    allpoi = compilepoi()

    allpoiny = allpoi[allpoi['region']=='NY']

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

    joinadvanbfpoly = gpd.sjoin(advanbfpoly, lakebfpoly, how = 'left', predicate = 'intersects')

    # matched poi's
    matchadvanlake = joinadvanbfpoly[~joinadvanbfpoly['GNIS_NAM_1'].isna()]

    # categories matched to lakes
    category_intersect = matchadvanlake[['naics_code','top_category']].drop_duplicates(subset='top_category',keep='first')

    '''
        naics_code                                       top_category
    59364       721110                             Traveler Accommodation
    59378       712120  Museums, Historical Sites, and Similar Institu...
    247544      713110                        Amusement Parks and Arcades
    269304      722410              Drinking Places (Alcoholic Beverages)
    284233      713940          Other Amusement and Recreation Industries
    346500        7225                Restaurants and Other Eating Places
    650964      721214  RV (Recreational Vehicle) Parks and Recreation...
    700170         487              Scenic and Sightseeing Transportation
    736719      561599        Travel Arrangement and Reservation Services
    648119      487210       Scenic and Sightseeing Transportation, Water
    111370      451120  Sporting Goods, Hobby, and Musical Instrument ...
    92663          483                               Water Transportation
    52638         4883        Support Activities for Water Transportation
    646593        4831  Deep Sea, Coastal, and Great Lakes Water Trans...
    32133          713     Amusement, Gambling, and Recreation Industries
    2843        721310  Rooming and Boarding Houses, Dormitories, and ...
    385501      711110                          Performing Arts Companies
    132662      711310  Promoters of Performing Arts, Sports, and Simi...
    462128         722                  Food Services and Drinking Places
    98948       114210                               Hunting and Trapping
    40358       711211                                   Spectator Sports
    240863      487110        Scenic and Sightseeing Transportation, Land
    '''
    naics_code_lake = [487110, 711211, 114210, 722, 711310, 711110, 721310,
                   713, 4831, 4883, 483, 451120, 487210, 561599, 487,
                   721214, 7225, 713940, 722410, 713110, 712120, 721110]

    # category associated with lake visits (maybe)
    category_intersect = category_intersect[category_intersect.naics_code.isin(naics_code_lake)]
    return category_intersect

def poigeomlakematchny():
    ''' Returns the NAICS codes and top categories of all the poi's
    that intersect with a lake in NY state. Use NY as a test case on 
    a smaller geography. Use a 50 m boundary between places and lakes.
    Places without a polygon use their lat lon and a circle is drawn
    around them.
    '''

    import geopandas as gpd
    import pandas as pd
    import shapely as shp

    outpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/poi_geom/clean"

    print("Compiling POI data")
    allpoi = compilepoi()

    # All the relevant sub-categories that are associated with natural amenities and green places
    subcatrelevant = ['Nature Parks and Other Similar Institutions',
                    'Zoos and Botanic Gardens',
                    'Historical Sites',
                    'RV (Recreational Vehicle) Parks and Campgrounds',
                    'Scenic and Sightseeing Transportation, Land']
    
    naics_code_lake = [487110, 711211, 114210, 722, 711310, 711110, 721310,
                713, 4831, 4883, 483, 451120, 487210, 561599, 487,
                721214, 7225, 713940, 722410, 713110, 712120, 721110]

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
    allpoigdp['geometry_wkt'] = allpoigdp.geometry.to_wkt()
    allpoigdp = pd.DataFrame(allpoigdp)
    allpoigdp = allpoigdp.merge(matchadvanlake, how = "right", on = "placekey")

    print("Saving POI's")
    cleanname = "poilake_geom_match"
    cleanpath = outpath + '/' + cleanname + ".parquet"
    allpoigdp.to_parquet(cleanpath, index=False)

        

def placekeypoilakematch():
    """Outputs all the placekeys from poi's that come from the function 
    catpoilakeny and intersect with a lake. Does this for all lakes in the country"""
    import deweydatapy as ddp
    import pandas as pd
    import shapely as shp
    import matplotlib.pyplot as plt
    import geopandas as gpd
    import pyarrow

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
        subcatrelevant = ['Nature Parks and Other Similar Institutions',
                        'Zoos and Botanic Gardens',
                        'Historical Sites',
                        'RV (Recreational Vehicle) Parks and Campgrounds',
                        'Scenic and Sightseeing Transportation, Land']
        
        naics_code_lake = [487110, 711211, 114210, 722, 711310, 711110, 721310,
                    713, 4831, 4883, 483, 451120, 487210, 561599, 487,
                    721214, 7225, 713940, 722410, 713110, 712120, 721110]
        
        inus = ['US']

        outsideregion = ['HI', 'PR', 'AK']

        # Remove outside region
        temp = temp[~temp["region"].isin(outsideregion)]

        # Keep relevant sub_categories (if multiple categories needed)
        temp = temp[temp["naics_code"].isin(naics_code_lake) | (temp["sub_category"].isin(subcatrelevant))]

        # keep only in US
        temp = temp[temp["iso_country_code"].isin(inus)]

        batch = pd.concat([batch, temp], axis = 0)

    print("Saving filtered file as csv.")
    cleanname = "poi_subcatfilter"
    cleanpath = outpath + '/' + cleanname + ".csv"
    batch.to_csv(cleanpath)
    print("Done saving csv.")

    # intersect advan shapefiles with the lakepolygons
    print("Intersecting advan shapefiles with the lakepolygons.")
    print("Loading shapefiles.")
    advanpoi = pd.read_csv(cleanpath)
    # (advan keeps geom as wkt need to convert it with this code to use with geopandas)
    # safegraph (now owned by advan) uses EPSG:4326 for their CRS (https://docs.safegraph.com/docs/geometry-data)

    # make a df and gpd for poi with missing polygon_wkt
    allpoina = advanpoi[advanpoi['polygon_wkt'].isna()]
    allpoinagpd = gpd.GeoDataFrame(allpoina, geometry= gpd.points_from_xy(allpoina.latitude, allpoina.longitude), crs="EPSG:4326")
    allpoinagpddf = pd.DataFrame(allpoinagpd)
    allpoinagpddf = allpoinagpddf.drop_duplicates()
    #allpoinagpddf = allpoinagpddf.rename(columns={'geometry':'latlon'})

    # make a df and gpd for poi without missing polygon_wkt
    allpoinona = advanpoi[~advanpoi['polygon_wkt'].isna()]
    allpoinona['geometry'] = shp.from_wkt(allpoinona['polygon_wkt'])
    allpoinonagpd = gpd.GeoDataFrame(allpoinona, geometry = allpoinona.geometry, crs="EPSG:4326")
    allpoinonadf = pd.DataFrame(allpoinonagpd)

    allpoidf = pd.concat([allpoinonadf,allpoinagpddf], axis = 0)

    allpoigdp = gpd.GeoDataFrame(allpoidf, geometry= allpoidf['geometry'], crs="EPSG:4326")
    allpoigdp = allpoigdp.to_crs('ESRI:102008')

    advanpoi['geometry']= shp.from_wkt(advanpoi.polygon_wkt) 
    advanpoi = gpd.GeoDataFrame(advanpoi, geometry = advanpoi.geometry, crs="EPSG:4326") 

    # load lake data
    lakepoly = "Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp"
    lakedat = gpd.read_file(lakepoly)

    # reporject to albers north american
    print('Reprojecting shapefiles to Albers North American.')
    advanpoi = advanpoi.to_crs('ESRI:102008')
    lakedat = lakedat.to_crs('ESRI:102008')

    # Make 100 meter buffers around lakes and 100 meter buffers around poi's
    lakebf = lakedat.buffer(100)
    lakedf = pd.DataFrame(lakedat)
    lakedf['lakebuff'] = lakebf
    lakedf['lakegeom'] = lakedat['geometry']
    lakebfpoly = gpd.GeoDataFrame(lakedf, geometry = lakedf.lakebuff, crs ='ESRI:102008')

    advanpoibf = advanpoi.buffer(100)
    advanpoidf = pd.DataFrame(advanpoi)
    advanpoidf['poibuff'] = advanpoibf
    advanpoidf['advangeom'] = advanpoi['geometry']
    advanbfpoly = gpd.GeoDataFrame(advanpoidf, geometry = advanpoidf.poibuff, crs ='ESRI:102008')

    #intersect the pois with lakes
    joinadvanbfpoly = gpd.sjoin(advanbfpoly, lakebfpoly, how = 'left', predicate = 'intersects')

    #filter the unmatched places
    joinadvanlake = joinadvanbfpoly[joinadvanbfpoly.GNIS_NAM_1.notna()]

    # save the matched poi
    joinadvanlakedf = pd.DataFrame(joinadvanlake)

    joinadvanlakedf = joinadvanlakedf[["placekey","region","parent_placekey","naics_code","sub_category","location_name","GNIS_NAM_1", "COMID_1"]]

    joinadvanlakedf.columns = map(str.lower, joinadvanlakedf.columns)

    cleanname = "poilake_match"
    cleanpath = outpath + '/' + cleanname + ".parquet"
    joinadvanlakedf.to_parquet(cleanpath, index=False)

    # save ny locations

    joinadvanlakedf = joinadvanlakedf[joinadvanlakedf["iso_country_code"].isin(["NY"])]
    nyname = "poilake_match_ny"
    cleanpath = outpath + '/' + nyname + ".parquet"
    joinadvanlakedf.to_parquet(cleanpath, index=False)

    #map the matched places
    #base = joinadvanlake.plot(color = 'red', edgecolor = 'red')
    #lakedat.plot(ax=base,color = 'blue', edgecolor = 'blue')
    # map the raw data
    #base = advanpoi.plot(color = 'red', edgecolor = 'red')
    #lakedat.plot(ax=base,color = 'blue', edgecolor = 'blue')