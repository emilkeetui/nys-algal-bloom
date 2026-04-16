################
# This script does the following: EDITTTTTTT




# 1. takes the panel of visits data (with distances and time) and merges it with: 
#   - demographics (tidycensus?)
#   - DONE (June 10, 2024): NEED TO REDOWNLOAD THESE TO INCLUDE ALL OF 2023 (2019-2023) devices (Monthly Normalization stats csv, actually I think it's Home panel summary ON DEWEY)
#   - Park attributes (like entrance fee and amenities)
#   - AAA gas prices
# 2. Creates following variables:
#   - avg. visits/visitor (raw_visit_counts/raw_visitor_counts)
#   - Normalized visits (avg. visits/visitor * visits)
#   - people per device (population/device)
#   - scaled visits (normalized visits*people per device)
#   - travel cost (VUF + cost/mile*distance +OC_time*traveltime)
# to our visits data. Then we turn the visits data into a balanced panel
# Author: Luc Esprabens
# Date created: April 22, 2024
# Date last edited: Dec 27, 2024
################



#####
# 0. download packages and set directories
#####

# Clean up workspace
rm(list = ls())

# download packages
if (!require("pacman")) install.packages("pacman")
pacman::p_load(
  tidyverse, tidylog, data.table, tigris, maps, sf, RColorBrewer, 
  furrr, R.utils, remotes, readxl, writexl, dplyr, tidyquant, xtable, 
  data.table, ggplot2, tidylog, haven, here, arsenal, fixest, stargazer, 
  lubridate, knitr, aod, pastecs, plotrix, AER, estimatr, glmnet, pointr,
  tidycensus, geosphere, arrow, zoo
  )
options("tidylog.display" = NULL)
options(scipen=999)
options(tigris_use_cache = TRUE)
sf::sf_use_s2(FALSE)
remotes::install_github('SafeGraphInc/SafeGraphR')
                                                  
# set directories
dir <- list()
dir$root <- paste0(getwd(),"/parks-valuation")
dir$shape <- paste0(dir$root, "/luc_ra/data/raw/shape/NY_State_Parks_Property_20231024")
dir$pattern <- paste0(dir$root,"/luc_ra/data/raw/monthly_patterns")
dir$clean <- paste0(dir$root,"/luc_ra/data/clean")
dir$temp <- paste0(dir$root,"/luc_ra/data/temp")
dir$distance_time <- paste0(dir$root, "/luc_ra/data/distance_time")
dir$figures <- paste0(dir$root,"/luc_ra/figures")
dir$tables <- paste0(dir$root,"/luc_ra/tables")
dir$places <- paste0(dir$root,"/luc_ra/data/raw/places")
lapply(dir, function(i) dir.create(i, recursive = T, showWarnings = F))


#####
# 1. Load in visits data and home panel summary
#####
vis <- fread(paste0(dir$clean, "/vis_with_time.csv")) %>% 
    mutate(visitor_cbgs = str_pad(visitor_cbgs, 12, side = "left", pad = "0"),
        poi_cbg = str_pad(poi_cbg, 12, side = "left", pad = "0"),
        year = year(date_range_start), month = month(date_range_start))

#test <- vis %>% mutate(state = substr(visitor_cbgs, start = 1, stop =2))

# home panel data
home_files <- list.files(path = paste0(dir$pattern, "/Home_Panel_Summary"), 
                         recursive = TRUE,
                         full.names = TRUE,
                         pattern = "*.csv.gz")
system.time(
  home_list <- lapply(home_files, fread)
)
home <- rbindlist(home_list) %>% filter(ISO_COUNTRY_CODE == "US")
#test2 <- home %>% mutate(state = substr(CENSUS_BLOCK_GROUP, start = 1, stop =2))

# merge vis with home
# vis_h <- vis %>% 
#    mutate(year = year(date_range_start), month = month(date_range_start)) %>% 
#    left_join(home, by = c("year" = "YEAR", "month" = "MON", "visitor_cbgs" = "CENSUS_BLOCK_GROUP")) %>%
#    rename(num_dev_residing = NUMBER_DEVICES_RESIDING, num_dev_daytime = NUMBER_DEVICES_PRIMARY_DAYTIME) %>% 
#    select(!c(REGION, ISO_COUNTRY_CODE))

# keep unique rows based on placekey (some times location name isn't recorded correctly)
test <- vis %>% 
  dplyr::select(!location_name) %>% 
  distinct(placekey, month, year, visitor_cbgs) # this makes it seem like there's no double counting. the name of the place was recorded incorrectly for some time periods

