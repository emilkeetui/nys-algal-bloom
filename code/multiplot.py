import pandas as pd
import geopandas as gpd
import os
from matplotlib import pyplot as plt
from matplotlib.colors import BoundaryNorm
from matplotlib.colors import TwoSlopeNorm
import pygris
import numpy as np

def multiplotmap(data, coefname, title, savename):
    # Create subplots: 1 row, 2 columns

    figure, axis = plt.subplots(2, 2)

    basename = {}
    var_iteration = 0
    for row in [0, 1]:
        for col in [0, 1]:
            if (len(coefname)-1 ) < var_iteration:
                ax = axis[row, col]
                ax.axis('off')
                continue
            # Define the colormap
            cmap = plt.get_cmap('PuOr')

            # Extract all colors from the colormap
            cmaplist = [cmap(i) for i in range(cmap.N)]

            # Create the new colormap
            cmap = cmap.from_list('Custom cmap', cmaplist, cmap.N)

            key = f"base_{row}_{col}"
            basename[key] = us.boundary.plot(ax=axis[row, col], facecolor="none", edgecolor="black", linewidth=0.3)

            if np.max(data[coefname[var_iteration]]) > 0 and np.min(data[coefname[var_iteration]]) < 0:
                # Define the bins and normalize, forcing 0 to be part of the colorbar
                norm = TwoSlopeNorm(vmin=np.min(data[coefname[var_iteration]]),
                                    vcenter=0,
                                    vmax=np.max(data[coefname[var_iteration]]))
                
                # Plot the data
                data.plot(ax=basename[key],
                          column=coefname[var_iteration],
                          cmap=cmap,
                          legend=True,
                          norm=norm)
            else:
                data.plot(ax=basename[key], 
                          column=coefname[var_iteration],
                          cmap='Reds',
                          legend=True)

            # Add a title to the map
            axis[row, col].set_title(title[var_iteration])

            # Plot the lake
            lake.plot(ax=basename[key], color='blue')
            
            #next variable
            var_iteration += 1

    # Adjust layout
    plt.tight_layout()

    # Save the figure
    plt.savefig("Z:/ek559/nys_algal_bloom/NYS algal bloom/plots" + "/" + savename + ".png")
    plt.show()

def multiplothist(data, coefname, title, savename):
    # Create subplots: 1 row, 2 columns
    figure, axis = plt.subplots(2, 2)

    basename = {}
    var_iteration = 0
    for row in [0, 1]:
        for col in [0, 1]:
            key = f"base_{row}_{col}"
            basename[key] = data[coefname[var_iteration]].hist()

            # Add a title to the map
            axis[row, col].set_title(title[var_iteration])
            
            #next variable
            var_iteration += 1

    # Adjust layout
    plt.tight_layout()

    # Save the figure
    plt.savefig("Z:/ek559/nys_algal_bloom/NYS algal bloom/plots" + "/" + savename + ".png")
    plt.close()

# Load the maps
cbsa = gpd.read_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbsa/nat_cbsa.shp")

lake = gpd.read_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp")
lake = lake.to_crs(cbsa.crs)

us = pygris.states(cb = True, resolution = "20m")
us = us[~us['NAME'].isin(['Hawaii', 'Alaska', 'Puerto Rico'])]
us = us.to_crs(cbsa.crs)

hedonic = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_nat attomid_visitor_home_cbg_mon_year .parquet")

cbsatemp = cbsa.merge(hedonic, left_on = 'CBSAFP', right_on = 'cbsa')

cbsatemp = cbsatemp.dropna(subset=['cbsa'])

multiplotmap(cbsatemp,
             ["ecs_coef",
             "mean_ResultMeasureValue_coef",
             "max_ResultMeasureValue_coef"],
             ["Lake Recreation ECS ($)",
              "Mean DO within 5km and year of sale (mg/l)",
              "Max DO within 5km and year of sale (mg/l)"],
             "hed_attomid_visitor_home_cbg_mon_year")

hedonic = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_nat_attomid_mon_year.parquet")

cbsatemp = cbsa.merge(hedonic, left_on = 'CBSAFP', right_on = 'cbsa')

cbsatemp = cbsatemp.dropna(subset=['cbsa'])

multiplotmap(cbsatemp,
             ["ecs_coef",
             "mean_ResultMeasureValue_coef",
             "max_ResultMeasureValue_coef"],
             ["Lake Recreation ECS ($)",
              "Mean DO within 5km and year of sale (mg/l)",
              "Max DO within 5km and year of sale (mg/l)"],
             "hed_home_cbg_mon_year")
