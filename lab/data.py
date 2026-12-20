"""All field names below describe our canonical interchange format."""
from pathlib import Path
import hashlib,json,urllib.request,urllib.parse,time
import numpy as np
import pandas as pd
from scipy.special import expit

IDS={'requests':'erm2-nwe9','sites':'kb2e-tjy3','events':'aq7i-eu5q'}

def validate_payload(b):
    if not b.strip() or b.lstrip().lower().startswith((b'<!doctype html',b'<html',b'<?xml')):
        raise ValueError('Provider returned an empty response or markup. Do not interpret as missing observations.')
    return b

def cache(url,folder='data/raw'):
    if not url.startswith('https://'): raise ValueError('HTTPS only')
    p=Path(folder)/hashlib.sha256(url.encode()).hexdigest()
    p.parent.mkdir(exist_ok=True,parents=True)
    meta=p.with_suffix('.json')
    if meta.exists():
        b=p.read_bytes()
        if hashlib.sha256(b).hexdigest()!=json.loads(meta.read_text())['sha256']:
            raise ValueError('cache checksum changed')
        return validate_payload(b)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url,timeout=90) as response:
                b=response.read()
            break
        except OSError:
            if attempt==3: raise
            time.sleep(2**attempt)
    validate_payload(b)
    tmp=p.with_suffix('.part')
    tmp.write_bytes(b)
    tmp.replace(p)
    meta.write_text(json.dumps(dict(url=url,sha256=hashlib.sha256(b).hexdigest(),
                                   fetched_utc=pd.Timestamp.now('UTC').isoformat())))
    return b

def acquire(start,end):
    # Dates are source-local calendar boundaries, never silently interpreted as UTC.
    start,end=[pd.Timestamp(x).date().isoformat() for x in (start,end)]
    if not 0<(pd.Timestamp(end)-pd.Timestamp(start)).days<=7:
        raise ValueError('Use one to seven days per batch, exclusive end')
    out=Path('data/interim')/(start+'_'+end)
    out.mkdir(parents=True,exist_ok=True)
    for name,i in IDS.items():
        schema=json.loads(cache('https://data.cityofnewyork.us/api/views/'+i))
        (out/(name+'.json')).write_text(json.dumps(schema,indent=2))
        fields={x['fieldName'] for x in schema['columns']}
        if name!='requests':
            b=cache(f'https://data.cityofnewyork.us/api/views/{i}/rows.csv?accessType=DOWNLOAD')
            if b.lstrip().startswith((b'<',b'{')): raise ValueError('CSV expected')
            (out/(name+'.csv')).write_bytes(b)
            continue
        keys='unique_key,created_date,complaint_type,descriptor,latitude,longitude'
        if not set(keys.split(','))<=fields: raise ValueError('Review changed 311 schema')
        rows=[]
        while True:
            query={'$where':f"created_date >= '{start}T00:00:00' AND created_date < '{end}T00:00:00'",
                   '$order':'created_date,unique_key','$select':keys,'$limit':5000,'$offset':len(rows)}
            page=json.loads(cache(f'https://data.cityofnewyork.us/resource/{i}.json?'+urllib.parse.urlencode(query)))
            if not isinstance(page,list): raise ValueError('Unexpected response')
            rows.extend(page)
            if len(page)<5000: break
        if not rows: raise ValueError('No 311 data, cannot infer zero')
        df=pd.DataFrame(rows).reindex(columns=keys.split(','))
        if df.unique_key.isna().any() or df.unique_key.duplicated().any(): raise ValueError('Bad request IDs')
        df.to_csv(out/'all311.csv',index=False)
        df.groupby(['complaint_type','descriptor'],dropna=False).size().to_csv(out/'review_pairs.csv')
    return out

def utc(x):
    stamps=[pd.Timestamp(v) for v in x]
    if any(t.tzinfo is None for t in stamps): raise ValueError('Explicit UTC offset required')
    return pd.to_datetime(stamps,utc=True)

def catalogue(hourly,threshold=15,gap=12):
    # Proposed screening definition. Each row is an hourly accumulation starting at time.
    h=hourly.copy()
    h['time']=utc(h.time)
    h=h.sort_values('time')
    if not h.time.diff().dropna().eq(pd.to_timedelta(1,unit='h')).all() or not np.isfinite(h.mm).all() or (h.mm<0).any():
        raise ValueError('Incomplete or invalid hourly series')
    wet=h[h.mm>0]
    windows=[]
    for _,g in wet.groupby(wet.time.diff().gt(pd.to_timedelta(gap,unit='h')).cumsum()):
        a,b=g.time.min(),g.time.max()+pd.to_timedelta(1,unit='h')
        if g.mm.max()>=threshold and a>=h.time.min()+pd.to_timedelta(gap,unit='h') and b<=h.time.max()-pd.to_timedelta(gap-1,unit='h'):
            windows.append((a,b,g.mm.sum()))
    return pd.DataFrame(windows,columns=['start','end','mm'])