# the two issues are Robert moses has different label and joseph davis has different placekey
# I think I need to consolidate the two
# robert moses is exact copy, so these are doubled
# for joseph davis the visits are very close but not exact. the visitor cbgs are exact though
test <- vis_h %>% group_by(placekey, month, year, visitor_cbgs) %>% mutate(n = n()) %>% filter(n > 1)
test2 <- vis_h %>% group_by(label, month, year, visitor_cbgs) %>% mutate(n = n()) %>% filter(n > 1)
fwrite(test, paste0(dir$clean, "test1.csv"))
fwrite(test2, paste0(dir$clean, "test2.csv"))
test3 <- vis_h %>% filter(label == "Joseph Davis State Park")
test4 <- vis_h %>% filter(placekey == "zzw-222@627-y5s-w49")
test5 <- vis_h %>% filter(placekey == "zzy-222@665-yh2-mtv" & month == 3 & year == 2023)
test6 <- vis_h %>% filter(label == "Captree/Robert Moses State Park")
table(test3$placekey) # zzz-222@665-yh2-mtv this is the main placekey
# probably want to filter if placekey is zzy-222@665-yh2-mtv (NOT ALL OF THESE) or if label is Captree/Robert Moses State Park
# can remove if label == Captree/Robert Moses State Park 92 rows
# need to remove joseph davis state park (zzy-222@665-yh2-mtv) if it overlaps with zzz-222@665-yh2-mtv - 14 rows
# then i should change the remaining zzy to zzz

t <- vis_h %>% 
  filter(label != "Captree/Robert Moses State Park") %>% 
  group_by(label, month, year, visitor_cbgs) %>% 
  mutate(n = n()) %>% 
  filter(n <= 1 | location_name != "Joseph Davis State Park") %>% 
  ungroup() %>% 
  mutate(placekey = ifelse(placekey == "zzy-222@665-yh2-mtv", "zzz-222@665-yh2-mtv", placekey))


# check the non matches 210 or 94 out of 1,298,689
dev_plot <- vis_h %>% 
  group_by(date_range_start) %>% 
  summarise(mean_dev_res = mean(num_dev_residing, na.rm = T))

ggplot(dev_plot) + 
  geom_line(aes(x = date_range_start, y = mean_dev_res), color = "blue")
ggsave(paste0(dir$figures, "/home_devices.jpg"))

not <- vis_h %>% 
    filter(is.na(num_dev_residing))

not <- vis %>% 
    mutate(year = year(date_range_start), month = month(date_range_start)) %>% 
    anti_join(home, by = c("year" = "YEAR", "month" = "MON", "visitor_cbgs" = "CENSUS_BLOCK_GROUP"))

# only ny visitors
ny_only <- vis %>% filter(substr(visitor_cbgs, 1, 2) %in% "36")



#####
# 2. Keep only state parks, no historic sites
#####

# A. keep only distinct placekeys, location names, label, street address and city for VUF and Amenities
#sp <- vis_h %>% 
#  distinct(placekey, location_name, label, street_address, city)

#fwrite(sp, paste0(dir$clean, "/sp_names.csv"))

# A. keep only state parks in the visits data - use amenity data to filter out historic parks: 138 state parks
sp_names <- fread(paste0(dir$clean, "/sp_no_historic.csv")) %>% 
  filter(label != "Captree/Robert Moses State Park") %>% # removes problematic captree
  mutate(placekey = ifelse(placekey == "zzy-222@665-yh2-mtv", "zzz-222@665-yh2-mtv", placekey)) # puts Joseph Davis state park duplicate into one

vis_sp <- vis %>% 
  filter(label != "Captree/Robert Moses State Park") %>% # handles robert moses
  group_by(label, month, year, visitor_cbgs) %>% 
  mutate(n = n()) %>% 
  filter(n <= 1 | location_name != "Joseph Davis State Park") %>% # handles joseph davis
  ungroup() %>% 
  mutate(placekey = ifelse(placekey == "zzy-222@665-yh2-mtv", "zzz-222@665-yh2-mtv", placekey)) %>% # handles joseph davis
  filter(placekey %in% unique(sp_names$placekey))



#####
# 3. get AAA gas prices for TC
#####

# A. load in scraped data
gas <- fread(paste0(dir$clean, "/aaa_gas_cost_final.csv"))

