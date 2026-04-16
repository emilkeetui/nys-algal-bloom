

def matchlakehousebystate(ptsdat, polydat, buffdist, outpath, overwrite = False):

    #############################
    # matchlakehousebystate matches houses to lakes and calculates the distance from lake to house
    # It does so one state at a time
    # ptsdat is the path to house shp data
    # polydat is the path to the lake shp data
    # buffdist is the max distance in meters to lakes to consider
    # outpath is a path to save the house data matched to lakes with distance calculated
    # overwrite checks if the file exists and if overwrite = False it skips files that already exist
    #############################
    
    # load required packages
    import shapely as shp
    import geopandas as gpd
    from pathlib import Path
    import numpy as np
    import pandas as pd
    import pyarrow
   

    # read house and lake shapefiles
    housepts = gpd.read_file(ptsdat)
    lakedat = gpd.read_file(polydat)
    
    # remove lake duplicates
    lakedat.drop_duplicates(subset=["GNIS_NAM_1", "geometry"])
    
    print("Number of houses in total dataset:", len(housepts))
    print("Number of lakes in total dataset:", len(lakedat))
    
    # make a unique id for each lake
    lakedat.reset_index(inplace=True)
    lakedat.rename(columns={'index':'lakeid'}, inplace = True)
    

    
    # reproject houses
    housepts = housepts.to_crs('ESRI:102008')
    lakebuff = lakebuff.to_crs('ESRI:102008')

    # make lake buffer
    lakebuff = lakedat.copy()
    lakebuff['geometry'] = lakebuff['geometry'].buffer(buffdist)
    

    
    # filter by state:
    states = housepts.state.unique()
    print(states)
    num = 0
    for s in states:

        file_path = outpath + "/" + "houselakematch" + "_" + s + ".parquet"
        file_path = Path(file_path) 
        if file_path.is_file() and not overwrite:
            print('File exists')
            num += 1
        else:
            print('Calculating for ',s)
            num += 1
            print(num, ' of ', len(states))
            housest = housepts[housepts['state']== s]
            # join housepts to lakes
            join = housest.sjoin(lakebuff, predicate="intersects")

            print("Number of houses matched within ", buffdist, "m of lakes:", len(join))
        
            # make a dataframe where house geometry is replaced with geometry of the house is near
            # first remove the pts geometry
            joinnogeom = join.drop('geometry', axis = 1)
            # keep only a few colums
            joinnogeom = joinnogeom[['attomid', 'propertyla', 'propertylo', 'index_right', 'lakeid', 'GNIS_NAM_1', 'COMID_1', 'GEOID10', 'state']]
            
            # merge the houses to the lake geometry 
            hhlakegeom = joinnogeom.merge(lakedat, how='left', on = 'lakeid')
            del joinnogeom

            # set indexes of the house data with pt geometry and lake geometry to the attomid
            hhlakegeom.set_index('attomid', inplace = True)
            join.set_index('attomid', inplace = True)

            print("length of house data: ", len(join[['propertyla']]))
            print("length of lake data: ",len(hhlakegeom[['propertyla']]))
            
            # now make the index based on row number
            hhlakegeom.reset_index(inplace=True)
            hhlakegeom.rename(columns={'index':'houseindex'}, inplace = True)
            join.reset_index(inplace=True)
            join.rename(columns={'index':'houseindex'}, inplace = True)

            # convert hhlakegeom to a geopanda
            print("Converting Hhlakegeom to a geopanda")
            hhlakegeom = gpd.GeoDataFrame(hhlakegeom, geometry = hhlakegeom["geometry"], crs = lakedat.crs)
            hhlakegeom = hhlakegeom.to_crs('ESRI:102008')

            # calculate distance between houses and lakes
            print("Calculating distances from houses to lakes")
            dist = join.distance(hhlakegeom, align=True)
            if len(join) != len(dist):
                print("Error! Number of distance calculations are not correct number.")
                return
            
            # add the distance to lake variable
            join['meters2lake'] = dist
            join['buffdist'] = buffdist
            print('Join columns: ', join.columns)

            print("removing unnecesary columns")
            # Remove unnecesary columns
            join = join[['attomid', 'propertyla', 'propertylo', 'buffdist','geometry','AREASQKM','meters2lake','GNIS_NAM_1', 'COMID_1', 'GEOID10', 'state']]

            join = join.to_wkt()

            # convert to dataframe and save
            joindf = pd.DataFrame(join)
            joindf.columns = map(str.lower, joindf.columns)
            outfile = outpath + "/" + "houselakematch" + "_" + s + ".parquet"
            print("Saving ", outfile)
            joindf.to_parquet(outfile, index=False)
            print("Done!")
            del joindf

