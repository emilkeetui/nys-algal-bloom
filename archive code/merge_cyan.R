#### Packages ####
##################

install.packages("tidyverse")
install.packages("dplyr")
install.packages("ggmap")
install.packages("plyr")
install.packages("terra")
install.packages("sf")
install.packages("raster")
install.packages("exactextractr")
install.packages("ggplot2")
install.packages("stars")
install.packages("tigris")
install.packages("png")
install.packages("jpeg")
install.packages("lubridate")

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


### Merge Geotiff Data ####
# Function cyanmergegeotiff
# merging different geotiff tiles 
# from a region with multiple tiles into one file.
# Takes the raw data path, region ("us", or "ny")
# output path, and if you want 
# a count of progress
# output file structure: 
# L201801001.L3m_DAY_CYAN_CI_cyano_us =
# LYEARWKDAY.L3m_DAY_CYAN_CI_cyano_us
###########################

cyanmergegeotiff <- function(rawpath, outpath, print_prog = FALSE, region){
cyandata <- rawpath

setwd(cyandata)

file_list <- list.files(pattern = "\\.tif$")

# L2018001.L3m_DAY_CYAN_CI_cyano_CYAN_CONUS_300m_7_2
# Create a list of lists, where each sublist contains files with the same first 46 characters
grouped_files <- split(file_list, substr(file_list,1, 46))

for (i in seq_along(grouped_files)) {
  ithgroup <-grouped_files[[i]]
  rasters <- lapply(ithgroup, rast)
  coll <- sprc(rasters)
  merged_rast <- merge(coll)
  
  #date conversion#
  date_str <- paste(substr(grouped_files[[i]][1], start = 2, stop = 5), 
                    substr(grouped_files[[i]][1], start = 6, stop = 8), sep = "-")
  converted_date <- as.Date(date_str, format = "%Y-%j")
  iso_week <- isoweek(converted_date)
  iso_year <- isoyear(converted_date)
  ##
  output_filename <- paste0("L", iso_year)
  if (iso_week<10){
    iso_week <- paste0("0", iso_week)
  }
  output_filename <- paste0(output_filename, iso_week)
  output_filename <- paste0(output_filename, substr(grouped_files[[i]][1], start = 6, stop = 30) )
 # output_filename <- substr(grouped_files[[i]][1], start = 1, stop = 30)
  if (print_prog == TRUE) {
    print(substr(grouped_files[[i]][1], start = 2, stop = 8))
  }
  if (region == "us"){
    output_filename <- paste0(output_filename, "_us.tif")
  }
  if (region == "ny"){
    output_filename <- paste0(output_filename, "_ny.tif")
  }
  output_filename <- paste0(outpath, output_filename)
  writeRaster(merged_rast, filename = output_filename, overwrite=TRUE)
}
}

#### Run cyanmergegeotiff for US ####
cyanmergegeotiff("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_us_daily_raw",
                 "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_us_daily_merged/",
                 "us",
                 print_prog = TRUE)


#### Run cyanmergegeotiff for NY ####
cyanmergegeotiff("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_ny_daily_raw",
                 "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_ny_daily_merged/",
                 "ny",
                 print_prog = TRUE)


### Merge Geotiff Data ####
# Function cyanweekagg
# aggregating geotiff files that cover the same area over a week different geotiff tiles 
# Takes the raw data path, region ("us", or "ny")
# output path, and if you want 
# a count of progress
# output file structure: 
# L201801.L3m_WEEK_MAX_CYAN_CI_cyano_ny =
# LYEARWK.L3m_week_agg_CYAN_CI_cyano_region
###########################

