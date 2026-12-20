import json, sys
sys.path.insert(0, '.')
import numpy as np, pandas as pd
from shapely.geometry import shape, mapping
from lab.ingest import requests
D='reports/generated/threshold-4in/DEVELOPMENT/pilot/'
t=pd.read_csv(D+'sensor_storm_table.csv'); pr=pd.read_csv(D+'predictions.csv')
t=t.merge(pr,on=['storm','sensor_id'],how='left')
cat=pd.read_csv('data/interim/storms.csv',parse_dates=['start','end'])
storms=[]
for st,g in t.groupby('storm'):
    if g.flood_4in.sum()==0: continue
    s=cat[cat.storm==st].iloc[0]
    req=requests(s.start, s.end+pd.Timedelta(hours=24))
    r=req[(~req.duplicate)&(~req.no_location)&req.street&(~req.boundary_ambiguous)]
    quiet=g[(g.street_311_500m==0)&g.determinable&g.p_env.notna()].sort_values(['p_env','sensor_id'],ascending=[False,True])
    rank={sid:i+1 for i,sid in enumerate(quiet.sensor_id.head(10))}
    sens=[]
    for x in g.itertuples():
        st_=('silent' if x.silent_flood else 'reported' if x.flood_4in else 'dry' if x.status=='dry_confirmed' else 'unknown')
        sens.append([round(x.latitude,5),round(x.longitude,5),x.sensor_name,st_,round(x.max_depth_mm/25.4,1),int(x.street_311_500m),round(x.radar_total_mm,1) if pd.notna(x.radar_total_mm) else None, rank.get(x.sensor_id,0)])
    local=s.start.tz_convert('America/New_York')
    storms.append(dict(id=st,date=local.strftime('%b %-d, %Y'),hours=int((s.end-s.start).total_seconds()//3600),peak=float(s.peak_mm_h),
        sensors=sens, reports=[[round(a,4),round(b,4)] for a,b in zip(r.lat,r.lon)]))
storms.sort(key=lambda d:d['id'])
gj=json.load(open('data/raw/boroughs.geojson'))
polys=[]
for f in gj['features']:
    g=shape(f['geometry']).simplify(0.0008,preserve_topology=True)
    geoms=getattr(g,'geoms',[g])
    for p in geoms:
        if p.area<2e-6: continue
        polys.append([[round(x,4),round(y,4)] for x,y in p.exterior.coords])
json.dump(dict(storms=storms,boroughs=polys),open('site/data.json','w'),separators=(',',':'))
import os; print(len(storms),'storms', os.path.getsize('site/data.json')//1024,'KB', sum(len(s['reports']) for s in storms),'reports')
print([ (s['id'], sum(1 for x in s['sensors'] if x[3]=='silent'), sum(1 for x in s['sensors'] if x[7] and x[3]=='silent')) for s in storms])
