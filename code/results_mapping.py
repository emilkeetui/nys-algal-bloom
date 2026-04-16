import pandas as pd
import geopandas as gpd
import os
from matplotlib import pyplot as plt
from matplotlib.colors import BoundaryNorm
from matplotlib.colors import TwoSlopeNorm
import pygris
import numpy as np
from importlib import reload
import seaborn as sns

cbsa = gpd.read_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbsa/nat_cbsa.shp")
cbsa = pd.DataFrame(cbsa)

cambridge = gpd.read_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/advan/poi_geom/clean/poilake_match_cbsa15700.shp")
cambridge[cambridge['placekey'].isin(["zzz-222@63s-qq3-rrk","zzz-222@63s-qq2-skf","zzy-222@63r-m7m-fj9","zzz-222@63s-qq3-kxq"])].plot()

# Functions
def coefhistmap(data, coefname, title, units, savename, cmap_name, weight=True, note = None):
    # Define the colormap
    cmap = plt.get_cmap(cmap_name)
    cmaplist = [cmap(i) for i in range(cmap.N)]
    cmap = cmap.from_list('Custom cmap', cmaplist, cmap.N)

    # Create subplots: 2 rows, 1 column
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 14))

    # Plot the map
    base = us.boundary.plot(ax=ax1, facecolor="none", edgecolor="black", linewidth=0.3)

    if np.max(data[coefname]) > 0 and np.min(data[coefname]) < 0:
        norm = TwoSlopeNorm(vmin=np.min(data[coefname]), vcenter=0, vmax=np.max(data[coefname]))
        data.plot(ax=base, column=coefname, cmap=cmap, legend=True, norm=norm)
    else:
        data.plot(ax=base, column=coefname, cmap='Reds', legend=True)

    ax1.set_title(title)
    lake.plot(ax=base, color='blue')

    # Histogram
    valid = data[[coefname, 'nobs']].dropna()
    ax2.hist(valid[coefname], bins=30, color='red', edgecolor='black', alpha=0.7)

    if weight:
        weighted_mean = np.average(np.array(valid[coefname]), weights=np.array(valid['nobs']))
        ax2.axvline(weighted_mean, color='blue', linestyle='--', linewidth=2, label='Weighted Mean')

    ax2.legend()
    ax2.set_xlabel(units)
    ax2.set_ylabel('Frequency')
    ax2.set_title(title)

    # Add annotation note
    if note is not None:
        plt.figtext(0.5, 0.005,
                    note,
                    ha='center', fontsize=10)

    # Layout and save
    plt.tight_layout()
    plt.subplots_adjust(left=0.095, right=0.88, top=0.959, bottom=0.08, wspace=0.2, hspace=0.163)
    plt.savefig("Z:/ek559/nys_algal_bloom/NYS algal bloom/plots" + "/" + savename + ".png")
    plt.close()

def histcomp(data, coefname, title, significance_level, units, savename, weight=True, note = None):
    # Create subplots: 2 rows, 1 column
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 14))

    # histogram with all significance
    valid = data[[coefname, 'nobs']].dropna()
    base = ax1.hist(valid[coefname], bins=30, color='red', edgecolor='black', alpha=0.7)

    ax1.set_title(title)
    ax1.legend()
    ax1.set_xlabel(units)
    ax1.set_ylabel('Frequency')
    
    if weight:
        weighted_mean = np.average(np.array(valid[coefname]), weights=np.array(valid['nobs']))
        ax1.axvline(weighted_mean, color='blue', linestyle='--', linewidth=2, label='Weighted Mean')

    # Histogram
    pval = coefname[:-4]
    pval = pval + 'pval'
    data = data[data[pval]<significance_level]
    valid = data[[coefname, 'nobs']].dropna()
    ax2.hist(valid[coefname], bins=30, color='red', edgecolor='black', alpha=0.7)

    if weight:
        weighted_mean = np.average(np.array(valid[coefname]), weights=np.array(valid['nobs']))
        ax2.axvline(weighted_mean, color='blue', linestyle='--', linewidth=2, label='Weighted Mean')

    ax2.legend()
    ax2.set_xlabel(units)
    ax2.set_ylabel('Frequency')
    ax2.set_title(f"{coefname} at {significance_level} significance level")

    # Add annotation note
    if note is not None:
        plt.figtext(0.5, 0.005,
                    note,
                    ha='center', fontsize=10)

    # Layout and save
    plt.tight_layout()
    plt.subplots_adjust(left=0.095, right=0.88, top=0.959, bottom=0.08, wspace=0.2, hspace=0.163)
    plt.savefig("Z:/ek559/nys_algal_bloom/NYS algal bloom/plots" + "/" + savename + ".png")
    plt.close()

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
    plt.close()

def fourwayhist(data1, data2, coefname, pvalname, title1, title2, label, savename, show = False):
    # creates 4 histograms on the same plot (both coef and then the obs that are significant at the 10% level)
    # Create figure and axes
    fig, axs = plt.subplots(2, 2, figsize=(12, 10))

    # Row 1, Col 1: All tc values from strategy 1
    axs[0, 0].hist(data1[coefname].dropna(), bins=30, color='skyblue', edgecolor='black')
    axs[0, 0].set_title(title1 + ': All p-values')
    axs[0, 0].set_xlabel(label)
    axs[0, 0].set_ylabel('Frequency')

    # Row 1, Col 2: All tc values from strategy 2
    axs[0, 1].hist(data2[coefname].dropna(), bins=30, color='salmon', edgecolor='black')
    axs[0, 1].set_title(title2 + ': All p-values')
    axs[0, 1].set_xlabel(label)
    axs[0, 1].set_ylabel('Frequency')

    # Row 2, Col 1: tc values where pval < 0.1 from strategy 1
    axs[1, 0].hist(data1[data1[pvalname] < 0.1][coefname].dropna(), bins=30, color='skyblue', edgecolor='black')
    axs[1, 0].set_title(title1 + ': p-values < 0.1')
    axs[1, 0].set_xlabel(label)
    axs[1, 0].set_ylabel('Frequency')

    # Row 2, Col 2: tc values where pval < 0.1 from strategy 2
    axs[1, 1].hist(data2[data2[pvalname] < 0.1][coefname].dropna(), bins=30, color='salmon', edgecolor='black')
    axs[1, 1].set_title(title2 + ': p-values < 0.1')
    axs[1, 1].set_xlabel(label)
    axs[1, 1].set_ylabel('Frequency')

    # Layout and save
    plt.tight_layout()
    plt.savefig("Z:/ek559/nys_algal_bloom/NYS algal bloom/plots" + "/" + savename + ".png")
    if show == True:
        plt.show()
    plt.close()

