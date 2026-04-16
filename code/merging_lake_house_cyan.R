install.packages("arrow")
install.packages("zoo")
install.packages("collapse")
install.packages("stargazer")
install.packages("arrow")
install.packages("collapse")
install.packages("data.table")
install.packages("exactextractr")
install.packages("ggplot2")
install.packages("ggmap")
install.packages("tidyverse")
install.packages("dplyr")
install.packages("plyr")
install.packages("terra")
install.packages("sf")
install.packages("raster")
install.packages("stars")
install.packages("tigris")
install.packages("png")
install.packages("jpeg")
install.packages("lubridate")
install.packages("data.table")
install.packages("arrow")
install.packages("zoo")
install.packages("collapse")
install.packages("stargazer")
install.packages("gt")
install.packages("psych")
install.packages("ggpubr")

library(ggpubr)
library(psych)
library(gt)
library(exactextractr)
library(ggplot2)
library(ggmap)
library(tidyverse)
library(dplyr)
library(plyr)
library(terra)
library(sf)
library(raster)
library(stars)
library(tigris)
library(png)
library(jpeg)
library(lubridate)
library(data.table)
library(arrow)
library(zoo)
library(collapse)
library(stargazer)

##### Lakeexample ##########
# Produces a map showing the 
# lake of your choice
# overlaid on a raster layer
############################
lakeexample <- function(cyanlayer, lakename){
  # cyanlayer is the path of the cyan raster
  # lakename is the string of the lakes name
lake_meris <- vect("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris_ny.shp")
cyancrs <- "+proj=aea +lat_0=23 +lon_0=-96 +lat_1=29.5 +lat_2=45.5 +x_0=0 +y_0=0 +datum=NAD83 +units=m +no_defs"
lake_meris <- terra::project(lake_meris, cyancrs)  
eg_lake <- terra::subset(lake_meris, lake_meris$GNIS_NAME == lakename)
eg_ext <- terra::ext(eg_lake)
eg_cyan <- rast(cyanlayer)
eg_cyan <- crop(eg_cyan, eg_ext)
plot(eg_cyan)
lines(eg_lake)
}

lakeexample("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/test_gis_out/L2018001.L3m_DAY_CYAN_CI_cyano_CYAN_CONUS_300m.tif",
            "Owasco Lake")

extract2lake <- function(cyandata, week = TRUE, func, outpath, outname){
### Extracts cyan cell values to lake polygons and builds a dataframe for each
### cyan file it reads. Each row of the dataframe is a lake cyan value over time t
### cyandata is the directory for the cyan data
### week is a boolean for if the data is weekly
### func is the summary used for the polygon extraction, see terra::mosaic for options
### outpath is the folder where the final file goes
### outname is the name of the final file
### Saves as .parquet data
### Meris file from: https://oceancolor.gsfc.nasa.gov/about/projects/cyan/ no great lakes
### But the file i use, lake_meris.shp, has great lakes because I added them to the meris file. 
### Can uniquely identify lakes by gnis_nam_1 and comid_1
  
  # Open the lake polygon file and project to cyan raster crs
  lake_meris <- vect("Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp")
  cyancrs <- "+proj=aea +lat_0=23 +lon_0=-96 +lat_1=29.5 +lat_2=45.5 +x_0=0 +y_0=0 +datum=NAD83 +units=m +no_defs"
  lake_meris <- terra::project(lake_meris, cyancrs)
  # Set working directory to the cyan weekly summaries
  setwd(cyandata)
  #extract file list from directory
  file_list <- list.files(pattern = "\\.tif$")
  # initialize the data frame as an empty data frame
  lake_cyan <- data.frame(
    AREASQKM   = double(),
    ELEVATION  = double(),
    COMID_1    = character(),
    GNIS_NAM_1 = character(),
    cyan_agg  = double(),
    year       = character(),
    week        = character())
  file_list_length <- length(file_list)
  
  # Crop lakes to correct extent
  cyan_ext <- rast(file_list[1])
  ext <- terra::ext(cyan_ext)
  lake_meris <- crop(lake_meris, ext)
  
  for (i in 1:file_list_length) {
    print(length(file_list))
    print(i)
    lake_meris_loop <- lake_meris
    rasters <- rast(file_list[[i]])
    cyanlayername <- (substring(file_list[[i]],1,18))
    # Make land cell cyan values missing #
    names(rasters) <- c(cyanlayername)
    cyan_noland <- rasters
    cyan_noland[[1]] <- ifel(rasters[[1]] == 254,
                             NA,
                             rasters[[1]]
    )
    # Convert DI cyano to CI cyano
    cyan_noland[[1]] <- 10**((cyan_noland[[1]])*0.011714-4.1870866)
    # EXTRACT MEAN CYAN CELL VALUE BY POLYGON #
    cyan_agg <- terra::extract(cyan_noland, 
                               lake_meris_loop, 
                               fun = func, na.rm = TRUE
    )  
    # extract all but the cyan values of mean_cyan
    lake_meris_loop$cyan_agg <- cyan_agg[,2]
    # transform the vector into a dataframe
    lake_mat <- as.data.frame(lake_meris_loop)
    lake_mat <- lake_mat[c('GNIS_NAM_1', 'COMID_1', 'cyan_agg')]
    # make year and week variable
    if (week == TRUE){
      lake_mat$week <- substring(cyanlayername[[1]],6,7) %>%
        as.numeric()
    }
    lake_mat$year <- substring(cyanlayername[[1]],2,5)
    # append lake_mat to lake_cyan (the final dataframe)
    lake_cyan <- rbind(lake_cyan, lake_mat)
  }
  lake_cyan$year <- as.numeric(lake_cyan$year)
  colnames(lake_cyan)[colnames(lake_cyan) == "cyan_agg"] <- func
  output_filename <- paste0(outpath, outname)
  output_filename <- paste0(output_filename, ".parquet")
  write_parquet(lake_cyan, output_filename)
  output_filename <- paste0(outpath, outname)
  output_filename <- paste0(output_filename, ".csv")
  write.csv(lake_cyan, output_filename)
}

