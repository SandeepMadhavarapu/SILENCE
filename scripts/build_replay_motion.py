"""Adds hourly radar frames and event timing to the replay data (site/motion.json)."""
import base64, json, sys
sys.path.insert(0, '.')
import numpy as np, pandas as pd
from lab.ingest import floodnet, requests
from lab import radar
D = 'reports/generated/threshold-4in/DEVELOPMENT/pilot/'
t = pd.read_csv(D + 'sensor_storm_table.csv')
cat = pd.read_csv('data/interim/storms.csv', parse_dates=['start', 'end'])
ev, se = floodnet()
base = json.load(open('site/data.json'))
out = {}
for S in base['storms']:
    st = cat[cat.storm == S['id']].iloc[0]
    hrs = radar.storm_hours(st.start, st.end)
    frames = []
    for h in hrs:
        v = np.load(radar._hour(h))
        q = np.clip(np.nan_to_num(v, nan=0) * 4, 0, 255).round().astype(np.uint8)  # 0.25 mm/h steps
        frames.append(base64.b64encode(q.tobytes()).decode())
    t0 = st.start
    req = requests(st.start, st.end + pd.Timedelta(hours=24))
    r = req[(~req.duplicate) & (~req.no_location) & req.street & (~req.boundary_ambiguous)]
    rep_t = [int((x - t0).total_seconds() // 60) for x in r.time]
    # flood onset per sensor (first event >= 4 in overlapping the window)
    g = t[t.storm == S['id']]
    names = list(g.sensor_id)
    win = ev[(ev.start < st.end + pd.Timedelta(hours=6)) & (ev.end > st.start) & (ev.max_depth_mm >= 101.6)]
    onset = win.groupby('sensor_id').start.min()
    on = [int((onset[n] - t0).total_seconds() // 60) if n in onset.index else -1 for n in names]
    out[S['id']] = dict(start=t0.isoformat(), rainMin=len(hrs) * 60, frames=frames, repT=rep_t, onset=on)
    assert len(rep_t) == len(S['reports']) and len(on) == len(S['sensors'])
meta = dict(rows=radar.ROWS.stop - radar.ROWS.start, cols=radar.COLS.stop - radar.COLS.start,
            lat0=radar.LAT0 - radar.ROWS.start * radar.STEP, lon0=radar.LON0 + radar.COLS.start * radar.STEP,
            step=radar.STEP, scale=0.25)
json.dump(dict(meta=meta, storms=out), open('site/motion.json', 'w'), separators=(',', ':'))
import os; print(os.path.getsize('site/motion.json') // 1024, 'KB')
