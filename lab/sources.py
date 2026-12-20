"""Adapters for independently reviewed, normalized exports. No guessed source columns."""
import pandas as pd
import numpy as np
from .data import utc,cache
from pathlib import Path
import json

def fetch_manifest(file):
    spec=json.loads(Path(file).read_text())
    for name,url in spec.items():
        if Path(name).name!=name or not name.isascii() or not name.replace('.','').replace('_','').isalnum():
            raise ValueError(name)
        data=cache(url)
        dest=Path('data/raw')/name
        if dest.exists() and dest.read_bytes()!=data: raise ValueError('Refusing to overwrite a different version')
        dest.write_bytes(data)

def map_requests(frame,dictionary):
    keys=['complaint_type','descriptor']
    if dictionary.duplicated(keys).any(): raise ValueError('Duplicate categories')
    joined=frame.merge(dictionary[keys+['flood']],how='left',on=keys,validate='many_to_one')
    if not joined.flood.isin([0,1]).all(): raise ValueError('Unreviewed categories')
    return joined

def context(points,tract_file=None,resolution=None):
    if resolution is not None:
        import h3
        return [h3.latlng_to_cell(a,b,resolution) for a,b in zip(points.lat,points.lon)]
    import geopandas as gp
    tracts=gp.read_file(tract_file).to_crs(4326)
    pts=gp.GeoDataFrame(points.copy(),geometry=gp.points_from_xy(points.lon,points.lat),crs=4326)
    result=gp.sjoin(pts,tracts[['area','geometry']],how='left',predicate='within')
    if len(result)!=len(points) or result.area.isna().any(): raise ValueError('Boundary, missing or ambiguous tract')
    return result.area.to_list()

def sample_static(points,path):
    import rasterio
    from rasterio.warp import transform
    with rasterio.open(path) as src:
        x,y=transform('EPSG:4326',src.crs,points.lon.to_list(),points.lat.to_list())
        vals=np.ma.array(list(src.sample(zip(x,y),indexes=1,masked=True)))
        if np.ma.getmaskarray(vals).any() or not np.isfinite(vals).all(): raise ValueError('Missing raster support')
        return vals[:,0].astype(float)

def history(pre,storms,areas):
    """Smoothed relative activity index. Not an identified incident reporting probability.
    pre contains independent historical, nonoverlapping, matched-duration comparison windows.
    """
    pre=pre.copy()
    pre['end']=utc(pre.end)
    rows=[]
    for w in storms.itertuples():
        past=pre[pre.end<utc([w.start])[0]]
        means=past.groupby('area').other.mean()
        if means.empty or (means<0).any(): raise ValueError('No valid comparison history')
        for area in areas:
            expected=means.loc[area]
            rows.append(dict(area=area,storm=w.storm,expected=expected,asof=past.end.max(),
                             base=(1+expected)/(2+expected+means.mean())))
    return pd.DataFrame(rows)
