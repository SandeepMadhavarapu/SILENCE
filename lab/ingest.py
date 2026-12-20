"""Real-data acquisition and normalization for the descriptive pilot.

Sources (all public, no API key):
  FloodNet flood events        NYC Open Data aq7i-eu5q  (times documented GMT, depths in inches)
  FloodNet sensor deployments  NYC Open Data kb2e-tjy3
  NYC 311 service requests     NYC Open Data erm2-nwe9  (created_date = America/New_York wall clock)
  Hourly rainfall              Iowa Environmental Mesonet ASOS archive, stations NYC, LGA, JFK

Every download is cached under data/raw with a JSON manifest (url, sha256, rows, fetched_utc).
Nothing here assigns dry labels: FloodNet publishes floods only, not sensor uptime.
"""
import argparse
import hashlib
import http.client
import io
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

from .source_units import inches_to_mm, request_interval

RAW = Path('data/raw')
INTERIM = Path('data/interim')
OPEN_DATA = 'https://data.cityofnewyork.us/resource/'
IEM = 'https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py'
STATIONS = ('NYC', 'LGA', 'JFK')
STUDY_START = '2020-10-01'

# Proposed 311 categories. Reviewed by the researcher before any inference (see
# configs/complaint_dictionary.csv). "street" = primary, "broad" = sensitivity.
STREET = ('Street Flooding (SJ)', 'Flooding on Street', 'Highway Flooding (SH)', 'Flooding on Highway')
BROAD = STREET + ('Catch Basin Clogged/Flooding (Use Comments) (SC)', 'Catch Basin Clogged')


def _get(url, attempts=4):
    for i in range(attempts):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                body = r.read()
            if body.lstrip()[:15].lower().startswith((b'<!doctype', b'<html')):
                raise OSError('HTML error page instead of data')
            return body
        except (OSError, http.client.HTTPException):
            if i == attempts - 1:
                raise
            time.sleep(2 ** i)


def _save(df, path, url):
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    meta = dict(url=url, rows=len(df), sha256=digest,
                fetched_utc=pd.Timestamp.now('UTC').isoformat())
    path.with_suffix('.manifest.json').write_text(json.dumps(meta, indent=2))
    return df


def _socrata(dataset, params, page=50000):
    rows, offset = [], 0
    while True:
        q = dict(params, **{'$limit': page, '$offset': offset})
        url = OPEN_DATA + dataset + '.csv?' + urllib.parse.urlencode(q)
        part = pd.read_csv(io.BytesIO(_get(url)), dtype=str)
        rows.append(part)
        if len(part) < page:
            break
        offset += page
    return pd.concat(rows, ignore_index=True), OPEN_DATA + dataset


# ---------------------------------------------------------------- FloodNet
def floodnet(refresh=False):
    ev, se = RAW / 'floodnet/events.csv', RAW / 'floodnet/sensors.csv'
    if refresh or not ev.exists():
        df, url = _socrata('aq7i-eu5q', {'$select': 'sensor_id,sensor_name,flood_start_time,flood_end_time,'
                                         'max_depth_inches,duration_mins,duration_above_4_inches_mins',
                                         '$order': 'flood_start_time,sensor_id'})
        _save(df, ev, url)
    if refresh or not se.exists():
        df, url = _socrata('kb2e-tjy3', {'$select': 'sensor_id,sensor_name,date_installed,date_removed,'
                                         'tidally_influenced,borough,census_tract,nta,latitude,longitude,'
                                         'lowest_point_height_delta_inches', '$order': 'sensor_id'})
        _save(df, se, url)
    return normalize_floodnet(pd.read_csv(ev, dtype=str), pd.read_csv(se, dtype=str))


