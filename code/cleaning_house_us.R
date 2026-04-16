library(arrow)
library(data.table)
library(lubridate)
library(dplyr)

################################################################################
# Purpose: Prepares the already matched national attom rec and assessor dataset
#          to merge with the lake dataset.
# Author: Emil Kee-Tui
# Date started: 6/24/24
################################################################################

#### Convert to parquet ####
#remove missing lat and lon 
#rename attomid
############################
ushouse <- fread("S:/attom_yz2834/housing_bind.csv")
# how many missing long and lat rows
sum(is.na(ushouse$PropertyLatitude))
# 44317 missing latititude out of total 48 million
sum(is.na(ushouse$PropertyLongitude))
# 44317 missing longitude out of total 48 million
# remove houses missing lat lon
ushouse <- ushouse[complete.cases(ushouse$PropertyLatitude),]
#rename attomid variable
names(ushouse)[4] <- "attomid"
write_parquet(ushouse, "S:/attom_yz2834/housing_bind.parquet")


###### Convert sale dates to week year format #####
###################################################
ushouse <- read_parquet("S:/attom_yz2834/housing_bind.parquet")
#date conversion#
ushouse$converted_date <- as.Date(ushouse$RecordingDate, "%Y-%m-%d")
ushouse$week <- lubridate::isoweek(ushouse$converted_date)
ushouse$year <- lubridate::isoyear(ushouse$converted_date)
#keep obs not missing sale date
ushouse <- ushouse[!is.na(ushouse$converted_date)]
#keep obs after 2017
#left with 17 million obs
ushouse <- ushouse[ushouse$year > 2017, ]
write_parquet(house, "S:/attom_yz2834/housing_bind.parquet")


####### House short ######
##########################
short <- ushouse[,c("attomid",
                        "PropertyLatitude",
                        "PropertyLongitude")]

unique.data.frame(short)
fwrite(short, "S:/attom_yz2834/housing_short_unique.csv")

##### NY Short #####
####################

nyhouse <- fread("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Housing data/ny_full_house_data.csv")
nyhouse$converted_date <- as.Date(nyhouse$RecordingDate, "%Y-%m-%d")
nyhouse <- nyhouse[nyhouse$converted_date > "2017-12-31", ]
names(nyhouse)[1] <- "attomid"
nyshort <- nyhouse[,c("attomid",
                    "PropertyLatitude",
                    "PropertyLongitude")]

unique.data.frame(nyshort)
fwrite(nyshort, "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Housing data/housing_short_unique_ny.csv")
