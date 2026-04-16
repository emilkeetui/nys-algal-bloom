# this code is from line 158 to line 190 of rec_dd_merge

        # Has distance to POI been merged already?
        if {'cbgcentmeters2poicent'}.issubset(tempcbsa.columns):
            continue
        else:
            dist2poi = pd.read_parquet(distpath + '/' + 'cbgdist2poi_' + cbsa[15:20] + ".parquet")
            dist2poi = dist2poi[['geoid10', 'placekey', 'cbgcentmeters2poicent']]
            dist2poi = dist2poi.rename(columns={'geoid10': 'visitor_home_cbg'})
            tempcbsa = tempcbsa.merge(dist2poi, how = 'left',  on = ['visitor_home_cbg','placekey'])
            tempcbsa['cbgtime2poimin'] = tempcbsa['cbgcentmeters2poicent']/1609.344
        
        # income
        if {'cbgmedinc2019adj'}.issubset(tempcbsa.columns):
            continue
        else:
            tempcbsa = tempcbsa.merge(cbginc, how = 'left',  on = ['visitor_home_cbg'])  

        # gas
        if {'regular'}.issubset(tempcbsa.columns):
            continue
        else:
            tempcbsa = tempcbsa.merge(gasprice, how = 'left', on = ['year','mon','region'])
        
        #tc = 2*gas*dist + 2 * (1/3) * wage (hourly) * time (hours)
        if {'tc'}.issubset(tempcbsa.columns):
            print('tc already calculated')
        else:
            print('calculating cost')
            tempcbsa['tc_regular'] = 2*tempcbsa['regular']*(tempcbsa['cbgcentmeters2poicent']/1609.344) + 2*(1/3)*(tempcbsa['cbgmedinc2019adj']/2080)*(tempcbsa['cbgtime2poimin']/60)
            tempcbsa['tc_regular'] = tempcbsa['tc_regular'].astype('float32')

        # visitor share (replace 0 visits with 0.00001)
        tempcbsa['cgb_visitor_count'] = tempcbsa['cgb_visitor_count'].replace(np.nan, 0.00001)
        tempcbsa['cgb_visitor_count'] = tempcbsa['cgb_visitor_count'].astype('float32') 
        tempcbsa['visitor_share'] = tempcbsa['cgb_visitor_count']/tempcbsa['number_devices_residing']
        tempcbsa['visitor_share'] = tempcbsa['visitor_share'].astype('float32')