# test weekly extract for ny
extract2lake("Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/test_extract",
             TRUE,
             'mean',
             "Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/test_extract_out/",
             "test_ny")

nycyan <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/test_extract_out/test_ny.parquet",
                       as_data_frame = TRUE)

# weekly extract for ny
extract2lake("Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_ny_weekly",
             TRUE,
             'mean',
             "Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_ny_weekly_csv/",
             "lake_summary_wk_ny")

nycyan <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_ny_weekly_csv/lake_summary_wk_ny.parquet",
                       as_data_frame = TRUE)

# weekly extract for US
extract2lake("Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_us_weekly",
             TRUE,
             'mean',
             "Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_us_weekly_csv/",
             "lake_summary_wk_us")

extract2lake("Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_us_weekly",
             TRUE,
             'max',
             "Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_us_weekly_csv/",
             "lake_summary_wk_max_us")

uscyan <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_us_weekly_csv/lake_summary_wk_us.parquet")

# Annual extract for ny
extract2lake("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_yearly_ny",
                   FALSE,
                   'mean',
                  "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_yearly_ny_csv/",
                  "lake_summary_yr_ny")

lake_yrsum <- read_parquet("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_yearly_ny_csv/lake_cyan_meris.parquet",
                    as_data_frame = TRUE)



#### Merge houselakecyan to house characteristics ####
######################################################

# Merges the house level lake data to the house characteristics data

mergehhcyanhhcharac <- function(hhcyan, hhcharac, outpath, outname){
  hhcharac  <- read_parquet(hhcharac) |> 
                subset(year >= 2018 & year <= 2022)
  hhcyan    <- read_parquet(hhcyan) 
  
  joined    <- left_join(hhcyan, hhcharac, by = c("attomid", "week", "year"))
  
  outfile_name <- paste0(outpath, outname, ".parquet")
  write_parquet(joined, outfile_name)
}

mergehhcyanhhcharac("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Housing data/Data/hhcyanbybuff.parquet",
                    "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Housing data/ny_full_house_data.parquet",
                    "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/mergedata/cyanhouse/",
                    "cyanhouse_ny")




### testing and playing with mergehhcharac

hhcharac <- "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Housing data/ny_full_house_data.parquet"
hhcyan <- "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Housing data/Data/lakehousekey/lakehousecyan_ny.parquet"

cyanraw <- read_parquet(hhcyansource)
cyanfourraw <-cyanraw[cyanraw$attomid == "168180534",]


#### Summary statistics ####
###########################

hhcyan <- read_parquet("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/mergedata/cyanhouse/cyanhouse.parquet")
hhsale <- hhcyan[complete.cases(hhcyan$TransferAmount),]


joined    <- joined %>% dplyr::mutate(totbufflake = rowSums(across(c("X5000mto10000mnumlake","X3000mto5000mnumlake","X1000mto3000mnumlake","X100mto1000mnumlake","X0mto100mnumlake")), na.rm = TRUE))
joined    <- joined %>% dplyr::mutate(meanlakearea = rowMeans(across(c("X5000mto10000mlakearea","X3000mto5000mlakearea","X1000mto3000mlakearea","X100mto1000mlakearea","X0mto100mlakearea")), na.rm = TRUE))