# B. create monthly average gas prices by state
gas <- gas %>% 
  mutate(year = substr(Date, start = 1, stop = 4), # extract year and month from the Date variable
        month = substr(Date, start = 5, stop = 6),
        regular = parse_number(Regular), # put gas prices into numeric, need to remove the $
        midgrade = parse_number(Midgrade),
        premium = parse_number(Premium),
        diesel = parse_number(Diesel)) %>% 
  group_by(State, year, month) %>% 
  summarize(avg_reg = mean(regular),
            avg_mid = mean(midgrade),
            avg_pre = mean(premium),
            avg_dies = mean(diesel)) %>% 
  mutate(year_mon = paste(year, month, sep = "-"), # missing 2/2019, 4/2019, 1/2020
        date = as.yearmon(year_mon)) %>%  # turns date into time series variable
  group_by(State) %>% 
  complete(date = seq(min(date), max(date), 1/12)) %>% # completes the time series to create balanced panel
  ungroup() %>% 
  dplyr::select(!year_mon) %>% 
  mutate(year = ifelse(is.na(year), format(as.Date(date), "%Y"), year),
        month = ifelse(is.na(month), format(as.Date(date), "%m"), month),
        # these next two lines used to work, but not anymore
        #year = ifelse(is.na(year), year(date), year), # assigns year of date to the missing years
        #month = ifelse(is.na(month), month(date), month), # same as year except with month
        avg_reg = ifelse(is.na(avg_reg), (lag(avg_reg) + lead(avg_reg))/2, avg_reg), # takes avg of lead and lag month for missing months
        avg_mid = ifelse(is.na(avg_mid), (lag(avg_mid) + lead(avg_mid))/2, avg_mid),
        avg_pre = ifelse(is.na(avg_pre), (lag(avg_pre) + lead(avg_pre))/2, avg_pre),
        avg_dies = ifelse(is.na(avg_dies), (lag(avg_dies) + lead(avg_dies))/2, avg_dies)) %>% 
  dplyr::select(!date)

fwrite(gas, paste0(dir$clean, "/monthly_gas_price.csv"))



#####
# 4. get State park vehicle use fees and amenities
#####

# A. load in vuf and amenity data
amen <- fread(paste0(dir$clean, "/sp_vuf_amenities.csv")) %>% 
  filter(statepark == 1) %>% # get rid of historic parks or places without an official website
  dplyr::select(!c(costumed_interpreters, demonstrations, "re-enactments", picnic_area)) %>%  #remove variables that are specific to historic parks
  filter(label != "Captree/Robert Moses State Park") %>% # captree issue
  mutate(placekey = ifelse(placekey == "zzy-222@665-yh2-mtv", "zzz-222@665-yh2-mtv", placekey)) %>% # puts Joseph Davis state park duplicate into one
  group_by(placekey, label) %>% 
  filter(row_number() == 1) # gets rid of duplicates, then with visits I can merge by placekey and label

#test2 <- vis_sp %>% filter(placekey == "zzz-222@665-yh2-mtv")
#test3 <- vis_sp %>% filter(placekey == "zzy-222@665-yh2-mtv")

#####
# 5. get CBG median HH income and create wages for opportunity cost of time
#####
# A. get income data from census
#census_api_key("2474030571044bb077334ef747355a9d82f1659b", overwrite = TRUE, install = TRUE)
Sys.setenv(CENSUS_KEY = "2474030571044bb077334ef747355a9d82f1659b") # Luc's key
Sys.getenv("CENSUS_KEY")

# B. get state codes
states <- vis_sp %>% 
  mutate(state_code = substr(visitor_cbgs, start = 1, stop = 2)) %>% 
  distinct(state_code)

# C. county median HH income for each CBG (state) in visits data from 2019 (2015-2019 5 year ACS)
med_inc <- get_acs(
  geography = "block group",
  variables = "B19013_001", # median HH income in the past 12 months
  state = c(states$state_code),
  year = 2019
)

# med_inc_t <- get_acs(
#   geography = "tract",
#   variables = "B19013_001", # median HH income in the past 12 months
#   state = c(states$state_code),
#   #county = "Los Angeles",
#   year = 2019
# )

med_inc_c <- get_acs(
  geography = "county",
  variables = "B19013_001", # median HH income in the past 12 months
  state = c(states$state_code),
  #county = "Los Angeles",
  year = 2019
)

# D. create wage rate for CBGs in data
wages <- med_inc %>% 
  #filter(GEOID %in% unique(vis_sp$visitor_cbgs)) %>%  # filter down to just CBGs in vis data
  mutate(wage = estimate/2080) %>%  # divide by hours in a typical 40 hour work week year
  dplyr::select(!c(NAME, variable, moe)) %>% 
  rename(med_inc = estimate)