# matchlakehousebystate("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/Data/housing_short_unique_us.shp","Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp", 40000,"Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/output", overwrite=True)
 
def combinematchlakehh(statepath, outpath, ptsdat, polydat, buffdist, overwrite=False):
    from pathlib import Path
    import numpy as np
    import pandas as pd
    import pyarrow

    matchlakehousebystate(ptsdat,
                          polydat, 
                          buffdist,
                          statepath,
                          overwrite)

    statepath = Path(statepath)
    tempfiles = list(statepath.glob('**/*.parquet'))
    
    combinestatedf = pd.read_parquet(tempfiles[0])
    num = 1
    for f in tempfiles[1:]:
        num += 1
        print('Reading and combining ', num, ' of ', len(tempfiles))
        statedf = pd.read_parquet(f)
        combinestatedf = pd.concat([combinestatedf,statedf])

    outpath = outpath + '/' + 'matchlakehouse_us' + '.parquet'
    print("Saving ", outpath)
    combinestatedf.to_parquet(outpath, index=False)
    print('Done!')

#combinematchlakehh("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/output","Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch","Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/Data/housing_short_unique_us.shp","Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp",10000,overwrite=True)
#matchlakehouse.combinematchlakehh("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/output","Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch")

def centroidmatchlakecbsacbg(cbgpath, lakepolypath, cbsapolypath, outpath, region):
    """Calculates distance from lake to CBG centroid for all lakes that lie within
    the same CBSA as the CBG."""
    import shapely as shp
    import geopandas as gpd
    from pathlib import Path
    import numpy as np
    import pandas as pd
    import matplotlib.pyplot as plt
    import pyarrow

    # read cbg, CSA, and lake shapefiles
    print('Reading in shapefiles.')
    cbg = gpd.read_file(cbgpath)
    lakedat = gpd.read_file(lakepolypath)
    cbsadat = gpd.read_file(cbsapolypath)

    # reporject to albers north american
    print('Reprojecting shapefiles to Albers North American.')
    cbg = cbg.to_crs('ESRI:102008')
    cbsadat = cbsadat.to_crs('ESRI:102008')
    lakedat = lakedat.to_crs('ESRI:102008')

    # make a unique id for each lake
    lakedat.reset_index(inplace=True)
    lakedat.rename(columns={'index':'lakeid'}, inplace = True)

    #join lakes to cbsa
    print('Matching lakes to CBSAs.')
    lakedatjoin = lakedat.sjoin(cbsadat, predicate="intersects")

    # make a dataframe where lake geometry is replaced with geometry of the cbsa it intersects
    # first remove the lake geometry
    lakedatjoinnogeom = lakedatjoin.drop(['geometry', 'index_right'], axis = 1)

    # merge the lake with no geom to the cbsa geometry 
    lakedatcbsageom = lakedatjoinnogeom.merge(cbsadat[['GEOID','geometry']], how='left', on = 'GEOID')

    # convert lakedatcbsageom to a geopanda
    lakedatcbsageom = gpd.GeoDataFrame(lakedatcbsageom, geometry = lakedatcbsageom["geometry"], crs = lakedat.crs)

    # cbgs are matched to lakes in the same cbsa as them
    # join cbg to lakes with cbsa geom
    # cbgwlakes has cbg geom but an indicator for which lakes are in the cbsa and each row is cbg and a lake
    print('Matching CBGs to lakes within their CBSAs...')

    # first create negative buffers to increase the chance of a cbg falling within a csa
    # negative buffers around the cbg of 1 meter
    print('Creating negative buffer for cbg...')
    cbgnegbuff = cbg.buffer(-1)

    # before adding the buff to the geom of algacbg we convert algacbg to a df
    cbgdf = pd.DataFrame(cbg)
    # add to algadf
    cbgdf['negbuff'] = cbgnegbuff
    # convert to geopanda with negbuff as geom
    cbgnegbuffgeom = gpd.GeoDataFrame(cbgdf, geometry=cbgdf['negbuff'], crs = cbg.crs)

    # Spatial join cbg neg buff with the lakes
    print('Joining cbgs with negative boundary to lakes with csa boundary.')
    cbgnegbuffmatchlake = cbgnegbuffgeom.sjoin(lakedatcbsageom, predicate="within")

    # convert to df, drop the negbuff, and then convert back to gdf with cbg geom as the geom
    # remove the neg buff geom and replace it with regular geom
    cbgnegbuffmatchlakedf = pd.DataFrame(cbgnegbuffmatchlake)
    cbgmatchlakedf = cbgnegbuffmatchlakedf.drop(['negbuff'], axis=1)
    cbgmatchlakecbggeom = gpd.GeoDataFrame(cbgmatchlakedf, geometry=cbgmatchlakedf['geometry'])    
    print('Done matching cbgs to lakes that lie within the lakes and cbgs csa boundary')
    
    # set index
    #newindex = cbgmatchlakecbggeom.set_index(['GEOID10', 'lakeid'])

    # remove geom from cbg and replace with lake geom of corresponding lake
    cbgwlakesnogeom = cbgmatchlakecbggeom.drop('geometry', axis=1)
    
    #cbg centroid
    cbgcentroid = cbgmatchlakecbggeom.centroid
    cbgcentroidgeom = cbgwlakesnogeom.copy()
    cbgcentroidgeom['centroid'] = cbgcentroid
    print('Cent geom')
    print(cbgcentroidgeom.centroid.head())
    print('Cbg geom')
    print(cbgmatchlakecbggeom.geometry.head())
    del cbgmatchlakecbggeom
    cbgmatchlakecbggeom = gpd.GeoDataFrame(cbgcentroidgeom, geometry=cbgcentroidgeom['centroid'],crs=cbsadat.crs)

    # merge the lake geom to the cbg with no geom
    cbgwlakegeom = cbgwlakesnogeom.merge(lakedat, how = 'left', on = 'lakeid')

    # convert to geodataframe
    cbgwlakegeom = gpd.GeoDataFrame(cbgwlakegeom, geometry = cbgwlakegeom["geometry"])

    # set index of cbgwith cbg geom and cbgwlakesnogeom
    cbgwlakegeom.set_index(['GEOID10', 'lakeid'], inplace=True)
    cbgmatchlakecbggeom.set_index(['GEOID10', 'lakeid'], inplace=True)

    # check if the cbg and lake dfs are the same size
    if cbgwlakegeom.shape[0] != cbgmatchlakecbggeom.shape[0]:
        print("Error! Number of distance calculations are not correct number.")
        return
    
    # calculate distance
    print('Calculate distance from each CBG to each lake in their CBSA.')
    dist = cbgwlakegeom.distance(cbgmatchlakecbggeom, align=True)

    # add the distance to lake variable
    cbgmatchlakecbggeom['cbgcentmeters2lake'] = dist

    # convert to dataframe and save
    print('Saving the file as parquet.')
    cbgmatchlakecbggeom = cbgmatchlakecbggeom.to_wkt()
    cbgmatchlakecbggeomdf = pd.DataFrame(cbgmatchlakecbggeom)
    del cbgmatchlakecbggeom
    outfile = outpath + "/" + "cbglakematch" + "_" + region + ".parquet"
    cbgmatchlakecbggeomdf.to_parquet(outfile, index=False)
    print("Done!")


