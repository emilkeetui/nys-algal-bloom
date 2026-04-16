#### Packages ####
##################

install.packages("tidyverse")
install.packages("dplyr")
install.packages("ggmap")
install.packages("data.table")
install.packages("stargazer")
install.packages("arrow")

library(ggmap)
library(tidyverse)
library(dplyr)
library(data.table)
library(stargazer)
library(arrow)
library(data.table)
library(lubridate)


### API Key ###
###############

register_google(key = "AIzaSyCjEEz7gGSBswR0kQueHdLsecdCjj5okw0", write = TRUE)

### Mergereccas ###
###################
# This function merges recorder and assessor data sets from attom
# recoder and assser are strings of the paths of recorder and assessor data respectively
# outpath is the path of the folder the data goes in
# outname is the name of the final file (leave file type out of outname)
# final file is a .parquet file
# testbalance is boolean if you want to test the balance of the match
###################

mergerecas <- function(record, assess, testbal = FALSE, outpath, outname){
  rawhouse <- "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Housing data"
  setwd(rawhouse)
  recorder <- fread(record, header = TRUE)
  assessor <- fread(assess, header = TRUE)
  
  # variable selection
  selected_recorder<-recorder %>%  select("[ATTOM ID]","DocumentRecordingStateCode","DocumentRecordingCountyName",
                                          "DocumentRecordingCountyFIPs","RecordingDate","TransferAmount","TransferTaxTotal",
                                          "PropertyAddressZIP","PropertyAddressZIP4", "InstrumentDate", "TransferTaxCity", "TransferTaxCounty",
                                          "PropertyAddressHouseNumber", "PropertyAddressStreetDirection","PropertyAddressStreetName",
                                          "PropertyAddressStreetSuffix","PropertyAddressStreetPostDirection","PropertyAddressUnitPrefix",
                                          "PropertyAddressUnitValue", "PropertyAddressCity","PropertyAddressState","PropertyAddressZIP",
                                          "PropertyAddressZIP4")
  
  remove("recorder")
  names(selected_recorder)[1] <- "attomid"
  
  selected_assessor<-assessor %>% select("[ATTOM ID]","SitusStateCode","SitusCounty","SitusStateCountyFIPS","CBSACode",
                                          "MSACode","CBSAName","MSAName","NeighborhoodCode","CensusFIPSPlaceCode",
                                          "CensusTract","CensusBlockGroup","CensusBlock","PropertyAddressFull","PropertyAddressHouseNumber",                
                                          "PropertyAddressStreetDirection","PropertyAddressStreetName",             
                                          "PropertyAddressStreetSuffix","PropertyAddressStreetPostDirection",
                                          "PropertyAddressUnitPrefix","PropertyAddressUnitValue",
                                          "PropertyAddressCity","PropertyAddressState",
                                          "PropertyAddressZIP","PropertyLatitude","PropertyLongitude",
                                          "LegalBlock1","LegalBlock2","LegalLotNumber1","LegalLotNumber2","LegalLotNumber3",
                                          "TaxYearAssessed","TaxAssessedValueTotal","TaxAssessedValueImprovements",
                                          "TaxAssessedValueLand","TaxAssessedImprovementsPerc","PreviousAssessedValue",
                                          "TaxMarketValueYear","TaxMarketValueTotal","TaxMarketValueImprovements",
                                          "TaxMarketValueLand","TaxMarketImprovementsPerc","TaxFiscalYear","TaxRateArea",
                                          "TaxBilledAmount","YearBuilt","AssessorLastSaleDate","AssessorLastSaleAmount",
                                          "AreaBuilding", "AreaGross", "Area1stFloor", "AreaUpperFloors","AreaLotAcres",
                                          "BathCount","BathPartialCount","BedroomsCount","UtilitiesWaterSource","UtilitiesSewageUsage",
                                          "RoomsCount","StoriesCount","UnitsCount","RoofMaterial","PorchArea","PatioArea",
                                          "DeckArea","ParkingSpaceCount","PoolArea","FenceArea","BuildingsCount","Foundation",
                                          "BathHouseArea","CabinArea", "ParkingGarage","ParkingGarageArea","ParkingCarport",                            
                                          "ParkingCarportArea")
  
  remove("assessor")
  names(selected_assessor)[1] <- "attomid"
  
  selected_assessor$assessor <- 1
  selected_recorder$recorder <- 1

  #### Matching ####
  full_dat<-dplyr::full_join(selected_recorder, selected_assessor,by = "attomid")
  
  num_unmatched_recorder <- sum(is.na(full_dat$assessor))
  print(paste0(num_unmatched_recorder, " observations were not matched to an assessor obs"))
  num_unmatched_assessor <- sum(is.na(full_dat$recorder))
  print(paste0(num_unmatched_assessor, " observations were not matched to a recorder obs"))
  matched <- sum(!is.na(full_dat$assessor) & !is.na(full_dat$recorder))
  print(paste0(matched, " observations were matched"))
  miss_id <- sum(is.na(full_dat$"attomid"))
  print(paste0(miss_id, " observations missing attom id"))
  remove(selected_assessor)
  remove(selected_recorder)
  
  full_dat$assessor[is.na(full_dat$assessor)]<-0
  full_dat$recorder[is.na(full_dat$recorder)]<-0
  full_dat$merged <- if_else(full_dat$assessor == 1 & full_dat$recorder == 1, full_dat$merged <- 1, full_dat$merged <- 0)
  
  # Saving data as parquet
  matched <- full_dat[merged==1]
  
  output_filname <- paste0(outpath, outname, ".parquet")
  write_parquet(matched, output_filname)

  # Test balance
  if (testbal == TRUE){
    merge_balance(full_dat)
  }
}