def scattercoefothervar(df, coefname, coefpvalname, savename, show=False, maintitle=None, siglevel=1):
    """
    Makes scatter plots of the coefficients in coefname that have at least the significance of siglevel.
    df: DataFrame with the coefficients.
    coefname: list of coefficient variable names [tc_coef, cyan_coef].
    coefpvalname: list of p-value variable names in the same order as coefname.
    siglevel: p-value threshold to include (e.g., 0.05).
    """
    import matplotlib.pyplot as plt
    import seaborn as sns

    # Set up the figure
    fig, axs = plt.subplots(3, 2, figsize=(14, 12))
    plt.subplots_adjust(hspace=0.4, wspace=0.3)

    # Optional main title
    if maintitle:
        fig.suptitle(maintitle, fontsize=16, y=0.98)

    # Define variable pairs
    x_vars = ['num_poi', 'nobs', 'num_0or4']
    colors = ['steelblue', 'darkorange']

    for i, x in enumerate(x_vars):
        # --- Column 1: tc vs x ---
        tempdf1 = df[df[coefpvalname[0]] < siglevel]
        ax = axs[i, 0]
        sns.scatterplot(x=tempdf1[x], y=tempdf1[coefname[0]], ax=ax, color=colors[0], alpha=0.6)
        sns.regplot(x=tempdf1[x], y=tempdf1[coefname[0]], ax=ax, scatter=False, color='black', lowess=True)
        ax.set_title(f"tc vs {x}")
        ax.set_xlabel(x)
        ax.set_ylabel("tc")

        # Axis lines at 0
        ax.axhline(0, color='grey', linewidth=1, linestyle='--', alpha=0.8)
        ax.axvline(0, color='grey', linewidth=1, linestyle='--', alpha=0.8)

        # --- Column 2: cyan vs x ---
        tempdf2 = df[df[coefpvalname[1]] < siglevel]
        ax = axs[i, 1]
        sns.scatterplot(x=tempdf2[x], y=tempdf2[coefname[1]], ax=ax, color=colors[1], alpha=0.6)
        sns.regplot(x=tempdf2[x], y=tempdf2[coefname[1]], ax=ax, scatter=False, color='black', lowess=True)
        ax.set_title(f"cyan vs {x}")
        ax.set_xlabel(x)
        ax.set_ylabel("cyan")

        # Axis lines at 0
        ax.axhline(0, color='grey', linewidth=1, linestyle='--', alpha=0.8)
        ax.axvline(0, color='grey', linewidth=1, linestyle='--', alpha=0.8)

    # Save and show
    plt.savefig(f"Z:/ek559/nys_algal_bloom/NYS algal bloom/plots/{savename}.png", bbox_inches='tight')
    if show:
        plt.show()
    plt.close()


# Load the maps
cbsa = gpd.read_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbsa/nat_cbsa.shp")

lake = gpd.read_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp")
lake = lake.to_crs(cbsa.crs)

us = pygris.states(cb = True, resolution = "20m")
us = us[~us['NAME'].isin(['Hawaii', 'Alaska', 'Puerto Rico'])]
us = us.to_crs(cbsa.crs)

#### Removing no visits, using 100 mile, and using a quadratic tc
rumfullcbg = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_100mile_nonovisittc2_mon_year_placekey_visitor_home_cbg.parquet",
                             columns=["tc_regular_coef", "tc_regular_pval", "cbsa"])
rumfullcounty = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_100mile_nonovisittc2_mon_year_placekey_county.parquet",
                                columns=["tc_regular_coef", "tc_regular_pval", "cbsa"])

# merge to rum data
cbsatempcbg = cbsa.merge(rumfullcbg, left_on = 'CBSAFP', right_on = 'cbsa')
cbsatempcbg = cbsatempcbg.dropna(subset=['cbsa'])
cbsatempcounty = cbsa.merge(rumfullcounty, left_on = 'CBSAFP', right_on = 'cbsa')
cbsatempcounty = cbsatempcounty.dropna(subset=['cbsa'])

fourwayhist(cbsatempcbg,
            cbsatempcounty,
            'tc_regular_coef',
            'tc_regular_pval',
            'Time, site, and CBG FE',
            'Time, site, and County FE',
            'Travel cost ($)',
            'cbgcntyfe_4wayhist_tc_reg_nonovisits_tcsquare')

#### Removing no visits and using 100 mile
rumfullcbg = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_100mile_nonovisit_mon_year_placekey_visitor_home_cbg.parquet")
rumfullcounty = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_100mile_nonovisit_mon_year_placekey_county.parquet")

# merge to rum data
cbsatempcbg = cbsa.merge(rumfullcbg, left_on = 'CBSAFP', right_on = 'cbsa')
cbsatempcbg = cbsatempcbg.dropna(subset=['cbsa'])
cbsatempcounty = cbsa.merge(rumfullcounty, left_on = 'CBSAFP', right_on = 'cbsa')
cbsatempcounty = cbsatempcounty.dropna(subset=['cbsa'])