cyanweekagg <- function(cyandata, region, print_prog = FALSE, outpath){
  setwd(cyandata)
  file_list <- list.files(pattern = "\\.tif$")
  file_list <- sort(file_list)
  #L201801001.L3m_DAY_CYAN_CI_cyano_ny
  # creates grouped lists for files that share the same 7 characters
  grouped_files <- split(file_list, substr(file_list,1, 7))
  for (i in seq_along(grouped_files)) {
    ithgroup <-grouped_files[[i]]
    rasters <- lapply(ithgroup, rast)
    spat_col <- sprc(rasters)
    m <- mosaic(spat_col, fun="max")
    # save grouped file
    output_filename <- paste0("L", substr(grouped_files[[i]][1], start = 2, stop = 7))
    output_filename <- paste0(output_filename, ".L3m_WEEK_MAX_CYAN_CI_cyano")
    if (print_prog == TRUE) {
      print(substr(output_filename, start = 2, stop = 7))
    }
    if (region == "us"){
      output_filename <- paste0(output_filename, "_us.tif")
    }
    if (region == "ny"){
      output_filename <- paste0(output_filename, "_ny.tif")
    }
    output_filename <- paste0(outpath, output_filename)
    writeRaster(m, filename = output_filename, overwrite=TRUE)
  }
}    

# Run cyanweekagg for ny #
cyanweekagg("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_ny_daily_merged",
            "ny",
            print_prog = TRUE,
            "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_ny_weekly/"
            )

# Run cyanweekagg for us #
cyanweekagg("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_us_daily_merged",
            "us",
            print_prog = TRUE,
            "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_us_weekly/"
            )


system("shutdown -l")

### Aggregating CyAN to the year ####
############################################

yearagg <- function(cyandata, func, outfile){
# aggregates the daily observations of cyan to an annual raster
# cyandata is the path of the daily files
# func is the aggregation function, a string eg max, mean see terra::mosaic for funcs
# outfile is the path to save the aggregated data
  
setwd(cyandata)

file_list <- list.files(pattern = "\\.tif$")

file_list <- sort(file_list)

for (x in 2018:2023){
  x_string <- toString(x)
  grouped_list <- list()
  for (num in 1:length(file_list)){
    if (substring(file_list[[num]],2,5)==x_string){
      grouped_list <- c(grouped_list, file_list[[num]])
    }
  }
  
  if (length(grouped_list) != 0){
  rasters <- lapply(grouped_list, rast)
  spat_col <- sprc(rasters)
  m <- mosaic(spat_col, fun=func)
  output_filename <- paste0("L", x_string)
  output_filename <- paste0(output_filename, ".L3m_YEAR_MAX_CYAN_300m")
  output_filename <- paste0(output_filename, ".tif")
  output_filename <- paste0("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_yearly/", output_filename)
  writeRaster(m, filename = output_filename, overwrite=TRUE)
  }
}
}

yearagg("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_merged"
        , "mean"
        ,"//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_yearly/")

system("shutdown -l")

### Plot& save aggregate yearly summaries ####
##############################################

cyandata <- "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_yearly"

setwd(cyandata)

file_list <- list.files(pattern = "\\.tif$")

file_list <- sort(file_list)

# Download state shapefile
nys_boundary <- states(cb = TRUE, resolution = "500k")
nys_boundary <- vect(nys_boundary)

# Reproject nys boundary to cyan projection
cyancrs <- "+proj=aea +lat_0=23 +lon_0=-96 +lat_1=29.5 +lat_2=45.5 +x_0=0 +y_0=0 +datum=NAD83 +units=m +no_defs"
nys_boundary <- terra::project(nys_boundary, cyancrs)

### Crop lake view to same extent as cyan ###
# CyAN extent: 1034403, 2234403, 2114826, 2714826
cyan_ext <- ext(1034403, 2234403, 2114826, 2714826)
lake <- crop(lake, cyan_ext)
lake2 <- crop(lake2, cyan_ext)
nys_boundary <- crop(nys_boundary, cyan_ext)