stargazer(joined[c("totbufflake","meanlakearea","totmeancyan","meancyan12wk")],
          title="Descriptive statistics/selected variables")

hhcomplete <- joined[complete.cases(joined$TransferAmount),]

stargazer(hhcomplete[c("totbufflake","meanlakearea","totmeancyan","meancyan12wk")], title="Descriptive statistics/selected variables")

hhcomplete <- joined[complete.cases(joined$YearBuilt),]
hhcomplete <- joined[complete.cases(joined$AreaBuilding),]

stargazer(hhcomplete[c("YearBuilt","AreaBuilding")],
          title="Descriptive statistics/selected variables")

house <- c("YearBuilt","AreaBuilding","AreaGross","Area1stFloor","AreaUpperFloors",
           "AreaLotAcres","BathCount","BedroomsCount","RoomsCount")

  hhcomplete$YearBuilt <- as.numeric(hhcomplete$YearBuilt)
  hhcomplete$TransferAmount <- as.numeric(hhcomplete$TransferAmount)
  hhcomplete$AreaGross <- as.numeric(hhcomplete$AreaGross)
  hhcomplete$AreaLotAcres <- as.numeric(hhcomplete$AreaLotAcres)
  hhcomplete$BedroomsCount <- as.numeric(hhcomplete$BedroomsCount)
  
stargazer(hhcomplete[c("YearBuilt","AreaBuilding","AreaGross","Area1stFloor","AreaUpperFloors",
                   "AreaLotAcres","BathCount","BedroomsCount","RoomsCount")],
          title="Descriptive statistics/selected variables")



# OBSOLETE

#### Merge key and lakecyan ####
################################

# Merges the lakehouse key, which shows which lake each house is near
# to the weekly cyan levels of each lake
# Lakehousekey is the path of lakehouse key data, data must be parquet
# lakecyan is the path of weekly cyan data, data must be parquet
# outpath is the path to the folder where the merged data is saved
# outname is the name of the merged data, do not include file extension
# final data is saved as a parquet file

mergekeylakecyan <- function(lakehousekey, lakecyan, outpath, outname){
  lakecyan  <- read_parquet(lakecyan, as_data_frame = FALSE) 
  joined    <- read_parquet(lakehousekey, as_data_frame = FALSE) |>
    left_join(lakecyan, by = "GNIS_NAM_1") |>
    compute() |> as.data.frame()
  outfile_name <- paste0(outpath, outname, ".parquet")
  write_parquet(joined, outfile_name)
}

mergekeylakecyan("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Housing data/Data/hhlakebuffbin.parquet",
                 "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_ny_weekly_csv/lake_summary_wk_ny.parquet",
                 "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Housing data/Data/lakehousekey/",
                 "lakehousecyan_ny")

#### lakehousejoin #####
# Joining the lake shapefile 
# to the house shapefile
#######################
# produces a dataset of houseids matched to lake characteristics at the buffer level
# also produces rolling means of cyan
# each row is a house matched to a single lake
# buffdist is the size of the buffer distance in meters
# ptsdat is the points dataset in csv or table format
# polydat is the polygon data
# outpath is the path of the matched dataset


