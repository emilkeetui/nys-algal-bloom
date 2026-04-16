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

##### Plotting lake, house, cbsa polygons and points #####

# houses
hh_ny <- vect("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/Data/housing_short_unique_ny.shp")
hh_us <- vect("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/Data/housing_short_unique_us.shp")

# lakes
lakepoly_ny <- vect("Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris_ny.shp")
lakepoly_us <- vect("Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp")

# cbsas and lower 48 cbsa
cbsapoly <- vect("Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbsa/nat_cbsa.shp")
lower48 <- cbsapoly[!grepl("HI|PR|AK", cbsapoly$NAME),]

# CSA's
csa <- combined_statistical_areas(year = 2011)
csa <- vect(csa)
csalower48 <- csa[!grepl("HI|PR|AK", csa$NAME),]
csalower48 <- csalower48[csalower48$GEOID != 364,]
csadf <- as.data.frame(csalower48)

# convert to same crs
lower48crs <- terra::crs(lower48)
csalower48crs <- terra::crs(csalower48)

lake <- terra::project(lakepoly_us, csalower48crs)
hh <- terra::project(hh_us, csalower48crs)

lake <- terra::project(lakepoly_us, lower48crs)
hh <- terra::project(hh_us, lower48crs)
hh <- terra::project(hh_ny, lower48crs)
# plot national cbsa and lakes
# saved as 1000 X 715
plotntl <- function(censuspoly, lakepolygon) {
  plot(lakepolygon, col='blue',border='blue')
  lines(censuspoly)
  title("Sentinal 3B Satellite Resolvable Lakes & Core Based Statistical Areas")
}
#cbsa
plotntl(lower48, lake)

legend(x = -125, y= 32,          # Position
       legend = c("Lake (CyAN)", "CBSA (Census)"),  # Legend texts
       lty = c(NA, 1),           # Line types
       pch = c(15,NA),
       col = c('blue', 'black'),           # Line colors
       bty = "n",               # Legend box
       lwd = 2)                 # Line width


#csa
plotntl(csalower48, lake)

legend(x = -125, y= 32,          # Position
       legend = c("Lake (CyAN)", "CSA (Census)"),  # Legend texts
       lty = c(NA, 1),           # Line types
       pch = c(15,NA),
       col = c('blue', 'black'),           # Line colors
       bty = "n",               # Legend box
       lwd = 2)                 # Line width


# plot arbitrary cbsa/csa and lakes
plothouselakefeatures <- function(specificplace, censuspoly,numhhs,st){
  censuspolyvect <- censuspoly[censuspoly$NAME == specificplace]
  censuspolyvect_ext <- terra::ext(censuspolyvect)
  lake_place <- crop(lake, censuspolyvect_ext)

  county <- counties(state=st)
  county <- vect(county)
  stateext <- terra::ext(county)
  house_place <- crop(hh, stateext)
  house_place <- crop(house_place, censuspolyvect_ext)
  place_cbg <- block_groups(state = st, year = 2010)
  place_cbg <- vect(place_cbg)
  
  plot(lake_place, col='blue',border='blue')
  lines(censuspolyvect)
  for (i in 1:numhhs){
    place_cbg_hh1 <- terra::intersect(house_place[i,],place_cbg)
    place_cbg_hh1df <- as.data.frame(place_cbg_hh1)
    place_cbg_hh1 <- place_cbg[place_cbg$GEOID10==place_cbg_hh1df$GEOID10,]
    points(house_place[i,],pch = 24,cex=2,col='purple',bg='purple')
    lines(place_cbg_hh1, col = 'red')
  }
}

# cbsa one house plot
plothouselakefeatures('Syracuse, NY',lower48,1,'NY')

legend(x = -75.75,y=43.74,          # Position
       legend = c("Lake (CyAN)", "CBSA (CENSUS)", "CBG (CENSUS)", "House (ATTOM)"),# Legend texts
       lty = c(NA, 1, 1, NA),           # Line types
       pch = c(15,NA,NA,24),           # point type
       col = c('blue', 'black', 'red','purple'),           # Line colors
       bty = "n", # Legend box
       pt.bg = c(NA,NA,NA,'purple'), #point color fill
       lwd = 1,
       cex=0.6)                 # Line width

title("Resolvable Lakes in Syracuse, NY", line = 2.5)

# csa one house plot
plothouselakefeatures('Syracuse-Auburn, NY',csalower48,1,'NY')

legend(x = -75.77,y=43.74,          # Position
       legend = c("Lake (CyAN)", "CSA (CENSUS)", "CBG (CENSUS)", "House (ATTOM)"),# Legend texts
       lty = c(NA, 1, 1, NA),           # Line types
       pch = c(15,NA,NA,24),           # point type
       col = c('blue', 'black', 'red','purple'),           # Line colors
       bty = "n", # Legend box
       pt.bg = c(NA,NA,NA,'purple'), #point color fill
       lwd = 1,                  # border width
       cex=0.7)                 # legend size

title("Resolvable Lakes in Syracuse-Auburn, NY", line = 2.5)




###### Plotting cbg and lakes #######

cbg_nj <- block_groups(state = "NJ", year = 2010)
cbg_nj <- vect(cbg_nj)

cbgtest <- cbg_nj[cbg_nj$GEOID10 == '340373742002',]
cbgtest <- vect(cbgtest)
cbgtestcrs <- terra::crs(cbgtest)

nj <- states()
nj <- nj[nj$STUSPS=='NJ',]
nj<- vect(nj)
nj<- terra::project(nj, cbgtestcrs)
# lakes
lakepoly_ny <- vect("Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris_ny.shp")

kres <- lakepoly_ny[lakepoly_ny$GNIS_NAM_1 == 'Kensico Resevoir']



kres <- terra::project(kres, cbgtestcrs)

dist<- distance(kres, cbgtest, unit='m')
