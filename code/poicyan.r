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

# NY #
outpath <- "Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/poi_week_extract"
outname <- "poi_summary_wk_ny"
cyanpath <- "Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_ny_weekly/"
func <- "mean"

# Open the polygon file and project to cyan raster crs
poly <- vect("Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/poi_geom/clean/poilake_geom_match.shp")

cyancrs <- "+proj=aea +lat_0=23 +lon_0=-96 +lat_1=29.5 +lat_2=45.5 +x_0=0 +y_0=0 +datum=NAD83 +units=m +no_defs"

poly <- terra::project(poly, cyancrs)
# Set working directory to the cyan weekly summaries
setwd(cyanpath)

#extract file list from directory
file_list <- list.files(pattern = "\\.tif$")

buffersm <- c(1000, 5000)

final_cyan <- data.frame(
                         placekey  = character(),
                         COMID_1    = character(),
                         GNIS_NAM_1 = character(),
                         year       = double(),
                         week        = double())

for (b in seq_along(buffersm)) {
  #initialize the data frame as an empty data frame
  poly_cyan <- data.frame(
                          cyan_agg  = double(),
                          placekey  = character(),
                          year       = double(),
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

    print(names(poly_buff_mat))

    poly_buff_mat <- poly_buff_mat %>%
      dplyr::group_by(placekey) %>%
      dplyr::summarise(cyanmean = mean(cyan_agg,
                                       na.rm = TRUE))

    names(poly_buff_mat)[length(names(poly_buff_mat))] <- cyanvarname

    # poly_buff_mat <- poly_buff_mat[, 1:7]

    # make year and week variable
    poly_buff_mat$week <- substring(cyanlayername[[1]], 6, 7) %>%
      as.numeric()
    poly_buff_mat$year <- substring(cyanlayername[[1]], 2, 5) %>%
      as.numeric()

    # append poly_mat to poly_cyan (the final dataframe)

    poly_cyan <- rbind(poly_cyan, poly_buff_mat)

  }
  by <- join_by(placekey, year, week)
  final_cyan <- dplyr::full_join(final_cyan, poly_cyan, by)
}
output_filename <- paste0(outpath, outname)
output_filename <- paste0(output_filename, ".parquet")
write_parquet(final_cyan, output_filename)