lakehousejoin <- function(bufflist, ptsdat, polydat, lakecyan, outpath, outname){
  house <- read_parquet(ptsdat)
  # Keep distinct houses since house contains time series
  print(paste("Observations of house data:", nrow(house)))
  house <- dplyr::distinct(house, attomid, .keep_all = TRUE)
  print(paste("Number unique houses:", nrow(house)))
  # missing lat and long
  house$PropertyLatitude <- as.numeric(house$PropertyLatitude)
  house$PropertyLongitude <- as.numeric(house$PropertyLongitude)
  print(paste("Properties without latitude:", sum(is.na(house$PropertyLatitude))))
  print(paste("Properties without longitude:", sum(is.na(house$PropertyLongitude))))
  house <- house[complete.cases(house[ , c('PropertyLatitude', 'PropertyLongitude')]), ]
  house <- house[, c('attomid', 'PropertyLatitude', 'PropertyLongitude')]
  
  #convert house lat lon to point vectors
  cyancrs <- "+proj=aea +lat_0=23 +lon_0=-96 +lat_1=29.5 +lat_2=45.5 +x_0=0 +y_0=0 +datum=NAD83 +units=m +no_defs"
  house_pts <- vect(house, geom=c("PropertyLongitude", "PropertyLatitude"), crs = "+proj=longlat +datum=WGS84 +no_defs +type=crs")
  house_pts <- terra::project(house_pts, cyancrs)
  #load lake polygon data
  lake_meris_vect <- vect(polydat)
  lake_meris_vect <- terra::project(lake_meris_vect, cyancrs)
  
  houselake <- data.frame( attomid = double(),
                           buffband = character(),
                           GNIS_NAM_1 = character())
  
  for (b in 1:(length(bufflist)-1)){
    for (i in 1:length(lake_meris_vect[,1])){
      lake_buff_out <- terra::buffer(lake_meris_vect[i], width = bufflist[b])
      lake_buff_in  <- terra::buffer(lake_meris_vect[i], width = bufflist[b+1])
      buff_diff     <- terra::symdif(lake_buff_out, lake_buff_in)
      loop_ext      <- terra::ext(buff_diff)
      loop_house    <- crop(house_pts, loop_ext)
      houserowid    <- extract(buff_diff, loop_house) %>%
        filter(complete.cases(.[, 2]))
      if (nrow(houserowid)>0){ # if at least one house falls within buffer
        buffdist      <- paste0(bufflist[b+1], "mto", bufflist[b], "m")
        housesinbuff  <- house_pts[houserowid$id.y, ] %>% 
          as.data.frame() %>%
          mutate(buffband = buffdist)
        housesinbuff$GNIS_NAM_1 <- buff_diff$GNIS_NAM_1[1]
        houselake     <- rbind(houselake, housesinbuff)
      }
      print(paste0(b, " bins of ", length(bufflist)-1))
      print(paste0(i, " lakes of ", nrow(lake_meris_vect)))
    }
  }
  
  houselake       <- houselake %>%
    group_by(attomid, buffband) %>%
    dplyr::mutate(num = n()) # Adds a new column 'num' with the count of occurrences
  names(houselake)[4]<- "numlakeinbuffdist"
  
  # Merge house lake key to lakecyan
  lakecyan      <- read_parquet(lakecyan, as_data_frame = TRUE) 
  houselake     <- left_join(houselake,lakecyan, by = "GNIS_NAM_1")
  
  # Convert data to wide - make each house a unique row
  bufflake <- data.frame( attomid = character(),
                          year = double(),
                          week = double()
  )
  # Create list of columns that contain lake characteristics at the buffer level.
  # These lists will be used to complete calculations across columns to summarize
  # overall lake qualities houses experience over all buffers.
  allbuffcyan <- c()
  allbuffarea <- c()
  allbufflake <- c()
  
  for (b in 1:(length(bufflist)-1)) {
    buffb <- paste0(bufflist[b+1], "mto", bufflist[b], "m")
    print(paste0("Converting to wide: on ", buffb))
    cyanwide <- houselake[houselake$buffband == buffb,]
    cyanwide <- subset(cyanwide, year >= 2018 & year <= 2022) 
    cyanwide <- cyanwide |> group_by(attomid,year,week) |> 
      dplyr::summarize(meancyan = mean(mean, na.rm = TRUE), 
                       numlakeinbuffdist = max(numlakeinbuffdist, na.rm = TRUE),
                       meanlakearea = mean(AREASQKM, na.rm = TRUE)) |> 
      ungroup()
    cyanwide <- cyanwide[,c("attomid",
                            "year",
                            "week",
                            "meancyan",
                            "numlakeinbuffdist",
                            "meanlakearea")]
    buffname          <- paste0("meancyan", buffb)
    names(cyanwide)[4]<- buffname
    allbuffcyan       <- c(allbuffcyan, buffname)
    
    buffname          <- paste0("numlake", buffb)
    names(cyanwide)[5]<- buffname
    allbufflake       <- c(allbufflake, buffname)
    
    buffname          <- paste0("lakearea", buffb)
    names(cyanwide)[6]<- buffname
    allbuffarea       <- c(allbuffarea, buffname)
    
    bufflake          <- full_join(bufflake, cyanwide, by = c("attomid","year","week"))
  }
  #write_parquet(bufflake, "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Housing data/Data/lakehousejoinfix_.parquet")
  
  bufflake    <- bufflake %>%
    dplyr::mutate(totmeancyan = rowMeans(across(allbuffcyan), na.rm = TRUE))
  bufflake    <- bufflake %>%
    dplyr::mutate(totbufflake = rowSums(across(allbufflake), na.rm = TRUE))
  bufflake    <- bufflake %>%
    dplyr::mutate(meanlakearea = rowMeans(across(allbuffarea), na.rm = TRUE))
  
  bufflake    <- bufflake %>% ddply("attomid",
                                    transform,
                                    totmeancyan12wk = rollmean(totmeancyan, 12, align="right", na.pad=TRUE, na.rm = TRUE)
  )
  outfile_name <- paste0(outpath, outname, ".parquet")
  write_parquet(bufflake, outfile_name)
  
  #Checking if observations are uniquely identified by house,year,week
  #unique <- anyDuplicated(dplyr::select(lakecyan, attomid, year, week)) == 0
}