def normalize_floodnet(events, sensors):
    e = events.copy()
    e['start'] = pd.to_datetime(e.flood_start_time).dt.tz_localize('UTC')  # documented GMT
    e['end'] = pd.to_datetime(e.flood_end_time).dt.tz_localize('UTC')
    e['max_depth_mm'] = [inches_to_mm(v) for v in e.max_depth_inches]
    if (e.end < e.start).any():
        raise ValueError('Reversed FloodNet event interval')
    s = sensors.copy()
    if s.sensor_id.duplicated().any():
        raise ValueError('Duplicate FloodNet sensor ids')
    s['installed'] = pd.to_datetime(s.date_installed).dt.tz_localize('UTC')
    s['removed'] = pd.to_datetime(s.date_removed).dt.tz_localize('UTC')
    s['tidal'] = s.tidally_influenced.str.lower().isin(['yes', 'true', 'y', '1'])
    for c in ['latitude', 'longitude']:
        s[c] = s[c].astype(float)
    unknown = set(e.sensor_id) - set(s.sensor_id)
    e['known_sensor'] = ~e.sensor_id.isin(unknown)
    return e[['sensor_id', 'start', 'end', 'max_depth_mm', 'known_sensor']], \
        s[['sensor_id', 'sensor_name', 'installed', 'removed', 'tidal', 'borough', 'census_tract',
           'latitude', 'longitude']]


# ---------------------------------------------------------------- Rainfall
def rain(end, refresh=False):
    path = RAW / 'rain/asos_hourly.csv'
    if refresh or not path.exists():
        if end is None:
            raise ValueError('No cached rainfall; pass an end date')
        parts = []
        s, e = pd.Timestamp(STUDY_START), pd.Timestamp(end)
        for year in range(s.year, e.year + 1):
            a, b = max(s, pd.Timestamp(f'{year}-01-01')), min(e, pd.Timestamp(f'{year}-12-31'))
            for x in STATIONS:  # one station-year per call keeps responses small
                q = [('data', 'p01i'), ('tz', 'Etc/UTC'), ('format', 'onlycomma'),
                     ('report_type', '3'), ('missing', 'M'), ('trace', '0.0001'), ('station', x),
                     ('year1', a.year), ('month1', a.month), ('day1', a.day),
                     ('year2', b.year), ('month2', b.month), ('day2', b.day)]
                parts.append(pd.read_csv(io.BytesIO(_get(IEM + '?' + urllib.parse.urlencode(q))), dtype=str))
        _save(pd.concat(parts, ignore_index=True), path, IEM)
    return hourly(pd.read_csv(path, dtype=str))


def hourly(raw):
    """Routine METARs report p01i = inches in the hour ending at the report time."""
    d = raw.copy()
    d['valid'] = pd.to_datetime(d.valid).dt.tz_localize('UTC')
    d['mm'] = pd.to_numeric(d.p01i, errors='coerce') * 25.4
    d['hour'] = d.valid.dt.ceil('h') - pd.to_timedelta(1, unit='h')  # hour starting time
    st = d.dropna(subset=['mm']).groupby(['hour', 'station']).mm.max().unstack()
    idx = pd.date_range(st.index.min(), st.index.max(), freq='h', tz='UTC')
    st = st.reindex(idx)
    out = pd.DataFrame({'time': idx, 'mm': st.max(axis=1).to_numpy(),
                        'stations': st.notna().sum(axis=1).to_numpy()})
    for x in STATIONS:
        out[x] = st[x].to_numpy() if x in st else np.nan
    return out


def storms(h, threshold=15.0, gap=12):
    """Storm = wet spell (separated by >= gap dry hours) whose wettest hour at the
    wettest of the three stations reaches threshold mm. Missing reference hours are
    treated as dry and counted in the output so the choice is visible."""
    h = h.sort_values('time').reset_index(drop=True)
    mm = h.mm.fillna(0)
    wet = h[mm > 0.2].copy()  # ignore trace-only hours
    spell = wet.time.diff().gt(pd.to_timedelta(gap, unit='h')).cumsum()
    rows = []
    for _, g in wet.groupby(spell):
        peak = g.mm.max()
        if peak >= threshold:
            start, end = g.time.min(), g.time.max() + pd.to_timedelta(1, unit='h')
            span = h[(h.time >= start) & (h.time < end)]
            rows.append(dict(start=start, end=end, peak_mm_h=round(peak, 1),
                             total_mm=round(span.mm.fillna(0).sum(), 1),
                             missing_hours=int(span.mm.isna().sum())))
    out = pd.DataFrame(rows)
    out.insert(0, 'storm', [f"S{t:%Y%m%d}" for t in out.start])
    if out.storm.duplicated().any():
        out['storm'] = out.storm + np.where(out.storm.duplicated(keep=False),
                                            '_' + out.start.dt.strftime('%H'), '')
    return out


