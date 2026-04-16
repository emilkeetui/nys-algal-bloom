.libPaths("Z:/ek559/RPackages")
install_packages <- FALSE
load_packages <- TRUE

if (install_packages == TRUE) {
    install.packages('fixest')
    install.packages('arrow')
    install.packages('ggplot2')
    install.packages('ISOweek')
    install.packages("data.table")
    install.packages("dplyr")
    install.packages("broom")
    install.packages("xtable")
    install.packages("kableExtra")
    install.packages("knitr")
    install.packages("Rmpfr")
    install.packages("httpgd")
    install.packages("Hmisc")
    install.packages("rlist")
    install.packages("AER")
    install.packages("ivreg")
    install.packages("plm", dependencies = TRUE)
    install.packages("jsonlite")
    install.packages("rlang")
}

if (load_packages == TRUE) {
library(plm)
library(ivreg)
library(kableExtra)
library(knitr)
library(xtable)
library(broom)
library(dplyr)
library(fixest)
library(arrow)
library(ggplot2)
library(ISOweek)
library(tidyverse)
library(lubridate)
library(rlist)
library(data.table)
library(AER)
library(jsonlite)
library(rlang)
}

#############################
###### rec dd logit #########
#############################

######################
# rum with lin TC cost
######################

rum <- function(rawpath,
                outpath,
                outpathecs,
                fixedeffects,
                outfileaddendum = "",
                filepattern = "^rec_dd_merge_\\d{5}\\.parquet$",
                remove_never_visit = FALSE,
                squaretc = FALSE,
                timeframe = NULL) {
  ### Runs the random utility model for cbsa's
  # timeframe is a vector of a start and end year inclusive
  # inclusive you want the data to run on
  # fixedeffects is a character vector of strings with
  # each string being form "mon + year"
  # remove_never_visit is a binary variable which removes
  # cbg's that never visit any location during the time period

  # initialize the list of coefficient dataframes
  fin_model_list <- list()
  for (fe in fixedeffects){
    model_df <- data.frame(
      tc_regular_coef = numeric(),
      cyan_mean_1000_coef = numeric(),
      tmin_coef= numeric(),
      tmax_coef= numeric(), 
      ppt_coef= numeric(),
      tc_regular_se = numeric(),
      cyan_mean_1000_se = numeric(),
      tmin_se= numeric(),
      tmax_se= numeric(), 
      ppt_se= numeric(),
      nobs = numeric(),
      tc_regular_pval = numeric(),
      cyan_mean_1000_pval = numeric(),
      tmin_pval= numeric(),
      tmax_pval= numeric(), 
      ppt_pval= numeric(),
      cbsa = character(),
      ecs_mean = numeric(),
      ecs_max = numeric(),
      ecs_min = numeric(),
      tc_regular_mean = numeric(),
      cyan_mean_1000_mean = numeric(),
      tmin_mean= numeric(),
      tmax_mean= numeric(), 
      ppt_mean= numeric(),
      num_poi = numeric(),
      mean_sample = numeric(),
      mean_cgb_visit = numeric(),
      num_0or4 = numeric(),
      tc_regular_lb = numeric(),
      cyan_mean_1000_lb = numeric(),
      tmin_lb= numeric(),
      tmax_lb= numeric(), 
      ppt_lb= numeric(),
      tc_regular_ub = numeric(),
      cyan_mean_1000_ub = numeric(),
      tmin_ub= numeric(),
      tmax_ub= numeric(), 
      ppt_ub= numeric()
    )
    fin_model_list[[fe]] <- model_df
  }

  # initialize the list of rum data files
  setwd(rawpath)
  print(filepattern)
  file_list <- list.files(pattern = filepattern)

  for (i in seq_along(file_list)) {
    print(paste(i, "of", length(file_list), " files"))

    # Get schema (column names only)
    parquet_cols <- names(open_dataset(file_list[i])$schema)

    required_cols <- c("tc_regular", "cyan_mean_1000", "lnsminuslno",
                       "mon", "year", "placekey", "visitor_home_cbg",
                       "cgb_visit_count", "number_devices_residing",
                       "visit0or4", "cgb_visitor_count","tmin", "tmax", "ppt")

    # Check which are missing
    missing_cols <- setdiff(required_cols, parquet_cols)

    if (length(missing_cols) == 0) {
      # All required columns exist, proceed to read
      cbsa <- read_parquet(file_list[i], col_select = all_of(required_cols))
    } else {
      warning(paste("Missing columns:", paste(missing_cols, collapse = ", ")))
      next
    }

    cbsa <- read_parquet(file_list[i], col_select = all_of(required_cols))

    if (!all(required_cols %in% names(cbsa))) {
      next
    }

    cbsa <- cbsa[complete.cases(cbsa[, c("tc_regular",
                                         "cyan_mean_1000",
                                         "lnsminuslno",
                                         "mon",
                                         "year",
                                         "placekey",
                                         "visitor_home_cbg",
                                         "ppt", 
                                         "tmax", 
                                         "tmin")]), ]

    if (remove_never_visit==TRUE){
        nevervisit <- cbsa %>% group_by(visitor_home_cbg) %>%
        summarise(max_visit = max(cgb_visitor_count),
                 .groups = "drop")    
        nevervisit <- nevervisit[nevervisit$max_visit <2, ]
        cbsa <- cbsa[!(cbsa$visitor_home_cbg %in% nevervisit$visitor_home_cbg), ]
        print('Removed')
    }

    if (nrow(cbsa)<10){
        next
    }

    if (squaretc==TRUE){
        cbsa$tc_regular_sq <- cbsa$tc_regular*cbsa$tc_regular
    }

    if (!is.null(timeframe)) {
      cbsa <- cbsa[cbsa$year >= timeframe[1] & cbsa$year <= timeframe[2], ]
    }

    reg_count <- 0
    for (fe in fixedeffects){
      reg_count <- reg_count + 1
      print(paste0(reg_count, " of ", length(fixedeffects), " reg"))
      cbsa$county <- substr(cbsa$visitor_home_cbg, 1, 5)
      xvars <- c("tc_regular", "cyan_mean_1000", "tmin", "tmax", "ppt")
      formula_str <- paste("lnsminuslno ~", paste(xvars, collapse = " + "))
      fe <- fe
      formula_str <- paste(formula_str, fe, sep = " | ")

      rum_model <- tryCatch({
        feols(as.formula(formula_str),
              data = cbsa,
              cluster = ~ mon + year + placekey + visitor_home_cbg,
              weights = ~ number_devices_residing)
      }, error = function(e) {
        message(sprintf("Skipping file %s due to error: %s", file_list[i], e$message))
        return(NULL)
      })

      if (is.null(rum_model)) next

      print("Succesfully ran regression.")

      # CS and EV calculation
      exp_v <- predict(rum_model, cbsa) %>% exp()
      df_v <- cbind(exp_v, cbsa[, c('year','mon','visitor_home_cbg','placekey')])
      ev <- df_v %>%
        group_by(visitor_home_cbg, year, mon) %>%
        summarise(ev = sum(exp_v, na.rm = TRUE), .groups = "drop")
      #ev$ev <- round(ev$ev + 1, digits = 13)
      ev$ecs <- ev$ev * (1 / (-1 * as.data.frame(t(coef(rum_model)))[[1]]))

      # save the summary data and coefficients
      sampledcell <- mean(cbsa$number_devices_residing, na.rm = TRUE)
      visitsum <- mean(cbsa$cgb_visit_count, na.rm = TRUE)
      visitsum <- data.frame(mean_sample = sampledcell,
                             mean_cgb_visit = visitsum)

      cbsa$visit0or4[cbsa$cgb_visitor_count < 5] <- 1
      num_0or4 <- mean(cbsa$visit0or4)
      num_0or4 <- data.frame(num_0or4 = num_0or4)

      num_poi <- length(unique(cbsa$placekey))
      num_poi <- data.frame(num_poi)

      tc_mean <- mean(cbsa$tc_regular, na.rm = TRUE)
      cyan_mean <- mean(cbsa$cyan_mean_1000, na.rm = TRUE)
      tmin_mean <- mean(cbsa$tmin, na.rm = TRUE)
      tmax_mean <- mean(cbsa$tmax, na.rm = TRUE) 
      ppt_mean <- mean(cbsa$ppt, na.rm = TRUE)

      mean_df <- data.frame(tc_regular_mean = tc_mean,
                            cyan_mean_1000_mean = cyan_mean,
                            tmin_mean = tmin_mean,
                            tmax_mean = tmax_mean,
                            ppt_mean = ppt_mean)

      tempmodelcoef <- as.data.frame(t(coef(rum_model)))
      names(tempmodelcoef) <- c("tc_regular_coef", "cyan_mean_1000_coef","tmin_coef", "tmax_coef", "ppt_coef")

      tempmodelse <- as.data.frame(t(se(rum_model)))
      names(tempmodelse) <- c("tc_regular_se", "cyan_mean_1000_se", "tmin_se", "tmax_se", "ppt_se")

      tempmodeln <- as.data.frame(t(nobs(rum_model)))
      names(tempmodeln) <- c("nobs")

      model_summary <- summary(rum_model)
      p_values <- as.data.frame(t(model_summary$coeftable[, "Pr(>|t|)"]))
      names(p_values) <- c("tc_regular_pval", "cyan_mean_1000_pval", "tmin_pval", "tmax_pval", "ppt_pval")
      #ev <- cbind(ev, p_values)

      df_confint <- as.data.frame(t(confint(rum_model, level = 0.95)))
      rownames(df_confint) <- NULL
      df_confint_lb <- df_confint[1, , drop = FALSE]
      names(df_confint_lb) <- c("tc_regular_lb", "cyan_mean_1000_lb", "tmin_lb", "tmax_lb", "ppt_lb")
      df_confint_ub <- df_confint[2, , drop = FALSE]
      names(df_confint_ub) <- c("tc_regular_ub", "cyan_mean_1000_ub", "tmin_ub", "tmax_ub", "ppt_ub")

      cbsa_code <- sub(".*merge_(\\d{5}).*", "\\1", file_list[i])
      cbsa_df <- data.frame(cbsa = cbsa_code, stringsAsFactors = FALSE)

      ecs_df <- data.frame(ecs_mean = mean(ev$ecs),
                           ecs_max = max(ev$ecs),
                           ecs_min = min(ev$ecs))

      tempmodel <- cbind(tempmodelcoef,
                         tempmodelse,
                         tempmodeln,
                         p_values,
                         cbsa_df,
                         ecs_df,
                         mean_df,
                         num_poi,
                         visitsum,
                         num_0or4,
                         df_confint_lb,
                         df_confint_ub)

      fin_model_list[[fe]] <- rbind(fin_model_list[[fe]], tempmodel)

      # save the ecs
      savefe <- gsub("\\s+", "", fe)
      savefe <- gsub("\\+", "_", savefe)

      if (!is.null(timeframe)) {
        outpathecstemp <- paste0(outpathecs,
                                 "/ecs_",
                                 outfileaddendum,
                                 cbsa_code,
                                 as.character(timeframe[1]),
                                 "_",
                                 as.character(timeframe[2]),
                                 "_",
                                 savefe,
                                 ".parquet")
      } else {
        outpathecstemp <- paste0(outpathecs,
                                 "/ecs_",
                                 outfileaddendum,
                                 cbsa_code,
                                 "_",
                                 savefe,
                                 ".parquet")
      }
      write_parquet(ev, outpathecstemp)
    }
  }

  for (fe in fixedeffects){
    savefe <- gsub("\\s+", "", fe)
    savefe <- gsub("\\+", "_", savefe)
    if (!is.null(timeframe)) {
      outpathtemp <- paste0(outpath,
                            "/rum_coef_se_100mile_",
                            as.character(timeframe[1]),
                            "_",
                            as.character(timeframe[2]),
                            "_",
                            outfileaddendum,
                            "_",
                            savefe,
                            ".parquet")
    } else {
      outpathtemp <- paste0(outpath,
                            "/rum_coef_se_",
                            outfileaddendum,
                            "_",
                            savefe,
                            ".parquet")
    }
    write_parquet(fin_model_list[[fe]], outpathtemp)
  }
}

# pre-covid dataset removing the remove_never_visit and having a tc_regular and weather
rum("Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs",
    c("mon + year + placekey + visitor_home_cbg"),
    outfileaddendum = "100milenonovistlowshare_weather",
    remove_never_visit = TRUE,
    timeframe = c(2019,2019),
    filepattern = "^rec_dd_merge_\\d{5}100mile\\.parquet$")

# post-covid dataset removing the remove_never_visit and having a tc_regular and weather
rum("Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs",
    c("mon + year + placekey + visitor_home_cbg"),
    outfileaddendum = "100milenonovistlowshare_weather",
    remove_never_visit = TRUE,
    timeframe = c(2021,2022),
    filepattern = "^rec_dd_merge_\\d{5}100mile\\.parquet$")

# whole dataset removing the remove_never_visit and having a tc_regular and weather
rum("Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs",
    c("mon + year + placekey + visitor_home_cbg"),
    outfileaddendum = "100milenonovistlowshare_weather",
    remove_never_visit = TRUE,
    filepattern = "^rec_dd_merge_\\d{5}100mile\\.parquet$")

# whole dataset removing the remove_never_visit and having a tc_regular and tc_regular_sq
rum("Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs",
    c("mon + year + placekey + visitor_home_cbg"),
    outfileaddendum = "100milenonovisttc2",
    remove_never_visit = TRUE,
    squaretc = TRUE,
    filepattern = "^rec_dd_merge_\\d{5}100mile\\.parquet$")

# whole dataset removing the remove_never_visit and having a tc_regular and tc_regular_sq
# including county fe
rum("Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs",
    c("mon + year + placekey + county"),
    outfileaddendum = "100milenonovisttc2",
    remove_never_visit = TRUE,
    squaretc = TRUE,
    filepattern = "^rec_dd_merge_\\d{5}100mile\\.parquet$")

# assessing individual places
rawpath <- "Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge"
filepattern = "^rec_dd_merge_\\d{5}100mile\\.parquet$"
file_list <- list("rec_dd_merge_14580100mile.parquet")
cbsa <- cbsa[!cbsa$placekey %in% list('zzy-223@5wg-gzj-zzz','zzy-222@5qp-y8r-f9f'), ]
fe <- c("mon + year + placekey + visitor_home_cbg")
file_list <- list("rec_dd_merge_15700100mile.parquet")
cbsa <- cbsa[!cbsa$placekey %in% list('zzy-222@63s-9jm-d5f','zzy-222@63s-9f5-7kf','zzy-222@63s-9jx-9mk','zzy-222@63s-9dm-5j9','zzy-222@63r-zyk-ks5','222-222@63s-9jy-xyv'),]

# whole dataset removing the remove_never_visit (cbg fe)
rum("Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs",
    c("mon + year + placekey + visitor_home_cbg"),
    outfileaddendum = "100milenonovist",
    remove_never_visit = TRUE,
    filepattern = "^rec_dd_merge_\\d{5}100mile\\.parquet$")

# whole dataset removing the remove_never_visit (county fe)
rum("Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs",
    c("mon + year + placekey + county"),
    outfileaddendum = "100milenonovist",
    remove_never_visit = TRUE,
    filepattern = "^rec_dd_merge_\\d{5}100mile\\.parquet$")