fourwayhist(cbsatempcbg,
            cbsatempcounty,
            'tc_regular_coef',
            'tc_regular_pval',
            'Time, site, and CBG FE',
            'Time, site, and County FE',
            'Travel cost ($)',
            'cbgcntyfe_4wayhist_tc_reg_nonovisits')

####
rumfullcbg = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_100mile_mon_year_placekey_visitor_home_cbg.parquet")
rumfullcounty = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_100mile_mon_year_placekey_county.parquet")

# merge rum data to map data
cbsatempcbg = cbsa.merge(rumfullcbg, left_on = 'CBSAFP', right_on = 'cbsa')
cbsatempcbg = cbsatempcbg.dropna(subset=['cbsa'])
cbsatempcounty = cbsa.merge(rumfullcounty, left_on = 'CBSAFP', right_on = 'cbsa')
cbsatempcounty = cbsatempcounty.dropna(subset=['cbsa'])

# TC four way graph
fourwayhist(cbsatempcbg,
            cbsatempcounty,
            'tc_regular_coef',
            'tc_regular_pval',
            'Time, site, and CBG FE',
            'Time, site, and County FE',
            'Travel cost ($)',
            'cbgcntyfe_4wayhist_tc_reg')

# cyan four way graph
fourwayhist(cbsatempcbg,
            cbsatempcounty,
            'cyan_mean_1000_coef',
            'cyan_mean_1000_pval',
            'Time, site, and CBG FE',
            'Time, site, and County FE',
            'Cyanobacterial cell/ml 1km of Lake POI',
            'cbgcntyfe_4wayhist_cyan_1km')

# scatter plot of size and direction of coef and other variable
# $ travel cost
scattercoefothervar(cbsatempcbg, 
                    ['tc_regular_coef','cyan_mean_1000_coef'],
                    ['tc_regular_pval', 'cyan_mean_1000_pval'],
                    "cbg_coef_scatter_tc_cyan", 
                    show=True, 
                    maintitle="RUM time, site, & CBG FE Coefficients")

scattercoefothervar(cbsatempcounty, 
                    ['tc_regular_coef','cyan_mean_1000_coef'],
                    ['tc_regular_pval', 'cyan_mean_1000_pval'],
                    "cnty_coef_scatter_tc_cyan", 
                    show=True, 
                    maintitle="RUM time, site, & county FE Coefficients")

# z score travel cost

rumfullcbg = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_100miletcz__mon_year_placekey_visitor_home_cbg.parquet")

# merge rum data to map data
cbsatempcbg = cbsa.merge(rumfullcbg, left_on = 'CBSAFP', right_on = 'cbsa')
cbsatempcbg = cbsatempcbg.dropna(subset=['cbsa'])

scattercoefothervar(cbsatempcbg, 
                    ['tc_regular_z_coef','cyan_mean_1000_coef'],
                    ['tc_regular_z_pval', 'cyan_mean_1000_pval'],
                    "cbg_coef_scatter_tcz_0.1pval", 
                    show=True, 
                    maintitle="RUM time, site, & CBG FE Coefficients: pval < 0.1",
                    siglevel=0.1)

##########

# rum coefficients 100 mile fe mon, year, placekey, county
rumfull = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_100mile__mon_year_placekey_county.parquet")

# merge rum data to map data
cbsatemp = cbsa.merge(rumfull, left_on = 'CBSAFP', right_on = 'cbsa')
cbsatemp = cbsatemp.dropna(subset=['cbsa'])

# TC mean
coefhistmap(cbsatemp, 
        'tc_regular_mean',
        'CBSA mean travel cost from CBG centroid to POI',
        'Dollars ($)',
        'tc_reg_mean_hist_map_100mile_fe_site_cnty_t',
        'PuOr',
        weight=False)
# TC coef
# all cbsa's
histcomp(cbsatemp,
        'tc_regular_coef',
        'Coefficients of travel cost from each CBSA RUM',
        0.1,
        'Dollars ($)',
        'tc_reg_b_hist_100mile_fe_site_cnty_t',
        note ="Coefficients are from separate RUM models for each CBSA.\n Includes site, county, month, and year fixed effects.\n Standard errors clustered at the CBG, site, month, and year level.\n Weighted by number of observations in CBSA RUM regression.")
coefhistmap(cbsatemp, 
        'tc_regular_coef',
        'Coefficients of travel cost from each CBSA RUM',
        'Dollars ($)',
        'tc_reg_b_hist_map_100mile_fe_site_cnty_t',
        'PuOr',
        note ="Coefficients are from separate RUM models for each CBSA.\n Includes site, county, month, and year fixed effects.\n Standard errors clustered at the CBG, site, month, and year level.\n Weighted by number of observations in CBSA RUM regression.")
# pvalue < 0.1
coefhistmap(cbsatemp[cbsatemp['tc_regular_pval']<0.1],
        'tc_regular_coef',
        'Significant at 10% Coefficients of travel cost from each CBSA RUM', 
        'Dollars ($)',
        'tc_reg_b_pval_hist_map_100mile_fe_site_cnty_t',
        'PuOr',
        note ="Coefficients are from separate RUM models for each CBSA.\n Includes site, county, month, and year fixed effects.\n Standard errors clustered at the CBG, site, month, and year level.\n Weighted by number of observations in CBSA RUM regression.")

# Cyan mean
coefhistmap(cbsatemp, 
        'cyan_mean_1000_mean',
        'Mean Cyanobacterial cell/ml 1km of Lake POI RUM',
        'Cell/ml',
        'cyan_cells_mean_hist_map_100mile_fe_site_cnty_t',
        'PuOr',
        weight=False)
# cyan coeff
histcomp(cbsatemp,
        'cyan_mean_1000_coef',
        'Coefficients of Cyanobacterial cell/ml 1km of Lake POI RUM',
        0.1,
        'CiCyano (1 Cicyano = 100,000,000 cell/ml)',
        'cyan_b_hist_100mile_fe_site_cnty_t',
        note ="Coefficients are from separate RUM models for each CBSA.\n Includes site, county, month, and year fixed effects.\n Standard errors clustered at the CBG, site, month, and year level.\n Weighted by number of observations in CBSA RUM regression.")
