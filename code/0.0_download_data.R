###################
# This script calls the Dewey API and downloads the following data:
# 1. Advan Weekly Patterns - Foot Traffic
# A Dewey data paid subscription and Dewey individual API key are needed.
# This code is adapted from (on Jan 30, 2024): https://community.deweydata.io/t/bulk-data-downloading-in-r-api-v3/26551
# and using the package deweydatayr: https://github.com/Dewey-Data/deweydatar
# there's a Python tutorial too: https://community.deweydata.io/t/bulk-data-downloading-in-python-api-v3/26649
###################

# Luc's API token for Dewey: tpU7MMY9.eWL44rJhb0qKyH0CR1kDwnShgPoOh8dc6pl48IgAmRc0X23usHLh8pqW

#####
# 0. Import necessary packages, set keys, set directories
#####

# Load "devtools" library (install it first, if don't have it)
library(devtools)
# Install deweydatar package from GitHub
install_github("Dewey-Data/deweydatar")
# Use deweydatar library
library(deweydatar)

# API key
apikey_ = "tpU7MMY9.eWL44rJhb0qKyH0CR1kDwnShgPoOh8dc6pl48IgAmRc0X23usHLh8pqW"

# Weekly Patterns - Foot Traffic
product_path_ = "https://app.deweydata.io/external-api/v3/products/50f21464-9d1b-4f44-89b5-f633ac31e64f/files"
meta = get_meta(apikey_, product_path_ , print_meta = TRUE)

# Monthly Patterns - Foot Traffic
product_path_ = "https://app.deweydata.io/external-api/v3/products/5acc9f39-1ca6-4535-b3ff-38f6b9baf85e/files"
meta = get_meta(apikey_, product_path_ , print_meta = TRUE)

#####
# 1.  download the files
#####

# creates a dataframe of the list of files we're interested in
# currently this gets us all of the weekly patterns files
files_df = get_file_list(apikey_, product_path_, start_page = 1, print_info = T) # can include "end_page ="  if only want to see a subset of the files

# select subset of data to download based on dates
date_start = "2023-12-01"
date_end = "2023-12-31"
sliced_files_df = slice_files_df(files_df, date_start, date_end)
dim(sliced_files_df)
head(sliced_files_df)

# set directory to download to
dir = paste0(getwd(), "/cellphone-data/weekly-patterns/2023/12")

# downloads the specified files to the directory we pick
system.time(
    download_files(sliced_files_df, dir, skip_exists = TRUE)
)

library(data.table)
test <- fread(paste0(dir, "/Weekly_Patterns_Foot_Traffic_Full_Historical_Data-61-DATE_RANGE_START-2018-01-29.csv.gz"))


# END