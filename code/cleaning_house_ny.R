install.packages("DescTools")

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
library(DescTools)

##### Cleaning the data #####
joined <- read_parquet("//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/mergedata/cyanhouse/cyanhouse_ny.parquet")
hhsale <- joined[complete.cases(joined$TransferAmount),]



###### Transfer Amount ######
hhsale$TransferAmount <- as.numeric(hhsale$TransferAmount)
hhsale <- hhsale[hhsale$TransferAmount > 1000,]
hhsale <- hhsale[hhsale$TransferAmount < 34000000,]
# winsorize 1 percentile and 99th using type 6 quantile 
# (very little diff between type 4 and 6)
hhsale$TransferAmount <- Winsorize(hhsale$TransferAmount, probs = c(0.01, 0.99), type = 6)

###### Area lot acres #####
hhsale$AreaLotAcres <- as.numeric(hhsale$AreaLotAcres)
hhsale <- hhsale[hhsale$AreaLotAcres > 0,]
hhsale$AreaLotAcres <- Winsorize(hhsale$AreaLotAcres, probs = c(0.01, 0.99), type = 6)

###### YearBuilt ######
hhsale$YearBuilt <- as.numeric(hhsale$YearBuilt)
hhsale <- hhsale[hhsale$YearBuilt > 1700,]

#### BedroomsCount ####
hhsale$BedroomsCount <- as.numeric(hhsale$BedroomsCount)
hist(hhsale$BedroomsCount)
# 5% have 0 bedrooms

###### totbufflake #####
hhsale <- hhsale[complete.cases(hhsale$totbufflake),]


##### Summary Tables #######
#### Summary lake house characteristics ####
lakesum <- psych::describe(hhsale[,19:22], fast = TRUE, skew = FALSE)
lakesum$vars <- NULL
lakesum$range <- NULL
rownames(lakesum) <- c("Mean Raw CIcyano", "Num of Lake within 15km", "Mean lake area (sqkm)", "Mean CIcyan 12 week")
lakesum <- signif(lakesum, digits = 3)
lakesum <- ggtexttable(lakesum, theme = ttheme("blank"))
foot <- paste0(
  "Mean Raw CIcyano measures the mean of the max cyan level detected in all",
  " lakes within 15 km of the house during the week the house was sold.",
  "Raw CIcyano ranges from 0-253. Mean CIcyan 12 week measures the mean CIcyano in",
  " all lakes within 15 km of a house during the 12 weeks up to and including the sale."
) %>%
  strwrap(width = 80) %>%
  paste(collapse = "\n")
lakesum %>% tab_add_hline(at.row = 1:2, row.side = "top", linewidth = 2) %>% 
  tab_add_vline(at.column = 2, column.side = "left", linewidth = 2) %>% 
  tab_add_hline(at.row = 5, row.side = "bottom", linewidth = 2) %>%
  tab_add_title(text = "Characteristics of houses sold within 15 km of a lake (2018-22)", face = "plain", size = 13) %>%
  tab_add_footnote(text = foot, size = 10, face = "italic")
ggsave("//rschfs1x/userrs/a-e/ek559_RS/Desktop/houselakesum.pdf", plot = last_plot())

#### Summary house characteristics ####
lakesum <- psych::describe(hhsale[, c("BedroomsCount", "YearBuilt", "AreaLotAcres", "TransferAmount")], fast = TRUE, skew = FALSE)
lakesum$vars <- NULL
lakesum$range <- NULL
rownames(lakesum) <- c("Bedrooms", "Year built", "Lot Acres", "Price")
lakesum <- signif(lakesum, digits = 3)
lakesum <- ggtexttable(lakesum, theme = ttheme("blank"))
lakesum %>% tab_add_hline(at.row = 1:2, row.side = "top", linewidth = 2) %>% 
  tab_add_vline(at.column = 2, column.side = "left", linewidth = 2) %>% 
  tab_add_hline(at.row = 5, row.side = "bottom", linewidth = 2) %>%
  tab_add_title(text = "Characteristics of houses sold within 15 km of a lake (2018-22)", face = "plain", size = 13)