# whole dataset (cbg fe)
rum("Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs",
    c("mon + year + placekey + visitor_home_cbg"),
    outfileaddendum = "100mile",
    filepattern = "^rec_dd_merge_\\d{5}100mile\\.parquet$")

# whole dataset (county fe)
rum("Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs",
    c("mon + year + placekey + county"),
    outfileaddendum = "100mile",
    filepattern = "^rec_dd_merge_\\d{5}100mile\\.parquet$")

system("shutdown -l")

shell("shutdown -l")


cbsa <- vect("Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbsa/nat_cbsa.shp")
cbsa <- as.data.frame(cbsa)
file_list <- list("rec_dd_merge_14580.parquet")

############################

rum("Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs",
    c("mon + year + placekey + county"))

rum("Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs",
    c("mon + year + placekey"))

system("shutdown -l")

shell("shutdown -l")

# post covid
#rum("Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge",
#    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum",
#    c(2020, 2023))

# pre covid
#rum("Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge",
#    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum",
#    c(2019, 2019))

### rec dd summary tables ###
rumresults <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_mon_year_placekey_new_var.parquet")

rumresults <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se.parquet")
rumresults <- rumresults[, names(rumresults) %in% c("mean_cgb_visit",
                                                    "tc_regular_mean",
                                                    "cyan_mean_1000_mean",
                                                    "nobs",
                                                    "num_poi",
                                                    "mean_sample",
                                                    "num_0or4")]
# 1 cicyano = 100000000 cell/ml
rumresults$cyan_cell_mean_1000_mean <- rumresults$cyan_mean_1000_mean*100000000

rumresults <- rumresults[, c("mean_cgb_visit",
                             "tc_regular_mean",
                             "cyan_mean_1000_mean",
                             "cyan_cell_mean_1000_mean",
                             "mean_sample",
                             "nobs",
                             "num_poi",
                             "num_0or4")]

rumresults$cyan_mean_1000_mean <- (rumresults$cyan_mean_1000_mean)*100

# Compute summary statistics: mean, sd, min, max, median
summary_stats <- data.frame(
  Mean = sapply(rumresults, mean, na.rm = TRUE),
  SD = sapply(rumresults, sd, na.rm = TRUE),
  Min = sapply(rumresults, min, na.rm = TRUE),
  Median = sapply(rumresults, median, na.rm = TRUE),
  Max = sapply(rumresults, max, na.rm = TRUE)
)

new_labels <- c("CBG visits to POI",
                "Travel cost CBG to POI ($)",
                "POI CICyano*100",
                "POI cyanobacteria (cell/ml)",
                "Cells sampled in CBG's",
                "Observations",
                "POI's",
                "Share of visitors 0 or 4")

# Assign new row names
rownames(summary_stats) <- new_labels

latex_table <- kbl(summary_stats,
                   format = "latex",
                   booktabs = TRUE,
                   caption = "CBSA summary characteristics",
                   digits = 2) %>%
  kable_paper("striped", full_width = F) %>%
  pack_rows("Mean of CBSA means", 1, 5) %>%
  pack_rows("Counts", 6, 7) %>%
  pack_rows("Shares", 8, 8)

# Write LaTeX code to a .tex file
sink("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/cbsa_mean_summary.tex")
cat(latex_table)
sink()

### regression output table ###
rumresults <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se.parquet")

# All coefficients
rumresults <- rumresults[, names(rumresults) %in% c("tc_regular_coef",
                                                    "cyan_mean_1000_coef",
                                                    "tc_regular_pval",
                                                    "cyan_mean_1000_pval")]

rumresults$mwtp_cyan <- (rumresults$cyan_mean_1000_coef*(1/100000000))/rumresults$tc_regular_coef                                             

# Compute summary statistics: mean, sd, min, max, median
summary_stats <- data.frame(
  Mean = sapply(rumresults, mean, na.rm = TRUE),
  SD = sapply(rumresults, sd, na.rm = TRUE),
  Min = sapply(rumresults, min, na.rm = TRUE),
  Median = sapply(rumresults, median, na.rm = TRUE),
  Max = sapply(rumresults, max, na.rm = TRUE),
  Count = sapply(rumresults, function(x) sum(!is.na(x)))
)

new_labels <- c("Travel Cost ($) CBG to POI",
                "POI CICyano",
                "Travel Cost P-value",
                "POI CICyano P-value",
                "MWTP -1 cell/ml cyanobac")

# Assign new row names
rownames(summary_stats) <- new_labels

summary_stats_final <- summary_stats

# Statistically significant coefficients
rumresults <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se.parquet")

rumresults$tc_regular_coef[rumresults$tc_regular_pval > 0.1] <- NA
rumresults$tc_regular_pval[rumresults$tc_regular_pval > 0.1] <- NA
rumresults$cyan_mean_1000_coef[rumresults$cyan_mean_1000_pval > 0.1] <- NA
rumresults$cyan_mean_1000_pval[rumresults$cyan_mean_1000_pval > 0.1] <- NA

rumresults <- rumresults[, names(rumresults) %in% c("tc_regular_coef",
                                                    "cyan_mean_1000_coef",
                                                    "tc_regular_pval",
                                                    "cyan_mean_1000_pval")]

rumresults$mwtp_cyan <- (rumresults$cyan_mean_1000_coef*(1/100000000))/rumresults$tc_regular_coef                                             

# Compute summary statistics: mean, sd, min, max, median
summary_stats <- data.frame(
  Mean = sapply(rumresults, mean, na.rm = TRUE),
  SD = sapply(rumresults, sd, na.rm = TRUE),
  Min = sapply(rumresults, min, na.rm = TRUE),
  Median = sapply(rumresults, median, na.rm = TRUE),
  Max = sapply(rumresults, max, na.rm = TRUE),
  Count = sapply(rumresults, function(x) sum(!is.na(x)))
)

# Rename the rows
new_labels <- c("Travel Cost ($) CBG to POI ",
                "POI CyAN ",
                "Travel Cost P-value ",
                "POI CyAN P-value ",
                "MWTP -1 cell/ml cyanobac ")

# Assign new row names
rownames(summary_stats) <- new_labels

# Merge the summary stats
summary_stats_final <- rbind(summary_stats_final, summary_stats)

latex_table <- kbl(summary_stats_final,
                   format = "latex",
                   booktabs = TRUE,
                   caption = "Coefficients from Recreation RUM models estimated for each CBSA",
                   digits = 4) %>%
  kable_paper("striped", full_width = F) %>%
  pack_rows("All p-values", 1, 5) %>%
  pack_rows("P-value \\leq 0.1", 6, 9)

# Write LaTeX code to a .tex file
sink("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_ceof.tex")
cat(latex_table)
sink()

###### Hedonic estimation #########

#### Hedonics Functions ####

#### Hedonic estimation ####

hedonic_basic <- function(rawpath,
                          outpath,
                          pathecs,
                          fixedeffects,
                          xvars,
                          pollutantunits,
                          outpathnote = NULL,
                          timeframe = NULL) {
  # This function estimates the hedonic model without the ecs values
  # from rum. It estimates the model separately for each cbsa but
  # saves the coefficients to a single file
  # pollutantunits is a character vector
  # xvars is a character vector
  #outpathnote is a string
  # fixedeffects is a character vector

  setwd(rawpath)

  house_file_list <- list.files(pattern = "^house_\\d{5}\\.parquet$")

  finaldflist <- list()

  outfe <- paste0(fixedeffects, collapse = "_")

  fixedeffects <- paste(fixedeffects, collapse = " + ")

  for (i in seq_along(house_file_list)) {
    print(paste(i, "of", length(house_file_list)))

    # check first if the ecs file exists
    if (file.exists(paste0(pathecs,
                           "/ecs_",
                           substr(house_file_list[i], 7, 11),
                           "_mon_year_placekey_new_var.parquet"))) {

      # read the hedonic and the ecs
      necessary_col <- c("saledate","attomid", "geoid10","ResultMeasure.MeasureUnitCode","transferamount")
      necessary_col <- c(necessary_col, c("mean_ResultMeasureValue", "max_ResultMeasureValue", "num_monitorreadings"))
      hedonic <- read_parquet(house_file_list[i], col_select = all_of(necessary_col))

      ecs <- read_parquet(paste0(pathecs,
                                 "/ecs_",
                                 substr(house_file_list[i], 7, 11),
                                 "_mon_year_placekey_new_var.parquet"))

      # clean variables
      names(hedonic)[names(hedonic) == "geoid10"] <- "visitor_home_cbg"
      #hedonic <- hedonic %>% mutate(lakebuff3k = ifelse(!is.na(GNIS_NAM_1),
      #                                                  1,
      #                                                  0))
      #hedonic <- hedonic %>% mutate(documenttypecode = ifelse(is.na(documenttypecode),
      #                                                        "na",
      #                                                        documenttypecode))
      hedonic$year <- year(hedonic$saledate)
      hedonic$mon <- month(hedonic$saledate)

      hedonic <- hedonic[!duplicated(hedonic), ]
      hedonic <- merge(hedonic, ecs, by = c("visitor_home_cbg", "mon", "year"))

      # select pollutant
      hedonic <- hedonic[hedonic$"ResultMeasure.MeasureUnitCode" %in% pollutantunits, ]

      formula_str <- paste("transferamount ~", paste(xvars, collapse = " + "))
      fe <- paste(fixedeffects, collapse = " + ")
      formula_str <- paste(formula_str, fe, sep = " | ")

      hed_model <- tryCatch({
        feols(as.formula(formula_str),
              data = hedonic,
              cluster = fixedeffects)
      }, error = function(e) {
        message(sprintf("Skipping file %s due to error: %s",
                        house_file_list[i],
                        e$message))
        return(NULL)
      })

      if (is.null(hed_model)) next

      aligndfcol <- function(df, xvars, rename) {
        # This function renames the columns of the result dataframes
        # for final joining together

        # Identify missing variables
        missing_vars <- setdiff(xvars, colnames(df))
        # Add missing variables with NA values
        for (var in missing_vars) {
          df[[var]] <- NA
        }
        # Reorder columns to match xvars
        df <- df[, xvars]

        colnames(df) <- paste0(xvars, rename)

        return(df)
      }

      # save the summary data and coefficients
      means_vector <- sapply(xvars, function(x) mean(hedonic[[x]], na.rm = TRUE))
      names(means_vector) <- paste0(names(means_vector), "_mean")
      mean_df <- as.data.frame(t(means_vector))

      tempmodelcoef <- as.data.frame(t(coef(hed_model)))
      tempmodelcoef <- aligndfcol(tempmodelcoef, xvars, "_coef")

      tempmodelse <- as.data.frame(t(se(hed_model)))
      tempmodelse <- aligndfcol(tempmodelse, xvars, "_se")

      tempmodeln <- as.data.frame(t(nobs(hed_model)))
      names(tempmodeln) <- c("nobs")

      model_summary <- summary(hed_model)
      p_values <- as.data.frame(t(model_summary$coeftable[, "Pr(>|t|)"]))
      p_values <- aligndfcol(p_values, xvars, "_pval")

      # Extract the CBSA code
      cbsa_df <- data.frame(cbsa = substr(house_file_list[i], 7, 11),
                            stringsAsFactors = FALSE)
      tempmodel <- cbind(tempmodelcoef, tempmodelse, tempmodeln, p_values, cbsa_df, mean_df)
      finaldflist <- rlist::list.append(finaldflist, tempmodel)

      # Clean up memory
      rm(hedonic, ecs, hed_model)
      gc()
    }
  }
  # Combine all data frames at once
  final_df <- rbindlist(finaldflist, fill = TRUE)
  if (!is.null(outpathnote)) {
    outpath <- file.path(outpath, paste0("/hedonic_", outfe, outpathnote, "_basic.parquet"))
  } else {
    outpath <- file.path(outpath, paste0("/hedonic_", outfe, "_basic.parquet"))
  }
  final_df <- as.data.frame(final_df)
  write_parquet(final_df, outpath)
}

### hedonic no ECS

hedonic_basic("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/us/clean",
              "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic",
              "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs/",
              c("attomid", "mon", "year"),
              c("mean_ResultMeasureValue", "max_ResultMeasureValue", "num_monitorreadings"),
              c("mg/L", "mg/l"),
              outpathnote = "do_mgl_noecs")

hedonic_basic("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/us/clean",
              "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic",
              "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs/",
              c("attomid", "mon", "year"),
              c("mean_ResultMeasureValue", "max_ResultMeasureValue", "num_monitorreadings"),
              c("%"),
              outpathnote = "do_percent_noecs")

### hedonic with ECS

hedonic_basic("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/us/clean",
              "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic",
              "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs/",
              c("attomid", "mon", "year"),
              c("ecs","mean_ResultMeasureValue", "max_ResultMeasureValue", "num_monitorreadings"),
              c("mg/L", "mg/l"),
              outpathnote = "do_mgl")

hedonic_basic("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/us/clean",
              "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic",
              "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs/",
              c("attomid", "mon", "year"),
              c("ecs", "mean_ResultMeasureValue", "max_ResultMeasureValue", "num_monitorreadings"),
              c("%"),
              outpathnote = "do_percent")

hedonic_basic("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/us/clean",
              "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic",
              "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs/",
              c("mon", "year"),
              c("yearbuilt", "arealotacres", "bathcount", "lakebuff3k", "ecs",
                "bedroomscount", "roomscount", "storiescount", "unitscount",
                "mean_ResultMeasureValue", "max_ResultMeasureValue"),
              c("mg/L", "mg/l"),
              outpathnote = "do_mgl")