for (x in 2018:2023){
  x_string <- toString(x)
  grouped_list <- list()
  for (num in 1:length(file_list)){
    if (substring(file_list[[num]],2,5)==x_string){
      ny_maxsum <- rast(file_list[[num]])
      plot(ny_maxsum)
      terra::lines(nys_boundary)
      output_filename <- paste0("max_cyan_", x_string)
      output_filename <- paste0(output_filename, ".png")
      ggplot2::ggsave(output_filename)
    }
  }
}


### Plot Meris and esri lakes onto the year aggregates raster ####
##################################################################

cyandata <- "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_yearly"

setwd(cyandata)

file_list <- list.files(pattern = "\\.tif$")

file_list <- sort(file_list)

# Download lake shapefile

# Downloaded from: https://hub.arcgis.com/datasets/esri::usa-detailed-water-bodies/explore
lake_esri <- vect("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/USA_Detailed_Water_Bodies/USA_Detailed_Water_Bodies.shp")

# Alternate file from: https://oceancolor.gsfc.nasa.gov/about/projects/cyan/ no great lakes
lake_meris <- vect("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/updatedValidLakes.shp")

# Match the CRS in lake to CyAN's CRSc #
# CyAN CRS: "+proj=aea +lat_0=23 +lon_0=-96 +lat_1=29.5 +lat_2=45.5 +x_0=0 +y_0=0 +datum=NAD83 +units=m +no_defs"
lake_meris

cyancrs <- "+proj=aea +lat_0=23 +lon_0=-96 +lat_1=29.5 +lat_2=45.5 +x_0=0 +y_0=0 +datum=NAD83 +units=m +no_defs"

lake_meris <- terra::project(lake_meris, cyancrs)
lake_esri <- terra::project(lake_esri, cyancrs)

### Crop lake view to same extent as cyan ###
# CyAN extent: 1034403, 2234403, 2114826, 2714826
cyan_ext <- ext(1034403, 2234403, 2114826, 2714826)
lake_meris <- crop(lake_meris, cyan_ext)
lake_esri <- crop(lake_esri, cyan_ext)

### Remove all polygons except lake/pond and reservoir ###
lake_esri <- subset(lake_esri, lake_esri$FTYPE == "Lake/Pond" | lake_esri$FTYPE == "Reservoir")

ny_maxsum <- rast(file_list[[1]])
plot(ny_maxsum)
terra::lines(lake_meris)

ny_maxsum <- rast(file_list[[1]])
plot(ny_maxsum)
terra::lines(lake_esri)

### Extracting cyan data to lake shapefiles ####
# ESRI #
############################################

###  Lake/pond Shapefiles ### 

# Downloaded from: https://hub.arcgis.com/datasets/esri::usa-detailed-water-bodies/explore
lake_esri <- vect("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/USA_Detailed_Water_Bodies/USA_Detailed_Water_Bodies.shp")

# Alternate file from: https://oceancolor.gsfc.nasa.gov/about/projects/cyan/ no great lakes
lake_meris <- vect("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/updatedValidLakes.shp")

nys_boundary <- states(cb = TRUE, resolution = "500k")
nys_boundary <- vect(nys_boundary)

# Match the CRS in lake to CyAN's CRSc #
# CyAN CRS: "+proj=aea +lat_0=23 +lon_0=-96 +lat_1=29.5 +lat_2=45.5 +x_0=0 +y_0=0 +datum=NAD83 +units=m +no_defs"
lake_esri
lake_meris

cyancrs <- "+proj=aea +lat_0=23 +lon_0=-96 +lat_1=29.5 +lat_2=45.5 +x_0=0 +y_0=0 +datum=NAD83 +units=m +no_defs"

lake_esri <- terra::project(lake_esri, cyancrs)
lake_meris <- terra::project(lake_meris, cyancrs)
nys_boundary <- terra::project(nys_boundary, cyancrs)