# wages_t <- med_inc_t %>% 
#   #filter(GEOID %in% unique(vis_sp$visitor_cbgs)) %>%  # filter down to just CBGs in vis data
#   mutate(wage = estimate/2080) %>%  # divide by hours in a typical 40 hour work week year
#   dplyr::select(!c(NAME, variable, moe)) %>% 
#   rename(med_inc = estimate)

wages_c <- med_inc_c %>% 
  #filter(GEOID %in% unique(vis_sp$visitor_cbgs)) %>%  # filter down to just CBGs in vis data
  mutate(wage_c = estimate/2080) %>%  # divide by hours in a typical 40 hour work week year
  dplyr::select(!c(NAME, variable, moe)) %>% 
  rename(med_inc = estimate)


# E. Get demographic variables for 2019

# cbg level
# race, sex, children pop
demo <- get_acs(
  geography = "block group",
  variables = c(white = "B02001_002",
                black = "B02001_003",
                native = "B02001_004", 
                asian = "B02001_005",
                nhpi = "B02001_006",
                hispanic = "B03002_012",
                #child = "B09001_001",
                male = "B01001_002"),
  summary_var = "B01003_001", # CBG population
  state = c(states$state_code),
  year = 2019
) %>% 
  mutate(share = (estimate / summary_est)) %>% # create share var
  select(GEOID, variable, share) %>% 
  pivot_wider(names_from = variable, values_from = share) # pivot wider

# median age
age <- get_acs(
  geography = "block group",
  variables = c(med_age = "B01002_001"),
  state = c(states$state_code),
  year = 2019
) %>% 
rename(med_age = estimate) %>% 
dplyr::select(c(GEOID, med_age))

# education for 25+
edu <- get_acs(
  geography = "block group",
  variables = c(no_school = "B15003_002",
                high_school = "B15003_017",
                some_college = "B15003_020", # more than one year
                college = "B15003_022",
                masters = "B15003_023",
                professional = "B15003_024",
                doctorate = "B15003_025"),
  summary_var = "B15003_001", # population 25+
  state = c(states$state_code),
  year = 2019
) %>% 
  mutate(share = (estimate / summary_est)) %>% # create share var
  select(GEOID, variable, share) %>% 
  pivot_wider(names_from = variable, values_from = share) %>% # pivot wider
  mutate(graduate = masters + professional + doctorate) %>% 
  dplyr::select(c(GEOID, no_school, high_school, some_college, college, graduate))

# population
pop <- get_acs(
  geography = "block group",
  variables = c(pop = "B01003_001"),
  state = c(states$state_code),
  year = 2019
) %>% 
rename(pop = estimate) %>% 
dplyr::select(c(GEOID, pop))

# merge demographics together and create variable for each (pivot wider)
demo <- demo %>% 
  left_join(age, by = "GEOID") %>% 
  left_join(edu, by = "GEOID") %>% 
  left_join(pop, by = "GEOID") %>% 
  rename(cbg = GEOID)

fwrite(demo, paste0(dir$clean, "/demographics.csv"))

# County level
demo_c <- get_acs(
  geography = "county",
  variables = c(white = "B02001_002",
                black = "B02001_003",
                native = "B02001_004", 
                asian = "B02001_005",
                nhpi = "B02001_006",
                hispanic = "B03002_012",
                #child = "B09001_001",
                male = "B01001_002"),
  summary_var = "B01003_001", # CBG population
  state = c(states$state_code),
  year = 2019
) %>% 
  mutate(share = (estimate / summary_est)) %>% # create share var
  select(GEOID, variable, share) %>% 
  pivot_wider(names_from = variable, values_from = share) # pivot wider

# median age
age_c <- get_acs(
  geography = "county",
  variables = c(med_age = "B01002_001"),
  state = c(states$state_code),
  year = 2019
) %>% 
rename(med_age = estimate) %>% 
dplyr::select(c(GEOID, med_age))

# education for 25+
edu_c <- get_acs(
  geography = "county",
  variables = c(no_school = "B15003_002",
                high_school = "B15003_017",
                some_college = "B15003_020", # more than one year
                college = "B15003_022",
                masters = "B15003_023",
                professional = "B15003_024",
                doctorate = "B15003_025"),
  summary_var = "B15003_001", # population 25+
  state = c(states$state_code),
  year = 2019
) %>% 
  mutate(share = (estimate / summary_est)) %>% # create share var
  select(GEOID, variable, share) %>% 
  pivot_wider(names_from = variable, values_from = share) %>% # pivot wider
  mutate(graduate = masters + professional + doctorate) %>% 
  dplyr::select(c(GEOID, no_school, high_school, some_college, college, graduate))

