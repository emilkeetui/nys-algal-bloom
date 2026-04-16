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
installpackage <- NULL
if (!is.null(installpackage)) {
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
  install.packages("ISOweek")
}

.libPaths("Z:/ek559/RPackages")

library(exactextractr)
library(ggplot2)
library(ggmap)
library(tidyverse)
library(plyr)
library(dplyr)
library(terra)
library(sf)
library(raster)
library(stars)
#library(tigris)
library(png)
library(jpeg)
library(lubridate)
library(data.table)
library(arrow)
library(zoo)
library(collapse)
library(ISOweek)
#library(stargazer)

outpath <- "Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/poi_week_extract/"
cyanpath <- "Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_us_weekly_201923/"
cbsapath <- "Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/poi_geom/clean/"

outnamebase <- "cbsa_poi_summary_wk"

# test locations
#outpath <- "Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/test_extract_out/"
#cyanpath <- "Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/test_extract/"
#cbsapath <- "Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/test_extract_cbsa/"

buffersm <- c(1000, 5000)

func <- "mean"

# make a list of the place polygon files based on the homepanel files
setwd("Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/homepanel")
filtered_homepanel_files <- list.files(pattern = 'homepanel_cbsa_[0-9]{5}\\.parquet$')
poly_file_list <- sub(".*cbsa_(\\d+)\\.parquet", "\\1", filtered_homepanel_files)
poly_file_list <- paste0("poilake_match_cbsa", poly_file_list, ".shp")

# Set working directory to the cyan weekly summaries
setwd(cyanpath)
file_list <- list.files(pattern = "\\.tif$")

cbsaloopnum <- 0
for (polyelem in poly_file_list) {
  cbsaloopnum <- cbsaloopnum + 1
  print(paste0("CBSA ", cbsaloopnum, " of ", length(poly_file_list)))
  poly <- vect(paste0(cbsapath, polyelem))
  cyancrs <- "+proj=aea +lat_0=23 +lon_0=-96 +lat_1=29.5 +lat_2=45.5 +x_0=0 +y_0=0 +datum=NAD83 +units=m +no_defs"
  poly <- terra::project(poly, cyancrs)

  final_cyan <- data.frame(
                           placekey  = character(),
                           comid_1    = character(),
                           gnis_nam_1 = character(),
                           year       = double(),
                           mon        = double(),
                           week        = double())

  for (b in seq_along(buffersm)) {
    #initialize the data frame as an empty data frame
    poly_cyan <- data.frame(
                            cyan_agg  = double(),
                            placekey  = character(),
                            gnis_nam_1 = character(),
                            comid_1 = character(),
                            year       = double(),
                            mon         = double(),
                            week        = double())

    cyanvarname <- paste0("cyan_", func, "_", buffersm[[b]])
    names(poly_cyan)[1] <- cyanvarname

    # MAKE Buffer AROUND THE POI's
    poly_buff <- terra::buffer(poly, buffersm[[b]])

    file_list_length <- length(file_list)

    for (i in 1:file_list_length) {
      print(paste0("buff ", b, ":", length(buffersm),
                   ". Cyan files: ", length(file_list)))
      print(i)
      poly_buff_loop <- poly_buff
      rasters <- rast(file_list[[i]])
      rasters <- crop(rasters, poly_buff)
      cyanlayername <- (substring(file_list[[i]], 1, 18))
      # Make land cell cyan values missing #
      names(rasters) <- c(cyanlayername)
      cyan_noland <- rasters
      cyan_noland[[1]] <- ifel(rasters[[1]] == 254,
        NA,
        rasters[[1]]
      )
      # Convert DI cyano to CI cyano
      cyan_noland[[1]] <- 10**((cyan_noland[[1]]) * 0.011714 - 4.1870866)
      # EXTRACT MEAN CYAN CELL VALUE BY POLYGON #
      cyan_agg <- terra::extract(cyan_noland,
        poly_buff_loop,
        fun = func, na.rm = TRUE
      )
      # extract all but the cyan values of mean_cyan
      poly_buff_loop$cyan_agg <- cyan_agg[, 2]

      poly_buff_mat <- as.data.frame(poly_buff_loop)

      poly_buff_mat <- poly_buff_mat %>%
        dplyr::group_by(placekey, gnis_nam_1, comid_1) %>%
        dplyr::summarise(cyanmean = mean(cyan_agg,
                                         na.rm = TRUE))

      names(poly_buff_mat)[length(names(poly_buff_mat))] <- cyanvarname

      # poly_buff_mat <- poly_buff_mat[, 1:7]
      print(names(poly_buff_mat))

      # make year, month, and week variable
      poly_buff_mat$week <- substring(cyanlayername[[1]], 6, 7) %>%
        as.numeric()
      poly_buff_mat$year <- substring(cyanlayername[[1]], 2, 5) %>%
        as.numeric()

      poly_buff_mat$iso_week <- paste0(poly_buff_mat$year, "-W", sprintf("%02d", poly_buff_mat$week))
      poly_buff_mat$date <- ISOweek2date(paste0(poly_buff_mat$iso_week, "-1"))
      poly_buff_mat$mon <- ifelse(year(poly_buff_mat$date) < poly_buff_mat$year, 1, month(poly_buff_mat$date))
      poly_buff_mat$date <- NULL
      poly_buff_mat$iso_week <- NULL

      # append poly_mat to poly_cyan (the final dataframe)

      poly_cyan <- rbind(poly_cyan, poly_buff_mat)
    }
    by <- join_by(placekey, year, mon, week, gnis_nam_1, comid_1)
    final_cyan <- dplyr::full_join(final_cyan, poly_cyan, by)
  }
  output_filename <- paste0(outpath, outnamebase, "_", gsub(".*cbsa([0-9]+)\\.shp$", "\\1", polyelem))
  output_filename <- paste0(output_filename, ".parquet")
  write_parquet(final_cyan, output_filename)
}
system("shutdown -l")

shell("shutdown -l")