hedonic_basic <- function(rawpath,
                          outpath,
                          pathecs,
                          fixedeffects,
                          iv_var = NULL,
                          endo_var = NULL,
                          timeframe = NULL) {
    # chat gpt
  setwd(rawpath)

  house_file_list <- list.files(pattern = "^house_\\d{5}\\.parquet$")

  fe_str <- paste(fixedeffects, collapse = " + ")

  for (i in seq_along(house_file_list)) {
    message(sprintf("Processing %d of %d: %s", i, length(house_file_list), house_file_list[i]))

    cbsa_code <- substr(house_file_list[i], 7, 11)
    ecs_path <- file.path(pathecs, paste0("ecs_", cbsa_code, ".parquet"))

    if (!file.exists(ecs_path)) next

    # Read only necessary columns
    cols_needed <- c("attomid", "geoid10", "saledate", "transferamount",
                     "num_monitorreadings", "mean_ResultMeasureValue",
                     "max_ResultMeasureValue", "ResultMeasure.MeasureUnitCode",
                     endo_var, iv_var)

    hedonic <- open_dataset(house_file_list[i])

    if (all(cols_needed %in% colnames(hedonic))) {
      hedonic <- read_parquet(house_file_list[i], col_select = all_of(cols_needed))
    } else {
    message("Skipping file due to missing columns")
    }

    ecs <- read_parquet(ecs_path)

    # Clean and prepare data
    setDT(hedonic)
    setnames(hedonic, "geoid10", "visitor_home_cbg")
    hedonic$year <- year(hedonic$saledate)
    hedonic$mon <- month(hedonic$saledate)
    hedonic <- hedonic[!duplicated(hedonic)]
    hedonic <- hedonic[hedonic$"ResultMeasure.MeasureUnitCode" %in% c("mg/L", "mg/l"), ]

    # Define regression variables
    if (!is.null(iv_var)) {
      xvars <- "num_monitorreadings"
    } else if (!is.null(fixedeffects)) {
      xvars <- c("mean_ResultMeasureValue", "max_ResultMeasureValue")
    } else {
      xvars <- c("yearbuilt", "arealotacres", "bathcount", "lakebuff3k", "ecs",
                 "bedroomscount", "roomscount", "storiescount", "unitscount",
                 "mean_ResultMeasureValue", "max_ResultMeasureValue")
    }

    # Build formula
    formula_str <- paste("transferamount ~", paste(xvars, collapse = " + "))
    if (!is.null(fixedeffects)) {
      formula_str <- paste(formula_str, fe_str, sep = " | ")
    }
    if (!is.null(iv_var)) {
      iv_formula <- paste(paste(endo_var, collapse = " + "), paste(iv_var, collapse = " + "), sep = " ~ ")
      formula_str <- paste(formula_str, iv_formula, sep = " | ")
    }

    # Fit model
    rum_model <- tryCatch({
      feols(as.formula(formula_str), data = hedonic, cluster = fixedeffects)
    }, error = function(e) {
      message(sprintf("Skipping %s due to error: %s", house_file_list[i], e$message))
      return(NULL)
    })

    if (is.null(rum_model)) next

    # Helper to align columns
    aligndfcol <- function(df, xvars, suffix) {
      missing_vars <- setdiff(xvars, colnames(df))
      for (var in missing_vars) df[[var]] <- NA
      df <- df[, xvars, drop = FALSE]
      setnames(df, paste0(xvars, suffix))
      return(df)
    }

    # Summary stats

    if (!is.null(iv_var)) {
      xvars <- paste0("fit_", endo_var)
      print(xvars)
    }

    means_vector <- sapply(xvars, function(x) mean(hedonic[[x]], na.rm = TRUE))
    mean_df <- as.data.frame(t(means_vector))
    setnames(mean_df, paste0(names(mean_df), "_mean"))

    tempmodelcoef <- aligndfcol(as.data.frame(t(coef(rum_model))), xvars, "_coef")
    tempmodelse <- aligndfcol(as.data.frame(t(se(rum_model))), xvars, "_se")
    tempmodeln <- data.frame(nobs = nobs(rum_model))
    p_values <- aligndfcol(as.data.frame(t(summary(rum_model)$coeftable[, "Pr(>|t|)"])), xvars, "_pval")
    cbsa_df <- data.frame(cbsa = cbsa_code, stringsAsFactors = FALSE)

    tempmodel <- cbind(tempmodelcoef, tempmodelse, tempmodeln, p_values, cbsa_df, mean_df)
    tempoutpath <- file.path(outpath, paste0("/temp/hed_", cbsa_code, "_", "end", "_basic.parquet"))
    write_parquet(tempmodel, tempoutpath)

    # Clean up memory
    rm(hedonic, ecs, rum_model)
    gc()
  }

  # Combine and write output

  setwd(paste0(outpath, "/temp"))
  findf <- data.frame()
  house_file_list <- list.files(pattern = "^hed_\\d{5}_end_basic\\.parquet$")
  for (i in house_file_list){
    hedonic <- read_parquet(house_file_list[i])
    findf <- rbind(findf, hedonic)
  }
  outpath <- file.path(outpath, paste0("/hedonic_", "end", "_basic.parquet"))
  write_parquet(findf, outpath)

  #final_df <- rbindlist(finaldflist, fill = TRUE)
  #outpath <- file.path(outpath, paste0("hedonic_", outfe, "_basic.parquet"))
  #write_parquet(final_df, outpath)
}

hedonic_basic("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/us/clean",
        "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic",
        "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs/",
        c("attomid", "mon", "year"))

#### Hedonic fixed effects estimation ####

hedonic_test <- function(rawpath,
                         outpath,
                         pathecs,
                         fixedeffects,
                         ecs_fixed_effects,
                         timeframe = NULL) {
  # This function estimates the hedonic model using the ecs values
  # from rum. It estimates the model separately for each cbsa but
  # saves the coefficients to a single file
  # a more complicated version of hedonic basic which runs hedonic model
  # with ECS generated with different fixed effects

  setwd(rawpath)

  house_file_list <- list.files(pattern = "^house_\\d{5}\\.parquet$")

  finaldflist <- list()
  for (fe in ecs_fixed_effects){
    finaldflist[[fe]] <- list()
  }

  for (i in seq_along(house_file_list)) {
    print(paste(i, "of", length(house_file_list)))

    #read hedonic file
    ecs_exists <- 0
    for (ecs_fe in ecs_fixed_effects){
      if (file.exists(paste0(pathecs,
                             "/ecs_",
                             substr(house_file_list[i], 7, 11),
                             "_",
                             ecs_fe,
                             ".parquet"))) {
        ecs_exists <- ecs_exists + 1
      }
    }

    if (ecs_exists > 0) {
      hedonic <- read_parquet(house_file_list[i])

      # clean variables
      names(hedonic)[names(hedonic) == "geoid10"] <- "visitor_home_cbg"
      hedonic <- hedonic %>% mutate(lakebuff3k = ifelse(!is.na(GNIS_NAM_1),
                                                        1,
                                                        0))
      hedonic <- hedonic %>% mutate(documenttypecode = ifelse(is.na(documenttypecode),
                                                              "na",
                                                              documenttypecode))
      hedonic$year <- year(hedonic$saledate)
      hedonic$mon <- month(hedonic$saledate)
      hedonic <- if ("__index_level_0__" %in% names(hedonic)) {
        hedonic %>% select(-"__index_level_0__")
      } else {
        hedonic %>% select(-"pwsid", -"method")
      }

      hedonic <- hedonic[!duplicated(hedonic), ]

      # select pollutant
      hedonic <- hedonic[hedonic$"ResultMeasure.MeasureUnitCode" %in% c("mg/L", "mg/l"), ]
    } else if (ecs_exists == 0) {
      next
    }

    for (ecs_fe in ecs_fixed_effects){
      print(paste0("ecs with fixed effect ", ecs_fe))

      # check first if the ecs file exists
      if (file.exists(paste0(pathecs,
                             "/ecs_",
                             substr(house_file_list[i], 7, 11),
                             "_",
                             ecs_fe,
                             ".parquet"))) {

        # read the ecs
        ecs <- read_parquet(paste0(pathecs,
                                   "/ecs_",
                                   substr(house_file_list[i], 7, 11),
                                   "_",
                                   ecs_fe,
                                   ".parquet"))

        hedonic_temp <- merge(hedonic, ecs, by = c("visitor_home_cbg", "mon", "year"))

        # regression
        if (!is.null(fixedeffects)) {
          xvars <- c("mean_ResultMeasureValue", "max_ResultMeasureValue")
          fe <- paste(fixedeffects, collapse = " + ")
        } else {
          xvars <- c("yearbuilt", "arealotacres", "bathcount", "lakebuff3k",
                     "ecs", "bedroomscount", "roomscount", "storiescount",
                     "unitscount", "mean_ResultMeasureValue",
                     "max_ResultMeasureValue")
          fe <- paste(c("mon", "year"), collapse = " + ")
        }

        formula_str <- paste("transferamount ~", paste(xvars, collapse = " + "))
        formula_str <- paste(formula_str, fe, sep = " | ")

        rum_model <- tryCatch({
          feols(as.formula(formula_str),
                data = hedonic_temp,
                cluster = fixedeffects)
        }, error = function(e) {
          message(sprintf("Skipping file %s due to error: %s",
                          house_file_list[i],
                          e$message))
          return(NULL)
        })

        if (is.null(rum_model)) next

        print(rum_model)

        aligndfcol <- function(df, xvars, rename) {
          # This function renames the columns of the result dataframes
          # for final joining together

          # Identify missing variables
          missing_vars <- setdiff(xvars, colnames(df))
          # Add missing variables with NA values
          for (var in missing_vars) {
            df[[var]] <- NA
          }
          # Reorder columns to match xvars
          df <- df[, xvars]

          colnames(df) <- paste0(xvars, rename)

          return(df)
        }

        # save the summary data and coefficients
        means_vector <- sapply(xvars, function(x) mean(hedonic_temp[[x]], na.rm = TRUE))
        names(means_vector) <- paste0(names(means_vector), "_mean")
        mean_df <- as.data.frame(t(means_vector))

        tempmodelcoef <- as.data.frame(t(coef(rum_model)))
        tempmodelcoef <- aligndfcol(tempmodelcoef, xvars, "_coef")

        tempmodelse <- as.data.frame(t(se(rum_model)))
        tempmodelse <- aligndfcol(tempmodelse, xvars, "_se")

        tempmodeln <- as.data.frame(t(nobs(rum_model)))
        names(tempmodeln) <- c("nobs")

        model_summary <- summary(rum_model)
        p_values <- as.data.frame(t(model_summary$coeftable[, "Pr(>|t|)"]))
        p_values <- aligndfcol(p_values, xvars, "_pval")

        # Extract the CBSA code
        cbsa_df <- data.frame(cbsa = substr(house_file_list[i], 7, 11),
                              stringsAsFactors = FALSE)

        tempmodel <- cbind(tempmodelcoef,
                           tempmodelse,
                           tempmodeln,
                           p_values,
                           cbsa_df,
                           mean_df)

        # Append to the list
        print("reached here")
        finaldflist[[ecs_fe]][[length(finaldflist[[ecs_fe]]) + 1]] <- tempmodel
      }
    }
  }

  for (ecs_fe in ecs_fixed_effects){
    # Combine all data frames at once
    final_df <- do.call(rbind, finaldflist[[ecs_fe]])
    outhedfe <- paste(fixedeffects, collapse = "_")
    outhedfe <- paste0("hedfe_", outhedfe)
    outecsfe <- paste0("ecsfe_", ecs_fe)
    outpath_temp <- paste0(outpath, "/", outhedfe, "_", outecsfe, ".parquet")
    write_parquet(final_df, outpath_temp)
  }
}

hedonic_test("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/us/clean",
        "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic",
        "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs/",
        c("attomid", "mon", "year"),
        c("mon_year", "mon_year_placekey", "mon_year_placekey_visitor_home_cbg"))

#### summary table ####

summary_table <- function(data,
                          variables,
                          variable_labels,
                          outpath,
                          table_note,
                          caption,
                          statistical_significance = FALSE,
                          number_observations = FALSE,
                          weights = FALSE,
                          sigfig = 2) {
  # data is a dataframe.
  # variables is a character vector of variables in data.
  # variable_labels is a character vector the same size as variables
  # and labels in the same order of variables.
  # statistical_significance is a boolean for whether each variable
  # you want in the table has statistical significance
  # you want to include in your table.
  # outpath is a string of the path and name of the file you want
  # to save the table.
  # table_note is a character vector of the table notes. Each element
  # is a new line.
  # caption is a string of the table caption which must include
  # \\label{tab:example} at the end of string to have a table label.
  # number_observations is boolean for whether you want to print the
  # number of observation summary statistics for each variable

  ### Child functions ###
  sum_stat_df <- function(df, var_label, weights) {
    # df is a dataframe
    # var_label is a character vector of variable labels
    if (isFALSE(weights)) {
      summary_stats <- data.frame(
        Mean = sapply(df, mean, na.rm = TRUE),
        SD = sapply(df, sd, na.rm = TRUE),
        Min = sapply(df, min, na.rm = TRUE),
        Median = sapply(df, median, na.rm = TRUE),
        Max = sapply(df, max, na.rm = TRUE),
        Count = sapply(df, function(x) sum(!is.na(x)))
      )
    } else {
      # Apply weighted functions to each column
      print(weights)
      summary_stats <- data.frame(
        Mean = sapply(df, function(x) weighted.mean(x, weights, na.rm = TRUE)),
        SD = sapply(df, sd, na.rm = TRUE),
        Min = sapply(df, min, na.rm = TRUE),
        Median = sapply(df, median, na.rm = TRUE),
        Max = sapply(df, max, na.rm = TRUE),
        Count = sapply(df, function(x) sum(!is.na(x)))
      )
    }
    rownames(summary_stats) <- var_label
    return(summary_stats)
  }

  make_nobs <- function(df, vars, vars_label) {
    nobs_var <- sub("_coef$", "_nobs", vars)
    nobs_pval <- sub("_coef$", "_nobs_pval", vars)
    for (i in seq_along(nobs_var)) {
      var <- nobs_var[[i]]
      df[[var]] <- df$nobs
      df[[var]][is.na(df[[vars[[i]]]])] <- NA
    }
    for (var in nobs_pval) {
      pval <- sub("_nobs", "", var)
      df[[var]] <- df[[pval]]
    }
    variable_list <- c()
    for (i in seq(vars)) {
      variable_list <- c(variable_list, vars[[i]])
      variable_list <- c(variable_list, nobs_var[[i]])
    }
    var_label <- c()
    for (i in seq(vars_label)) {
      var_label <- c(var_label, vars_label[[i]])
      var_label <- c(var_label, paste0(vars_label[[i]], " nobs"))
    }
    return(list(df = df, variable_list = variable_list, variable_labels = var_label))
  }
  ### end of child  functions ###

  # if you want each coef to also have summary obs data
  if (isTRUE(number_observations)) {
    nobs_results <- make_nobs(data, variables, variable_labels)
    data <- nobs_results[[1]]
    variables <- nobs_results[[2]]
    variable_labels <- nobs_results[[3]]
  }

  # summarize and label variables of all significance
  allsigdata <- data[, variables]
  allsigdata <- sum_stat_df(allsigdata, variable_labels, weights)

  if (isTRUE(statistical_significance)) {
    # keep all rows where variable pval is significant
    siglabel <- paste0(variable_labels, " ")
    sigdata <- data
    for (var in variables){
      if (grepl("_nobs$", var)) {
        pval <- paste0(var, "_pval")
      } else {
        pval <- sub("_coef$", "_pval", var)
      }
      sigdata[[var]][sigdata[[pval]] > 0.1] <- NA
    }
    sigdata <- sigdata[, variables]
    sigdata <- sum_stat_df(sigdata, siglabel, weights)

    # merge the sum stats from sig and non-sig data
    data <- rbind(allsigdata, sigdata)

    # make the table
    latex_table <- kableExtra::kbl(data,
                                   format = "latex",
                                   booktabs = TRUE,
                                   caption = caption,
                                   digits = sigfig) %>%
      kableExtra::kable_paper("striped", full_width = FALSE) %>%
      kableExtra::pack_rows(index = c("All p-values" = length(variables),
                                      "P-value \\leq 0.1" = length(variables)))
  }

  if (isFALSE(statistical_significance)) {
    latex_table <- kableExtra::kbl(allsigdata,
                                   format = "latex",
                                   booktabs = TRUE,
                                   caption = caption,
                                   digits = sigfig) %>%
      kableExtra::kable_paper("striped", full_width = FALSE)
  }

  sink(outpath)
  cat(
    latex_table %>% kableExtra::kable_styling(latex_options = "scale_down") %>%
      kableExtra::add_footnote(table_note, notation = "number")
  )
  sink()
  print(latex_table)
}

