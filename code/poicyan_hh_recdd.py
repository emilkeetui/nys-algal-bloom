import os
import geopandas as gpd
import rasterio
from rasterio.mask import mask
from shapely.geometry import Polygon
import pandas as pd
import numpy as np
import pyproj
import glob

# Paths
outpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/test_extract_out/"
#"Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/poi_week_extract/"
#
outname = "cbsa_poi_summary_wk"
cyanpath = "Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/test_extract/"
#"Z:/ek559/nys_algal_bloom/NYS algal bloom/Algal bloom data/algal bloom data/cyan_us_weekly/"
#
func = np.nanmean

# Open the polygon file and project to cyan raster crs
poly = gpd.read_file(r"Z:\ek559\nys_algal_bloom\NYS algal bloom\advan\poi_geom\clean\poilake_match_cbsa10740.shp")

cyancrs = "+proj=aea +lat_0=23 +lon_0=-96 +lat_1=29.5 +lat_2=45.5 +x_0=0 +y_0=0 +datum=NAD83 +units=m +no_defs"
transformer = pyproj.Transformer.from_crs(poly.crs, cyancrs, always_xy=True)
poly = poly.to_crs(cyancrs)

# Set working directory to the cyan weekly summaries
os.chdir(cyanpath)

# Extract file list from directory
file_list = glob.glob("*.tif")

buffersm = [1000, 5000]

final_cyan = pd.DataFrame(columns=['placekey', 'comid_1', 'gnis_nam_1', 'year', 'week'])
print(f"line 37 {final_cyan}")
elemcount = 0
for b in buffersm:
    elemcount =+ 1
    poly_cyan = pd.DataFrame(columns=['cyan_agg', 'placekey', 'year', 'week'])
    cyanvarname = f"cyan_{func.__name__}_{b}"
    poly_cyan.rename(columns={'cyan_agg': cyanvarname}, inplace=True)
    print(f"line 44 {poly_cyan}")
    # Make buffer around the POIs
    poly_buff = poly.copy()
    poly_buff['geometry'] = poly_buff.buffer(b)
    print(f"line 48 {poly_buff}")
    for i, file in enumerate(file_list):
        print(f"buff {elemcount}:{len(buffersm)}. Cyan files: {len(file_list)}")
        print(i)
        poly_buff_loop = poly_buff.copy()
        with rasterio.open(file) as src:
            rasters = src.read(1)
            cyanlayername = file[:18]
            rasters[rasters == 254] = np.nan
            rasters = 10 ** (rasters * 0.011714 - 4.1870866)
            out_image, out_transform = mask(src, poly_buff_loop.geometry, crop=True)
            cyan_agg = func(out_image, axis=(1, 2))
            poly_buff_loop['cyan_agg'] = cyan_agg

        poly_buff_mat = poly_buff_loop[['placekey', 'cyan_agg']].copy()
        print(f"line 63 {poly_buff_mat}")
        poly_buff_mat = poly_buff_mat.groupby('placekey').agg({'cyan_agg': 'mean'}).reset_index()
        print(f"line 65 {poly_buff_mat}")
        poly_buff_mat.rename(columns={'cyan_agg': cyanvarname}, inplace=True)

        poly_buff_mat['week'] = int(cyanlayername[5:7])
        poly_buff_mat['year'] = int(cyanlayername[1:5])

        poly_cyan = pd.concat([poly_cyan, poly_buff_mat], ignore_index=True)
        print(f"line 72 {poly_cyan}")

    final_cyan = pd.merge(final_cyan, poly_cyan, on=['placekey', 'year', 'week'], how='outer')
    print(f"line 75 {final_cyan}")


output_filename = os.path.join(outpath, f"{outname}.parquet")
final_cyan.to_parquet(output_filename)

#df['date'] = pd.to_datetime(df['year'].astype(str) + df['week'].astype(str) + '1', format='%G%V%u')
# Extract the month as a number
#df['month'] = df['date'].dt.month