# all cbsa's
coefhistmap(cbsatemp, 
        'cyan_mean_1000_coef',
        'Coefficients of Cyanobacterial cell/ml 1km of Lake POI RUM',
        'CiCyano (1 Cicyano = 100,000,000 cell/ml)',
        'cyan_b_hist_map_100mile_fe_site_cnty_t',
        'PuOr',
        note ="Coefficients are from separate RUM models for each CBSA.\n Includes site, county, month, and year fixed effects.\n Standard errors clustered at the CBG, site, month, and year level.\n Weighted by number of observations in CBSA RUM regression.")
# cbsa's with pvalue < 0.1
coefhistmap(cbsatemp[cbsatemp['cyan_mean_1000_pval']<0.1],
        'cyan_mean_1000_coef',
        'Significant at 10% Coefficients of Cyanobacterial cell/ml 1km of Lake POI RUM',
        'CiCyano (1 Cicyano = 100,000,000 cell/ml)',
        'cyan_b_pval_hist_map_100mile_fe_site_cnty_t',
        'PuOr',
        note ="Coefficients are from separate RUM models for each CBSA.\n Includes site, county, month, and year fixed effects.\n Standard errors clustered at the CBG, site, month, and year level.\n Weighted by number of observations in CBSA RUM regression.")

# scatter of num poi and tc_coef
x = rumfull['tc_regular_coef']
y = rumfull['num_poi']
coefficients = np.polyfit(x, y, 1)
p = np.poly1d(coefficients)
plt.scatter(x, y)
plt.plot(x, p(x), label='Linear Fit', color='red')
plt.xlabel('tc_regular_coef')
plt.ylabel('Number of POI')
plt.title(f'Scatter of tc_regular_coef and number of POI in CBSA')
plt.legend()
plt.figtext(0.5, 0.01, 'Coefficients are from separate RUM models for each CBSA with mon, year, site, and county FE.', ha='center', fontsize=10)
plt.tight_layout(rect=[0, 0.03, 1, 0.95])  # Adjust layout to make room for the note
plt.savefig("Z:/ek559/nys_algal_bloom/NYS algal bloom/plots/tc_b_numpoi_scatter_fe_site_cnty_t.png")
plt.close()

# scatter of num_0or4 and cyan
x = rumfull['tc_regular_coef']
y = rumfull['num_0or4']
coefficients = np.polyfit(x, y, 1)
p = np.poly1d(coefficients)
plt.scatter(x, y)
plt.plot(x, p(x), label='Linear Fit', color='red')
plt.xlabel('tc_regular_coef')
plt.ylabel('Share visitors to POI 0 or 4')
plt.title(f'Scatter of tc_regular_coef and share of 0 or 4 visitors from CBG to POI')
plt.legend()
plt.figtext(0.5, 0.01, 'Coefficients are from separate RUM models for each CBSA with mon, year, site, and county FE.', ha='center', fontsize=10)
plt.tight_layout(rect=[0, 0.03, 1, 0.95])  # Adjust layout to make room for the note
plt.savefig("Z:/ek559/nys_algal_bloom/NYS algal bloom/plots/tc_reg_b_num0or4_scatter_fe_site_cnty_t.png")
plt.close()

# scatter of obs and cyan
x = rumfull['tc_regular_coef']
y = rumfull['nobs']
coefficients = np.polyfit(x, y, 1)
p = np.poly1d(coefficients)
plt.scatter(x, y)
plt.plot(x, p(x), label='Linear Fit', color='red')
plt.xlabel('tc_regular_coef')
plt.ylabel('Number of observations')
plt.title(f'Scatter of tc_regular_coef and number of CBSA RUM observations')
plt.legend()
plt.figtext(0.5, 0.01, 'Coefficients are from separate RUM models for each CBSA with mon, year, site, and county FE.', ha='center', fontsize=10)
plt.tight_layout(rect=[0, 0.03, 1, 0.95])  # Adjust layout to make room for the note
plt.savefig("Z:/ek559/nys_algal_bloom/NYS algal bloom/plots/tc_reg_b_numobs_scatter_fe_site_cnty_t.png")
plt.close()

# scatter of num poi and cyan
x = rumfull['cyan_mean_1000_coef']
y = rumfull['num_poi']
coefficients = np.polyfit(x, y, 1)
p = np.poly1d(coefficients)
plt.scatter(x, y)
plt.plot(x, p(x), label='Linear Fit', color='red')
plt.xlabel('cyan_mean_1000_coef')
plt.ylabel('Number of POI')
plt.title(f'Scatter of cyan_mean_1000_coef and number of POI in CBSA')
plt.legend()
plt.figtext(0.5, 0.01, 'Coefficients are from separate RUM models for each CBSA with mon, year, site, and county FE.', ha='center', fontsize=10)
plt.tight_layout(rect=[0, 0.03, 1, 0.95])  # Adjust layout to make room for the note
plt.savefig("Z:/ek559/nys_algal_bloom/NYS algal bloom/plots/cyan_b_numpoi_scatter_fe_site_cnty_t.png")
plt.close()

# scatter of num_0or4 and cyan
x = rumfull['cyan_mean_1000_coef']
y = rumfull['num_0or4']
coefficients = np.polyfit(x, y, 1)
p = np.poly1d(coefficients)
plt.scatter(x, y)
plt.plot(x, p(x), label='Linear Fit', color='red')
plt.xlabel('cyan_mean_1000_coef')
plt.ylabel('Share visitors to POI 0 or 4')
plt.title(f'Scatter of cyan_mean_1000_coef and share of 0 or 4 visitors from CBG to POI')
plt.legend()
plt.figtext(0.5, 0.01, 'Coefficients are from separate RUM models for each CBSA with mon, year, site, and county FE.', ha='center', fontsize=10)
plt.tight_layout(rect=[0, 0.03, 1, 0.95])  # Adjust layout to make room for the note
plt.savefig("Z:/ek559/nys_algal_bloom/NYS algal bloom/plots/cyan_b_num0or4_scatter_fe_site_cnty_t.png")
plt.close()

