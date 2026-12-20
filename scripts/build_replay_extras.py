"""Adds radius counts, a per-storm overview and the Woodhull Ave case study to site/data.json."""
import glob, json, sys
sys.path.insert(0, '.')
import numpy as np, pandas as pd
from lab import radar
from lab.ingest import requests
D = 'reports/generated/threshold-4in/DEVELOPMENT/pilot/'
t = pd.read_csv(D + 'sensor_storm_table.csv')
cat = pd.read_csv('data/interim/storms.csv', parse_dates=['start', 'end'])
data = json.load(open('site/data.json'))
for S in data['storms']:
    g = t[t.storm == S['id']]
    assert len(g) == len(S['sensors'])
    for s, (_, x) in zip(S['sensors'], g.iterrows()):
        assert s[2] == x.sensor_name
        del s[8:]
        s += [int(x.street_311_250m), int(x.street_311_1000m), 1 if x.flood_4in else 0]
# overview of every development storm (including those with no flood)
summ = pd.read_csv(D + 'storm_summary.csv')
dev = summ[~summ.reserved]
data['overview'] = [dict(id=r.storm, date=pd.Timestamp(r.start).tz_convert('America/New_York').strftime('%b %-d, %Y'),
                         floods=int(r.flood_4in), silent=int(r.silent_floods), deployed=int(r.deployed))
                    for r in dev.itertuples()]
# case study: Woodhull Ave / 193rd St, Oct 30 2025
sid, fid = 'S20251030', 877
w = t[(t.storm == sid) & (t.fk_id == fid)].iloc[0]
rows = []
for f in glob.glob('data/raw/fieldkit/data/*.json'):
    j = json.load(open(f))
    if '20251030' in j['key']:
        rows += [r for r in j['data'] if r['fk_id'] == fid]
d = pd.DataFrame(rows).drop_duplicates('time').sort_values('time')
d['t'] = pd.to_datetime(d.time, unit='ms', utc=True)
a, b = pd.Timestamp('2025-10-30 17:00', tz='UTC'), pd.Timestamp('2025-10-31 01:00', tz='UTC')
d = d[(d.t >= a) & (d.t < b)]
st = cat[cat.storm == sid].iloc[0]
req = requests(st.start, st.end + pd.Timedelta(hours=24))
req = req[(~req.duplicate) & (~req.no_location) & req.street]
dist = np.hypot((req.lat - w.latitude) * 111.2, (req.lon - w.longitude) * 111.2 * np.cos(np.radians(40.7)))
near = req[dist <= 1.0].assign(km=dist[dist <= 1.0])
hrs = [h for h in radar.storm_hours(a - pd.Timedelta(hours=1), b - pd.Timedelta(hours=1))]
r, c = radar.cell([w.latitude], [w.longitude])
rain = [[int((h - a).total_seconds() // 60) - 60, round(float(np.nan_to_num(np.load(radar._hour(h))[r[0], c[0]])), 1)] for h in hrs]
data['case'] = dict(storm=sid, name='Woodhull Ave and 193rd St, Queens', start=a.isoformat(), minutes=int((b - a).total_seconds() // 60),
                    depth=[[int((x - a).total_seconds() // 60), round(v, 2)] for x, v in zip(d.t, d.max_in)],
                    rain=rain, reports=[[int((x - a).total_seconds() // 60), round(k, 2)] for x, k in zip(near.time, near.km)],
                    peak_in=round(float(d.max_in.max()), 1))
json.dump(data, open('site/data.json', 'w'), separators=(',', ':'))
print(len(data['overview']), 'storms;', 'case points', len(data['case']['depth']), 'reports<=1km', len(near), 'min km', near.km.min().round(2) if len(near) else None)
print(sorted(data['case']['reports'])[:12])