# full summary table
fullresultstable <- function(df, tablename, columns, sigfig = 2, 
                             tablepath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/",
                             fontsize = "small",
                             caption = NULL,
                             heading = NULL){
# df is a datatable with the columns you want to make into a latex table
# tablename is a string you want the latex table saved as. Must have .tex at the end
# columns is a character string of the columns from df you want to include in the table
# table path is the string of the path the latex table file is saved as, must end with /.
# sigfig is a number of the number of significant figures
fullsum <- rum[,columns]
numeric_cols <- sapply(fullsum, is.numeric)
fullsum[numeric_cols] <- lapply(fullsum[numeric_cols], function(x) signif(x, sigfig))
latex_table <- kable(fullsum, format = "latex", booktabs = TRUE, longtable = TRUE) %>% 
                kable_styling(latex_options = c("repeat_header"))
# Wrap with LaTeX font size command
latex_table <- paste0("\\begin{", fontsize, "}\n", latex_table, "\n\\end{", fontsize, "}")
# Add heading above table if provided
if (!is.null(heading)) {
latex_table <- paste0("\\section*{", heading, "}\n", latex_table)
}
writeLines(latex_table, paste0(tablepath, tablename, ".tex"))
}

fullresultstable <- function(df, tablename, columns, sigfig = 2, 
                             tablepath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/",
                             fontsize = "small",
                             caption = NULL,
                             heading = NULL,
                             label = NULL) {
    # df is a datatable with the columns you want to make into a latex table
    # tablename is a string you want the latex table saved as. Must have .tex at the end
    # columns is a character string of the columns from df you want to include in the table
    # table path is the string of the path the latex table file is saved as, must end with /.
    # sigfig is a number of the number of significant figures
  fullsum <- df[, columns]
  numeric_cols <- sapply(fullsum, is.numeric)
  fullsum[numeric_cols] <- lapply(fullsum[numeric_cols], function(x) signif(x, sigfig))

  # Generate LaTeX table
  latex_table <- kable(fullsum, format = "latex", booktabs = TRUE, longtable = TRUE, caption = caption) %>%
    kable_styling(latex_options = c("repeat_header"))

  # Add label inside the table environment if provided
  if (!is.null(label)) {
    latex_table <- sub("\\\\begin\\{longtable\\}", paste0("\\\\begin{longtable}\n\\\\label{", label, "}"), latex_table)
  }

  # Wrap with font size
  latex_table <- paste0("\\begin{", fontsize, "}\n", latex_table, "\n\\end{", fontsize, "}")

  # Add heading above table if provided
  if (!is.null(heading)) {
    latex_table <- paste0("\\section*{", heading, "}\n", latex_table)
  }

  # Save to .tex file
  writeLines(latex_table, paste0(tablepath, tablename, ".tex"))
}

fullresultstable <- function(df, tablename, columns, sigfig = 2, 
                             tablepath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/",
                             fontsize = "small",
                             title = NULL) {
  # df is a datatable with the columns you want to make into a latex table
  # tablename is a string you want the latex table saved as. Must have .tex at the end
  # columns is a character string of the columns from df you want to include in the table
  # tablepath is the string of the path the latex table file is saved as, must end with /
  # sigfig is the number of significant figures
  # fontsize is a LaTeX font size string (e.g., "tiny", "scriptsize", "small", "normalsize", "large")
  # title is a string to be printed above the table as a bolded title

  fullsum <- df[, columns]
  numeric_cols <- sapply(fullsum, is.numeric)
  fullsum[numeric_cols] <- lapply(fullsum[numeric_cols], function(x) signif(x, sigfig))

  latex_table <- kable(fullsum, format = "latex", booktabs = TRUE, longtable = TRUE) %>%
    kable_styling(latex_options = c("repeat_header"))

  # Add title above the table if provided
  if (!is.null(title)) {
    latex_table <- paste0("\\textbf{", title, "}\\\\\n", latex_table)
  }

  # Wrap with LaTeX font size command
  latex_table <- paste0("\\begin{", fontsize, "}\n", latex_table, "\n\\end{", fontsize, "}")

  writeLines(latex_table, paste0(tablepath, tablename, ".tex"))
}


### End Hedonic Functions ###

#### Hedonic regression ####
hedonic("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/us/clean",
        "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_nat",
        "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs/")

hedonic("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/us/clean",
        "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_nat",
        "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs/",
        c("attomid", "mon", "year"))

hedonic("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/us/clean",
        "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_nat",
        "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs/",
        c("attomid", "visitor_home_cbg", "mon", "year"))


#### Hedonic Regression results table ####

hed_basic <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_attomid_mon_yeardo_percent_noecs_basic.parquet")
summary_table(hed_basic,
              c("mean_ResultMeasureValue_coef",
                "max_ResultMeasureValue_coef",
                "num_monitorreadings_coef"),
              c("Mean DO (%)",
                "Max DO (%)",
                "Num readings past year"),
                "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_attomid_mon_yeardo_percent_noecs_basic.tex",
              c("Includes house, month, and year fixed effects.", "Standard errors clustered at the house, month, and year level.",
                "Means of coefficients are weighted by number of observations in the hedonic regression."),
                "Coefficients from hedonic model estimated for each CBSA \\label{tab:hedonic_attomid_mon_yeardo_percent_noecs_basic}",
                statistical_significance <- TRUE,
                number_observations <- TRUE,
                c(hed_basic$nobs)/sum(hed_basic$nobs))

hed_basic <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_attomid_mon_yeardo_mgl_basic.parquet")
summary_table(hed_basic,
              c("mean_ResultMeasureValue_coef",
                "max_ResultMeasureValue_coef",
                "num_monitorreadings_coef"),
              c("Mean DO (mg/l)",
                "Max DO (mg/l)",
                "Num readings past year"),
                "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_attomid_mon_yeardo_mgl_noecs_basic.tex",
              c("Includes house, month, and year fixed effects.", "Standard errors clustered at the house, month, and year level.",
                "Means of coefficients are weighted by number of observations in the hedonic regression."),
                "Coefficients from hedonic model estimated for each CBSA \\label{tab:hedonic_attomid_mon_yeardo_mgl_noecs_basic}",
                statistical_significance <- TRUE,
                number_observations <- TRUE,
                weights<-c(hed_basic$nobs)/sum(hed_basic$nobs))

hed_basic <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_attomid_mon_yeardo_percent_basic.parquet")
summary_table(hed_basic,
              c("ecs_coef",
                "mean_ResultMeasureValue_coef",
                "max_ResultMeasureValue_coef",
                "num_monitorreadings_coef"),
              c("ECS",
                "Mean DO (%)",
                "Max DO (%)",
                "Num readings past year"),
                "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_attomid_mon_yeardo_percent_basic.tex",
              c("Includes house, month, and year fixed effects.", "Standard errors clustered at the house, month, and year level.",
                "Means of coefficients are weighted by number of observations in the hedonic regression.", "ECS estimated with mon, year, place, and county FE."),
                "Coefficients from hedonic model estimated for each CBSA \\label{tab:hedonic_attomid_mon_yeardo_percent_basic}",
                statistical_significance <- TRUE,
                number_observations <- TRUE,
                c(hed_basic$nobs)/sum(hed_basic$nobs))

hed_basic <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_attomid_mon_yeardo_mgl_basic.parquet")
summary_table(hed_basic,
              c("ecs_coef",
                "mean_ResultMeasureValue_coef",
                "max_ResultMeasureValue_coef",
                "num_monitorreadings_coef"),
              c("ECS",
                "Mean DO (mg/l)",
                "Max DO (mg/l)",
                "Num readings past year"),
                "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_attomid_mon_yeardo_mgl_basic.tex",
              c("Includes house, month, and year fixed effects.", "Standard errors clustered at the house, month, and year level.",
                "Means of coefficients are weighted by number of observations in the hedonic regression.", "ECS estimated with mon, year, place, and county FE."),
                "Coefficients from hedonic model estimated for each CBSA \\label{tab:hedonic_attomid_mon_yeardo_percent_basic}",
                statistical_significance <- TRUE,
                number_observations <- TRUE,
                weights<-c(hed_basic$nobs)/sum(hed_basic$nobs))

hed_basic <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_attomid_mon_year_basic.parquet")
summary_table(hed_basic,
              c("mean_ResultMeasureValue_coef",
                "max_ResultMeasureValue_coef"),
              c("Mean DO (mg/l)",
                "Max DO (mg/l)"),
                "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedfe_attomid_mon_year_basic.tex",
              c("Includes house, month, and year fixed effects.", "Standard errors clustered at the house, month, and year level.",
                "Means of coefficients are weighted by number of observations in the hedonic regression."),
                "Coefficients from hedonic model estimated for each CBSA \\label{tab:hedfe_attomid_mon_year_basic}",
                statistical_significance <- TRUE,
                number_observations <- TRUE,
                c(hed_basic$nobs)/sum(hed_basic$nobs))

hedonicresults <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedfe_attomid_mon_year_ecsfe_mon_year.parquet")
summary_table(hedonicresults,
              c("ecs_coef",
                "mean_ResultMeasureValue_coef",
                "max_ResultMeasureValue_coef"),
              c("ECS",
                "Mean DO (mg/l)",
                "Max DO (mg/l)"),
                "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedfe_attomid_mon_year_ecsfe_mon_year.tex",
                c("ECS is estimated at the CBG level including month and year fixed effects.","Includes house, month, and year fixed effects.", "Standard errors clustered at the house, month, and year level."),
                "Coefficients from hedonic model estimated for each CBSA \\label{tab:hedfe_attomid_mon_year_ecsfe_mon_year}",
                statistical_significance <- TRUE,
                number_observations <- TRUE)

hedonicresults <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedfe_attomid_mon_year_ecsfe_mon_year_placekey.parquet")
summary_table(hedonicresults,
              c("ecs_coef",
                "mean_ResultMeasureValue_coef",
                "max_ResultMeasureValue_coef"),
              c("ECS",
                "Mean DO (mg/l)",
                "Max DO (mg/l)"),
                "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedfe_attomid_mon_year_ecsfe_mon_year_placekey.tex",
                c("ECS is estimated at the CBG level including month, year, and site fixed effects.","Includes house, month, and year fixed effects.", "Standard errors clustered at the house, month, and year level."),
                "Coefficients from hedonic model estimated for each CBSA \\label{tab:hedfe_attomid_mon_year_ecsfe_mon_year_placekey}",
                statistical_significance <- TRUE,
                number_observations <- TRUE)

hedonicresults <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedfe_attomid_mon_year_ecsfe_mon_year_placekey_visitor_home_cbg.parquet")
summary_table(hedonicresults,
              c("ecs_coef",
                "mean_ResultMeasureValue_coef",
                "max_ResultMeasureValue_coef"),
              c("ECS",
                "Mean DO (mg/l)",
                "Max DO (mg/l)"),
                "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedfe_attomid_mon_year_ecsfe_mon_year_placekey_visitor_home_cbg.tex",
                c("ECS is estimated at the CBG level including month, year, site, and CBG fixed effects.","Includes house, month, and year fixed effects.", "Standard errors clustered at the house, month, and year level."),
                "Coefficients from hedonic model estimated for each CBSA \\label{tab:hedfe_attomid_mon_year_ecsfe_mon_year_placekey_visitor_home_cbg}",
                statistical_significance <- TRUE,
                number_observations <- TRUE)

hedonicresults <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_nat_attomid_mon_year.parquet")
summary_table(hedonicresults,
              c("ecs_coef",
                "mean_ResultMeasureValue_coef",
                "max_ResultMeasureValue_coef"),
              c("ECS",
                "Mean DO (mg/l)",
                "Max DO (mg/l)"),
                "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_coef_attomid_mon_year.tex",
                c("Includes house, month, and year fixed effects.", "Standard errors clustered at the house, month, and year level."),
                "Coefficients from hedonic model estimated for each CBSA \\label{tab:hed_house_mon_year_fe}",
                statistical_significance <- TRUE,
                number_observations <- TRUE)

hedonicresults <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_nat attomid_visitor_home_cbg_mon_year .parquet")
summary_table(hedonicresults,
              c("ecs_coef",
                "mean_ResultMeasureValue_coef",
                "max_ResultMeasureValue_coef"),
              c("ECS",
                "Mean DO (mg/l)",
                "Max DO (mg/l)"),
                "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_coef_cbg_attomid_mon_year.tex",
                c("Includes CBG, house, month, and year fixed effects.", "Standard errors clustered at the CBG, house, month, and year level."),
                "Coefficients from hedonic model estimated for each CBSA \\label{tab:hed_cbg_house_mon_year_fe}",
                statistical_significance <- TRUE,
                number_observations <- TRUE)

### RUM summary stats
# mon,year,site, and cbg FE with dropping the never visitors, weather, and removing visit shares higher than 0.1
rum <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_100milenonovistlowshare_weather_mon_year_placekey_visitor_home_cbg.parquet")
summary_table(rum,
              c("tc_regular_coef",
                "cyan_mean_1000_coef"),
              c("Travel cost ($)",
                "CyAN within 1km of site"),
                "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_100milenonovistlowshare_weather_mon_year_placekey_visitor_home_cbg.tex",
                c("Includes site, CBG, month, and year fixed effects.",
                "Standard errors clustered at the CBG, site, month, and year level.",
                "Means are weighted by number of observations in each CBSA RUM estimate."),
                "Coefficients from RUM model estimated for each CBSA. \\label{tab:rum_coef_se_100milenonovistlowshare_weather_mon_year_placekey_visitor_home_cbg}",
                statistical_significance <- TRUE,
                number_observations <- TRUE,
                c(rum$nobs)/sum(rum$nobs),
                sigfig <- 3)

# mon,year,site, and cbg FE with dropping the never visitors and using quadratic tc 100milenonovisttc2
rum <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_100mile_nonovisittc2_mon_year_placekey_visitor_home_cbg.parquet")
summary_table(rum,
              c("tc_regular_coef",
                "cyan_mean_1000_coef"),
              c("Travel cost ($)",
                "CyAN within 1km of site"),
                "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_100mile_nonovisittc2_mon_year_placekey_visitor_home_cbg.tex",
                c("Includes site, CBG, month, and year fixed effects.",
                "Standard errors clustered at the CBG, site, month, and year level.",
                "Means are weighted by number of observations in each CBSA RUM estimate."),
                "Coefficients from RUM model estimated for each CBSA. \\label{tab:rum_coef_se_100mile_nonovisittc2_mon_year_placekey_visitor_home_cbg}",
                statistical_significance <- TRUE,
                number_observations <- TRUE,
                c(rum$nobs)/sum(rum$nobs),
                sigfig <- 3)

# mon,year,site, and county FE with dropping the never visitors and using quadratic tc 100milenonovisttc2
rum <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_100mile_nonovisittc2_mon_year_placekey_county.parquet")
summary_table(rum,
              c("tc_regular_coef",
                "cyan_mean_1000_coef"),
              c("Travel cost ($)",
                "CyAN within 1km of site"),
                "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_100mile_nonovisittc2_mon_year_placekey_county.tex",
                c("Includes site, CBG, month, and year fixed effects.",
                "Standard errors clustered at the CBG, site, month, and year level.",
                "Means are weighted by number of observations in each CBSA RUM estimate."),
                "Coefficients from RUM model estimated for each CBSA. \\label{tab:rum_coef_se_100mile_nonovisittc2_mon_year_placekey_county}",
                statistical_significance <- TRUE,
                number_observations <- TRUE,
                c(rum$nobs)/sum(rum$nobs),
                sigfig <- 3)

