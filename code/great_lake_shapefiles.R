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

#### Produce a lakeshapefile ####
#################################

#TO DO:
# MAKE UNIQUE LAKEID (GNIS+COMID)
# STRIP COMMAS FROM GNIS

# The main lake shapefile comes from MERIS
# The Meris shapefile does not include greatlakes
# We merge the greatlakes shapefiles fro ESRI shapefiles
# Final lake shapefile is the Meris lakes + ESRI great lakes
# Can uniquely identify lakes by gnis_nam_1 and comid_1

# Esri file from: https://hub.arcgis.com/datasets/esri::usa-detailed-water-bodies/explore
lake_esri <- vect("Z:/ek559/nys_algal_bloom/NYS algal bloom/USA_Detailed_Water_Bodies/USA_Detailed_Water_Bodies.shp")

lake_esri_mat <- as.data.frame(lake_esri)

# Meris file from: https://oceancolor.gsfc.nasa.gov/about/projects/cyan/ no great lakes
lake_meris <- vect("Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/updatedValidLakes.shp")

### State boundaries ###
state_boundary <- states(cb = TRUE, resolution = "500k")
state_boundary <- vect(state_boundary)

### Reproject the CRS in lake to CyAN's CRS ###
# CyAN CRS: "+proj=aea +lat_0=23 +lon_0=-96 +lat_1=29.5 +lat_2=45.5 +x_0=0 +y_0=0 +datum=NAD83 +units=m +no_defs"

cyancrs <- "+proj=aea +lat_0=23 +lon_0=-96 +lat_1=29.5 +lat_2=45.5 +x_0=0 +y_0=0 +datum=NAD83 +units=m +no_defs"

lake_meris <- terra::project(lake_meris, cyancrs)
lake_esri <- terra::project(lake_esri, cyancrs)
state_boundary <- terra::project(state_boundary, cyancrs)

### Remove all polygons except lake/pond and reservoir ###
great_lakes_esri <- subset(lake_esri, lake_esri$NAME == "Lake Ontario" | lake_esri$NAME == "Lake Erie" 
                           | lake_esri$NAME == "Lake Superior" | lake_esri$NAME == "Lake Michigan"
                           | lake_esri$NAME == "Lake Huron")
great_lakes_esri$COMID_1 <- 1:5

lake_meris <- terra::union(lake_meris, great_lakes_esri)

lake_meris$GNIS_NAM_1[is.na(lake_meris$GNIS_NAM_1)] <-lake_meris$NAME[!is.na(lake_meris$NAME)] 

lake_meris$AREASQKM[is.na(lake_meris$AREASQKM)] <-lake_meris$SQKM[!is.na(lake_meris$SQKM)]

lake_meris <- lake_meris[c('AREASQKM', 'FCODE', 'COMID_1', 'GNIS_NAM_1')]

writeVector(lake_meris, "Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp", overwrite=TRUE)

### Crop lake view to same extent as cyan ###
# CyAN extent: 1034403, 2234403, 2114826, 2714826
cyan_ext <- ext(1034403, 2234403, 2114826, 2714826)
lake_meris_ny <- crop(lake_meris, cyan_ext)
nys_boundary <- crop(state_boundary, cyan_ext)

writeVector(lake_meris_ny, "Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris_ny.shp", overwrite=TRUE)