# population
pop_c <- get_acs(
  geography = "county",
  variables = c(pop = "B01003_001"),
  state = c(states$state_code),
  year = 2019
) %>% 
rename(pop = estimate) %>% 
dplyr::select(c(GEOID, pop))

# merge demographics together and create variable for each (pivot wider)
demo_c <- demo_c %>% 
  left_join(age_c, by = "GEOID") %>% 
  left_join(edu_c, by = "GEOID") %>% 
  left_join(pop_c, by = "GEOID") %>% 
  rename(county = GEOID)

fwrite(demo_c, paste0(dir$clean, "/demographics_county.csv"))


# check group population vs total population
# pop <- get_acs(
#   geography = "block group",
#   variables = c(hisp = "B03002_001",
# race = "B02001_001",
# edu = "B15003_001"),
#   summary_var = "B01003_001", 
#   state = c(states$state_code),
#   year = 2019
# )
# pop_ch <- pop %>% 
#   mutate(share = estimate/summary_est) %>% 
#   select(GEOID, NAME, variable, share)






#####
# 6. load in distance and time data
#####
# locations
locations <- fread(paste0(dir$distance_time, "/dist_mat_150_locations_v2.csv"))

# distance matrix
dist <- read_fwf(paste0(dir$distance_time, "/Luc_TC.OUT")) %>% 
  mutate(id = row_number()) %>% 
  dplyr::select(id, everything()) %>% 
  #filter(!is.na(X7)) %>% 
  dplyr::select(!c(X1, X8)) %>% 
  rename(cbg_lat = X2, cbg_lon = X3, poi_lat = X4, poi_lon = X5, dist_mi = X6, time = X7) %>% 
  mutate(time_h = (hour(time)*60 + minute(time))/60) # convert hours to minutes then to hours so it can be multiplied by wage

fwrite(dist, paste0(dir$distance_time, "/tc.csv"))

# merge distance and times with locations
dist_mat <- locations %>% 
  left_join(dist, by = "id") %>% 
  dplyr::select(!c(test, origin_lat, origin_lon, target_lat, target_lon, id, cbg_lat, cbg_lon, poi_lat, poi_lon))

fwrite(dist_mat, paste0(dir$distance_time, "/dist_mat_final.csv"))



#####
# 7. filter distance matrix to 150 miles, then expand to create balanced panel over 5 years
#####

# A. filter dist matrix to less than 150 miles

check1 <- check %>% 
  filter(placekey == "zzw-222@627-y5s-w49") # i can jsut remove captree observations

check2 <- check %>% 
  filter(placekey == "zzy-222@665-yh2-mtv" | placekey == "zzz-222@665-yh2-mtv") # can remove the zzy too

dist_mat150 <- dist_mat %>% 
  filter(dist_mi <= 150) %>% 
  filter(!is.na(dist_mi)) %>% 
  filter(placekey != "zzy-222@665-yh2-mtv") %>% 
  filter(label != "Captree/Robert Moses State Park") %>% 
  mutate(visitor_cbgs = str_pad(visitor_cbgs, 12, side = "left", pad = "0"),
        poi_cbg = str_pad(poi_cbg, 12, side = "left", pad = "0"),
        id = row_number())
  

#dist_mat150 <- dist_mat %>% 
#  filter(dist_mi <= 150) %>% 
#  filter(!is.na(dist_mi)) %>% 
#  mutate(visitor_cbgs = str_pad(visitor_cbgs, 12, side = "left", pad = "0"),
#        poi_cbg = str_pad(poi_cbg, 12, side = "left", pad = "0"),
#        id = row_number()) %>%
#  filter(placekey != "zzy-222@665-yh2-mtv") # filter out the duplicate Joseph Davis state park combinations
  # NEED TO FILTER OUT CAPTREE TOO IF THERES DUPLICATES THERE

  #mutate(placekey = ifelse(placekey == "zzy-222@665-yh2-mtv", "zzz-222@665-yh2-mtv", placekey)) %>% 
  #j <- dist_mat150 %>% filter(placekey == "zzy-222@665-yh2-mtv") %>% dplyr::select(!c(id, placekey, poi_name))
#j2 <- dist_mat150 %>% filter(placekey == "zzz-222@665-yh2-mtv") %>% dplyr::select(!c(id, placekey, poi_name))
#all.equal(j, j2)

# B. Expand distance matrix to be panel of all combinations over 2019-2023
# create dataframe of all time periods
months <- tibble(month = 1:12)
years <- tibble(year = c(2019, 2020, 2021, 2022, 2023))
month_year <- crossing(years, months)

# gets all combinations of distance matrix and month_year data - takes 10 seconds
system.time(
  tc <- crossing(dist_mat150, month_year)
)