### Crop lake view to same extent as cyan ###
# CyAN extent: 1034403, 2234403, 2114826, 2714826
cyan_ext <- ext(1034403, 2234403, 2114826, 2714826)
lake_esri <- crop(lake_esri, cyan_ext)
lake_meris <- crop(lake_meris, cyan_ext)
nys_boundary <- crop(nys_boundary, cyan_ext)

### Remove all polygons except lake/pond and reservoir ###
lake_esri <- subset(lake_esri, lake_esri$FTYPE == "Lake/Pond" | lake_esri$FTYPE == "Reservoir")


### Set working directory to the cyan weekly summaries
cyandata <- "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_weekly"

setwd(cyandata)

### extract file list from directory
file_list <- list.files(pattern = "\\.tif$")

### Extract each lake mean cyan and append each week into one data set ###

# initialize the data frame as an empty data frame
lake_cyan <- data.frame( Join_Count = character(),
                         TARGET_FID = character(),
                         COMID      = character(),
                         FDATE      = character(),
                         RESOLUTION = character(),
                         GNIS_ID    = character(),
                         GNIS_NAME  = character(),
                         AREASQKM   = double(),
                         ELEVATION  = double(),
                         REACHCODE  = character(),
                         FTYPE      = character(),
                         FCODE      = character(),
                         SHAPE_LENG = double(),
                         SHAPE_AREA = double(),
                         shore_dist = double(),
                         max_window = double(),
                         POINTID    = character(),
                         COMID_1    = character(),
                         GNIS_NAM_1 = character(),
                         new_flag   = character(),
                         mean_cyan  = double(),
                         year       = character(),
                         day        = character())

file_list_length <- length(file_list)
for (i in 1:file_list_length) {
  print(length(file_list))
  print(i)
  lake_esri_loop <- lake_esri
  rasters <- rast(file_list[[1]])
  cyanlayername <- (substring(file_list[[i]],1,15))
  
  # Make land cell cyan values missing #
  names(rasters) <- c(cyanlayername)
  cyan_noland <- rasters
  cyan_noland[[1]] <- ifel(rasters[[1]] > 253,
                          NA,
                          rasters[[1]]
                          )
  print("extracted layer with no land")
  # EXTRACT MEAN CYAN CELL VALUE BY POLYGON #
  mean_cyan <- terra::extract(cyan_noland, 
                              lake_esri_loop, 
                              fun = mean, na.rm=TRUE
                              )  
  print("extracted mean layer to lakes")
  
  # extract all but the cyan values of mean_cyan
  lake_esri_loop$mean_cyan <- mean_cyan[,2]
  
  # transform the vector into a dataframe
  lake_mat <- as.data.frame(lake_esri_loop)
  print("converted spatvec to matrix")
  
  # make year and day variable
  lake_mat$year <- substring(cyanlayername[[1]],2,5)
  lake_mat$day <- substring(cyanlayername[[1]],6,8)
    
  # append lake_mat to lake_cyan (the final dataframe)
  lake_cyan <- rbind(lake_cyan, lake_mat)
}

lake_cyan <- lake_cyan[complete.cases(lake_cyan[ , c('NAME')]), ] 

gsub(",", "", lake_cyan$NAME)

lake_cyan$year <- as.numeric(lake_cyan$year)

output_filename <- paste0("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_weekly_extracted_csv/", 
                          "lake_cyan_esri.csv")
write.table(lake_cyan, output_filename)

lake_cyan <- lake_cyan[complete.cases(lake_cyan[ , c('mean_cyan')]), ]

output_filename <- paste0("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_weekly_extracted_csv/", 
                          "lake_cyan_esri_nona.csv")
write.table(lake_cyan, output_filename)

#### Extract each lake mean cyan and append each week into one data set using MERIS ####
# Extracting mean cyan with MERIS DOES NOT WORK. ALL lakes are empty!!##

# Alternate file from: https://oceancolor.gsfc.nasa.gov/about/projects/cyan/ no great lakes
lake_meris <- vect("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/updatedValidLakes.shp")

