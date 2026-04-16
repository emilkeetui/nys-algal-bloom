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

house <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/attom_yz2834/housing_cbghuccbsa.parquet")
do <- read_parquet("Z:/ek559/water_instrument/documentation/doCharacteristicNameWQP.parquet")

huchouse <- unique(house$huc12)

# finding all wq data files that contain one of the hucs matched to a house
setwd("Z:/ek559/water_instrument/huc_wq_data")

finhuc <- data.frame(CharacteristicName = character())
count <- 0
for (i in huchouse){
    count <- count + 1
    print(count)
    filepath <- paste0('huc_wq_data_n_', i, '_raw_data.rds')
    huc <- readRDS(filepath)
    huc <- unique(huc$CharacteristicName)
    house_pts <- terra::vect(house[house$huc12 == i,], geom=c("propertylongitude", "propertylatitude"))

}

huc$ActivityStartDate