#####
# 8. merge travel cost data with expanded panel and calculate TC for all combinations in distance matrix
#####

# RERUN THIS IF WE WANT DEMOGRAPHICS AT SOME POINT
# A. Merge distance matrix with wages and demographics of visitor home cbg
tc <- tc  %>% 
  mutate(#tract = substr(visitor_cbgs, start = 1, stop = 11),
        county = substr(visitor_cbgs, start = 1, stop = 5)) %>% 
  left_join(wages, by = c("visitor_cbgs" = "GEOID")) %>%
  #left_join(wages_t, by = c("tract" = "GEOID")) %>% 
  left_join(wages_c, by = c("county" = "GEOID")) %>% 
  mutate(county_wage = ifelse(is.na(wage), 1, 0), # indicator if using county wage instead of cbg wage
      wage = ifelse(is.na(wage), wage_c, wage),
      med_inc = wage*2080) %>% 
  dplyr::select(!c(med_inc.x, med_inc.y, wage_c)) %>% 
  left_join(demo, by = c("visitor_cbgs" = "cbg")) %>% 
  left_join(demo_c, by = "county") %>% 
  mutate(county_demo = ifelse(is.na(pop.x), 1, 0),
        pop.x = ifelse(is.na(pop.x), pop.y, pop.x),
        male.x = ifelse(is.na(male.x), male.y, male.x),
        white.x = ifelse(is.na(white.x), white.y, white.x),
        black.x = ifelse(is.na(black.x), black.y, black.x),
        native.x = ifelse(is.na(native.x), native.y, native.x),
        asian.x = ifelse(is.na(asian.x), asian.y, asian.x),
        nhpi.x = ifelse(is.na(nhpi.x), nhpi.y, nhpi.x),
        hispanic.x = ifelse(is.na(hispanic.x), hispanic.y, hispanic.x),
        med_age.x = ifelse(is.na(med_age.x), med_age.y, med_age.x),
        no_school.x = ifelse(is.na(no_school.x), no_school.y, no_school.x),
        high_school.x = ifelse(is.na(high_school.x), high_school.y, high_school.x),
        some_college.x = ifelse(is.na(some_college.x), some_college.y, some_college.x),
        college.x = ifelse(is.na(college.x), college.y, college.x),
        graduate.x = ifelse(is.na(graduate.x), graduate.y, graduate.x),
        ) %>% 
  rename(pop = pop.x, male = male.x, white = white.x, black = black.x, native = native.x, asian = asian.x,
        nhpi = nhpi.x, hispanic = hispanic.x, med_age = med_age.x, no_school = no_school.x, high_school = high_school.x,
        some_college = some_college.x, college = college.x, graduate = graduate.x) %>% 
  dplyr::select(!c(pop.y, male.y, white.y, black.y, native.y, asian.y, nhpi.y, hispanic.y, med_age.y, no_school.y,
            high_school.y, some_college.y, college.y, graduate.y))

# B. Merge with park vuf (omit amenities for now, maybe later merge them with park ASC to regress)
vuf <- amen %>% 
  ungroup() %>% 
  dplyr::select(placekey, mean_vuf) # label,

tc <- tc %>% 
  #mutate(label = ifelse(placekey == "zzz-222@63v-wxq-fzz", "Long Point State Park on Lake Chautauqua", label)) %>% # for some reason even though the values were the same, long point wasn't merging so this manually changes the name
  left_join(vuf, by = c("placekey")) #, "label"

# C. Merge with gas prices by visitor state and month-year
states_info <- fips_codes %>% # bring in state fips code info
  distinct(state_code, state_name)

reg_gas <- gas %>% 
  dplyr::select(c(State, year, month, avg_reg)) %>%  # just keep regular gas
  mutate(month = as.numeric(month),
        year = as.numeric(year)) # convert month and year to numeric

tc <- tc %>% 
  mutate(state_code = substr(visitor_cbgs, start = 1, stop = 2)) %>% 
  left_join(states_info, by = "state_code") %>% # merge to get state names in distance matrix
  left_join(reg_gas, by = c("state_name" = "State", "year", "month")) # merge with regular gas by year, month, and visitor state

# D. Calculate Travel cost with: tc = 2*gas*dist + 2 * (1/3) * wage * time
tc <- tc %>% 
  filter(placekey != "zzz-222@629-b4s-6ff") %>% # drop hither woods nature preserve
  mutate(tc = mean_vuf + 2*avg_reg*dist_mi + 2*(1/3)*wage*time_h)

fwrite(tc, paste0(dir$clean, "/tc.csv"))