# matchlake house by state
# matchlakehousebystate("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/Data/housing_short_unique_us.shp","Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp", 20000,"Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/output")

# new york houses
#matchlakehouse("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/Data/housing_short_unique_ny.shp", "Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris_ny.shp", 20000, "Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/", "ny")

# new york houses new housing short unique with python and cbg code
# matchlakehouse(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\Housing data\Data\housing_short_unique_ny.shp", "Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris_ny.shp", 10000, "Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/", "ny")
# us houses
#matchlakehouse("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/Data/housing_short_unique_us.shp", "Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp", 20000, "Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/", "us")

#    cbg = "Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbg/nat_cbg.shp"
#    lakepoly = "Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp"
#    cbsapoly = "Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbsa/nat_cbsa.shp"

#matchlakecbg("Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbg/nat_cbg.shp","Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp","Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbsa/nat_cbsa.shp","Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data","us")
#matchlakehouse.centroidmatchlakecbsacbg("Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbg/nat_cbg.shp","Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp","Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbsa/nat_cbsa.shp","Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data","us")


#centroidmatchlakecbg("Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbg/nat_cbg.shp", "Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp", 10000)

def centroidmatchlakecbg(cbgpath, lakepolypath, maxlakedist):
    """Calculates distance from lake to CBG centroid within a certain distance of the lake.
    Outputs a file with cbg wkt geometry and distance to closest lake, and if within distance x of a lake"""

    import shapely as shp
    import geopandas as gpd
    from pathlib import Path
    import numpy as np
    import pandas as pd
    import matplotlib.pyplot as plt
    import pyarrow

    # read cbg, CBSA, and lake shapefiles
    print('Reading in shapefiles.')
    cbg = gpd.read_file(cbgpath)
    lakedat = gpd.read_file(lakepolypath)

    # reporject to albers north american
    print('Reprojecting shapefiles to Albers North American.')
    cbg = cbg.to_crs('ESRI:102008')
    lakedat = lakedat.to_crs('ESRI:102008')

    # make a unique id for each lake
    lakedat.reset_index(inplace=True)
    lakedat.rename(columns={'index':'lakeid'}, inplace = True)

    print("Making lake buffer")
    # make lake buffer of x meters
    lakebuff = lakedat.buffer(maxlakedist)
    # before adding the buff to the geom of lakebuff we convert to a df
    lakedatdf = pd.DataFrame(lakedat)
    lakedatdf['lakebuff'] = lakebuff
    # convert to geopanda with buff as geom
    lakebuff = gpd.GeoDataFrame(lakedatdf, geometry=lakedatdf['lakebuff'], crs = lakedat.crs)

    #join lakes to cbg
    print('Matching lakes to cbgs.')
    cbgpoly = cbg.sjoin(lakebuff, predicate="intersects")
    cbgpoly.reset_index(inplace=True, drop=True)

    # from cbgpoly make two dataframes - one with cbg geom and one with lake poly
    cbgpoly = cbgpoly.drop(['lakebuff', 'index_right'], axis = 1)

    # merge the cbg with no geom (cbglakepoly) to the lake geometry and make a geopanda
    cbglakepoly = cbgpoly.drop(['geometry'], axis = 1) 
    cbglakepoly = cbglakepoly.merge(lakedat, how='left', on = ['lakeid', 'AREASQKM', 'FCODE', 'COMID_1', 'GNIS_NAM_1'])
    cbglakepoly = gpd.GeoDataFrame(cbglakepoly, geometry = cbglakepoly["geometry"], crs = lakedat.crs)

    if cbglakepoly.shape[0] != cbgpoly.shape[0]:
        print("Error! Number of distance calculations are not correct number.")
        return

    print("Calculating distance from CBG to lake")
    dist = cbglakepoly.distance(cbgpoly, align=True)

    print("Calculating distance from CBG to lake")
    cbgpoly['cbgdist2lk'] = dist
        
    cbgpoly = cbgpoly.groupby(['STATEFP10', 'COUNTYFP10', 'TRACTCE10', 'BLKGRPCE10', 'GEOID10',
       'NAMELSAD10', 'MTFCC10', 'FUNCSTAT10', 'ALAND10', 'AWATER10',
       'INTPTLAT10', 'INTPTLON10', 'COUNTYFP', 'STATEFP', 'geometry']).agg({'cbgdist2lk': 'min'})
    cbgpoly.reset_index(inplace=True)

    mergedf = cbg.merge(cbgpoly, how='left', on = ['STATEFP10', 'COUNTYFP10', 'TRACTCE10', 'BLKGRPCE10', 'GEOID10',
       'NAMELSAD10', 'MTFCC10', 'FUNCSTAT10', 'ALAND10', 'AWATER10',
       'INTPTLAT10', 'INTPTLON10', 'COUNTYFP', 'STATEFP', 'geometry'])
    
    print("Binary var for min dist to lake")
    mergedf['cbgmind2lk'] = mergedf['cbgdist2lk'].apply(lambda x: 1 if x > 10000 else 0)
    
    mergedf.columns = map(str.lower, mergedf.columns)

    mergeshp = gpd.GeoDataFrame(mergedf, geometry = mergedf["geometry"], crs = cbg.crs)

    print("Saving shapefile")
    mergeshp.to_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/cbgdist2lake_us.shp", index=False)

    print("Saving NY shapefile")
    mergeshp = mergeshp[mergeshp['geoid10'].str.startswith('36')]

    mergeshp.to_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/cbgdist2lake_ny.shp", index=False)
    print("Done!")