### Balance test of the merge from mergerecas ###
# this function assesses the balance of variables across the succesfully matched obs and unmatched obs
# It takes as inputs mergeddata which is the path or name of the merged parquet data
#################################################

merge_balance <- function(mergeddata) {

house <- mergeddata

assessor_dat <- house[assessor==1]
recorder_dat <- house[recorder==1]

# Assessor data
assessor_dat <- assessor_dat[, c("RecordingDate","TransferAmount", "merged", "assessor")]
assessor_dat$mergestr <- toString(assessor_dat$merged)
assessor_dat$year <- year(ymd(assessor_dat$RecordingDate))

# Recorder data
recorder_dat <- recorder_dat[, c("YearBuilt","AssessorLastSaleDate","AssessorLastSaleAmount",
                                 "AreaBuilding", "AreaGross", "Area1stFloor", "AreaUpperFloors","AreaLotAcres",
                                 "BathCount","BathPartialCount","BedroomsCount",
                                 "RoomsCount","StoriesCount","UnitsCount","RoofMaterial","PorchArea","PatioArea",
                                 "DeckArea","ParkingSpaceCount","PoolArea","FenceArea","BuildingsCount","Foundation",
                                 "BathHouseArea","CabinArea", "ParkingGarage","ParkingGarageArea","ParkingCarport",                            
                                 "ParkingCarportArea", "merged", "recorder")]

# Building the balance table
res<-t.test(assessor_dat$merged, assessor_dat$TransferAmount)
}


### run merge for nys ###
#########################

rawhouse <- "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Housing data"
setwd(rawhouse)

mergerecas("./data/ny_recorder.csv", 
           "./data/ny_assessor.csv", 
           testbal = FALSE, 
           "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Housing data/", 
           "ny_full_house_data")

### Convert sale dates to week year format ###
##############################################

saledatetoweek <- function(indata, outpath, outname){
  house <- read_parquet("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Housing data/ny_full_house_data.parquet")
  #date conversion#
  house$converted_date <- as.Date(house$RecordingDate, "%Y-%m-%d")
  house$week <- isoweek(house$converted_date)
  house$year <- isoyear(house$converted_date)
  house <- house[!is.na(house$converted_date)]
  house <- subset(house, select = -c(converted_date, assessor, recorder, merged))
  outfile <- paste0(outpath, outname, ".parquet")
  write_parquet(house, outfile)
}

saledatetoweek("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Housing data/ny_full_house_data.parquet",
               "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Housing data/",
               "ny_full_house_data")

house <- "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/Housing data/ny_full_house_data.csv"


### Finding missing lat and long ###
####################################

full_house_dat<-read.csv("./ny_full_house_data.csv")

missing_lat   <- full_house_dat[is.na(full_house_dat$PropertyLatitude), ]
missing_long  <- full_house_dat[is.na(full_house_dat$PropertyLongitude), ]

missing_long$fulladdress <- paste(missing_long$PropertyAddressFull, missing_long$PropertyAddressCity.x, 
                                  missing_lat$PropertyAddressState.x, missing_lat$PropertyAddressZIP.x, sep = ', ')

missing_long  <- missing_long %>% select("X.ATTOM.ID.", "fulladdress")

# API to find lat/lon #
# This is the API code that pulls from google: missing_long  <- mutate_geocode(missing_long, location = fulladdress, output = "latlona")
# write.csv(missing_long,file = "./missing_long.csv",row.names = FALSE, col.names = T)

api_latlon <- read.csv("./missing_long.csv")

### Make variables characters ###
api_latlon$X.ATTOM.ID.  <- as.character(api_latlon$X.ATTOM.ID.)
api_latlon$lat          <- as.character(api_latlon$lat)
api_latlon$lon          <- as.character(api_latlon$lon)

full_house_dat_latlon <- left_join(full_house_dat, api_latlon,by = "X.ATTOM.ID.")

## Latitude ##
# Replace missing lat #
full_house_dat_latlon <-  full_house_dat_latlon %>%
                          mutate(PropertyLatitude = case_when(is.na(PropertyLatitude) ~ lat,
                                                              TRUE ~ PropertyLatitude))
# Assess #
sum(is.na(full_house_dat_latlon$PropertyLatitude))
# Only one observation still missing
# It is missing everything, we should remove it
still_missing_lat    <- full_house_dat_latlon[is.na(full_house_dat_latlon$PropertyLatitude), ]
full_house_dat_latlon <- full_house_dat_latlon[complete.cases(full_house_dat_latlon$PropertyLatitude), ]
remove(still_missing_lat)

## Longitude ##
sum(is.na(full_house_dat_latlon$PropertyLongitude))
full_house_dat_latlon <-  full_house_dat_latlon %>%
                          mutate(PropertyLongitude = case_when(is.na(PropertyLongitude) ~ lon,
                                                              TRUE ~ PropertyLongitude))
# Assess #
sum(is.na(full_house_dat_latlon$PropertyLatitude))
# No more missing longitude or latitude

# Save the data
write.csv(full_house_dat_latlon,file = "./full_house_data.csv",row.names = FALSE, col.names = T)
full_house_dat<-read.csv("./full_house_data.csv")

###########

#How many row with no missing data
sum(complete.cases(full_dat))
# 21 have all the data

# how many missing long and lat rows
sum(is.na(full_dat$PropertyLatitude))
# 326 missing latititude
sum(is.na(full_dat$PropertyLongitude))
# 326 missing longitude

# sum(is.na(missing$PropertyAddressFull))
#missing <- full_dat[is.na(full_dat$PropertyLatitude),]
#full_dat<-full_dat[complete.cases(full_dat$PropertyLatitude),]
#full_dat<-full_dat[complete.cases(full_dat$PropertyLongitude),]