# ---------------------------------------------------------------- 311
def requests(start_utc, end_utc, refresh=False):
    """Flood-related 311 requests (BROAD set) for one window, normalized to UTC
    and de-duplicated across NYC311's two parallel category taxonomies."""
    def local(t):
        return t.tz_convert('America/New_York').tz_localize(None)

    # pad one hour each side so DST-ambiguous stamps are fetched, then filter in UTC
    a = (local(start_utc) - pd.to_timedelta(1, unit='h')).strftime('%Y-%m-%dT%H:%M:%S')
    b = (local(end_utc) + pd.to_timedelta(1, unit='h')).strftime('%Y-%m-%dT%H:%M:%S')
    path = RAW / f"311/{start_utc:%Y%m%dT%H}_{end_utc:%Y%m%dT%H}.csv"
    if refresh or not path.exists():
        cats = ','.join("'" + c.replace("'", "''") + "'" for c in BROAD)
        df, url = _socrata('erm2-nwe9', {
            '$select': 'unique_key,created_date,complaint_type,descriptor,latitude,longitude,open_data_channel_type',
            '$where': f"created_date >= '{a}' AND created_date < '{b}' AND descriptor in ({cats})",
            '$order': 'created_date,unique_key'})
        _save(df, path, url)
    return normalize_requests(pd.read_csv(path, dtype=str), start_utc, end_utc)


def normalize_requests(df, start_utc, end_utc, tolerance_min=15):
    d = df.copy()
    if d.empty:
        return d.assign(time=pd.Series(dtype='datetime64[ns, UTC]'), street=False, duplicate=False)
    iv = [request_interval(v[:19]) for v in d.created_date]
    d['early'] = pd.to_datetime([x[0] for x in iv], utc=True)
    d['late'] = pd.to_datetime([x[1] for x in iv], utc=True)
    d['ambiguous'] = [x[2] for x in iv]
    d['time'] = d.early
    d['street'] = d.descriptor.isin(STREET)
    d['lat'] = pd.to_numeric(d.latitude, errors='coerce')
    d['lon'] = pd.to_numeric(d.longitude, errors='coerce')
    d['no_location'] = d.lat.isna() | d.lon.isna()
    # NYC311 publishes many requests twice: legacy "Sewer | Street Flooding (SJ)" and new
    # "Sewer Maintenance | Flooding on Street", with different unique_keys, identical
    # coordinates and timestamps a few minutes apart. Keep the earliest of each cluster.
    d = d.sort_values(['time', 'unique_key']).reset_index(drop=True)
    d['loc'] = d.lat.round(5).astype(str) + ',' + d.lon.round(5).astype(str)
    d['duplicate'] = False
    family = np.where(d.descriptor.str.contains('Catch Basin'), 'basin', 'flood')
    d['family'] = family
    tol = pd.to_timedelta(tolerance_min, unit='min')
    for _, g in d[~d.no_location].groupby(['loc', 'family']):
        last = None
        for i, t in zip(g.index, g.time, strict=True):
            if last is not None and t - last <= tol:
                d.loc[i, 'duplicate'] = True
            else:
                last = t
    inside = (d.time >= start_utc) & (d.time < end_utc)
    early_in = (d.early >= start_utc) & (d.early < end_utc)
    late_in = (d.late >= start_utc) & (d.late < end_utc)
    straddle = d.ambiguous & (early_in != late_in)
    d['boundary_ambiguous'] = straddle
    return d[inside | straddle].drop(columns=['loc'])


def main():
    p = argparse.ArgumentParser(description='Download and normalize real pilot inputs')
    p.add_argument('--end', default=pd.Timestamp.now('UTC').strftime('%Y-%m-%d'))
    p.add_argument('--refresh', action='store_true')
    a = p.parse_args()
    ev, se = floodnet(a.refresh)
    h = rain(a.end, a.refresh)
    cat = storms(h)
    INTERIM.mkdir(parents=True, exist_ok=True)
    cat.to_csv(INTERIM / 'storms.csv', index=False)
    print(f'FloodNet events {len(ev)}, sensors {len(se)}, hourly rows {len(h)}, storms {len(cat)}')


if __name__ == '__main__':
    main()
