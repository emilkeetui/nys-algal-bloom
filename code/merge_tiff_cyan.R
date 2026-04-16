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