# scatter of obs and cyan
x = rumfull['cyan_mean_1000_coef']
y = rumfull['nobs']
coefficients = np.polyfit(x, y, 1)
p = np.poly1d(coefficients)
plt.scatter(x, y)
plt.plot(x, p(x), label='Linear Fit', color='red')
plt.xlabel('cyan_mean_1000_coef')
plt.ylabel('Number of observations')
plt.title(f'Scatter of cyan_mean_1000_coef and number of CBSA RUM observations')
plt.legend()
plt.figtext(0.5, 0.01, 'Coefficients are from separate RUM models for each CBSA with mon, year, site, and county FE.', ha='center', fontsize=10)
plt.tight_layout(rect=[0, 0.03, 1, 0.95])  # Adjust layout to make room for the note
plt.savefig("Z:/ek559/nys_algal_bloom/NYS algal bloom/plots/cyan_b_numobs_scatter_fe_site_cnty_t.png")
plt.close()
###

# rum coefficients 100 mile fe mon, year, placekey, cbg
rumfull = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se_100mile__mon_year_placekey_visitor_home_cbg.parquet")

# merge rum data to map data
cbsatemp = cbsa.merge(rumfull, left_on = 'CBSAFP', right_on = 'cbsa')
cbsatemp = cbsatemp.dropna(subset=['cbsa'])

# TC mean
coefhistmap(cbsatemp, 
        'tc_regular_mean',
        'CBSA mean travel cost from CBG centroid to POI',
        'Dollars ($)',
        'tc_reg_mean_hist_map_100mile_fe_site_cbg_t',
        'PuOr',
        weight=False)

# TC coef
histcomp(cbsatemp,
        'tc_regular_mean',
        'Coefficients of travel cost from each CBSA RUM',
        0.1,
        'Dollars ($)',
        'tc_reg_b_hist_100mile_fe_site_cbg_t',
        note ="Coefficients are from separate RUM models for each CBSA.\n Includes site, CBG, month, and year fixed effects.\n Standard errors clustered at the CBG, site, month, and year level.\n Weighted by number of observations in CBSA RUM regression.")

# all cbsa's
coefhistmap(cbsatemp, 
        'tc_regular_coef',
        'Coefficients of travel cost from each CBSA RUM',
        'Dollars ($)',
        'tc_reg_b_hist_map_100mile_fe_site_cbg_t',
        'PuOr',
        note ="Coefficients are from separate RUM models for each CBSA.\n Includes site, CBG, month, and year fixed effects.\n Standard errors clustered at the CBG, site, month, and year level.\n Weighted by number of observations in CBSA RUM regression.")
# pvalue < 0.1
coefhistmap(cbsatemp[cbsatemp['tc_regular_pval']<0.1],
        'tc_regular_coef',
        'Significant at 10% Coefficients of travel cost from each CBSA RUM', 
        'Dollars ($)',
        'tc_reg_b_pval_hist_map_100mile_fe_site_cbg_t',
        'PuOr',
        note ="Coefficients are from separate RUM models for each CBSA.\n Includes site, CBG, month, and year fixed effects.\n Standard errors clustered at the CBG, site, month, and year level.\n Weighted by number of observations in CBSA RUM regression.")

# Cyan mean
coefhistmap(cbsatemp, 
        'cyan_mean_1000_mean',
        'Mean Cyanobacterial cell/ml 1km of Lake POI RUM',
        'Cell/ml',
        'cyan_cells_mean_hist_map_100mile_fe_site_cbg_t',
        'PuOr',
        weight=False)
# cyan coeff
histcomp(cbsatemp,
        'cyan_mean_1000_coef',
        'Coefficients of Cyanobacterial cell/ml 1km of Lake POI RUM',
        0.1,
        'CiCyano (1 Cicyano = 100,000,000 cell/ml)',
        'cyan_b_hist_100mile_fe_site_cnty_t',
        note ="Coefficients are from separate RUM models for each CBSA.\n Includes site, cbg, month, and year fixed effects.\n Standard errors clustered at the CBG, site, month, and year level.\n Weighted by number of observations in CBSA RUM regression.")

# all cbsa's
coefhistmap(cbsatemp, 
        'cyan_mean_1000_coef',
        'Coefficients of Cyanobacterial cell/ml 1km of Lake POI RUM',
        'CiCyano (1 Cicyano = 100,000,000 cell/ml)',
        'cyan_b_hist_map_100mile_fe_site_cbg_t',
        'PuOr',
        note ="Coefficients are from separate RUM models for each CBSA.\n Includes site, CBG, month, and year fixed effects.\n Standard errors clustered at the CBG, site, month, and year level.\n Weighted by number of observations in CBSA RUM regression.")
# cbsa's with pvalue < 0.1
coefhistmap(cbsatemp[cbsatemp['cyan_mean_1000_pval']<0.1],
        'cyan_mean_1000_coef',
        'Significant at 10% Coefficients of Cyanobacterial cell/ml 1km of Lake POI RUM',
        'CiCyano (1 Cicyano = 100,000,000 cell/ml)',
        'cyan_b_pval_hist_map_100mile_fe_site_cbg_t',
        'PuOr',
        note ="Coefficients are from separate RUM models for each CBSA.\n Includes site, CBG, month, and year fixed effects.\n Standard errors clustered at the CBG, site, month, and year level.\n Weighted by number of observations in CBSA RUM regression.")