nys_boundary <- states(cb = TRUE, resolution = "500k")
nys_boundary <- vect(nys_boundary)

# Match the CRS in lake to CyAN's CRSc #
# CyAN CRS: "+proj=aea +lat_0=23 +lon_0=-96 +lat_1=29.5 +lat_2=45.5 +x_0=0 +y_0=0 +datum=NAD83 +units=m +no_defs"
lake_esri
lake_meris

cyancrs <- "+proj=aea +lat_0=23 +lon_0=-96 +lat_1=29.5 +lat_2=45.5 +x_0=0 +y_0=0 +datum=NAD83 +units=m +no_defs"

lake_esri <- terra::project(lake_esri, cyancrs)
lake_meris <- terra::project(lake_meris, cyancrs)
nys_boundary <- terra::project(nys_boundary, cyancrs)

### Crop lake view to same extent as cyan ###
# CyAN extent: 1034403, 2234403, 2114826, 2714826
cyan_ext <- ext(1034403, 2234403, 2114826, 2714826)
lake_esri <- crop(lake_esri, cyan_ext)
lake_meris <- crop(lake_meris, cyan_ext)
nys_boundary <- crop(nys_boundary, cyan_ext)

### Set working directory to the cyan weekly summaries
cyandata <- "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_weekly"

setwd(cyandata)

### extract file list from directory
file_list <- list.files(pattern = "\\.tif$")


# initialize the data frame as an empty data frame
lake_cyan <- data.frame( Join_Count = character(),
                         TARGET_FID = character(),
                         COMID      = character(),
                         FDATE      = character(),
                         RESOLUTION = character(),
                         GNIS_ID    = character(),
                         GNIS_NAME  = character(),
                         AREASQKM   = double(),
                         ELEVATION  = double(),
                         REACHCODE  = character(),
                         FTYPE      = character(),
                         FCODE      = character(),
                         SHAPE_LENG = double(),
                         SHAPE_AREA = double(),
                         shore_dist = double(),
                         max_window = double(),
                         POINTID    = character(),
                         COMID_1    = character(),
                         GNIS_NAM_1 = character(),
                         new_flag   = character(),
                         mean_cyan  = double(),
                         year       = character(),
                         day        = character())

file_list_length <- length(file_list)
for (i in 1:file_list_length) {
  print(length(file_list))
  print(i)
  lake_meris_loop <- lake_meris
  rasters <- rast(file_list[[1]])
  cyanlayername <- (substring(file_list[[1]],1,15))
  
  # Make land cell cyan values missing #
  names(rasters) <- c(cyanlayername)
  cyan_noland <- rasters
  cyan_noland[[1]] <- ifel(rasters[[1]] > 253,
                           NA,
                           rasters[[1]]
  )
  print("extracted layer with no land")
  # EXTRACT MEAN CYAN CELL VALUE BY POLYGON #
  mean_cyan <- terra::extract(cyan_noland, 
                              lake_meris_loop, 
                              fun = mean, na.rm = TRUE
  )  
  print("extracted mean layer to lakes")
  
  # extract all but the cyan values of mean_cyan
  lake_meris_loop$mean_cyan <- mean_cyan[,2]
  
  # transform the vector into a dataframe
  lake_mat <- as.data.frame(lake_meris_loop)
  lake_mat <- lake_mat[c('GNIS_NAM_1', 'mean_cyan', 'ELEVATION', 'AREASQKM')]
  
  print("converted spatvec to matrix")
  
  # make year and day variable
  lake_mat$year <- substring(cyanlayername[[1]],2,5)
  lake_mat$day <- substring(cyanlayername[[1]],6,8)
  
  # append lake_mat to lake_cyan (the final dataframe)
  lake_cyan <- rbind(lake_cyan, lake_mat)
}

lake_cyan$year <- as.numeric(lake_cyan$year)