# mon,year,site, and cbg FE with dropping the never visitors and including weather
rum <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_100mile_nonovisit_mon_year_placekey_visitor_home_cbg.parquet")
summary_table(rum,
              c("tc_regular_coef",
                "cyan_mean_1000_coef"),
              c("Travel cost ($)",
                "CyAN within 1km of site"),
                "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_100mile_nonovisitweather_mon_year_placekey_visitor_home_cbg.tex",
                c("Includes site, CBG, month, and year fixed effects.",
                "Standard errors clustered at the CBG, site, month, and year level.",
                "Means are weighted by number of observations in each CBSA RUM estimate."),
                "Coefficients from RUM model estimated for each CBSA. \\label{tab:rum_coef_se_100mile_nonovisit_weather_mon_year_placekey_visitor_home_cbg}",
                statistical_significance <- TRUE,
                number_observations <- TRUE,
                c(rum$nobs)/sum(rum$nobs),
                sigfig <- 3)

# mon,year,site, and county FE
rum <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_100mile__mon_year_placekey_county.parquet")
summary_table(rum,
              c("tc_regular_coef",
                "cyan_mean_1000_coef"),
              c("Travel cost ($)",
                "CyAN within 1km of site"),
                "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_100mile__mon_year_placekey_county.tex",
                c("Includes site, county, month, and year fixed effects.",
                "Standard errors clustered at the CBG, site, month, and year level.",
                "Means are weighted by number of observations in each CBSA RUM estimate."),
                "Coefficients from RUM model estimated for each CBSA. \\label{tab:rum_coef_se_100mile__mon_year_placekey_county}",
                statistical_significance <- TRUE,
                number_observations <- TRUE,
                c(rum$nobs)/sum(rum$nobs),
                sigfig <- 3)

fullresultstable(rum,
                 "fulltabrum_coef_se_100mile__mon_year_placekey_county",
                 c("cbsa","nobs","tc_regular_coef","tc_regular_lb","tc_regular_ub","cyan_mean_1000_coef","cyan_mean_1000_lb","cyan_mean_1000_ub"),
                 fontsize = "scriptsize",
                 title = "CBSA RUM results (FE:mon,year,site,county; SE cluster:mon,year,site,cbg)")

# mon,year,site, and cbg FE
rum <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_100mile__mon_year_placekey_visitor_home_cbg.parquet")
summary_table(rum,
              c("tc_regular_coef",
                "cyan_mean_1000_coef"),
              c("Travel cost ($)",
                "CyAN within 1km of site"),
                "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_100mile__mon_year_placekey_visitor_home_cbg.tex",
                c("Includes site, cbg, month, and year fixed effects.",
                "Standard errors clustered at the CBG, site, month, and year level.",
                "Means are weighted by number of observations in each CBSA RUM estimate."),
                "Coefficients from RUM model estimated for each CBSA. \\label{tab:rum_coef_se_100mile__mon_year_placekey_visitor_home_cbg}",
                statistical_significance <- TRUE,
                number_observations <- TRUE,
                c(rum$nobs)/sum(rum$nobs),
                sigfig <- 3)

fullresultstable(rum,
                 "fulltabrum_coef_se_100mile__mon_year_placekey_visitor_home_cbg",
                 c("cbsa","nobs","tc_regular_coef","tc_regular_lb","tc_regular_ub","cyan_mean_1000_coef","cyan_mean_1000_lb","cyan_mean_1000_ub"),
                 fontsize = "scriptsize",
                 title = "CBSA RUM results (FE:mon,year,site,cbg; SE cluster:mon,year,site,cbg)")



rumallfe <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_mon_year_placekey_visitor_home_cbg.parquet")
rumallfe$mwtp_cyan_coef <- (rumallfe$cyan_mean_1000_coef)/rumallfe$tc_regular_coef
rumallfe$mwtp_cyan_pval <- pmin(rumallfe$tc_regular_pval, rumallfe$cyan_mean_1000_pval)
summary_table(rumallfe,
              c("tc_regular_coef",
                "cyan_mean_1000_coef",
                "mwtp_cyan_coef"),
              c("Travel cost ($)",
                "CyAN within 1km of site",
                "MWTP -1 cyanobacteria cell"),
                "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_mon_year_placekey_visitor_home_cbg.tex",
                c("Includes site, CBG, month, and year fixed effects.", "Standard errors clustered at the CBG, month, and year level."),
                "Coefficients from RUM model estimated for each CBSA \\label{tab:rum_coef_se_mon_year_placekey_visitor_home_cbg}",
                statistical_significance <- TRUE,
                number_observations <- TRUE,
                c(rumallfe$nobs)/sum(rumallfe$nobs))

rumallfe <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_mon_year_placekey.parquet")
rumallfe$mwtp_cyan_coef <- (rumallfe$cyan_mean_1000_coef)/rumallfe$tc_regular_coef
rumallfe$mwtp_cyan_pval <- pmin(rumallfe$tc_regular_pval, rumallfe$cyan_mean_1000_pval)
summary_table(rumallfe,
              c("tc_regular_coef",
                "cyan_mean_1000_coef",
                "mwtp_cyan_coef"),
              c("Travel cost ($)",
                "CyAN within 1km of site",
                "MWTP -1 cyanobacteria cell"),
                "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_mon_year_placekey.tex",
                c("Includes site, month, and year fixed effects.", "Standard errors clustered at the CBG, month, and year level."),
                "Coefficients from RUM model estimated for each CBSA \\label{tab:rum_coef_se_mon_year_placekey}",
                statistical_significance <- TRUE,
                number_observations <- TRUE,
                c(rumallfe$nobs)/sum(rumallfe$nobs))

rumallfe <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_mon_year.parquet")
summary_table(rumallfe,
              c("tc_regular_coef",
                "cyan_mean_1000_coef"),
              c("Travel cost ($)",
                "CyAN within 1km of site"),
                "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_mon_year.tex",
                c("Includes month and year fixed effects.", "Standard errors clustered at the CBG, month, and year level."),
                "Coefficients from RUM model estimated for each CBSA \\label{tab:rum_coef_se_mon_year}",
                statistical_significance <- TRUE,
                number_observations <- TRUE)

rumresults <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_mon_year_placekey_new_var.parquet")
rumresults$mwtp_cyan_coef <- (rumresults$cyan_mean_1000_coef)/rumresults$tc_regular_coef
rumresults$mwtp_cyan_pval <- pmin(rumresults$tc_regular_pval, rumresults$cyan_mean_1000_pval)
summary_table(rumresults,
              c("tc_regular_coef",
                "cyan_mean_1000_coef",
                "mwtp_cyan_coef"),
              c("Travel cost ($)",
                "CyAN within 1km of site",
                "MWTP -1 cyanobacteria cell"),
                "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_mon_year_placekey_county.tex",
                c("Includes month, year, site and visitor county fixed effects.", "Standard errors clustered at the CBG, month, and year level."),
                "Coefficients from RUM model estimated for each CBSA \\label{tab:rum_coef_se_mon_year_placekey_county}",
                statistical_significance <- TRUE,
                number_observations <- TRUE,
                c(rumresults$nobs)/sum(rumresults$nobs))

hedonicresults <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_nat.parquet")

summary_stats <- summary_table(hedonicresults,
                              c("yearbuilt_mean",
                              "arealotacres_mean",
                              "bathcount_mean",
                              "lakebuff3k_mean",
                              "ecs_mean",
                              "bedroomscount_mean",
                              "roomscount_mean",
                              "storiescount_mean",
                              "mean_ResultMeasureValue_mean",
                              "max_ResultMeasureValue_mean"),
                              c("Year built",
                              "Area lot acres",
                              "Bath count",
                              "3km from Lake",
                              "ECS",
                              "Bedrooms count",
                              "Room count",
                              "Stories count",
                              "Mean DO (mg/l)",
                              "Max DO (mg/l)"))

hedonicresults <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_nat_attomid_mon_year.parquet")

summary_stats <- summary_table(hedonicresults,
                               c("ecs_mean",
                                 "mean_ResultMeasureValue_mean",
                                 "max_ResultMeasureValue_mean"),
                               c("ECS",
                                 "Mean DO (mg/l)",
                                 "Max DO (mg/l)"),
                                "Coefficients from hedonic model estimated for each CBSA",
                                "tab:hedonic_coef_attomid_mon_year",
                                "Includes house, month, and year fixed effects. Standard errors clustered at the house, month, and year level",
                                "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_cbsa_summary_attomid_mon_year.tex")

#### Regression summary tables ####

hedonicresults <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_nat.parquet")
stat <- summary_table(hedonicresults,
                      c("yearbuilt_coef",
                        "arealotacres_coef",
                        "bathcount_coef",
                        "lakebuff3k_coef",
                        "ecs_coef",
                        "bedroomscount_coef",
                        "roomscount_coef",
                        "storiescount_coef",
                        "mean_ResultMeasureValue_coef",
                        "max_ResultMeasureValue_coef"),
                      c("Year built ",
                        "Area lot acres ",
                        "Bath count ",
                        "3km from Lake ",
                        "ECS ",
                        "Bedrooms count ",
                        "Room count ",
                        "Stories count ",
                        "Mean DO (mg/l) ",
                        "Max DO (mg/l) "))

statsig <- summary_table(hedonicresults,
                         c("yearbuilt_coef",
                          "arealotacres_coef",
                          "bathcount_coef",
                          "lakebuff3k_coef",
                          "ecs_coef",
                          "bedroomscount_coef",
                          "roomscount_coef",
                          "storiescount_coef",
                          "mean_ResultMeasureValue_coef",
                          "max_ResultMeasureValue_coef"),
                         c("Year built",
                          "Area lot acres",
                          "Bath count",
                          "3km from Lake",
                          "ECS",
                          "Bedrooms count",
                          "Room count",
                          "Stories count",
                          "Mean DO (mg/l)",
                          "Max DO (mg/l)"),
                         statistical_significance <- TRUE)


# Merge the summary stats
summary_stats_final <- rbind(stat, statsig)

latex_table <- kbl(summary_stats_final,
                   format = "latex",
                   booktabs = TRUE,
                   caption = "Coefficients from hedonic model estimated for each CBSA",
                   digits = 2) %>%
  kable_paper("striped", full_width = F) %>%
  pack_rows("All p-values", 1, 10) %>%
  pack_rows("P-value \\leq 0.1", 11, 20)

latex_table %>% kable_styling(latex_options = "scale_down") %>%
  add_footnote(c("Footnote 1", "Have a good day."), notation = "number")

# Write LaTeX code to a .tex file
sink("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_coef.tex")
cat(latex_table)
sink()


### RUM summary table

rumresults <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_mon_year_placekey_new_var.parquet")

###### Tampa- st petes clearwater recdd and hed ######

# The problem is positive TC.
# Attempts to fix that didnt work:
# Tried removing locations like paintball where water quality wouldnt be an issue 
# Changed fixed effects and standard errors
# keeping only non-synthetic poi's (positive and significant at the 10% level)
# using decensored visitor number as dependent variable leads to positive and 10% significant
# using censored visitor number as dependent variable leads to positive and 10% significant