def cbgtopoidist():
    """Calculates distance from lake POI to CBG centroid for all lake POI's that lie within
    the same CBSA as the CBG."""
    import geopandas as gpd
    import pandas as pd
    import os

    # file bases
    cbgdirectory = "Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbg"
    poidirectory = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/poi_geom/clean"
    outpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/cbsa_data/rec_dd_data/cbg_dist2_poi"

    # cbg's
    files = os.listdir(cbgdirectory)

    # Filter files that start with 'poilake_match_cbsa_' and end with '.parquet'
    cbg_files = [file for file in files if file.startswith('cbg_cbsa_') and file.endswith('.shp')]

    loopcount = 0
    for file in cbg_files:
        loopcount += 1
        print(f"File {loopcount} of {len(cbg_files)}")
        # read cbg, CSA, and lake shapefiles
        print('Reading in shapefiles.')
        cbg_path = cbgdirectory + '/' + file
        cbg = gpd.read_file(cbg_path)
        cbgcbsageoid = file[-9:-4]
        poifile = poidirectory + "/poilake_match_cbsa" + cbgcbsageoid + ".shp"
        poi = gpd.read_file(poifile)

        # reporject to albers north american
        print('Reprojecting shapefiles to Albers North American.')
        cbg = cbg.to_crs('ESRI:102008')
        poi = poi.to_crs('ESRI:102008')
        cbgcrs = cbg.crs
        poicrs = poi.crs

        #cbg centroid
        cbgcentroid = cbg.centroid
        cbg['cbgcentroid'] = cbgcentroid
        cbg = gpd.GeoDataFrame(cbg, geometry=cbg['cbgcentroid'], crs=cbg.crs)
        cbg = cbg.drop(columns=['geometry'])

        #poi centroid
        poicentroid = poi.centroid
        poi['poicentroid'] = poicentroid
        poi = gpd.GeoDataFrame(poi, geometry=poi['poicentroid'], crs=poi.crs)
        poi = poi.drop(columns=['geometry', 'csafp', 'cbsafp', 'geoid',
                                'name', 'namelsad', 'lsad', 'memi',
                                'mtfcc', 'intptlat', 'intptlon'])

        # make cartesian product of poi's and cbg's
        certprod = cbg.merge(poi, how = "cross")

        certprod_poi = gpd.GeoDataFrame(certprod, geometry=certprod.poicentroid, crs=poicrs)
        certprod_cbg = gpd.GeoDataFrame(certprod, geometry=certprod.cbgcentroid, crs=cbgcrs)

        # check if the cbg and poi crs are the same
        if certprod_poi.crs != certprod_cbg.crs:
            print("Error! Crs of CBG and POI are not the same.")
            return
        
        print('Calculating distance from each CBG cent to each POI cent.')
        dist = certprod_cbg.distance(certprod_poi, align=True)

        # add the distance to lake variable
        certprod_cbg['cbgcentmeters2poicent'] = dist

        # convert to dataframe and save
        print('Saving the file as parquet.')
        certprod_cbg = pd.DataFrame(certprod_cbg)
        certprod_cbg = certprod_cbg.drop(columns=['cbgcentroid', 'poicentroid', 'geometry'])
        print(certprod_cbg.columns)
        outfile = outpath + "/" + "cbgdist2poi" + "_" + file[-9:-4] + ".parquet"
        certprod_cbg.to_parquet(outfile, index=False)
        print("Done!")