output_filename <- paste0("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_weekly_extracted_csv/", 
                          "lake_cyan_meris.csv")
write.table(lake_cyan, output_filename)

### Making DEC HAB warnings comparable to CyAN ####
###################################################

# 2012 - 2018 data
nys_dec_18 <- read.csv("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/Harmful_Algal_Bloom_Statewide_Occurrence_Summary__2012-2018_20231024.csv", sep =",")

nys_dec_23 <- read.csv("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/Harmful_Algal_Blooms_by_Waterbody_Summary__Beginning_2019_20231024.csv", sep =",")

nys_dec_18$startdate <- as.Date(nys_dec_18$Date.of.First.Listing, "%m/%d/%Y")
nys_dec_23$startdate <- as.Date(nys_dec_23$Date.First.Report, "%m/%d/%Y")

nys_dec_18$enddate <- as.Date(nys_dec_18$Date.of.Last.Listing, "%m/%d/%Y")
nys_dec_23$enddate <- as.Date(nys_dec_23$Date.Last.Report, "%m/%d/%Y")

nys_dec_18$startday <- yday(nys_dec_18$startdate)
nys_dec_23$startday <- yday(nys_dec_23$startdate)

nys_dec_18$endday <- yday(nys_dec_18$enddate)
nys_dec_23$endday <- yday(nys_dec_23$enddate)

nys_dec_18 <- subset(nys_dec_18, Year>2017)
nys_dec_18 <- subset(nys_dec_18, select = c(Year, Waterbody.Name, startday, 
                                            endday, County, startdate, enddate))
nys_dec_23 <- subset(nys_dec_23, select = c(Year, Waterbody.Name, startday, 
                                            endday, County, startdate, enddate))

nys_dec <- rbind(nys_dec_18, nys_dec_23)

## Make a variable that is the start of the week of the bloom ##
nys_dec$dayofweek_start <- 0
for (x in seq(from = 7, to = 366, by = 7)){
  print(x)
  lb <- x - 6
  nrow <- length(nys_dec$startday)
  for (y in 1:nrow){
    if (nys_dec$startday[y] >= lb & nys_dec$startday[y] <= x){
            nys_dec$dayofweek_start[y] = lb
    }
  }
}

## Make a variable that is the day of the week of the end of bloom ##
nys_dec$dayofweek_end <- 0
for (x in seq(from = 7, to = 366, by = 7)){
  print(x)
  lb <- x - 6
  nrow <- length(nys_dec$endday)
  for (y in 1:nrow){
    if (nys_dec$endday[y] >= lb & nys_dec$endday[y] <= x){
      nys_dec$dayofweek_end[y] = lb
    }
  }
}

nys_dec$dec_bloom <- 1

output_filename <- paste0("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/", 
                          "nys_dec.csv")
write.table(nys_dec, output_filename)

### Merge DEC and CyAN to check for detection wedges ###
########################################################

mean_cyan <- read.csv("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_weekly_extracted_csv/lake_cyan_esri_nona.csv", sep=" ")

mean_cyan <- dplyr::rename(mean_cyan, name = NAME)
mean_cyan <- dplyr::rename(mean_cyan, dayofweek_start = day)

#mean_cyan <- subset(mean_cyan, select = c(year, name, mean_cyan, dayofweek_start))

nys_dec <- read.csv("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/nys_dec.csv", sep = " ")

nys_dec <- dplyr::rename(nys_dec, name = Waterbody.Name)
nys_dec <- dplyr::rename(nys_dec, year = Year)



### Extracting cyan data to lake shapefiles ####
## No loop TEST version
################################################

###  Lake/pond Shapefiles ### 

# Downloaded from: https://hub.arcgis.com/datasets/esri::usa-detailed-water-bodies/explore
lake <- vect("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/USA_Detailed_Water_Bodies/USA_Detailed_Water_Bodies.shp")

