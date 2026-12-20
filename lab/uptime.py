"""Sensor uptime from the public FieldKit API behind the FloodNet dashboard.

The dashboard (dataviz.floodnet.nyc) is served by api.fieldkit.org. For each station it
returns 10-minute depth buckets in inches, including dry readings of 0. A bucket with a
reading proves the sensor was reporting; a missing bucket means no data reached the server.

Fetching is deliberately slow (one request at a time, a pause between requests) and
cached, so the full history is pulled once. Readings are used only to decide whether a
sensor was online and dry; the FloodNet event table stays the source of flood depths.
"""
import hashlib
import json
import time
import urllib.parse

import numpy as np
import pandas as pd

from .ingest import RAW, _get
from .source_units import inches_to_mm

API = 'https://api.fieldkit.org'
PROJECT = 174          # FloodNet project id on FieldKit
DEPTH_SENSOR = 44      # wh.floodnet.depth
BUCKET_MIN = 10
PAUSE_S = 2.0
BATCH = 25


def stations(refresh=False):
    path = RAW / 'fieldkit/stations.json'
    if refresh or not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(_get(f'{API}/projects/{PROJECT}/stations'))
    rows = []
    for x in json.loads(path.read_text())['stations']:
        mods = [m['hardwareIdBase64'] for c in x['configurations']['all'] for m in c['modules']
                if m['name'] == 'wh.floodnet']
        lon, lat = x['location']['precise']
        rows.append(dict(fk_id=x['id'], fk_name=x['name'].strip(), module=mods[0] if mods else None,
                         lat=lat, lon=lon))
    return pd.DataFrame(rows)


def match(sensors, fk, max_m=50):
    """Open Data sensor -> FieldKit station by location (<= max_m), name as tie-break."""
    from .pilot import haversine
    d = haversine(sensors.latitude.to_numpy(), sensors.longitude.to_numpy(),
                  fk.lat.to_numpy(), fk.lon.to_numpy())
    out = []
    for i, s in enumerate(sensors.itertuples()):
        near = np.where(d[i] <= max_m)[0]
        if len(near) == 0:
            out.append((s.sensor_id, None, None, np.nan))
            continue
        same = [j for j in near if fk.fk_name.iloc[j] == str(s.sensor_name).strip()]
        j = same[0] if same else near[np.argmin(d[i][near])]
        out.append((s.sensor_id, int(fk.fk_id.iloc[j]), fk.module.iloc[j], float(d[i][j])))
    return pd.DataFrame(out, columns=['sensor_id', 'fk_id', 'module', 'match_m'])


def readings(fk_ids, modules, start, end):
    """10-minute buckets for a batch of stations over [start, end). Cached per batch."""
    key = f"{start:%Y%m%dT%H}_{end:%Y%m%dT%H}_{'-'.join(map(str, fk_ids))}"
    path = RAW / 'fieldkit/data' / (hashlib.sha256(key.encode()).hexdigest()[:20] + '.json')
    if path.exists():
        cached = json.loads(path.read_text())
        if cached.get('key') == key:
            return pd.DataFrame(cached['data']), cached['bucket_s']
    sens = ','.join(f'{m},{DEPTH_SENSOR}' for m in modules)
    q = dict(stations=','.join(map(str, fk_ids)), start=int(start.timestamp() * 1000),
             end=int(end.timestamp() * 1000), resolution=5000)
    url = f'{API}/sensors/data?' + urllib.parse.urlencode(q) + '&sensors=' + urllib.parse.quote(sens, safe=',')
    body = json.loads(_get(url))
    time.sleep(PAUSE_S)
    bucket_s = int(body['bucketSize'])
    path.parent.mkdir(parents=True, exist_ok=True)
    data = [dict(fk_id=r['stationId'], time=r['time'], max_in=r['max']) for r in body['data']]
    path.write_text(json.dumps(dict(key=key, url=url, bucket_s=bucket_s, data=data)))
    return pd.DataFrame(data), bucket_s


def coverage(table, cat, sensors, lag_h=6):
    """Add uptime columns to the sensor-storm table (development storms only)."""
    fk = stations()
    m = match(sensors, fk)
    t = table.merge(m, on='sensor_id', how='left')
    cols = []
    for storm, g in t.groupby('storm', sort=False):
        st = cat[cat.storm == storm].iloc[0]
        start, end = st.start, st.end + pd.to_timedelta(lag_h, unit='h')
        g = g[g.fk_id.notna()]
        ids, mods = g.fk_id.astype(int).tolist(), g.module.tolist()
        got = [readings(ids[i:i + BATCH], mods[i:i + BATCH], start, end)
               for i in range(0, len(ids), BATCH)]
        frames = [f for f, _ in got]
        bucket_s = got[0][1] if got else BUCKET_MIN * 60
        # Uptime = share of 10-minute windows with at least one reading, whatever the
        # bucket size the API chose (sensors do not report every single minute).
        expected = int((end - start).total_seconds() // (BUCKET_MIN * 60))
        r = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=['fk_id', 'time', 'max_in'])
        r['window'] = (pd.to_numeric(r.time) // (BUCKET_MIN * 60 * 1000)).astype('int64') if len(r) else []
        agg = r.groupby('fk_id').agg(buckets=('window', 'nunique'), fk_max_in=('max_in', 'max'))
        for fid in ids:
            b = agg.buckets.get(fid, 0)
            mx = agg.fk_max_in.get(fid, np.nan)
            cols.append(dict(storm=storm, fk_id=fid, buckets=int(b), expected_buckets=expected, bucket_s=bucket_s,
                             uptime=min(b / expected, 1.0) if expected else np.nan,
                             fk_max_mm=inches_to_mm(round(mx, 4)) if pd.notna(mx) and mx >= 0 else np.nan))
    up = pd.DataFrame(cols)
    t = t.merge(up, on=['storm', 'fk_id'], how='left')
    t['uptime'] = t.uptime.fillna(0.0)
    return t
