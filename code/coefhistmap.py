import pandas as pd
import geopandas as gpd
import os
from matplotlib import pyplot as plt
from matplotlib.colors import BoundaryNorm
from matplotlib.colors import TwoSlopeNorm
import pygris
import numpy as np
from importlib import reload

# Functions
cbsa = gpd.read_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbsa/nat_cbsa.shp")

lake = gpd.read_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp")
lake = lake.to_crs(cbsa.crs)

us = pygris.states(cb = True, resolution = "20m")
us = us[~us['NAME'].isin(['Hawaii', 'Alaska', 'Puerto Rico'])]
us = us.to_crs(cbsa.crs)

def coefhistmap(data, coefname, title, units, savename, cmap_name):
    # Define the colormap
    cmap = plt.get_cmap(cmap_name)

    # Extract all colors from the colormap
    cmaplist = [cmap(i) for i in range(cmap.N)]

    # Create the new colormap
    cmap = cmap.from_list('Custom cmap', cmaplist, cmap.N)

    # Create subplots: 1 row, 2 columns
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 14))

    # Plot the map on the first subplot
    base = us.boundary.plot(ax=ax1, facecolor="none", edgecolor="black", linewidth=0.3)

    if np.max(data[coefname]) > 0 and np.min(data[coefname]) < 0:
        # Define the bins and normalize, forcing 0 to be part of the colorbar
        norm = TwoSlopeNorm(vmin=np.min(data[coefname]),
                            vcenter=0,
                            vmax=np.max(data[coefname]))
        
        # Plot the data
        data.plot(ax=base, column=coefname, cmap=cmap, legend=True, norm=norm)
    else:
        data.plot(ax=base, column=coefname, cmap='Reds', legend=True)

    # Add a title to the map
    ax1.set_title(title)

    # Plot the lake
    lake.plot(ax=base, color='blue')

    # Create the histogram on the second subplot

    valid = data[[coefname, 'nobs']].dropna()

    weighted_mean = np.average(np.array(valid[coefname]), weights=np.array(valid['nobs']))
    
    print(weighted_mean)

    ax2.hist(valid[coefname], bins=30, color='red', edgecolor='black', alpha=0.7)

    # Add vertical line for weighted mean
    ax2.axvline(weighted_mean, color='blue', linestyle='--', linewidth=2, label='Weighted Mean')

    # Optional: Add legend
    ax2.legend()

    # Add labels and title to the histogram
    ax2.set_xlabel(units)
    ax2.set_ylabel('Frequency')
    ax2.set_title(title)

    # Adjust layout
    plt.tight_layout()
    plt.subplots_adjust(left=0.095, right=0.88, top=0.959, bottom=0.065, wspace=0.2, hspace=0.163)
    # Save the figure
    plt.savefig("Z:/ek559/nys_algal_bloom/NYS algal bloom/plots" + "/" + savename + ".png")
    plt.show()