# 100 mile
rawpath<-"Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge"
outpath<- "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum"
outpathecs<- "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs"
fixedeffects<-c("mon + year + placekey + visitor_home_cbg")
timeframe <- NULL
filepattern = "^rec_dd_merge_45300100mile.parquet$"
rum_tampa <- function(rawpath, outpath, outpathecs, fixedeffects,filepattern = "^rec_dd_merge_45300.parquet$", timeframe = NULL) {
  ### Runs the random utility model for cbsa's
  # timeframe is a vector of a start and end year
  # inclusive you want the data to run on
  # fixedeffects is a character string where each element is of the form "mon + year + placekey"

  # initialize the list of coefficient dataframes
  fin_model_list <- list()
  for (fe in fixedeffects){
    model_df <- data.frame(
      tc_regular_coef = numeric(),
      cyan_mean_1000_coef = numeric(),
      tc_regular_se = numeric(),
      cyan_mean_1000_se = numeric(),
      nobs = numeric(),
      tc_regular_pval = numeric(),
      cyan_mean_1000_pval = numeric(),
      cbsa = character(),
      ecs_mean = numeric(),
      ecs_max = numeric(),
      ecs_min = numeric(),
      tc_regular_mean = numeric(),
      cyan_mean_1000_mean = numeric(),
      num_poi = numeric(),
      mean_sample = numeric(),
      mean_cgb_visit = numeric(),
      num_0or4 = numeric()
    )
    fin_model_list[[fe]] <- model_df
  }

  # initialize the list of rum data files
  setwd(rawpath)
  file_list <- list.files(pattern = filepattern)

  # loop through the files
  for (i in seq_along(file_list)) {
    print(paste(i, "of", length(file_list), " files"))
  
    cbsa <- read_parquet(file_list[i])
  
    print(paste('before drop', length(unique(cbsa$visitor_home_cbg))))

    remove_never_visit <- TRUE
    if (remove_never_visit==TRUE){
        nevervisit <- cbsa %>% group_by(visitor_home_cbg) %>%
        summarise(max_visit = max(cgb_visitor_count),
                 .groups = "drop")    
        nevervisit <- nevervisit[nevervisit$max_visit <2, ]
        cbsa <- cbsa[!(cbsa$visitor_home_cbg %in% nevervisit$visitor_home_cbg), ]
        print('Removed')
    }
    print(paste('after drop', length(unique(cbsa$visitor_home_cbg))))

    # remove rows with the paintball location
    #cbsa <- cbsa %>% filter(placekey != "222-222@8dj-m9v-rzf")
    #cbsa <- cbsa %>% filter(placekey != "zzy-222@8dj-m9t-brk")

    #cbsa <- cbsa %>% group_by(visitor_home_cbg, year, mon) %>% mutate(num_poi_per_cbg = n())
    #cbsa <- cbsa %>% group_by(visitor_home_cbg, placekey) %>% mutate(cbg_obs = n())
    #cbsa <- cbsa %>% group_by(visitor_home_cbg, placekey) %>% mutate(cbg_poi_obs = n())

    #cbsa <- cbsa[cbsa$synthetic == "FALSE", ]

    required_cols <- c("tc_regular", "cyan_mean_1000", "lnsminuslno",
                        "mon", "year", "placekey", "visitor_home_cbg")
  
    if (!all(required_cols %in% names(cbsa))) {
      next
    }
    
    cbsa <- cbsa[complete.cases(cbsa[, c("tc_regular",
                                        "cyan_mean_1000",
                                        "lnsminuslno",
                                        "mon",
                                        "year",
                                        "placekey",
                                        "visitor_home_cbg")]), ]
                                    
    for (j in fixedeffects){
        if (grepl("placekeyxcbg", j)){
            cbsa$placekeyxcbg <- paste0(as.character(cbsa$placekey), as.character(cbsa$visitor_home_cbg))
        }
    }

    cbsa$tc_square <- cbsa$tc_regular*cbsa$tc_regular

    if (!is.null(timeframe)) {
    cbsa <- cbsa[cbsa$year >= timeframe[1] & cbsa$year <= timeframe[2], ]
    }
    cbsa$county <- substr(cbsa$visitor_home_cbg, 1, 5)
    print(paste0('before reg',length(unique(cbsa$visitor_home_cbg))))
    reg_count <- 0
    for (fe in fixedeffects){
      reg_count <- reg_count + 1
      print(paste0(reg_count, ' of ', length(fixedeffects), ' reg'))

      xvars <- c("tc_regular", "tc_square", "cyan_mean_1000")
      formula_str <- paste("lnsminuslno ~", paste(xvars, collapse = " + "))
      fe <- fe
      formula_str <- paste(formula_str, fe, sep = " | ")
      print(formula_str)
      rum_model <- tryCatch({
        feols(as.formula(formula_str),
              data = cbsa,
              cluster = ~ mon + year + visitor_home_cbg)
      }, error = function(e) {
        message(sprintf("Skipping file %s due to error: %s", file_list[i], e$message))
        return(NULL)
      })

      if (is.null(rum_model)) next

      print(rum_model)

      # CS and EV calculation
      exp_v <- predict(rum_model, cbsa) %>% exp()
      df_v <- cbind(exp_v, cbsa[, c('year','mon','visitor_home_cbg','placekey')])
      ev <- df_v %>%
                  group_by(visitor_home_cbg, year, mon) %>%
                  summarise(ev = sum(exp_v, na.rm = TRUE), .groups = "drop")
      #ev$ev <- round(ev$ev + 1, digits = 13)
      ev$ecs <- ev$ev * (1 / (-1 * as.data.frame(t(coef(rum_model)))[[1]]))
  
      # save the summary data and coefficients
      sampledcell <- mean(cbsa$number_devices_residing, na.rm = TRUE)
      visitsum <- mean(cbsa$cgb_visit_count, na.rm = TRUE)
      visitsum <- data.frame(mean_sample = sampledcell,
                             mean_cgb_visit = visitsum)

      cbsa$visit0or4[cbsa$cgb_visitor_count < 5] <- 1
      num_0or4 <- mean(cbsa$visit0or4)
      num_0or4 <- data.frame(num_0or4 = num_0or4)

      num_poi <- length(unique(cbsa$placekey))
      num_poi <- data.frame(num_poi)

      tc_mean <- mean(cbsa$tc_regular, na.rm = TRUE)
      cyan_mean <- mean(cbsa$cyan_mean_1000, na.rm = TRUE)
      mean_df <- data.frame(tc_regular_mean = tc_mean,
                            cyan_mean_1000_mean = cyan_mean)

      tempmodelcoef <- as.data.frame(t(coef(rum_model)))
      names(tempmodelcoef) <- c("tc_regular_coef", "cyan_mean_1000_coef")

      tempmodelse <- as.data.frame(t(se(rum_model)))
      names(tempmodelse) <- c("tc_regular_se", "cyan_mean_1000_se")

      tempmodeln <- as.data.frame(t(nobs(rum_model)))
      names(tempmodeln) <- c("nobs")

      model_summary <- summary(rum_model)
      p_values <- as.data.frame(t(model_summary$coeftable[, "Pr(>|t|)"]))
      names(p_values) <- c("tc_regular_pval", "cyan_mean_1000_pval")
      #ev <- cbind(ev, p_values)

      cbsa_code <- sub("rec_dd_merge_(.*)\\.parquet", "\\1", file_list[i])
      cbsa_df <- data.frame(cbsa = cbsa_code, stringsAsFactors = FALSE)

      ecs_df <- data.frame(ecs_mean = mean(ev$ecs),
                          ecs_max = max(ev$ecs),
                          ecs_min = min(ev$ecs))

      tempmodel <- cbind(tempmodelcoef,
                         tempmodelse,
                         tempmodeln,
                         p_values,
                         cbsa_df,
                         ecs_df,
                         mean_df,
                         num_poi,
                         visitsum,
                         num_0or4)

      fin_model_list[[fe]] <- rbind(fin_model_list[[fe]], tempmodel)

      # save the ecs
      cbsa_code <- sub(".*merge_(\\d+)\\.parquet", "\\1", file_list[i])

      savefe <- gsub("\\s+", "", fe)
      savefe <- gsub("\\+", "_", savefe)

      if (!is.null(timeframe)) {
        outpathecstemp <- paste0(outpathecs,
                                 "/ecs_",
                                 cbsa_code,
                                 as.character(timeframe[1]),
                                 "_",
                                 as.character(timeframe[2]),
                                 "_",
                                 savefe,
                                 ".parquet")
      } else {
        outpathecstemp <- paste0(outpathecs,
                                 "/ecs_",
                                 cbsa_code,
                                 "_",
                                 savefe,
                                 ".parquet")
      }
      write_parquet(ev, outpathecstemp)
    }
  }

  for (fe in fixedeffects){
    savefe <- gsub("\\s+", "", fe)
    savefe <- gsub("\\+", "_", savefe)
    if (!is.null(timeframe)) {
      outpathtemp <- paste0(outpath,
                      "/rum_coef_se_tampa",
                      as.character(timeframe[1]),
                      "_",
                      as.character(timeframe[2]),
                      "_",
                      savefe,
                      ".parquet")
    } else {
      outpathtemp <- paste0(outpath,
                      "/rum_coef_se_tampa_nopaintball",
                      "_",
                      savefe,
                      ".parquet")
    }
    write_parquet(fin_model_list[[fe]], outpathtemp)
  }
}

# placekeyxcbg
rum_tampa("Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs",
    filepattern = "^rec_dd_merge_45300100mile\\.parquet$",
    c("mon + year + placekey + county"))

# 100 mile
rum_tampa("Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs",
    filepattern = "^rec_dd_merge_45300100mile\\.parquet$",
    c("mon + year + placekey + county"))

# whole dataset
rum_tampa("Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs",
    c("mon + year + placekey + visitor_home_cbg"))

cbsa <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_tampa_nopaintball.parquet")
cbsa <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_tampa_nopaintball_mon_year_placekey.parquet")
cbsa <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_tampa_nopaintball_mon_year_placekey_visitor_home_cbg.parquet")
cbsa <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_tampa_nopaintball_mon_year.parquet")
ecs <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs/ecs_45300_mon_year_placekey.parquet")

cbsa <- cbsa %>%
  group_by(visitor_home_cbg, placekey, year, mon) %>%
  mutate(num_poi_per_cbg = n())

thirteenchoice <- cbsa[cbsa$num_poi_per_cbg == 13, ]

cbsa_unique <- cbsa_unique %>%
  group_by(visitor_home_cbg) %>%
  mutate(num_poi_per_cbg = n())

cbsa$cyan_na <- ifelse(is.na(cbsa$cyan_mean_1000), 1, 0)


cbsa_summary <- cbsa %>%
    group_by(placekey) %>%
    summarise(tot_miss = sum(is.na(cyan_na)),
                mean_cyan = mean(cyan_mean_1000),
              mean_vist = mean(cgb_visit_count))

miss <- cbsa %>% group_by(placekey) %>% mutate(tot_miss = sum(is.na(cyan_na)))

### 

# simply keeping cbg's within the cbsa and removing their visits to lakes within x miles doesnt work
# need to try to expand the cbg's to have at least 100 mile radius
rum_tpa_tc <- function(rawpath) {

  setwd(rawpath)
  file_list <- list.files(pattern = "^rec_dd_merge_45300.parquet$")

  for (i in seq_along(file_list)) {
    print(paste(i, "of", length(file_list), " files"))

    cbsa <- read_parquet(file_list[i])

    # remove rows with the paintball location
    #cbsa <- cbsa %>% filter(placekey != "222-222@8dj-m9v-rzf")
    #cbsa <- cbsa %>% filter(placekey != "zzy-222@8dj-m9t-brk")

    #cbsa <- cbsa %>% group_by(visitor_home_cbg, year, mon) %>% mutate(num_poi_per_cbg = n())
    #cbsa <- cbsa %>% group_by(visitor_home_cbg, placekey) %>% mutate(cbg_obs = n())
    #cbsa <- cbsa %>% group_by(visitor_home_cbg, placekey) %>% mutate(cbg_poi_obs = n())

    #cbsa <- cbsa[cbsa$synthetic == "FALSE", ]

    cbsa$weights <- cbsa$number_devices_residing/(sum(cbsa$number_devices_residing))
    for (tc in c("tc_regular_crowfly", "tc_regular_crowfly_no10k")){
      xvars <- c(tc, "cyan_mean_1000")
      yvar <- paste0("lnsminuslno_", tc, "~")
      formula_str <- paste(yvar, paste(xvars, collapse = " + "))
      cbsa$new_var <- substr(cbsa$visitor_home_cbg, 1, 5)
      fe <- "mon + year + placekey + new_var"
      formula_str <- paste(formula_str, fe, sep = " | ")
      print(formula_str)
      rum_model <- tryCatch({
          feols(as.formula(formula_str),
              data = cbsa,
              cluster = ~ mon + year + placekey + visitor_home_cbg,
              weights = ~ number_devices_residing)
      }, error = function(e) {
          message(sprintf("Skipping file %s due to error: %s", file_list[i], e$message))
          return(NULL)
      })

      print(rum_model)
    }
  }
}

rum_tpa_tc("Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge")

cbsa_unique <- cbsa_nonull %>% distinct(visitor_home_cbg, placekey, .keep_all = TRUE)

cbsa_unique <- cbsa_unique %>%
  group_by(visitor_home_cbg) %>%
  mutate(num_poi_per_cbg = n())


##### Hedonic Tampa

# ecs is collinear with the fixed effects - using one ecs over the whole period 
# means it doesnt very which means that it is collinear with house fixed effects
# recalculate ecs by predicting it for the time period before the sale of the house
hedonic_tpa <- function(rawpath,
                        outpath,
                        pathecs,
                        fixedeffects,
                        timeframe = NULL,
                        iv_var = NULL,
                        endo_var = NULL) {
  # This function estimates the hedonic model using the ecs values
  # from rum. It estimates the model separately for each cbsa but
  # saves the coefficients to a single file
  # iv_var is a character string of the iv variables
  # endo_var is a character string of the endogenous variables

  setwd(rawpath)

  house_file_list <- list.files(pattern = "^house_45300.parquet$")

  finaldflist <- list()

  outfe <- paste(fixedeffects, collapse = "_")

  fixedeffects <- paste(fixedeffects, collapse = " + ")

  for (i in seq_along(house_file_list)) {
    print(paste(i, "of", length(house_file_list)))

    # check first if the ecs file exists
    if (file.exists(paste0(pathecs,
                           "/ecs_",
                           substr(house_file_list[i], 7, 11),
                           ".parquet"))) {

      # read the hedonic and the ecs
      hedonic <- read_parquet(house_file_list[i])
      ecs <- read_parquet(paste0(pathecs,
                                 "/ecs_",
                                 substr(house_file_list[i], 7, 11),
                                 ".parquet"))

      # clean variables
      names(hedonic)[names(hedonic) == "geoid10"] <- "visitor_home_cbg"
      #hedonic <- hedonic %>% mutate(lakebuff3k = ifelse(!is.na(GNIS_NAM_1),
      #                                                  1,
      #                                                  0))
      #hedonic <- hedonic %>% mutate(documenttypecode = ifelse(is.na(documenttypecode),
      #                                                        "na",
      #                                                        documenttypecode))
      hedonic$year <- year(hedonic$saledate)
      hedonic$mon <- month(hedonic$saledate)
      hedonic <- if ("__index_level_0__" %in% names(hedonic)) {
        hedonic %>% select(-"__index_level_0__")
      } else {
        hedonic %>% select(-"pwsid", -"method")
      }

      hedonic <- hedonic[!duplicated(hedonic), ]
      hedonic <- merge(hedonic, ecs, by = c("visitor_home_cbg", "mon", "year"))

      # select pollutant
      hedonic <- hedonic[hedonic$"ResultMeasure.MeasureUnitCode" %in% c("mg/L", "mg/l"), ]

      # regression
      if (!is.null(fixedeffects)) {
        xvars <- c("ecs")
      }
      if (is.null(fixedeffects)) {
        xvars <- c("yearbuilt", "arealotacres", "bathcount", "ecs",
                   "bedroomscount", "roomscount", "storiescount", "unitscount",
                   "mean_ResultMeasureValue", "max_ResultMeasureValue")
      }
      if (!is.null(iv_var)) {
        xvars <- 1
      }

      formula_str <- paste("transferamount ~", paste(xvars, collapse = " + "))
      fe <- paste(fixedeffects, collapse = " + ")
      formula_str <- paste(formula_str, fe, sep = " | ")

      if (!is.null(iv_var)) {
        check_var <- c(endo_var, iv_var)
        if (all(check_var %in% names(hedonic))) {
          endo_var <- paste(endo_var, collapse = " + ")
          iv_var <- paste(iv_var, collapse = " + ")
          iv_forumla <- paste(endo_var, iv_var, sep = " ~ ")
          formula_str <- paste(formula_str, iv_forumla, sep = " | ")
        } else {
          next
        }
      }
      print(formula_str)
      rum_model <- tryCatch({
        feols(as.formula(formula_str),
              data = hedonic,
              cluster = fixedeffects)
      }, error = function(e) {
        message(sprintf("Skipping file %s due to error: %s",
                        house_file_list[i],
                        e$message))
        return(NULL)
      })

      if (is.null(rum_model)) next

      aligndfcol <- function(df, xvars, rename) {
        # This function renames the columns of the result dataframes
        # for final joining together

        # Identify missing variables
        missing_vars <- setdiff(xvars, colnames(df))
        # Add missing variables with NA values
        for (var in missing_vars) {
          df[[var]] <- NA
        }
        # Reorder columns to match xvars
        df <- df[, xvars]

        colnames(df) <- paste0(xvars, rename)

        return(df)
      }

      # save the summary data and coefficients
      means_vector <- sapply(xvars, function(x) mean(hedonic[[x]], na.rm = TRUE))
      names(means_vector) <- paste0(names(means_vector), "_mean")
      mean_df <- as.data.frame(t(means_vector))

      tempmodelcoef <- as.data.frame(t(coef(rum_model)))
      tempmodelcoef <- aligndfcol(tempmodelcoef, xvars, "_coef")

      tempmodelse <- as.data.frame(t(se(rum_model)))
      tempmodelse <- aligndfcol(tempmodelse, xvars, "_se")

      tempmodeln <- as.data.frame(t(nobs(rum_model)))
      names(tempmodeln) <- c("nobs")

      model_summary <- summary(rum_model)
      p_values <- as.data.frame(t(model_summary$coeftable[, "Pr(>|t|)"]))
      p_values <- aligndfcol(p_values, xvars, "_pval")

      # Extract the CBSA code
      cbsa_df <- data.frame(cbsa = substr(house_file_list[i], 7, 11),
                            stringsAsFactors = FALSE)

      tempmodel <- cbind(tempmodelcoef,
                         tempmodelse,
                         tempmodeln,
                         p_values,
                         cbsa_df,
                         mean_df)

      # Append to the list
      finaldflist[[length(finaldflist) + 1]] <- tempmodel
    }
  }
  # Combine all data frames at once
  final_df <- do.call(rbind, finaldflist)
  outpath <- paste(outpath, "_", outfe, ".parquet")
  write_parquet(final_df, outpath)
}