#####
# 9. Merge TC data with vis_sp by placekey, month, and year
#####

# A. left join should keep the zero visits, an inner join should just be the visits we do see
vis_f <- vis_sp %>% 
  filter(placekey != "zzz-222@629-b4s-6ff") %>% # drop hither woods nature preserve
  dplyr::select(c(placekey, label, raw_visit_counts, raw_visitor_counts, visits, visitor_cbgs, poi_cbg, year, month, poi_lon, poi_lat)) #%>% num_dev_residing, num_dev_daytime,
  #mutate(label = ifelse(placekey == "zzw-222@627-y5s-w49", "Robert Moses State Park", label)) 
  

an <- tc %>% 
  dplyr::select(!c(NAME, long_cbg, lat_cbg, poi_name, distance, time)) %>% 
  #mutate(label = ifelse(placekey == "zzw-222@627-y5s-w49", "Robert Moses State Park", label)) %>% 
  left_join(vis_f, by = c("placekey", "month", "year", "label", "visitor_cbgs", "poi_cbg", "long_poi" = "poi_lon", "lat_poi" = "poi_lat"))



#an <- tc %>% 
#  dplyr::select(!c(NAME, long_cbg, lat_cbg, poi_name, distance, time)) %>% 
#  mutate(visitor_cbgs = str_pad(visitor_cbgs, 12, side = "left", pad = "0"),
#        poi_cbg = str_pad(poi_cbg, 12, side = "left", pad = "0")) %>% 
  #mutate(label = ifelse(placekey == "zzw-222@627-y5s-w49", "Robert Moses State Park", label)) %>% 
#  left_join(vis_f, by = c("placekey", "month", "year", "visitor_cbgs"))

# t <- vis_f %>% 
#  anti_join(tc, by = c("placekey", "month", "year", "label", "visitor_cbgs", "poi_cbg",  "poi_lon" = "long_poi", "poi_lat" = "lat_poi" ))




####
# 10. create variables necessary for analysis for data without zeros
####

# A. Merge with home stats to get number of devices residing for each visitor cbg
an <- an %>% 
  dplyr::select(!c(raw_visit_counts, raw_visitor_counts)) %>% # num_dev_residing, num_dev_daytime, 
  left_join(home, by = c("year" = "YEAR", "month" = "MON", "visitor_cbgs" = "CENSUS_BLOCK_GROUP")) %>%
  rename(num_dev_residing = NUMBER_DEVICES_RESIDING, num_dev_daytime = NUMBER_DEVICES_PRIMARY_DAYTIME) %>% 
  select(!c(REGION, ISO_COUNTRY_CODE)) %>% 
  mutate(dist_1 = ifelse(dist_mi <= 1, 1, 0),
        dist_3 = ifelse(dist_mi <= 3, 1, 0),
        dist_5 = ifelse(dist_mi <= 5, 1, 0),
        dist_10 = ifelse(dist_mi <= 10, 1, 0),
        dist_15 = ifelse(dist_mi <= 15, 1, 0),
        dist_20 = ifelse(dist_mi <= 20, 1, 0),
        dist_25 = ifelse(dist_mi <= 25, 1, 0),
        dist_50 = ifelse(dist_mi <= 50, 1, 0),
        dist_100 = ifelse(dist_mi <= 100, 1, 0))
  
mean_dev_na <- an |> 
  distinct(visitor_cbgs, year, month, .keep_all = T) |> 
  group_by(visitor_cbgs) |> 
  arrange(year, month) |> 
  #filter(is.na(num_dev_residing)) |> 
  mutate(num_dev_residing = ifelse(is.na(num_dev_residing), 
    (lag(num_dev_residing) + lead(num_dev_residing))/2, num_dev_residing)) |>  # takes mean of closest obs (time wise)
    #num_dev_residing = ifelse(is.na(num_dev_residing), # if mean didn't work, takes previous value
    #lag(num_dev_residing), num_dev_residing),
    #num_dev_residing = ifelse(is.na(num_dev_residing), # if above two didn't work, takes lead value
    #lead(num_dev_residing), num_dev_residing)) |> 
  fill(num_dev_residing, .direction = "downup") |> # i use fill to fill both up and down, so the rest of the NAs that weren't filled in with mean get closest
  ungroup() |> 
  select(c(visitor_cbgs, month, year, num_dev_residing))
  #filter(is.na(num_dev_residing))

