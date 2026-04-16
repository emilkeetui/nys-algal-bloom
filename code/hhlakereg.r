install.packages('fixest')
install.packages('arrow')
install.packages('ggplot2')
install.packages('ISOweek')
install.packages("data.table")

library(dplyr)
library(fixest)
library(arrow)
library(ggplot2)
library(ISOweek)

#linear hab/avg HAB
hhlin <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/hhlakeclpse_reg.parquet")

# reg formula
hcharac <- c("yearbuilt", "areabuilding", "bathcount", 
            "bedroomscount", "lnwgtmean_6monthmaxlag", 
            "lnmonthmax_1lag", "meandist2lake", "numlake")
formula_str <- paste("lnp ~", paste(hcharac, collapse = " + "))
fe <- "csw0(week, countycode, statename^year)"
formula_str <- paste(formula_str, fe, sep = " | ")
lindisthab <- feols(as.formula(formula_str), data = hhlin)
summary(lindisthab, cluster = ~week + countycode + statename^year)

vardic <- c("lnp"="Ln(Price)", "yearbuilt" = "Year built", "areabuilding" = "Building area", 
            "bathcount" = "Num Bathrooms", 
            "bedroomscount"="Num bedrooms", "lnwgtmean_6monthmaxlag" = "ln(Wght mean lag 6 month CIcyano)",
             "lnmonthmax_1lag"= "ln(lag 1 month max CIcyano)", 
            "meandist2lake" = "Mean dist2lake's within 40 km (m)", "numlake"="Num lake within 40 km")
etable(lindisthab, dict = vardic, cluster = ~week + countycode + statename^year, 
        file = "Z:/ek559/nys_algal_bloom/NYS algal bloom/output/reg_tables/lindisthab.tex",
        title = "Linear Distance to Lake and CIcyano, Aggregated to House Levels",
        replace = TRUE)

# covid linear hab/avg HAB

# Remove the dates before feb 2020
hhlin$ISO_week <- paste0(hhlin$year, "-W", sprintf("%02d", hhlin$week), "-1")
hhlin$date <- ISOweek2date(hhlin$ISO_week)
hhlin$ISO_week <- NULL
date_cutoff <- as.Date("2020-02-01")
hhlin_nocovid <- subset(hhlin, date <= date_cutoff)

hcharac <- c("yearbuilt", "areabuilding", "bathcount", 
            "bedroomscount", "lnwgtmean_6monthmaxlag", 
            "lnmonthmax_1lag", "meandist2lake", "numlake")
formula_str <- paste("lnp ~", paste(hcharac, collapse = " + "))
fe <- "csw0(week, countycode, statename^year)"
formula_str <- paste(formula_str, fe, sep = " | ")
lindisthabnocovid <- feols(as.formula(formula_str), data = hhlin_nocovid)
summary(lindisthabnocovid, cluster = ~week + countycode + statename^year)

vardic <- c("lnp"="Ln(Price)", "yearbuilt" = "Year built", "areabuilding" = "Building area", 
            "bathcount" = "Num Bathrooms", 
            "bedroomscount"="Num bedrooms", "lnwgtmean_6monthmaxlag" = "ln(Wght mean lag 6 month CIcyano)",
             "lnmonthmax_1lag"= "ln(lag 1 month max CIcyano)", 
            "meandist2lake" = "Mean dist2lake's within 40 km (m)", "numlake"="Num lake within 40 km")
etable(lindisthabnocovid, dict = vardic, cluster = ~week + countycode + statename^year, 
        file = "Z:/ek559/nys_algal_bloom/NYS algal bloom/output/reg_tables/lindisthabnocovid.tex",
        title = "Linear Distance to Lake and CIcyano, Aggregated to House Levels Before Feb 2020",
        notes = "Data excludes any sales after Feb 2020 to remove the impact of COVID-19.",
        replace = TRUE)