def cbgtopoidistcbsa45300():
    """Calculates distance from lake POI to CBG centroid for all lake POI's that lie within
    the same CBSA as the CBG."""
    import geopandas as gpd
    import pandas as pd
    import os

    # file bases
    cbgdirectory = "Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbg"
    poidirectory = "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/poi_geom/clean"
    outpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/cbsa_data/rec_dd_data/cbg_dist2_poi"

    # cbg's
    files = os.listdir(cbgdirectory)

    # Filter files that start with 'poilake_match_cbsa_45300' and end with '.parquet'
    cbg_files = [file for file in files if file.startswith('cbg_cbsa_45300') and file.endswith('.shp')]

    loopcount = 0
    for file in cbg_files:
        loopcount += 1
        print(f"File {loopcount} of {len(cbg_files)}")
        # read cbg, CSA, and lake shapefiles
        print('Reading in shapefiles.')
        cbg_path = cbgdirectory + '/' + file
        cbg = gpd.read_file(cbg_path)
        cbgcbsageoid = file[-9:-4]
        poifile = poidirectory + "/poilake_match_cbsa" + cbgcbsageoid + ".shp"
        poi = gpd.read_file(poifile)

        # reporject to albers north american
        print('Reprojecting shapefiles to Albers North American.')
        cbg = cbg.to_crs('ESRI:102008')
        poi = poi.to_crs('ESRI:102008')
        cbgcrs = cbg.crs
        poicrs = poi.crs

        #cbg centroid
        cbgcentroid = cbg.centroid
        cbg['cbgcentroid'] = cbgcentroid
        cbg = gpd.GeoDataFrame(cbg, geometry=cbg['cbgcentroid'], crs=cbg.crs)
        cbg = cbg.drop(columns=['geometry'])

        #poi centroid
        poicentroid = poi.centroid
        poi['poicentroid'] = poicentroid
        poi = gpd.GeoDataFrame(poi, geometry=poi['poicentroid'], crs=poi.crs)
        poi = poi.drop(columns=['geometry', 'csafp', 'cbsafp', 'geoid',
                                'name', 'namelsad', 'lsad', 'memi',
                                'mtfcc', 'intptlat', 'intptlon'])

        # make cartesian product of poi's and cbg's
        certprod = cbg.merge(poi, how = "cross")

        certprod_poi = gpd.GeoDataFrame(certprod, geometry=certprod.poicentroid, crs=poicrs)
        certprod_cbg = gpd.GeoDataFrame(certprod, geometry=certprod.cbgcentroid, crs=cbgcrs)

        # check if the cbg and poi crs are the same
        if certprod_poi.crs != certprod_cbg.crs:
            print("Error! Crs of CBG and POI are not the same.")
            return
        
        print('Calculating distance from each CBG cent to each POI cent.')
        dist = certprod_cbg.distance(certprod_poi, align=True)

        # add the distance to lake variable
        certprod_cbg['cbgcentmeters2poicent'] = dist

        # convert to dataframe and save
        print('Saving the file as parquet.')
        certprod_cbg = pd.DataFrame(certprod_cbg)
        certprod_cbg = certprod_cbg.drop(columns=['cbgcentroid', 'poicentroid', 'geometry'])
        print(certprod_cbg.columns)
        outfile = outpath + "/" + "cbgdist2poi" + "_" + file[-9:-4] + ".parquet"
        certprod_cbg.to_parquet(outfile, index=False)
        print("Done!")