# scatter of num poi and tc_coef
x = rumfull['tc_regular_coef']
y = rumfull['num_poi']
coefficients = np.polyfit(x, y, 1)
p = np.poly1d(coefficients)
plt.scatter(x, y)
plt.plot(x, p(x), label='Linear Fit', color='red')
plt.xlabel('tc_regular_coef')
plt.ylabel('Number of POI')
plt.title(f'Scatter of tc_regular_coef and number of POI in CBSA')
plt.legend()
plt.figtext(0.5, 0.01, 'Coefficients are from separate RUM models for each CBSA with mon, year, site, and cbg FE.', ha='center', fontsize=10)
plt.tight_layout(rect=[0, 0.03, 1, 0.95])  # Adjust layout to make room for the note
plt.savefig("Z:/ek559/nys_algal_bloom/NYS algal bloom/plots/tc_b_numpoi_scatter_fe_site_cbg_t.png")
plt.close()

# scatter of num_0or4 and cyan
x = rumfull['tc_regular_coef']
y = rumfull['num_0or4']
coefficients = np.polyfit(x, y, 1)
p = np.poly1d(coefficients)
plt.scatter(x, y)
plt.plot(x, p(x), label='Linear Fit', color='red')
plt.xlabel('tc_regular_coef')
plt.ylabel('Share visitors to POI 0 or 4')
plt.title(f'Scatter of tc_regular_coef and share of 0 or 4 visitors from CBG to POI')
plt.legend()
plt.figtext(0.5, 0.01, 'Coefficients are from separate RUM models for each CBSA with mon, year, site, and cbg FE.', ha='center', fontsize=10)
plt.tight_layout(rect=[0, 0.03, 1, 0.95])  # Adjust layout to make room for the note
plt.savefig("Z:/ek559/nys_algal_bloom/NYS algal bloom/plots/tc_reg_b_num0or4_scatter_fe_site_cbg_t.png")
plt.close()

# scatter of obs and cyan
x = rumfull['tc_regular_coef']
y = rumfull['nobs']
coefficients = np.polyfit(x, y, 1)
p = np.poly1d(coefficients)
plt.scatter(x, y)
plt.plot(x, p(x), label='Linear Fit', color='red')
plt.xlabel('tc_regular_coef')
plt.ylabel('Number of observations')
plt.title(f'Scatter of tc_regular_coef and number of CBSA RUM observations')
plt.legend()
plt.figtext(0.5, 0.01, 'Coefficients are from separate RUM models for each CBSA with mon, year, site, and cbg FE.', ha='center', fontsize=10)
plt.tight_layout(rect=[0, 0.03, 1, 0.95])  # Adjust layout to make room for the note
plt.savefig("Z:/ek559/nys_algal_bloom/NYS algal bloom/plots/tc_reg_b_numobs_scatter_fe_site_cbg_t.png")
plt.close()

# scatter of num poi and cyan
x = rumfull['cyan_mean_1000_coef']
y = rumfull['num_poi']
coefficients = np.polyfit(x, y, 1)
p = np.poly1d(coefficients)
plt.scatter(x, y)
plt.plot(x, p(x), label='Linear Fit', color='red')
plt.xlabel('cyan_mean_1000_coef')
plt.ylabel('Number of POI')
plt.title(f'Scatter of cyan_mean_1000_coef and number of POI in CBSA')
plt.legend()
plt.figtext(0.5, 0.01, 'Coefficients are from separate RUM models for each CBSA with mon, year, site, and cbg FE.', ha='center', fontsize=10)
plt.tight_layout(rect=[0, 0.03, 1, 0.95])  # Adjust layout to make room for the note
plt.savefig("Z:/ek559/nys_algal_bloom/NYS algal bloom/plots/cyan_b_numpoi_scatter_fe_site_cbg_t.png")
plt.close()

# scatter of num_0or4 and cyan
x = rumfull['cyan_mean_1000_coef']
y = rumfull['num_0or4']
coefficients = np.polyfit(x, y, 1)
p = np.poly1d(coefficients)
plt.scatter(x, y)
plt.plot(x, p(x), label='Linear Fit', color='red')
plt.xlabel('cyan_mean_1000_coef')
plt.ylabel('Share visitors to POI 0 or 4')
plt.title(f'Scatter of cyan_mean_1000_coef and share of 0 or 4 visitors from CBG to POI')
plt.legend()
plt.figtext(0.5, 0.01, 'Coefficients are from separate RUM models for each CBSA with mon, year, site, and cbg FE.', ha='center', fontsize=10)
plt.tight_layout(rect=[0, 0.03, 1, 0.95])  # Adjust layout to make room for the note
plt.savefig("Z:/ek559/nys_algal_bloom/NYS algal bloom/plots/cyan_b_num0or4_scatter_fe_site_cbg_t.png")
plt.close()

# scatter of obs and cyan
x = rumfull['cyan_mean_1000_coef']
y = rumfull['nobs']
coefficients = np.polyfit(x, y, 1)
p = np.poly1d(coefficients)
plt.scatter(x, y)
plt.plot(x, p(x), label='Linear Fit', color='red')
plt.xlabel('cyan_mean_1000_coef')
plt.ylabel('Number of observations')
plt.title(f'Scatter of cyan_mean_1000_coef and number of CBSA RUM observations')
plt.legend()
plt.figtext(0.5, 0.01, 'Coefficients are from separate RUM models for each CBSA with mon, year, site, and cbg FE.', ha='center', fontsize=10)
plt.tight_layout(rect=[0, 0.03, 1, 0.95])  # Adjust layout to make room for the note
plt.savefig("Z:/ek559/nys_algal_bloom/NYS algal bloom/plots/cyan_b_numobs_scatter_fe_site_cbg_t.png")
plt.close()
###

hfg

#####
# Load the rum data
rumfull = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/rum/rum_coef_se.parquet")

cbsa = cbsa.merge(rumfull, left_on = 'CBSAFP', right_on = 'cbsa')