############################################
# LEFT OUT BIN FURTHEST from the LAKE dist bin, lin HAB and hh charac, county fe
############################################




############################################
# LEFT OUT BIN CLOSEST to LAKE dist bin, lin HAB and hh charac, county fe
############################################
hhbindat <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/houselakematch/multdistbinclpse_regus.parquet")

hcharac <- c("yearbuilt", "areabuilding", "bathcount", 
            "bedroomscount")
bin_vars <- names(hhbindat)[grepl("bin", names(hhbindat))]
bin_vars <- bin_vars[!grepl("0_400", bin_vars)]
bin_vars <- bin_vars[!grepl("bloom", bin_vars)]
bin_vars <- bin_vars[!grepl("^hab", bin_vars)]
fe <- "week + countycode + statename^year"
hhbin <- c(hcharac, bin_vars)
print(length(hhbin))
formula_str <- paste("saleamountcpiadjust ~", paste(hhbin, collapse = " + "))
formula_str <- paste(formula_str, fe, sep = " | ")
nonlindistlinhab <- feols(as.formula(formula_str), data = hhbindat)
nonlindistlinhab <- summary(nonlindistlinhab, cluster = ~week + countycode + statename^year)

###
# plot lhab coefficients
###

# data dictionary for plot
lhab <- hhbin[grepl("^lhab", hhbin)]
extracted_dist <- sub(".*_(.*?)_.*", "\\1", lhab)
sorted_extract_dist <- as.character(sort(as.numeric(extracted_dist)))
sorted_extract_dist <- paste0("^", sorted_extract_dist, "$")

renamelhab_vector <- setNames(extracted_dist, lhab)
hhbin <- hhbin[!grepl("^lhab", hhbin)]
othervarnamed_vector <- setNames(hhbin, hhbin)
lhs <- c("saleamountcpiadjust" = "Price")
plotvectors <- c(othervarnamed_vector, renamelhab_vector, lhs)
setFixest_coefplot(dict = plotvectors, lab.cex = 0.8, lab.fit = "simple", main = "Linear CIcyano Effect on House Sale Price ($)")
png("Z:/ek559/nys_algal_bloom/NYS algal bloom/output/figures/nonlindistlinhab.png")
coefplot(nonlindistlinhab, drop = c('bin', hcharac), order = sorted_extract_dist, 
        sub = "Standard errors clustered at county, week, and stateXyear level. Left out bin is 0-400m." , 
        xlab = "Meters from Lake")
dev.off()

###
# Dist bin alone
###

bin_vars <- names(hhbindat)[grepl("^bin", names(hhbindat))]
bin_vars <- bin_vars[!grepl("bin_0_400", bin_vars)]
vars <- c(bin_vars, hcharac)
fe <- "week + countycode + statename^year"
hhbin <- c(hcharac, bin_vars)
formula_str <- paste("saleamountcpiadjust ~", paste(hhbin, collapse = " + "))
formula_str <- paste(formula_str, fe, sep = " | ")
bindist <- feols(as.formula(formula_str), data = hhbindat)
bindist <- summary(bindist, cluster = ~week + countycode + statename^year)
setFixest_coefplot(lab.cex = 0.8, lab.fit = "simple", main = "Distance Effect on House Sale Price ($)")
png("Z:/ek559/nys_algal_bloom/NYS algal bloom/output/figures/bindist.png")
coefplot(bindist, drop = c(hcharac), 
        sub = "Standard errors clustered at county, week, and stateXyear level. Left out bin is 0-400m." , 
        xlab = "Meters from Lake")
dev.off()

###
# Binary hab
###

bin_vars <- names(hhbindat)[grepl("bin", names(hhbindat))]
bin_vars <- bin_vars[!grepl("0_400", bin_vars)]
bin_vars <- bin_vars[!grepl("bloom_", bin_vars)]
bin_vars <- bin_vars[!grepl("hab", bin_vars)]
fe <- "week + countycode + statename^year"
hhbin <- c(hcharac, bin_vars)
formula_str <- paste("saleamountcpiadjust ~", paste(hhbin, collapse = " + "))
formula_str <- paste(formula_str, fe, sep = " | ")
bloombin <- feols(as.formula(formula_str), data = hhbindat)
bloombin <- summary(bloombin, cluster = ~week + countycode + statename^year)

