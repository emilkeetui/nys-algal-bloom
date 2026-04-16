def makebuffs(lakedata,buffs,outdir,geoextent):
    ### buffs is a list of buffers in meters
    ### geoextent is a string that will be put at the end of the final file denoting the geographic extent of the data
    ### outdir is the directory for the output files
    ### lakedata is the location of the lake file in shp format
    
    buffs.sort(reverse=True)
    
    from qgis import processing
    import os
    
    #make parent folder for output

    if not os.path.exists(outdir):
        os.mkdir(outdir)
        print(f"Directory '{outdir}' created successfully.")
    else:
        print(f"Directory '{outdir}' already exists.")
    
    # make output folder for final data set
    
    finaloutfolder = outdir + "/buffout"

    if not os.path.exists(finaloutfolder):
        os.mkdir(finaloutfolder)
        print(f"Directory '{finaloutfolder}' created successfully.")
    else:
        print(f"Directory '{finaloutfolder}' already exists.")
  
    # load lake layer (shp)
    print("Loading lake layer...")
    path_to_lake_layer = lakedata

    lakelayer = iface.addVectorLayer(path_to_lake_layer, 'lake_layer', 'ogr' )
    print("Success.") 
    
    # make buffs
    print("Making buffs...")
    buffdir = []
    for b in buffs:
        print(b, "buffs...")
        filename = finaloutfolder +"/lakebuff"
        distname = str(b) + 'm'
        filename = filename + distname
        filename = filename + 'buff'
        filename = filename + geoextent + '.shp'
    
        buffdir = buffdir + [filename]
    
        processing.runAndLoadResults("native:buffer",{
                                    'INPUT':lakedata,
                                    'DISTANCE':b,
                                    'SEGMENTS': 5,
                                    'END_CAP_STYLE': 0,
                                    'JOIN_STYLE': 0,
                                    'MITER_LIMIT': 2,
                                    'OUTPUT': filename
                                    })
    print("Success.")
    
makebuffs('//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes/lake_meris.shp',
                    [10000,5000,1000,500,100,20,0],
                    "//rschfs1x/userRS/a-e/ek559_RS/Documents/nys_algal_bloom/NYS algal bloom/MERIS_OLCI_Lakes",
                    "us")