hedonic_tpa("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/us/clean",
            "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_nat",
            "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs/",
            fixedeffects = "mon + year + attomid",
            iv_var = c("mean_ResultMeasureValue_up", "max_ResultMeasureValue_up"),
            endo_var = c("mean_ResultMeasureValue", "max_ResultMeasureValue"))


model_dfs <- list()

for (fe in fixedeffects) {
  model_df <- data.frame(
    tc_regular_coef = numeric(),
    cyan_mean_1000_coef = numeric(),
    tc_regular_se = numeric(),
    cyan_mean_1000_se = numeric(),
    nobs = numeric()
  )
  
  model_dfs[[fe]] <- model_df

  model_dfs[[fe]] <- cbind(model_dfs[[fe]], temp_df)
}

#################
# Deprecated Code
#################

############################
# rum with quadratic TC cost
# DOES NOT FIX POSITIVE TC
# MAKES IT WORSE
############################

# No inflection point for quadratic formula since concavity doesnt change
# I include TC^2 to capture that peoples distance to a site
# could change their preference for visiting the site
# ie i live close to a site so I know its dirty and dont visit it

rum <- function(rawpath,
                outpath,
                outpathecs,
                fixedeffects,
                outfileaddendum = "",
                filepattern = "^rec_dd_merge_\\d{5}\\.parquet$",
                timeframe = NULL) {
  ### Runs the random utility model for cbsa's
  # timeframe is a vector of a start and end year
  # inclusive you want the data to run on
  # fixedeffects is a character vector of strings with
  # each string being form "mon + year"

  # initialize the list of coefficient dataframes
  fin_model_list <- list()
  for (fe in fixedeffects){
    model_df <- data.frame(
      tc_regular_coef = numeric(),
      tc_regular_sq_coef = numeric(),
      cyan_mean_1000_coef = numeric(),
      tc_regular_se = numeric(),
      tc_regular_sq_se = numeric(),
      cyan_mean_1000_se = numeric(),
      inflection_pt = numeric(),
      nobs = numeric(),
      tc_regular_pval = numeric(),
      tc_regular_sq_pval = numeric(),
      cyan_mean_1000_pval = numeric(),
      cbsa = character(),
      ecs_mean = numeric(),
      ecs_max = numeric(),
      ecs_min = numeric(),
      tc_regular_mean = numeric(),
      tc_regular_sq_mean = numeric(),
      cyan_mean_1000_mean = numeric(),
      num_poi = numeric(),
      mean_sample = numeric(),
      mean_cgb_visit = numeric(),
      num_0or4 = numeric(),
      tc_regular_lb = numeric(),
      tc_regular_sq_lb = numeric(),
      cyan_mean_1000_lb = numeric(),
      tc_regular_ub = numeric(),
      tc_regular_sq_ub = numeric(),
      cyan_mean_1000_ub = numeric()
    )
    fin_model_list[[fe]] <- model_df
  }

  # initialize the list of rum data files
  setwd(rawpath)
  print(filepattern)
  file_list <- list.files(pattern = filepattern)
  
  for (i in seq_along(file_list)) {
    print(paste(i, "of", length(file_list), " files"))

    # Get schema (column names only)
    parquet_cols <- names(open_dataset(file_list[i])$schema)

    required_cols <- c("tc_regular", "cyan_mean_1000", "lnsminuslno",
                       "mon", "year", "placekey", "visitor_home_cbg",
                       "cgb_visit_count", "number_devices_residing",
                       "visit0or4", "cgb_visitor_count")

    # Check which are missing
    missing_cols <- setdiff(required_cols, parquet_cols)

    if (length(missing_cols) == 0) {
      # All required columns exist, proceed to read
      cbsa <- read_parquet(file_list[i], col_select = all_of(required_cols))
    } else {
      warning(paste("Missing columns:", paste(missing_cols, collapse = ", ")))
      next
    }

    cbsa <- read_parquet(file_list[i], col_select = all_of(required_cols))

    if (!all(required_cols %in% names(cbsa))) {
      next
    }

    cbsa <- cbsa[complete.cases(cbsa[, c("tc_regular",
                                         "tc_regular_z",
                                         "cyan_mean_1000",
                                         "lnsminuslno",
                                         "mon",
                                         "year",
                                         "placekey",
                                         "visitor_home_cbg")]), ]

    if (any(cbsa$tc_regular < 0)) {
        break
        }

    cbsa$tc_regular_sq <- cbsa$tc_regular^2

    if (!is.null(timeframe)) {
      cbsa <- cbsa[cbsa$year >= timeframe[1] & cbsa$year <= timeframe[2], ]
    }

    reg_count <- 0
    for (fe in fixedeffects){
      reg_count <- reg_count + 1
      print(paste0(reg_count, " of ", length(fixedeffects), " reg"))
      cbsa$county <- substr(cbsa$visitor_home_cbg, 1, 5)
      xvars <- c("tc_regular", "tc_regular_sq", "cyan_mean_1000")
      formula_str <- paste("lnsminuslno ~", paste(xvars, collapse = " + "))
      fe <- fe
      formula_str <- paste(formula_str, fe, sep = " | ")

      rum_model <- tryCatch({
        feols(as.formula(formula_str),
              data = cbsa,
              cluster = ~ mon + year + placekey + visitor_home_cbg,
              weights = ~ number_devices_residing)
      }, error = function(e) {
        message(sprintf("Skipping file %s due to error: %s", file_list[i], e$message))
        return(NULL)
      })

      if (is.null(rum_model)) next

      print("Succesfully ran regression.")

      # CS and EV calculation
      exp_v <- predict(rum_model, cbsa) %>% exp()
      df_v <- cbind(exp_v, cbsa[, c('year','mon','visitor_home_cbg','placekey')])
      ev <- df_v %>%
        group_by(visitor_home_cbg, year, mon) %>%
        summarise(ev = sum(exp_v, na.rm = TRUE), .groups = "drop")
      #ev$ev <- round(ev$ev + 1, digits = 13)
      ev$ecs <- ev$ev * (1 / (-1 * as.data.frame(t(coef(rum_model)))[[1]]))

      # save the summary data and coefficients
      sampledcell <- mean(cbsa$number_devices_residing, na.rm = TRUE)
      visitsum <- mean(cbsa$cgb_visit_count, na.rm = TRUE)
      visitsum <- data.frame(mean_sample = sampledcell,
                             mean_cgb_visit = visitsum)

      cbsa$visit0or4[cbsa$cgb_visitor_count < 5] <- 1
      num_0or4 <- mean(cbsa$visit0or4)
      num_0or4 <- data.frame(num_0or4 = num_0or4)

      num_poi <- length(unique(cbsa$placekey))
      num_poi <- data.frame(num_poi)

      tc_mean <- mean(cbsa$tc_regular, na.rm = TRUE)
      tc_sq_mean <- mean(cbsa$tc_regular_sq, na.rm = TRUE)
      cyan_mean <- mean(cbsa$cyan_mean_1000, na.rm = TRUE)
      mean_df <- data.frame(tc_regular_mean = tc_mean,
                            tc_regular_sq_mean = tc_sq_mean,
                            cyan_mean_1000_mean = cyan_mean)

      tempmodelcoef <- as.data.frame(t(coef(rum_model)))
      names(tempmodelcoef) <- c("tc_regular_coef", "tc_regular_sq_coef", "cyan_mean_1000_coef")
      tempmodelcoef$inflection_pt <- tempmodelcoef$tc_regular_coef/

      tempmodelse <- as.data.frame(t(se(rum_model)))
      names(tempmodelse) <- c("tc_regular_se", "tc_regular_sq_se", "cyan_mean_1000_se")

      tempmodeln <- as.data.frame(t(nobs(rum_model)))
      names(tempmodeln) <- c("nobs")

      model_summary <- summary(rum_model)
      p_values <- as.data.frame(t(model_summary$coeftable[, "Pr(>|t|)"]))
      names(p_values) <- c("tc_regular_pval", "tc_regular_sq_pval", "cyan_mean_1000_pval")
      #ev <- cbind(ev, p_values)

      df_confint <- as.data.frame(t(confint(rum_model, level = 0.95)))
      rownames(df_confint) <- NULL
      df_confint_lb <- df_confint[1, , drop = FALSE]
      names(df_confint_lb) <- c("tc_regular_lb","tc_regular_sq_lb", "cyan_mean_1000_lb")
      df_confint_ub <- df_confint[2, , drop = FALSE]
      names(df_confint_ub) <- c("tc_regular_ub","tc_regular_sq_ub", "cyan_mean_1000_ub")

      cbsa_code <- sub(".*merge_(\\d{5}).*", "\\1", file_list[i])
      cbsa_df <- data.frame(cbsa = cbsa_code, stringsAsFactors = FALSE)

      ecs_df <- data.frame(ecs_mean = mean(ev$ecs),
                           ecs_max = max(ev$ecs),
                           ecs_min = min(ev$ecs))

      tempmodel <- cbind(tempmodelcoef,
                         tempmodelse,
                         tempmodeln,
                         p_values,
                         cbsa_df,
                         ecs_df,
                         mean_df,
                         num_poi,
                         visitsum,
                         num_0or4,
                         df_confint_lb,
                         df_confint_ub)

      fin_model_list[[fe]] <- rbind(fin_model_list[[fe]], tempmodel)

      # save the ecs
      savefe <- gsub("\\s+", "", fe)
      savefe <- gsub("\\+", "_", savefe)

      if (!is.null(timeframe)) {
        outpathecstemp <- paste0(outpathecs,
                                 "/ecs_",
                                 outfileaddendum,
                                 cbsa_code,
                                 as.character(timeframe[1]),
                                 "_",
                                 as.character(timeframe[2]),
                                 "_",
                                 savefe,
                                 ".parquet")
      } else {
        outpathecstemp <- paste0(outpathecs,
                                 "/ecs_100",
                                 outfileaddendum,
                                 cbsa_code,
                                 "_",
                                 savefe,
                                 ".parquet")
      }
      write_parquet(ev, outpathecstemp)
    }
  }

  for (fe in fixedeffects){
    savefe <- gsub("\\s+", "", fe)
    savefe <- gsub("\\+", "_", savefe)
    if (!is.null(timeframe)) {
      outpathtemp <- paste0(outpath,
                            "/rum_coef_se_100mile_",
                            as.character(timeframe[1]),
                            "_",
                            as.character(timeframe[2]),
                            "_",
                            savefe,
                            ".parquet")
    } else {
      outpathtemp <- paste0(outpath,
                            "/rum_coef_se_100mile_",
                            "_",
                            savefe,
                            ".parquet")
    }
    write_parquet(fin_model_list[[fe]], outpathtemp)
  }
}

# whole dataset
rum("Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs",
    c("mon + year + placekey + visitor_home_cbg"),
    outfileaddendum = "100miletcsq",
    filepattern = "^rec_dd_merge_\\d{5}100mile\\.parquet$")

# whole dataset
rum("Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs",
    c("mon + year + placekey + county"),
    outfileaddendum = "100mile",
    filepattern = "^rec_dd_merge_\\d{5}100mile\\.parquet$")

system("shutdown -l")

shell("shutdown -l")

############################
# rum with quadratic TC z score
# DOES NOT FIX POSITIVE TC
# MAKES IT WORSE
############################

# No inflection point for quadratic formula since concavity doesnt change
# I include TC^2 to capture that peoples distance to a site
# could change their preference for visiting the site
# ie i live close to a site so I know its dirty and dont visit it