cbsa = cbsa.dropna(subset=['cbsa'])

# Make the figures

# TC mean
# All cbsa's

coefhistmap(cbsa, 
        'tc_regular_mean',
        'Mean CBG centroid to POI travel cost',
        'Dollars ($)',
        'tc_regular_mean_hist_map',
        'PuOr')

# TC coef
# all cbsa's

coefhistmap(cbsa, 
        'tc_regular_coef',
        'Coefficient travel cost from CBG centroid to POI (RUM)',
        'Dollars ($)',
        'tc_regular_coef_hist_map',
        'PuOr')

# TC coef
# cbsa's with pvalue < 0.1

coefhistmap(cbsa[cbsa['tc_regular_pval']<0.1],
        'tc_regular_coef',
        'Travel cost coefficients with p-val<0.1 (RUM)', 
        'Dollars ($)',
        'tc_regular_coef_pval_hist_map',
        'PuOr')

# Cyan mean
# all cbsa's
cbsa['cyan_cells_mean_1000_mean'] = cbsa['cyan_mean_1000_mean']*100000000
coefhistmap(cbsa, 
        'cyan_cells_mean_1000_mean',
        'Mean Cyanobacterial cell/ml 1km of Lake POI',
        'Cell/ml',
        'cyan_cells_mean_1000_mean_hist_map',
        'PuOr')

# Cyan coef
# all cbsa's

coefhistmap(cbsa, 
        'cyan_mean_1000_coef',
        'Coefficient of Mean CyAN 1km of Lake POI (RUM)',
        'CiCyano (1 Cicyano = 100,000,000 cell/ml)',
        'cyan_mean_1000_coef_hist_map',
        'PuOr')

# Cyan coef
# cbsa's with pvalue < 0.1

coefhistmap(cbsa[cbsa['cyan_mean_1000_pval']<0.1],
        'cyan_mean_1000_coef',
        'Mean CyAN 1km of Lake POI coefficients with pval<0.1 (RUM)',
        'CiCyano (1 Cicyano = 100,000,000 cell/ml)',
        'cyan_mean_1000_coef_pval_0.1_hist_map',
        'PuOr')

coefhistmap(cbsa, 
        'num_poi',
        'Number of Lake POIs',
        'Count',
        'num_poi_hist_map',
        'PuOr')

coefhistmap(cbsa, 
        'mean_sample',
        'Mean Number of Cellphones Sampled in CBG',
        'Count',
        'mean_sample_hist_map',
        'PuOr')

coefhistmap(cbsa, 
        'mean_cgb_visit',
        'Mean CBG Visits to a Lake POI',
        'Visits per CBG',
        'mean_cgb_visit_hist_map',
        'PuOr')

# MWTP for cyan
cbsa['cyan_mean_1000_coef'] = np.where(cbsa['cyan_mean_1000_pval']>0.1,
                                       np.nan,
                                       cbsa['cyan_mean_1000_coef'])
cbsa['tc_regular_coef'] = np.where(cbsa['tc_regular_pval']>0.1,
                                       np.nan,
                                       cbsa['tc_regular_coef'])
cbsa['mwtp_cyan'] = cbsa['cyan_mean_1000_coef']/cbsa['tc_regular_coef']

coefhistmap(cbsa, 
        'mwtp_cyan',
        'MWTP for CyAN at POI',
        'CyAN/$',
        'mwtp_cyan_pval_hist_map',
        'PuOr')

### Hedonic

# load the hedonic data

# Load the hedonic data
cbsa = gpd.read_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbsa/nat_cbsa.shp")

hedonic = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_attomid_mon_yeardo_percent_basic.parquet")

cbsa = cbsa.merge(hedonic, left_on = 'CBSAFP', right_on = 'cbsa')

cbsa = cbsa.dropna(subset=['cbsa'])

coefhistmap(cbsa[cbsa['mean_ResultMeasureValue_pval']<0.1],
           'mean_ResultMeasureValue_coef',
           'Hedonic coefficient of mean % DO',
           '%',
           'hed_mean_do_percent_fe_p10',
           'PuOr')

coefhistmap(cbsa,
           'mean_ResultMeasureValue_coef',
           'Hedonic coefficient of mean % DO',
           '%',
           'hed_mean_do_percent_fe_allp',
           'PuOr')

coefhistmap(cbsa[cbsa['max_ResultMeasureValue_pval']<0.1],
           'max_ResultMeasureValue_coef',
           'Hedonic coefficient of max % DO',
           '%',
           'hed_max_do_percent_fe_p10',
           'PuOr')

coefhistmap(cbsa,
           'max_ResultMeasureValue_coef',
           'Hedonic coefficient of max % DO',
           '%',
           'hed_max_do_percent_fe_allp',
           'PuOr')

coefhistmap(cbsa[cbsa['num_monitorreadings_pval']<0.1],
           'num_monitorreadings_coef',
           'Hedonic coefficient of number monitor readings % DO',
           '%',
           'hed_numread_do_percent_fe_p10',
           'PuOr')

coefhistmap(cbsa,
           'num_monitorreadings_coef',
           'Hedonic coefficient of number monitor readings % DO',
           '%',
           'hed_numread_do_percent_fe_allp',
           'PuOr')

# Load the hedonic data
cbsa = gpd.read_file("Z:/ek559/nys_algal_bloom/NYS algal bloom/census_data/census_cbsa/nat_cbsa.shp")

hedonic = pd.read_parquet("Z:/ek559/nys_algal_bloom/NYS algal bloom/results/hedonic/hedonic_nat.parquet")

cbsa = cbsa.merge(hedonic, left_on = 'CBSAFP', right_on = 'cbsa')

cbsa = cbsa.dropna(subset=['cbsa'])

# summary stat mean 

coefhistmap(cbsa,
        'yearbuilt_mean',
        'Mean year built',
        'Year',
        'yearbuilt_mean_hist_map',
        'PuOr')