# Alternate file from: https://oceancolor.gsfc.nasa.gov/about/projects/cyan/ no great lakes
lake2 <- vect("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/updatedValidLakes.shp")

nys_boundary <- states(cb = TRUE, resolution = "500k")
nys_boundary <- vect(nys_boundary)

# Match the CRS in lake to CyAN's CRSc #
# CyAN CRS: "+proj=aea +lat_0=23 +lon_0=-96 +lat_1=29.5 +lat_2=45.5 +x_0=0 +y_0=0 +datum=NAD83 +units=m +no_defs"
lake
lake2
cyan

cyan <- rast("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_merged/L2020129.L3m_DAY_CYAN_CI_cyano_CYAN_CONUS_300m.tif")

### Match the CRS in lake to CyAN's CRSc ###
# CyAN CRS: "+proj=aea +lat_0=23 +lon_0=-96 +lat_1=29.5 +lat_2=45.5 +x_0=0 +y_0=0 +datum=NAD83 +units=m +no_defs"
lake
lake2
cyan

cyancrs <- "+proj=aea +lat_0=23 +lon_0=-96 +lat_1=29.5 +lat_2=45.5 +x_0=0 +y_0=0 +datum=NAD83 +units=m +no_defs"
lake <- terra::project(lake, cyancrs)
lake2 <- terra::project(lake2, cyancrs)
nys_boundary <- terra::project(nys_boundary, cyancrs)

### Crop lake view to same extent as cyan ###
# CyAN extent: 1034403, 2234403, 2114826, 2714826
cyan_ext <- ext(1034403, 2234403, 2114826, 2714826)
lake <- crop(lake, cyan_ext)
lake2 <- crop(lake2, cyan_ext)
nys_boundary <- crop(nys_boundary, cyan_ext)

### Remove all polygons except lake/pond and reservoir
lake <- subset(lake, lake$FTYPE == "Lake/Pond" | lake$FTYPE == "Reservoir")

### transform the CyAN data to cell concentration ###
cyan <- ifel(cyan >= 1 &
                    cyan <= 253, 
                   10**((cyan)*0.011714-4.1870866),
                   cyan)

### add a land and water layer ###
# cyan$land == 1 means its land and cyan$land == 0 means its water
land <- cyan
names(land)[1] <- "land"
add(cyan) <- land
cyan$land <- ifel(cyan$L2020129.L3m_DAY_CYAN_CI_cyano_CYAN_CONUS_300m_7_2 == 254,
                  cyan$land == 0,
                  cyan$land == 1)


### Extract cell values from raster onto vector ###

# Make land cell cyan values missing
cyan_noland <- cyan
cyan_noland$L2020129.L3m_DAY_CYAN_CI_cyano_CYAN_CONUS_300m_7_2 <- ifel(
                  cyan$L2020129.L3m_DAY_CYAN_CI_cyano_CYAN_CONUS_300m_7_2 == 254,
                  NA,
                  cyan$L2020129.L3m_DAY_CYAN_CI_cyano_CYAN_CONUS_300m_7_2)

# EXTRACT MEAN CYAN CELL VALUE BY POLYGON #

mean_cyan <- terra::extract(cyan_noland, 
                            lake, 
                            fun = mean, 
                            )

# extract all but the first column of mean_cyan
lake$mean_cyan <- mean_cyan[,2]

# extract all but the cyan values of mean_cyan
lake$mean_cyan <- mean_cyan[,2]

# transform the vector into a dataframe
lake_mat <- as.data.frame(lake)

#extract the geometry from the spatvec
lake_geom <- geom(lake, xnm="x", ynm="y")

# merge lake_mat and lake_geom

# make a time variable for the date

### Make local clusters of algal blooms ###
# Average cyan images over several weeks, then make clusters, then 
# use as.polygons to turn the clusters into polygons, then use those 
# polygons to summarize cell concentration values
cyan_patch <- patches(cyanlake, directions = 8, zeroAsNA=TRUE)