###
# plot bloombin coefficients
###

# data dictionary for plot
bloom <- hhbin[grepl("^bloombin", hhbin)]
extracted_dist <- sub(".*_(.*?)_.*", "\\1", bloom)
sorted_extract_dist <- as.character(sort(as.numeric(extracted_dist)))
sorted_extract_dist <- paste0("^", sorted_extract_dist, "$")

renamebloom_vector <- setNames(extracted_dist, bloom)
hhbin <- hhbin[!grepl("^bloombin", hhbin)]
othervarnamed_vector <- setNames(hhbin, hhbin)
lhs <- c("saleamountcpiadjust" = "Price")
plotvectors <- c(othervarnamed_vector, renamebloom_vector, lhs)
setFixest_coefplot(dict = plotvectors, lab.cex = 0.8, lab.fit = "simple", main = "Binary CIcyano Bloom Effect on House Sale Price ($)")
png("Z:/ek559/nys_algal_bloom/NYS algal bloom/output/figures/bloombin.png")
coefplot(bloombin, drop = c('^bin', hcharac), order = sorted_extract_dist, 
        sub = "Standard errors clustered at county, week, and stateXyear level. Left out bin is 0-400m." , 
        xlab = "Meters from Lake")
dev.off()

# regression table
vardic <- c("saleamountcpiadjust"="Price", "yearbuilt" = "Year built", "areabuilding" = "Building area", 
            "bathcount" = "Num Bathrooms", "bedroomscount" = "Num bedrooms")
etable(nonlindistlinhab, dict = vardic, cluster = ~week + countycode + statename^year, 
        file = "Z:/ek559/nys_algal_bloom/NYS algal bloom/output/reg_tables/nonlindistlinhab.tex",
        title = "Distance Bins to Lake, Continuous Measure of Harmful Algal Blooms",
        replace = TRUE,
        notes = "Excluded bin is 0-400 m from lake. 
                Measure of harmful algal blooms is the mean weekly maximum CIcyano in the previous 6 months.")






# dist bin, bin hab, and hh charac, lake fe
hcharac <- c("yearbuilt", "areabuilding", "bathcount", 
            "bedroomscount")
bin_vars <- names(hhbindat)[grepl("bin", names(hhbindat))]
bin_vars <- bin_vars[!grepl("0_400", bin_vars)]
bin_vars <- bin_vars[!grepl("hab", bin_vars)]
fe <- "csw0(week, countycode, statename^year)"
hhbin <-  c(hcharac, bin_vars, lake_vars)
formula_str <- paste("saleamountcpiadjust ~", paste(hhbin, collapse = " + "))
formula_str <- paste(formula_str, fe, sep = " | ")
bindistbinhab <- feols(as.formula(formula_str), data = hhbindat)

vardic <- c("saleamountcpiadjust"="Price", "yearbuilt" = "Year built", "areabuilding" = "Building area", 
            "bathcount" = "Num Bathrooms", "bedroomscount" = "Num bedrooms")
etable(bindistbinhab, dict = vardic, cluster = ~week + countycode + statename^year, 
        file = "Z:/ek559/nys_algal_bloom/NYS algal bloom/output/reg_tables/bindistbinhab.tex",
        title = "Distance Bins to Lake, Previous 6 Month Harmful Algal Bloom Present or Absent",
        replace = TRUE,
        notes = "Excluded bin is 0-400 m from lake. I use a binary measure of a bloom taking place.
                A bloom occurs when at least one pixel in a lake experiences a maximum 
                CIcyano > 0.0001 in the past 6 months.")