lakehousejoin(c(10000,5000,3000,1000,100,0),
              "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Housing data/ny_full_house_data.csv",
              "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris_ny.shp",
              "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_ny_weekly_csv/lake_summary_wk_ny.parquet",
              "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Housing data/Data/",
              "hhcyanbybuff")
# US lakehouse join
lakehousejoin(c(10000,5000,3000,1000,100,0),
              "S:/attom_yz2834/housing_bind.parquet",
              "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp",
              "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_us_weekly_csv/lake_summary_wk_us.parquet",
              "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Housing data/Data/",
              "ushhcyanbybuff")

newnewlakehousejoin <- function(buff, ptsdat, polydat, outpath){
  print("Loading house data...")
  house_pts <- vect(ptsdat)
  print("Done.")
  #convert house lat lon to point vectors
  cyancrs <- "+proj=aea +lat_0=23 +lon_0=-96 +lat_1=29.5 +lat_2=45.5 +x_0=0 +y_0=0 +datum=NAD83 +units=m +no_defs"
  print("Reprojecting house data...")
  house_pts <- terra::project(house_pts, cyancrs)
  print("Done.")
  
  #load lake polygon data
  print("Loading lake polygon data...")
  lake_meris_vect <- vect(polydat)
  print("Done.")
  print("Reprojecting lake data...")
  lake_meris_vect <- terra::project(lake_meris_vect, cyancrs)
  print("Done.")
  print("Making lake ID...")
  lake_meris_vect$lakeid <- seq_along(lake_meris_vect[,1])
  print("Done.")
  print("Making lake buffers...")
  lake_buff <- terra::buffer(lake_meris_vect, width = buff)
  print("Done.")
  print("Extracting house...")
  house_extract <- terra::extract(lake_buff, house_pts) 
  print("done")
  remove(lake_buff)
  
  print("Making house ID")
  house_pts$yid <- seq_along(house_pts[,1])
  
  print("Colnames extract")
  colnames(house_extract)[1] <- 'yid'
  
  print("Keeping non-missing houses in extract")
  house_extract <- house_extract[!is.na(house_extract$GNIS_NAM_1), ]
  
  print("Keeping relevant columns")
  house_extract <- house_extract[c("yid","GNIS_NAM_1","shore_dist","AREASQKM","SQKM","ELEVATION", "lakeid")]
  
  print("Merge extracted house and house")
  matchlakehouse <- merge(house_pts, house_extract, by.x = "yid", by.y = "yid")
  
  print("Keeping non-missing houses in merged extract")
  matchlakehouse <- matchlakehouse[!is.na(matchlakehouse$GNIS_NAM_1), ]
  
  remove(house_pts)
  
  remove(house_extract)
  
  print("make house save with columns of matchlakehouse w 1 row")
  housesave <- as.data.frame(matchlakehouse[1,])
  print("remove first and only row")
  housesave <- housesave[-1,]
  print("Add distance to lake variable")
  housesave <- cbind(housesave, data.frame(dist2lake=double()))
  print("save as arrow table")
  housesave <- arrow_table(housesave)
  
  for (i in lakelist){
    if (length(matchlakehouse[matchlakehouse$lakeid == lakelist[i],])>0){
      n<-1+n
      print(paste0("Calc distances to lake ", n, " of ", lenlist))
      dis_pts <- terra::distance(matchlakehouse[matchlakehouse$lakeid == lakelist[i],], 
                                 lake_meris_vect[lake_meris_vect$lakeid == lakelist[i],], 
                                 pairwise = FALSE, 
                                 unit="km")
      dat <- as.data.frame(matchlakehouse[matchlakehouse$lakeid == lakelist[i],])
      dat$dist2lake <- dis_pts
      dat <- arrow_table(dat)
      housesave <- rbind(housesave,dat)
    }
  }
  outfile_name <- paste0(outpath, "houselakematch", "_us", ".parquet")
  write_parquet(housesave, outfile_name)
}

newnewlakehousejoin(10000,
                    "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Housing data/housing_short_unique_us.shp",
                    "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp",
                    "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Housing data/Data/")

