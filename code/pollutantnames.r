library(broom)
library(dplyr)
library(fixest)
library(arrow)
library(ggplot2)
library(ISOweek)
library(tidyverse)
###
# Characteristic name and features of wqp pollutant data
# in particular how is dissolved oxygen recorded

house <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/attom_yz2834/housing_cbghuccbsa.parquet")
huchouse <- unique(house$huc12)
uphuc <- unique(house$upstreamhuc12)
huchouse <- c(huchouse, uphuc)
huchouse <- unique(huchouse)

# finding all wq data files that contain one of the hucs matched to a house
setwd("Z:/ek559/water_instrument/huc_wq_data")

finhuc <- data.frame(CharacteristicName = character())
count <- 0
for (i in huchouse){
    count <- count + 1
    print(count)
    filepath <- paste0('huc_wq_data_n_', i, '_raw_data.rds')
    if (file.exists(filepath)){
        huc <- readRDS(filepath)
        huc <- unique(huc$CharacteristicName)
        temp_df <- data.frame(CharacteristicName = huc)
        finhuc <- rbind(finhuc, temp_df)
        finhuc <- unique(finhuc)
    }
}

do <- finhuc$CharacteristicName[grep("do|dissolved oxygen", finhuc$CharacteristicName, ignore.case = TRUE)]
do <- finhuc$CharacteristicName[grep("dissolved oxygen", finhuc$CharacteristicName, ignore.case = TRUE)]
do <- data.frame(do)
write_parquet(do, "Z:/ek559/water_instrument/documentation/doCharacteristicNameWQP.parquet")

# Saving the rds files to only the do observations after 2017 and before 2023
do <- read_parquet("Z:/ek559/water_instrument/documentation/doCharacteristicNameWQP.parquet")
do <- do$do[grep("dissolved oxygen", do$do, ignore.case = TRUE)]

required_cols <- c("ActivityStartDate",
                   "CharacteristicName",
                   "ResultMeasureValue",
                   "ResultMeasure.MeasureUnitCode",
                   "MonitoringLocationLatitude",
                   "MonitoringLocationLongitude",
                   "MonitoringLocationIdentifier")

count <- 0
for (i in huchouse) {
    count <- count + 1
    print(count)
    filepath <- paste0('huc_wq_data_n_', i, '_raw_data.rds')
    if (file.exists(filepath)) {
        huc <- readRDS(filepath)
        huc <- huc[huc$ActivityStartDate > as.Date("2017-01-01"), ]
        huc <- huc[huc$ActivityStartDate < as.Date("2023-01-01"), ]
        huc <- huc[huc$CharacteristicName %in% do, ]
        if (nrow(huc) > 0 && all(required_cols %in% colnames(huc))) {
            huc <- huc %>% dplyr::select(ActivityStartDate,
                                        CharacteristicName,
                                        ResultMeasureValue,
                                        ResultMeasure.MeasureUnitCode,
                                        MonitoringLocationLatitude,
                                        MonitoringLocationLongitude,
                                        MonitoringLocationIdentifier)
            outpath <- paste0("Z:/ek559/water_instrument/huc_do_data","/huc_wq_data_n_",i,"_do.parquet")
            write_parquet(huc, outpath)
        }
    }
}