def build(folder):
    """Join reviewed UTC, millimetre inputs. Inputs are never inferred from event summaries."""
    def read(name):
        return pd.read_csv(Path(folder)/(name+'.csv'),dtype={'site':str,'area':str,'block':str,'storm':str})
    sites,obs,rain,req,windows,history=map(read,['sites','minute','rain','requests','storms','history'])
    for table in [obs,req]: table['time']=utc(table.time)
    for k in ['start','end']: windows[k]=utc(windows[k])
    history['asof']=utc(history['asof'])
    if sites.site.duplicated().any() or windows.storm.duplicated().any() or req.id.duplicated().any():
        raise ValueError('Duplicate identifiers')
    if req.area.isna().any() or not req.flood.isin([0,1]).all(): raise ValueError('Review request geography and categories')
    if obs.duplicated(['site','time']).any(): raise ValueError('Duplicate minutes')
    if not windows.start.is_monotonic_increasing or (windows.start < windows.end.shift()).any():
        raise ValueError('Overlapping or unordered windows')
    rows=[]
    for w in windows.itertuples():
        if w.end<=w.start or w.start.floor('min')!=w.start or w.end.floor('min')!=w.end:
            raise ValueError('Bad window')
        ticks=pd.date_range(w.start,w.end,freq='min',inclusive='left')
        if w.requests_complete!=1: raise ValueError('Unknown 311 coverage')
        q=req[(req.time>=w.start)&(req.time<w.end)]
        measurements=obs[(obs.time>=w.start)&(obs.time<w.end)]
        for s in sites.itertuples():
            o=measurements[measurements.site==s.site].set_index('time').reindex(ticks)
            valid=(o.online==1)&(o.qc==1)&np.isfinite(o.depth_mm)&(o.depth_mm>=0)
            status='complete' if valid.all() else ('offline' if (o.online==0).any() else 'unknown')
            area=q[q.area==s.area]
            h=history[(history.area==s.area)&(history.storm==w.storm)]
            if len(h)!=1 or h['asof'].iloc[0]>=w.start: raise ValueError('Historical leakage or missing history')
            mm=rain[(rain.storm==w.storm)&(rain.site==s.site)].rain_mm.item()
            rows.append(dict(storm=w.storm,start=w.start.isoformat(),site=s.site,block=s.block,
                lat=s.lat,lon=s.lon,elevation=s.elevation,impervious=s.impervious,group=s.group,
                rain=mm,expected=h.expected.item(),base=h.base.item(),reports=int(area.flood.sum()),
                other=int((area.flood==0).sum()),status=status,depth=o.depth_mm.max() if valid.all() else np.nan))
    return pd.DataFrame(rows)

def synthetic(seed=20261219):
    rng=np.random.default_rng(seed)
    n=48
    i=np.arange(n)
    z=rng.uniform(0,20,n)
    imp=rng.uniform(.2,1,n)
    base=rng.uniform(.1,.8,n)
    frames=[]
    for j in range(22):
        rain=rng.uniform(17,55)+rng.normal(0,4,n)
        depth=np.maximum(0,2*rain-3*z+60*imp+rng.normal(0,38,n))
        disruption=rng.uniform(.15,1,n)
        exp=rng.uniform(4,25,n)
        frames.append(pd.DataFrame(dict(storm=f'S{j:02}',start=(pd.Timestamp('2020-01-01',tz='UTC')+pd.to_timedelta(10*j,unit='D')).isoformat(),
            site=['L%02d'%v for v in i],lat=40.61+i//8*.035,lon=-74.07+i%8*.035,
            block=i//8,group=np.where(i%2,'A','B'),elevation=z,impervious=imp,rain=rain,
            reports=rng.poisson((.05+3*expit((depth-100)/12))*base*disruption),
            other=rng.poisson(exp*disruption),expected=exp,base=base,
            status=np.where(rng.random(n)<.04,'unknown','complete'),depth=depth)))
    d=pd.concat(frames,ignore_index=True)
    d.loc[d.status!='complete','depth']=np.nan
    return d