rum <- function(rawpath,
                outpath,
                outpathecs,
                fixedeffects,
                outfileaddendum = "",
                filepattern = "^rec_dd_merge_\\d{5}\\.parquet$",
                timeframe = NULL) {
  ### Runs the random utility model for cbsa's
  # timeframe is a vector of a start and end year
  # inclusive you want the data to run on
  # fixedeffects is a character vector of strings with
  # each string being form "mon + year"

  # initialize the list of coefficient dataframes
  fin_model_list <- list()
  for (fe in fixedeffects){
    model_df <- data.frame(
      tc_regular_z_coef = numeric(),
      cyan_mean_1000_coef = numeric(),
      tc_regular_z_se = numeric(),
      cyan_mean_1000_se = numeric(),
      nobs = numeric(),
      tc_regular_z_pval = numeric(),
      cyan_mean_1000_pval = numeric(),
      cbsa = character(),
      ecs_mean = numeric(),
      ecs_max = numeric(),
      ecs_min = numeric(),
      tc_regular_z_mean = numeric(),
      cyan_mean_1000_mean = numeric(),
      num_poi = numeric(),
      mean_sample = numeric(),
      mean_cgb_visit = numeric(),
      num_0or4 = numeric(),
      tc_regular_z_lb = numeric(),
      cyan_mean_1000_lb = numeric(),
      tc_regular_z_ub = numeric(),
      cyan_mean_1000_ub = numeric()
    )
    fin_model_list[[fe]] <- model_df
  }

  # initialize the list of rum data files
  setwd(rawpath)
  print(filepattern)
  file_list <- list.files(pattern = filepattern)
  
  for (i in seq_along(file_list)) {
    print(paste(i, "of", length(file_list), " files"))

    # Get schema (column names only)
    parquet_cols <- names(open_dataset(file_list[i])$schema)

    required_cols <- c("tc_regular_z", "cyan_mean_1000", "lnsminuslno",
                       "mon", "year", "placekey", "visitor_home_cbg",
                       "cgb_visit_count", "number_devices_residing",
                       "visit0or4", "cgb_visitor_count")

    # Check which are missing
    missing_cols <- setdiff(required_cols, parquet_cols)

    if (length(missing_cols) == 0) {
      # All required columns exist, proceed to read
      cbsa <- read_parquet(file_list[i], col_select = all_of(required_cols))
    } else {
      warning(paste("Missing columns:", paste(missing_cols, collapse = ", ")))
      next
    }

    cbsa <- read_parquet(file_list[i], col_select = all_of(required_cols))

    if (!all(required_cols %in% names(cbsa))) {
      next
    }

    cbsa <- cbsa[complete.cases(cbsa[, c("tc_regular_z",
                                         "cyan_mean_1000",
                                         "lnsminuslno",
                                         "mon",
                                         "year",
                                         "placekey",
                                         "visitor_home_cbg")]), ]

    if (any(cbsa$tc_regular < 0)) {
        break
        }

    if (!is.null(timeframe)) {
      cbsa <- cbsa[cbsa$year >= timeframe[1] & cbsa$year <= timeframe[2], ]
    }

    reg_count <- 0
    for (fe in fixedeffects){
      reg_count <- reg_count + 1
      print(paste0(reg_count, " of ", length(fixedeffects), " reg"))
      cbsa$county <- substr(cbsa$visitor_home_cbg, 1, 5)
      xvars <- c("tc_regular_z", "cyan_mean_1000")
      formula_str <- paste("lnsminuslno ~", paste(xvars, collapse = " + "))
      fe <- fe
      formula_str <- paste(formula_str, fe, sep = " | ")

      rum_model <- tryCatch({
        feols(as.formula(formula_str),
              data = cbsa,
              cluster = ~ mon + year + placekey + visitor_home_cbg,
              weights = ~ number_devices_residing)
      }, error = function(e) {
        message(sprintf("Skipping file %s due to error: %s", file_list[i], e$message))
        return(NULL)
      })

      if (is.null(rum_model)) next

      print("Succesfully ran regression.")
      print(i)
      print(summary(rum_model))
      # CS and EV calculation
      exp_v <- predict(rum_model, cbsa) %>% exp()
      df_v <- cbind(exp_v, cbsa[, c('year','mon','visitor_home_cbg','placekey')])
      ev <- df_v %>%
        group_by(visitor_home_cbg, year, mon) %>%
        summarise(ev = sum(exp_v, na.rm = TRUE), .groups = "drop")
      #ev$ev <- round(ev$ev + 1, digits = 13)
      ev$ecs <- ev$ev * (1 / (-1 * as.data.frame(t(coef(rum_model)))[[1]]))

      # save the summary data and coefficients
      sampledcell <- mean(cbsa$number_devices_residing, na.rm = TRUE)
      visitsum <- mean(cbsa$cgb_visit_count, na.rm = TRUE)
      visitsum <- data.frame(mean_sample = sampledcell,
                             mean_cgb_visit = visitsum)

      cbsa$visit0or4[cbsa$cgb_visitor_count < 5] <- 1
      num_0or4 <- mean(cbsa$visit0or4)
      num_0or4 <- data.frame(num_0or4 = num_0or4)

      num_poi <- length(unique(cbsa$placekey))
      num_poi <- data.frame(num_poi)

      tc_z_mean <- mean(cbsa$tc_regular_z, na.rm = TRUE)
      cyan_mean <- mean(cbsa$cyan_mean_1000, na.rm = TRUE)
      mean_df <- data.frame(tc_regular_z_mean = tc_z_mean,
                            cyan_mean_1000_mean = cyan_mean)

      tempmodelcoef <- as.data.frame(t(coef(rum_model)))
      names(tempmodelcoef) <- c("tc_regular_z_coef", "cyan_mean_1000_coef")

      tempmodelse <- as.data.frame(t(se(rum_model)))
      names(tempmodelse) <- c("tc_regular_z_se", "cyan_mean_1000_se")

      tempmodeln <- as.data.frame(t(nobs(rum_model)))
      names(tempmodeln) <- c("nobs")

      model_summary <- summary(rum_model)
      p_values <- as.data.frame(t(model_summary$coeftable[, "Pr(>|t|)"]))
      names(p_values) <- c("tc_regular_z_pval", "cyan_mean_1000_pval")
      #ev <- cbind(ev, p_values)

      df_confint <- as.data.frame(t(confint(rum_model, level = 0.95)))
      rownames(df_confint) <- NULL
      df_confint_lb <- df_confint[1, , drop = FALSE]
      names(df_confint_lb) <- c("tc_regular_z_lb", "cyan_mean_1000_lb")
      df_confint_ub <- df_confint[2, , drop = FALSE]
      names(df_confint_ub) <- c("tc_regular_z_ub", "cyan_mean_1000_ub")

      cbsa_code <- sub(".*merge_(\\d{5}).*", "\\1", file_list[i])
      cbsa_df <- data.frame(cbsa = cbsa_code, stringsAsFactors = FALSE)

      ecs_df <- data.frame(ecs_mean = mean(ev$ecs),
                           ecs_max = max(ev$ecs),
                           ecs_min = min(ev$ecs))

      tempmodel <- cbind(tempmodelcoef,
                         tempmodelse,
                         tempmodeln,
                         p_values,
                         cbsa_df,
                         ecs_df,
                         mean_df,
                         num_poi,
                         visitsum,
                         num_0or4,
                         df_confint_lb,
                         df_confint_ub)

      fin_model_list[[fe]] <- rbind(fin_model_list[[fe]], tempmodel)

      # save the ecs
      savefe <- gsub("\\s+", "", fe)
      savefe <- gsub("\\+", "_", savefe)

      if (!is.null(timeframe)) {
        outpathecstemp <- paste0(outpathecs,
                                 "/ecs_",
                                 outfileaddendum,
                                 cbsa_code,
                                 as.character(timeframe[1]),
                                 "_",
                                 as.character(timeframe[2]),
                                 "_",
                                 savefe,
                                 ".parquet")
      } else {
        outpathecstemp <- paste0(outpathecs,
                                 "/ecs_100",
                                 outfileaddendum,
                                 cbsa_code,
                                 "_",
                                 savefe,
                                 ".parquet")
      }
      write_parquet(ev, outpathecstemp)
    }
  }

  for (fe in fixedeffects){
    savefe <- gsub("\\s+", "", fe)
    savefe <- gsub("\\+", "_", savefe)
    if (!is.null(timeframe)) {
      outpathtemp <- paste0(outpath,
                            "/rum_coef_se_100miletcz_",
                            as.character(timeframe[1]),
                            "_",
                            as.character(timeframe[2]),
                            "_",
                            savefe,
                            ".parquet")
    } else {
      outpathtemp <- paste0(outpath,
                            "/rum_coef_se_100miletcz_",
                            "_",
                            savefe,
                            ".parquet")
    }
    write_parquet(fin_model_list[[fe]], outpathtemp)
  }
}

# whole dataset
rum("Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs",
    c("mon + year + placekey + visitor_home_cbg"),
    outfileaddendum = "100miletcz",
    filepattern = "^rec_dd_merge_\\d{5}100mile\\.parquet$")

# whole dataset
rum("Z:/ek559/nys_algal_bloom/NYS algal bloom/rec_dd_merge",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum",
    "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs",
    c("mon + year + placekey + county"),
    outfileaddendum = "100mile",
    filepattern = "^rec_dd_merge_\\d{5}100mile\\.parquet$")

system("shutdown -l")

shell("shutdown -l")

# mon,year,site, and cbg FE
rum <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_100miletcz__mon_year_placekey_visitor_home_cbg.parquet")
summary_table(rum,
              c("tc_regular_z_coef",
                "cyan_mean_1000_coef"),
              c("travel cost (z score)",
                "CyAN within 1km of site"),
                "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_100miletcz__mon_year_placekey_visitor_home_cbg.tex",
                c("Includes site, cbg, month, and year fixed effects.",
                "Standard errors clustered at the CBG, site, month, and year level.",
                "Means are weighted by number of observations in each CBSA RUM estimate."),
                "Coefficients from RUM model estimated for each CBSA. \\label{tab:rum_coef_se_100miletcz__mon_year_placekey_visitor_home_cbg}",
                statistical_significance <- TRUE,
                number_observations <- TRUE,
                c(rum$nobs)/sum(rum$nobs),
                sigfig <- 3)

###################
### IV HEDOONIC reg
###################

rawpath <- "Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/us/clean"
setwd(rawpath)
house_file_list <- list.files(pattern = "^house_\\d{5}\\.parquet$")
hedonic <- read_parquet(house_file_list[12])
hedonic <- hedonic[hedonic$"ResultMeasure.MeasureUnitCode" %in% c("mg/l", "mg/L"), ]
hedonic$year <- year(hedonic$saledate)
hedonic$mon <- month(hedonic$saledate)

hedonic <- hedonic[complete.cases(hedonic[, c("transferamount","mean_ResultMeasureValue","max_ResultMeasureValue","num_monitorreadings","mean_ResultMeasureValue_up","max_ResultMeasureValue_up","num_monitorreadings")]), ]

# Create a list to store dummy matrices if needed
dummy_list <- list()

for (fe in fixedeffects) {
  # Ensure the column is a factor
  hedonic[[fe]] <- as.factor(hedonic[[fe]])

  # Create dummy variables using dynamic formula
  formula_str <- as.formula(paste("~", fe))
  dummies <- model.matrix(formula_str, data = hedonic)[, -1]  # Drop intercept

  # Store the dummy matrix in the list
  dummy_list[[fe]] <- dummies

  # Combine with original dataframe
  hedonic <- cbind(hedonic, dummies)
}

fixedeffects <- c("attomid", "mon", "year")

x <- as.matrix(hedonic[, c("mean_ResultMeasureValue", "max_ResultMeasureValue", "num_monitorreadings")])

y <- as.matrix(hedonic[, c("transferamount")])

z <- hedonic[, c("mean_ResultMeasureValue_up", "max_ResultMeasureValue_up", "num_monitorreadings_up")]
for (fe in fixedeffects){
  z <- cbind(z, dummy_list[[fe]])
}
z <- as.matrix(z)

tsls <- function(x, y, z, cluster_ids) {
  # z is a matrix of exogenous regressors
  # x is a matrix of endogenous regressors
  # y is a vector of the dependent variable

  # check z is invertible
  if (qr(t(z) %*% z)$rank < ncol(t(z) %*% z)) {
    # QR decomposition
    qr_z <- qr(z)

    # Extract independent columns
    z_indep <- z[, qr_z$pivot[1:qr_z$rank]]

    # Original column names
    original_cols <- colnames(z)

    # Retained (independent) column names
    retained_cols <- original_cols[qr_z$pivot[1:qr_z$rank]]

    # Dropped columns
    dropped_cols <- setdiff(original_cols, retained_cols)

    # Print removed column names
    print(paste("Removed following columns to make Z invertible", dropped_cols))

    z <- z_indep
  }

  # Projection matrix onto instrument space
  Pz <- z %*% solve(t(z) %*% z) %*% t(z)
  # First stage: fitted values of x
  x_hat <- Pz %*% x
  # Second stage
  betas <- solve(t(x_hat) %*% x) %*% t(x_hat) %*% y

  # Cluster robust standard errors
  # Residuals
  e_hat <- y - x %*% betas

  # Bread
  bread <- solve(t(x_hat) %*% x)

  # Function to compute cluster-robust meat matrix
  cluster_meat <- function(cluster_ids) {
    unique_clusters <- unique(cluster_ids)
    meat <- matrix(0, ncol(x), ncol(x))
    for (g in unique_clusters) {
      idx <- which(cluster_ids == g)
      x_g <- x[idx, , drop = FALSE]
      e_g <- e_hat[idx, , drop = FALSE]
      meat <- meat + t(x_g) %*% e_g %*% t(e_g) %*% x_g
    }
    return(meat)
  }

  # Compute meat matrices
  meat_list <- list()
  for (cluster in cluster_ids) {
    meat_list[[cluster]] <- cluster_meat(hedonic[[cluster]])
  }

  # Compute intersection cluster (e.g., attomid + mon + year)
  intersection_id <- interaction(hedonic[, fixedeffects], drop = TRUE)
  meat_intersection <- cluster_meat(intersection_id)

  # CGM multi-way clustered variance
  meat_multiway <- Reduce(`+`, meat_list) - (length(fixedeffects) - 1) * meat_intersection
  vcov_multiway <- bread %*% meat_multiway %*% bread
  se_multiway <- sqrt(diag(vcov_multiway))

  # p value
  # t-statistics
  t_stats <- betas / se_multiway

  # Two-tailed p-values using t distribution
  p_values <- 2 * (1 - pnorm(abs(t_stats)))
  df <- nrow(x_hat) - ncol(x_hat)  # degrees of freedom
  p_values <- 2 * (1 - pt(abs(t_stats), df = df))
}

hedonic_ivtest <- function(rawpath,
                          outpath,
                          pathecs,
                          fixedeffects,
                          iv_var = NULL,
                          endo_var = NULL,
                          timeframe = NULL) {
    # chat gpt
  setwd(rawpath)

  house_file_list <- list.files(pattern = "^house_\\d{5}\\.parquet$")

  fe_str <- paste(fixedeffects, collapse = " + ")

  for (i in seq_along(house_file_list)) {
    message(sprintf("Processing %d of %d: %s", i, length(house_file_list), house_file_list[i]))

    cbsa_code <- substr(house_file_list[i], 7, 11)
    ecs_path <- file.path(pathecs, paste0("ecs_", cbsa_code, ".parquet"))

    if (!file.exists(ecs_path)) next

    # Read only necessary columns
    cols_needed <- c("attomid", "geoid10", "saledate", "transferamount",
                     "num_monitorreadings", "mean_ResultMeasureValue",
                     "max_ResultMeasureValue", "ResultMeasure.MeasureUnitCode",
                     endo_var, iv_var)

    hedonic <- open_dataset(house_file_list[i])

    if (all(cols_needed %in% colnames(hedonic))) {
      hedonic <- read_parquet(house_file_list[i], col_select = all_of(cols_needed))
    } else {
    message("Skipping file due to missing columns")
    }

    ecs <- read_parquet(ecs_path)

    # Clean and prepare data
    setDT(hedonic)
    setnames(hedonic, "geoid10", "visitor_home_cbg")
    hedonic$year <- year(hedonic$saledate)
    hedonic$mon <- month(hedonic$saledate)
    hedonic <- hedonic[!duplicated(hedonic)]
    hedonic <- hedonic[hedonic$"ResultMeasure.MeasureUnitCode" %in% c("mg/L", "mg/l"), ]

    # Define regression variables
    if (!is.null(iv_var)) {
      xvars <- "num_monitorreadings"
    } else if (!is.null(fixedeffects)) {
      xvars <- c("mean_ResultMeasureValue", "max_ResultMeasureValue")
    } else {
      xvars <- c("yearbuilt", "arealotacres", "bathcount", "lakebuff3k", "ecs",
                 "bedroomscount", "roomscount", "storiescount", "unitscount",
                 "mean_ResultMeasureValue", "max_ResultMeasureValue")
    }

    # Build formula
    formula_str <- paste("transferamount ~", paste(xvars, collapse = " + "))
    if (!is.null(fixedeffects)) {
      formula_str <- paste(formula_str, fe_str, sep = " | ")
    }
    if (!is.null(iv_var)) {
      iv_formula <- paste(paste(endo_var, collapse = " + "), paste(iv_var, collapse = " + "), sep = " ~ ")
      formula_str <- paste(formula_str, iv_formula, sep = " | ")
    }

    # Fit model
    rum_model <- tryCatch({
      feols(as.formula(formula_str), data = hedonic, cluster = fixedeffects, mem.clean = TRUE, lean = TRUE)
    }, error = function(e) {
      message(sprintf("Skipping %s due to error: %s", house_file_list[i], e$message))
      return(NULL)
    })

    if (is.null(rum_model)) next
    print(rum_model)
    #tempoutpath <- file.path(outpath, paste0("/hed_iv.parquet"))
    #write_parquet(rum_model, tempoutpath)

    # Clean up memory
    rm(hedonic, ecs, rum_model)
    gc()
  }
}

hedonic_ivtest("Z:/ek559/nys_algal_bloom/NYS algal bloom/Housing data/us/clean",
        "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic",
        "Z:/ek559/nys_algal_bloom/NYS algal bloom/results/ecs/",
        c("attomid", "mon", "year"),
        c("mean_ResultMeasureValue_up", "max_ResultMeasureValue_up"),
        c("mean_ResultMeasureValue", "max_ResultMeasureValue"))
