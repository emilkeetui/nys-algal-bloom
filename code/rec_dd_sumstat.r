library(broom)
library(dplyr)
library(fixest)
library(arrow)
library(ggplot2)
library(ISOweek)
library(tidyverse)
library(psych)
library(lubridate)


### Summary statistics
### rum full panel
rumfull <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se.parquet")

describe(rumfull, fast=TRUE)

png(paste0(outpath, "histline_", var, ".png"), width = 800, height = 600)
hist(rumfull$tc_regular_coef, main = "Travel Cost RUM coefficient", xlab = "$", col = "lightblue", border = "black")
lines(density(rumfull$tc_regular_coef),
      col = "red",
      lwd = 2)

hist(rumfull$cyan_mean_1000_coef, main = "Cyan RUM coefficient", xlab = "$", col = "lightblue", border = "black")
lines(density(rumfull$cyan_mean_1000_coef),
      col = "red",
      lwd = 2)

rumfull$tc_sig <- ifelse(rumfull$tc_regular_pval < 0.1, 1, 0)
hist(rumfull$tc_regular_coef[rumfull$tc_sig==1], main = "Cyan RUM coefficient", xlab = "$", col = "lightblue", border = "black")
lines(density(rumfull$tc_regular_coef[rumfull$tc_sig == 1]),
      col = "red",
      lwd = 2)

rumfull$cyan_sig <- ifelse(rumfull$cyan_mean_1000_coef < 0.1, 1, 0)
hist(rumfull$cyan_mean_1000_coef[rumfull$cyan_sig == 1],
      main = "Cyan RUM coefficient",
      xlab = "$",
      col = "lightblue",
      border = "black")
lines(density(rumfull$cyan_mean_1000_coef[rumfull$cyan_sig == 1]),
      col = "red",
      lwd = 2)

### Hedonic
hedonic <- read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_nat.parquet")

# Save the plot as a PNG file
histline <- function(df, var, outpath, xlab = NA) {
  df <- df[!is.na(df[[var]]), ]
  png(paste0(outpath, "histline_", var, ".png"), width = 800, height = 600)
  hist(df[[var]],
       main = var,
       xlab = xlab,
       col = "lightblue",
       border = "black")
  lines(density(df[[var]]),
        col = "red",
        lwd = 2)
  dev.off()
}

xvars <- c("yearbuilt", "arealotacres", "bathcount", "lakebuff3k", "ecs",
           "bedroomscount", "roomscount", "storiescount", "unitscount",
           "mean_ResultMeasureValue", "max_ResultMeasureValue")

for (i in seq_along(xvars)){
  var <- xvars[i]
  sig <- paste0(var, "_pval")
  tempdf <- hedonic[hedonic[[sig]] < 0.1, ]
  var <- paste0(var, "_coef")
  histline(tempdf,
           var,
           "Z:/ek559/nys_algal_bloom/NYS algal bloom/plots/sig10_")
}

for (i in seq_along(xvars)){
  var <- xvars[i]
  var <- paste0(var, "_coef")
  histline(hedonic,
           var,
           "Z:/ek559/nys_algal_bloom/NYS algal bloom/plots/")
}
## Gives count, mean, standard deviation, standard error of the mean, and confidence interval (default 95%).
##   data: a data frame.
##   measurevar: the name of a column that contains the variable to be summariezed
##   groupvars: a vector containing names of columns that contain grouping variables
##   na.rm: a boolean that indicates whether to ignore NA's
##   conf.interval: the percent range of the confidence interval (default is 95%)
summarySE <- function(data=NULL, measurevar, groupvars=NULL, na.rm=TRUE,
                      conf.interval=.95, .drop=TRUE) {
    library(plyr)

    # New version of length which can handle NA's: if na.rm==T, don't count them
    length2 <- function (x, na.rm=na.rm) {
        if (na.rm) sum(!is.na(x))
        else       length(x)
    }

    # This does the summary. For each group's data frame, return a vector with
    # N, mean, and sd
    datac <- ddply(data, groupvars, .drop=.drop,
      .fun = function(xx, col) {
        c(N    = length2(xx[[col]], na.rm=na.rm),
          mean = mean   (xx[[col]], na.rm=na.rm),
          sd   = sd     (xx[[col]], na.rm=na.rm)
        )
      },
      measurevar
    )

    # Rename the "mean" column   
    datac <- rename(datac, c("mean" = measurevar))

    datac$se <- datac$sd / sqrt(datac$N)  # Calculate standard error of the mean

    # Confidence interval multiplier for standard error
    # Calculate t-statistic for confidence interval: 
    # e.g., if conf.interval is .95, use .975 (above/below), and use df=N-1
    ciMult <- qt(conf.interval/2 + .5, datac$N-1)
    datac$ci <- datac$se * ciMult

    return(datac)
}

## Summary variable list

graphvar <- list(c("tot_health_visit_perdev",
                   "num_bloom_visit_1k_perdev",
                   "num_nobloom_visit_1k_perdev",
                   "tot_lake_visit_1k_perdev",
                   "number_devices_residing"))

vartitle <- list(c("Mean Total Healthcare Visitors per Device Sampled in CBG",
                   "Mean Total Visitors to Bloom Lake POI's per Device Sampled in CBG (1k Bloom)",
                   "Mean Visitors to Bloom-Free Lake POI's per Device Sampled in CBG (1k Bloom)",
                   "Mean Visitors to Lake POI's per Device Sampled in CBG (1k Bloom)",
                   "Number of Devices Sampled in CBG"))

## Summary graphs by week

for (sumvar in seq_along(graphvar[[1]])) {
  sumvardf <- summarySE(poilvl,
                        measurevar = graphvar[[1]][sumvar],
                        groupvars = c("week"))

  varindex <- grep(graphvar[[1]][sumvar], colnames(sumvardf))

  graph <- ggplot(sumvardf,
                  aes(x = week,
                      y = sumvardf[, varindex],
                      colour = "red")) +
    geom_errorbar(
                  aes(ymin = sumvardf[, varindex] - se,
                      ymax = sumvardf[, varindex] + se),
                  width = .1, colour = "blue") +
    geom_line() +
    geom_point() +
    ggtitle(vartitle[[1]][sumvar]) +
    xlab("Week") +
    labs(caption = "Standard errors depicted with vertical blue bars.") +
    theme(plot.title = element_text(size = 12),
          legend.position = "none",
          axis.title.y = element_blank(),
          axis.text.y = element_text(size = 18),
          axis.title.x = element_text(size = 18),
          axis.text.x = element_text(size = 18))

  pathout <- "Z:/ek559/health_algal_blooms/sum_out"
  filenameout <- paste0(vartitle[[1]][sumvar], "_week.png")
  ggsave(filenameout, graph, path = pathout)
}