#centroidmatchlakecbsacbg("Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbg/nat_cbg.shp",
#                         "Z:/ek559/health_algal_blooms/advan_data/lake_places/clean/poilake_geom_match.shp",
#                         "Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbsa/nat_cbsa.shp")



#####
# OBSELETE CODE
###

def matchlakehouse(ptsdat, polydat, buffdist, outpath, region):

    #############################
    # Obselete because it uses more than 10 gb of ram to calculate for the whole country

    # matchlakehouse matches houses to lakes and calculates the distance from lake to house
    # ptsdat is the path to points data
    # polydat is the path to the lake data
    # buffdist is the max distance in meters to lakes to consider
    # outpath is a path to save the house data matched to lakes with distance calculated
    # region is a string referring to the region under study
    #############################
    
    # load required packages
    import shapely as shp
    import geopandas as gpd
    from pathlib import Path
    import numpy as np
    import pandas as pd
    import pyarrow
    
    # read house and lake shapefiles
    housepts = gpd.read_file(ptsdat)
    lakedat = gpd.read_file(polydat)
    
    # remove lake duplicates
    lakedat.drop_duplicates(subset=["GNIS_NAM_1", "geometry"])
    
    print("Number of houses in total dataset:", len(housepts))
    print("Number of lakes in total dataset:", len(lakedat))
    
    # make a unique id for each lake
    lakedat.reset_index(inplace=True)
    lakedat.rename(columns={'index':'lakeid'}, inplace = True)
    
    # make lake buffer
    lakebuff = lakedat.copy()
    lakebuff['geometry'] = lakebuff['geometry'].buffer(buffdist)
    
    # reproject houses
    housepts = housepts.to_crs('ESRI:102008')
    lakebuff = lakebuff.to_crs('ESRI:102008')
    
    # join housepts to lakes
    join = housepts.sjoin(lakebuff, predicate="intersects")
    del lakebuff
    del housepts
    print("Number of houses matched within ", buffdist, "m of lakes:", len(join))
    
    # make a dataframe where house geometry is replaced with geometry of the lake house is near
    # first remove the pts geometry
    joinnogeom = join.drop('geometry', axis = 1)
    # keep only a few colums
    joinnogeom = joinnogeom[['attomid', 'PropertyLa', 'PropertyLo', 'index_right', 'lakeid', 'GNIS_NAM_1', 'COMID_1', 'GEOID10']]
    
    # merge the houses to the lake geometry 
    hhlakegeom = joinnogeom.merge(lakedat, how='left', on = 'lakeid')
    
    # set indexes of the house data with pt geometry and lake geometry to the attomid
    hhlakegeom.set_index('attomid', inplace = True)
    join.set_index('attomid', inplace = True)

    print("length of house data: ", len(join[['PropertyLa']]))
    print("length of lake data: ",len(hhlakegeom[['PropertyLa']]))
    
    # now make the index based on row number
    hhlakegeom.reset_index(inplace=True)
    hhlakegeom.rename(columns={'index':'houseindex'}, inplace = True)
    join.reset_index(inplace=True)
    join.rename(columns={'index':'houseindex'}, inplace = True)

    # convert hhlakegeom to a geopanda
    print("Converting Hhlakegeom to a geopanda")
    hhlakegeom = gpd.GeoDataFrame(hhlakegeom, geometry = hhlakegeom["geometry"], crs = lakedat.crs)
    hhlakegeom = hhlakegeom.to_crs('ESRI:102008')
    del lakedat

    # calculate distance between houses and lakes
    print("Calculating distances from houses to lakes")
    dist = join.distance(hhlakegeom, align=True)
    if len(join) != len(dist):
        print("Error! Number of distance calculations are not correct number.")
        return
    
    # add the distance to lake variable
    join['meters2lake'] = dist
    join['buffdist'] = buffdist
    print('Join columns: ', join.columns)

    print("removing unnecesary columns")
    # Remove unnecesary columns
    join = join[['attomid', 'PropertyLa', 'PropertyLo', 'buffdist','geometry','AREASQKM','meters2lake','GNIS_NAM_1', 'COMID_1', 'GEOID10']]

    join = join.to_wkt()

    # convert to dataframe and save
    joindf = pd.DataFrame(join)
    del join
    joindf.columns = map(str.lower, joindf.columns)
    outfile = outpath + "houselakematch" + "_" + region + ".parquet"
    print("Saving ", outfile)
    joindf.to_parquet(outfile, index=False)
    print("Done!")