# merge analysis data with filled NAs of num_dev_residing
an <- an |> 
  left_join(mean_dev_na, by = c("visitor_cbgs", "year", "month")) |> 
  rename(num_dev_residing = num_dev_residing.x) |> 
  mutate(num_dev_residing = ifelse(is.na(num_dev_residing), num_dev_residing.y, num_dev_residing)) |> 
  select(!num_dev_residing.y)

# FIGURED THIS OUT - CBG is only recorded if visits from that CBG happened
# t <- an %>% 
#   dplyr::select(!c(raw_visit_counts, raw_visitor_counts)) %>% # num_dev_residing, num_dev_daytime, 
#   anti_join(home, by = c("year" = "YEAR", "month" = "MON", "visitor_cbgs" = "CENSUS_BLOCK_GROUP")) #%>%
#     rename(num_dev_residing = NUMBER_DEVICES_RESIDING, num_dev_daytime = NUMBER_DEVICES_PRIMARY_DAYTIME) %>% 
#     select(!c(REGION, ISO_COUNTRY_CODE))

# B. plot distance histogram for all combinations
ggplot(an, aes(x = dist_mi)) + 
  geom_histogram(binwidth = 5, color = "black", fill = "blue") +
  labs(title = "distance from home CBG centroid to SP (all combos)", x = "Distance (mi)", y = "Count") +
  theme_classic()
ggsave(paste0(dir$figures, "/dist_hist.jpg"))

ggplot(an, aes(x = time_h)) + 
  geom_histogram(color = "black", fill = "blue") +
  labs(title = "time from home CBG centroid to SP (all combos)", x = "Time (h)", y = "Count") +
  theme_classic()
ggsave(paste0(dir$figures, "/time_hist.jpg"))

# C. plot distance histogram for just dest-origin pairs with visits
vis_dist <- an %>% 
  filter(!is.na(visits))

ggplot(vis_dist, aes(x = dist_mi)) + 
  geom_histogram(binwidth = 5, color = "black", fill = "blue") +
  labs(title = "distance from home CBG centroid to SP (visits only)", x = "Distance (mi)", y = "Count") +
  theme_classic()
ggsave(paste0(dir$figures, "/dist_hist_vis.jpg"))

ggplot(vis_dist, aes(x = time_h)) + 
  geom_histogram(color = "black", fill = "blue") +
  labs(title = "time from home CBG centroid to SP (visits only)", x = "Time (h)", y = "Count") +
  theme_classic()
ggsave(paste0(dir$figures, "/time_hist_vis.jpg"))


# B. Give small shares to zero visit places
an <- an %>% 
  #filter(dist_3 == 0) %>% 
  filter(!is.na(tc)) %>% 
  filter(!is.na(num_dev_residing)) %>% 
  #filter(visitor_cbgs != "361031349031" | visits == 25260) %>% 
  mutate(visits = ifelse(is.na(visits), 0.00001/num_dev_residing, visits),
        tot_choices = 4*num_dev_residing) %>%  # 4 choices in a month multiplied by the population of the cbg
  group_by(visitor_cbgs, month, year) %>% 
  mutate(tot_cbg_vis = sum(visits),
        out = tot_choices - tot_cbg_vis)  #%>% 
  #filter(out >= 0)
  

an3 <- an2 %>% filter(out >= 0)
summary(an3$out)

mino <- min(an2$out)
t <- an2 %>% filter(out == mino)

fwrite(an, paste0(dir$clean, "/analysis.csv"))



m <- min(an2$out)
t <- an2 %>% filter(out == m) # might be best to remove this observation as an outlier - 25260 visits in one month? but the max in that cbg is 40
t2 <- vis_f %>% filter(placekey == "222-222@627-y93-9j9")
t3 <- an2 %>% filter(out <= 0)

to caluclate share, i ca do 4*num_dev_residing and then do group by and sum up visits from CBG x to all state parks in that time period 
then its visits/N*4








#####
# 2. Add in the zero visit locations to create a balanced panel - 138(parks)*25896 (non NY)*60(time)
#####
# ILL PROBABLY NEED dist_mat_150 or dist_mat to limit the balancing to things that are within 150 miles
# assign very small non-zero visit share (1/cbg pop for example)
# going to be big - 214,418,880 observations. that means there are a lot of zeros
# THIS NEEDS TO BE UPDATED: 151,290,720 obs if remove out of state
# we're keeping all visitors for now

# drop historical sites first, make sure it's only state parks

vis_bal <- vis_h %>% 
    complete(visitor_cbgs, placekey, date_range_start)

Market: a CBG (about 15,000 in NY) where the set of "products" is all parks within 150 miles of the CBG. 
Additionally, a household makes 4 decisions (the D in Dans model) in one month on whether to visit a park or not.


# create variables like scaled visits


# END