coefhistmap(cbsa,
        'bathcount_mean',
        'Mean number of bathrooms',
        'Count',
        'bathcount_mean_hist_map',
        'PuOr')

coefhistmap(cbsa,
        'arealotacres_mean',
        'Mean area of lot (acres)',
        'Acres',
        'arealotacres_mean_hist_map',
        'PuOr')

coefhistmap(cbsa,
        'roomscount_mean',
        'Mean number of rooms',
        'Count',
        'roomscount_mean_hist_map',
        'PuOr')

coefhistmap(cbsa,
        'bedroomscount_mean',
        'Mean number of bedrooms',
        'Count',
        'bedroomscount_mean_hist_map',
        'PuOr')

coefhistmap(cbsa,
        'unitscount_mean',
        'Mean number of units',
        'Count',
        'unitscount_mean_hist_map',
        'PuOr')

coefhistmap(cbsa,
        'storiescount_mean',
        'Mean number of stories',
        'Count',
        'storiescount_mean_hist_map',
        'PuOr')

coefhistmap(cbsa,
        'mean_ResultMeasureValue_mean',
        'Year of sale mean dissolved oxygen within 5 km (mg/l)',
        'mg/l',
        'mean_ResultMeasureValue_mean_hist_map',
        'PuOr')

coefhistmap(cbsa,
        'max_ResultMeasureValue_mean',
        'Max dissolved oxygen within 5 km of house (mg/l)',
        'mg/l',
        'max_ResultMeasureValue_mean_hist_map',
        'PuOr')

# ECS
coefhistmap(cbsa,
        'ecs_coef',
        'Coefficient of CBG mean ECS of lake recreation (hedonic)',
        'Dollars ($)',
        'ecs_coef_hist_map',
        'PuOr')

# DO
coefhistmap(cbsa,
        'mean_ResultMeasureValue_coef',
        'Coefficient of mean DO in year of sale (hedonic)', 
        'mg/l',
        'mean_do_coef_hist_map',
        'PuOr')

# DO
coefhistmap(cbsa, 
        'max_ResultMeasureValue_coef',
        'Coefficient of max DO in year of sale (hedonic)', 
        'mg/l',
        'max_do_coef_hist_map',
        'PuOr')

# ecs pval<0.1
coefhistmap(cbsa[cbsa['ecs_pval']<0.1], 
        'ecs_coef',
        'Coefficient of CBG ECS of lake recreation with pval<0.1 (hedonic)',
        'mg/l',
        'ecs_pval_coef_hist_map',
        'PuOr')

# DO pval<0.1
coefhistmap(cbsa[cbsa['mean_ResultMeasureValue_pval']<0.1], 
        'mean_ResultMeasureValue_coef',
        'Coefficient of mean DO in year of sale pval<0.1 (hedonic)', 
        'mg/l',
        'mean_do_pval_coef_hist_map',
        'PuOr')

# DO pval<0.1
coefhistmap(cbsa[cbsa['max_ResultMeasureValue_pval']<0.1], 
        'max_ResultMeasureValue_coef',
        'Coefficient of max DO in year of sale pval<0.1 (hedonic)',
        'mg/l', 
        'max_do_pval_coef_hist_map',
        'PuOr')

varname = ['yearbuilt_coef', 'arealotacres_coef', 'bathcount_coef',
 'lakebuff3k_coef', 'bedroomscount_coef', 'roomscount_coef',
 'storiescount_coef']
varlabel = ['Year built', 'Area lot acres', 'Bathrooms', 'Within 3km of a lake',
            'Bedrooms', 'Rooms', 'Stories']
for i in range(len(varname)):
    coefhistmap(cbsa,
                varname[i],
                'Hedonic coefficient: ' + varlabel[i],
                varlabel[i],
                varname[i] + 'hist_map',
                'PuOr')
    tempvar = varname[i].replace("_coef", "_pval")
    coefhistmap(cbsa[cbsa[tempvar]<0.1],
                varname[i],
                'Hedonic coefficient: ' + varlabel[i] + ' pval < 0.1',
                varlabel[i],
                varname[i] + 'hist_map_pval',
                'PuOr')

# Multiplot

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


# archive code

# Map

#def coefmap(data, coefname, title, savename, cmap):
    # maps and save a coefficient from cbsa dataframe
#    base = us.boundary.plot(facecolor="none", edgecolor="black", linewidth=0.3)

#    data.plot(ax=base, column=coefname, cmap=cmap, legend=True)

    # Save the figure
        # Add a title
#    base.set_title(title)
#    lake.plot(ax = base, color='blue')
#    plt.savefig("Z:/ek559/nys_algal_bloom/NYS algal bloom/plots" + "/" + savename + ".png")

def coefmap(data, coefname, title, savename, cmap_name):
    # Define the colormap
    cmap = plt.get_cmap(cmap_name)

    # Extract all colors from the colormap
    cmaplist = [cmap(i) for i in range(cmap.N)]

    # Create the new colormap
    cmap = cmap.from_list('Custom cmap', cmaplist, cmap.N)

    base = us.boundary.plot(facecolor="none", edgecolor="black", linewidth=0.3)

    if np.max(data[coefname])>0 and np.min(data[coefname])<0:
        # Define the bins and normalize, forcing 0 to be part of the colorbar
        norm = TwoSlopeNorm(vmin=np.min(data[coefname]),
                                vcenter=0,
                                vmax=np.max(data[coefname]))
        
        # Plot the data
        data.plot(ax=base, column=coefname, cmap=cmap, legend=True, norm=norm)
    else:
        data.plot(ax=base, column=coefname, cmap='Reds', legend=True)

    # Add a title
    base.set_title(title)

    # Plot the lake
    lake.plot(ax=base, color='blue')

    # Save the figure
    plt.savefig("Z:/ek559/nys_algal_bloom/NYS algal bloom/plots" + "/" + savename + ".png")
    plt.close()