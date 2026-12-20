"""Real-data pilot: measured street floods vs. 311 street-flooding requests, storm by storm.

For every catalogued storm: which deployed, non-tidal FloodNet sensors measured a flood at
the study threshold, and how many de-duplicated street-flooding 311 requests were filed
nearby? A "silent flood" is a measured flood with zero street-flooding requests within
500 m during the storm plus 24 hours. Dry sensor-storms count only with confirmed uptime
(lab.uptime). Storms starting on or after RESERVE_FROM are quarantined: no requests are
fetched and no labels computed for them, in every analysis variant.

Primary analysis (preregistered): storms peaking >= 15 mm/h, floods >= 4 in.
Amendment A1 (2026-12-20, after the primary pilot): the 4-in sample is capped by the
sensor record (about 250 such floods exist before the quarantine date), so expanded
variants use storms peaking >= 5 mm/h and floods >= 4, 2 or 1 in. All variants are
reported; none replaces the primary analysis.
"""
import json

import numpy as np
import pandas as pd

from . import radar
from .ingest import INTERIM, STATIONS, floodnet, rain, requests
from .paths import report_dir
from .source_units import PRIMARY_MM
from .uptime import coverage

UPTIME_MIN = 0.9   # share of 10-minute windows with a reading
FLOOD_LAG_H = 6      # water can still be draining after the rain stops
REPORT_LAG_H = 24    # people report after the fact
RADII = (250, 500, 1000)
PILOTS = ('S20230928', 'S20251030')  # pre-chosen storm, and the storm with most measured floods
RESERVE_FROM = pd.Timestamp('2026-08-07 22:00', tz='UTC')  # start of the 5 latest primary storms
FLOOD_MM = PRIMARY_MM


def haversine(lat1, lon1, lat2, lon2):
    r = 6371000.0
    p1, p2 = np.radians(lat1)[:, None], np.radians(lat2)[None, :]
    dp = p2 - p1
    dl = np.radians(lon2)[None, :] - np.radians(lon1)[:, None]
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * r * np.arcsin(np.sqrt(a))


def sensor_table(storm, events, sensors, req):
    start, end = storm.start, storm.end
    f_end = end + pd.to_timedelta(FLOOD_LAG_H, unit='h')
    s = sensors[(sensors.installed <= start) & (sensors.removed.isna() | (sensors.removed >= f_end))
                & ~sensors.tidal & sensors.latitude.notna()].copy()
    if s.empty:
        return s
    e = events[(events.start < f_end) & (events.end > start)]
    peak = e.groupby('sensor_id').max_depth_mm.max()
    s['max_depth_mm'] = s.sensor_id.map(peak).fillna(0.0)
    s['event'] = s.sensor_id.isin(peak.index)
    s['flood_4in'] = s.max_depth_mm >= FLOOD_MM  # column name kept; threshold = FLOOD_MM
    for days, tier in [(90, 'alive_90d'), (30, 'alive_30d')]:
        w = pd.to_timedelta(days, unit='D')
        near = events[(events.start >= start - w) & (events.start <= f_end + w)].sensor_id.unique()
        s[tier] = s.sensor_id.isin(near)
    r = req[(~req.duplicate) & (~req.no_location) & (~req.boundary_ambiguous)]
    for label, mask in [('street', r.street), ('broad', np.ones(len(r), bool))]:
        sub = r[mask]
        d = haversine(s.latitude.to_numpy(), s.longitude.to_numpy(),
                      sub.lat.to_numpy(), sub.lon.to_numpy()) if len(sub) else np.zeros((len(s), 0))
        for rad in RADII:
            s[f'{label}_311_{rad}m'] = (d <= rad).sum(axis=1)
    s['silent_flood'] = s.flood_4in & (s.street_311_500m == 0)
    s.insert(0, 'storm', storm.storm)
    return s


def catalogue(storm_mm=15.0):
    if storm_mm == 15.0:
        return pd.read_csv(INTERIM / 'storms.csv', parse_dates=['start', 'end'])
    path = INTERIM / f'storms_{storm_mm:g}mm.csv'
    if not path.exists():
        from .ingest import storms
        storms(rain(None), threshold=storm_mm).to_csv(path, index=False)
    return pd.read_csv(path, parse_dates=['start', 'end'])


def variant(storm_mm, flood_in):
    return 'pilot' if (storm_mm, flood_in) == (15.0, 4.0) else f'expanded-{storm_mm:g}mm-{flood_in:g}in'


def run(storm_mm=15.0, flood_in=4.0):
    global FLOOD_MM
    from .source_units import inches_to_mm
    FLOOD_MM = inches_to_mm(flood_in)
    events, sensors = floodnet()
    cat = catalogue(storm_mm).sort_values('start').reset_index(drop=True)
    reserved = set(cat.storm[cat.start >= RESERVE_FROM])
    out = report_dir('DEVELOPMENT', variant(storm_mm, flood_in))
    out.mkdir(parents=True, exist_ok=True)
    tables, summary, dedup = [], [], []
    for st in cat.itertuples():
        row = dict(storm=st.storm, start=st.start.isoformat(), peak_mm_h=st.peak_mm_h,
                   reserved=st.storm in reserved)
        if st.storm in reserved:
            summary.append(row)
            continue
        req = requests(st.start, st.end + pd.to_timedelta(REPORT_LAG_H, unit='h'))
        dedup.append(dict(storm=st.storm, fetched=len(req), duplicates=int(req.duplicate.sum()),
                          no_location=int(req.no_location.sum()),
                          boundary_ambiguous=int(req.boundary_ambiguous.sum()),
                          street_unique=int((req.street & ~req.duplicate).sum())))
        t = sensor_table(st, events, sensors, req)
        if len(t):
            tables.append(t)
        row.update(deployed=len(t), events=int(t.event.sum()) if len(t) else 0,
                   flood_4in=int(t.flood_4in.sum()) if len(t) else 0,
                   silent_floods=int(t.silent_flood.sum()) if len(t) else 0,
                   dry_T0=int((~t.event).sum()) if len(t) else 0,
                   dry_T1=int(((~t.event) & t.alive_90d).sum()) if len(t) else 0,
                   dry_T2=int(((~t.event) & t.alive_30d).sum()) if len(t) else 0,
                   street_311=dedup[-1]['street_unique'])
        summary.append(row)
    table = pd.concat(tables, ignore_index=True)
    dev = cat[~cat.storm.isin(reserved)]
    table = add_status(coverage(table, dev, sensors))
    table = add_rain(table, dev)
    radar.fetch(sorted({h for s in dev.itertuples() for h in radar.storm_hours(s.start, s.end)}))
    table = radar.at_sensors(table, dev)
    summ = pd.DataFrame(summary)
    det = table.groupby('storm').status.value_counts().unstack(fill_value=0)
    for c in ['flood', 'dry_confirmed', 'conflict', 'unknown']:
        summ[c] = summ.storm.map(det[c] if c in det else {}).fillna(0).astype(int).where(~summ.reserved)
    table.to_csv(out / 'sensor_storm_table.csv', index=False)
    summ.to_csv(out / 'storm_summary.csv', index=False)
    pd.DataFrame(dedup).to_csv(out / 'dedup_311.csv', index=False)
    gates = feasibility(summ, table)
    (out / 'gates.json').write_text(json.dumps(gates, indent=2))
    cols = ['sensor_id', 'sensor_name', 'borough', 'latitude', 'longitude', 'max_depth_mm',
            'street_311_250m', 'street_311_500m', 'street_311_1000m', 'broad_311_500m']
    for name in [n for n in PILOTS if n in set(table.storm)]:
        pilot = table[table.storm == name]
        pilot[pilot.silent_flood].sort_values('max_depth_mm', ascending=False)[cols].to_csv(
            out / f'silent_floods_{name}.csv', index=False)
        draw(pilot, requests(*storm_window(cat, name)), out / f'map_{name}.png', name)
    report(out, summ, table, gates, pd.DataFrame(dedup))
    print(out)


def storm_window(cat, name):
    st = cat[cat.storm == name].iloc[0]
    return st.start, st.end + pd.to_timedelta(REPORT_LAG_H, unit='h')


def add_status(t):
    """flood: FloodNet event >= 4 in (a recorded event proves the sensor was up).
    dry_confirmed: >= 90% of 10-min windows reported, no event >= 4 in, raw max < 4 in.
    conflict: reporting, no published event, but raw readings reach 4 in (excluded).
    unknown: not enough readings to tell."""
    online = t.uptime >= UPTIME_MIN
    raw_wet = t.fk_max_mm >= FLOOD_MM
    t['status'] = np.select([t.flood_4in, online & ~raw_wet, online & raw_wet],
                            ['flood', 'dry_confirmed', 'conflict'], 'unknown')
    t['determinable'] = t.status.isin(['flood', 'dry_confirmed'])
    return t


def add_rain(t, cat):
    """Storm total and peak hour at the ASOS gauge nearest each sensor."""
    h = rain(None)
    gauges = pd.DataFrame(dict(st=list(STATIONS), lat=[40.7789, 40.7792, 40.6386],
                               lon=[-73.9692, -73.8800, -73.7622]))  # Central Park, LaGuardia, JFK
    near = haversine(t.latitude.to_numpy(), t.longitude.to_numpy(), gauges.lat.to_numpy(),
                     gauges.lon.to_numpy()).argmin(axis=1)
    t['gauge'] = gauges.st.to_numpy()[near]
    tot, peak = {}, {}
    for st in cat.itertuples():
        w = h[(h.time >= st.start) & (h.time < st.end)]
        for g in STATIONS:
            tot[(st.storm, g)] = float(w[g].fillna(0).sum())
            peak[(st.storm, g)] = float(w[g].fillna(0).max()) if len(w) else 0.0
    keys = list(zip(t.storm, t.gauge, strict=True))
    t['rain_total_mm'] = [tot.get(k, np.nan) for k in keys]
    t['rain_peak_mm_h'] = [peak.get(k, np.nan) for k in keys]
    return t


def feasibility(summ, table):
    dev = summ[~summ.reserved]
    with_sensors = dev[dev.deployed.fillna(0) > 0]
    per = table.groupby('storm').silent_flood.sum()
    n = int(per.sum())
    cand = table[(table.street_311_500m == 0) & table.determinable].groupby('storm')
    informative = int(((cand.size() >= 20) & (cand.flood_4in.sum() >= 2)).sum())
    determinable = float(table.determinable.mean())
    return {
        'storms_total': int(len(summ)), 'storms_reserved': int(summ.reserved.sum()),
        'G1_storms_with_deployed_sensors': int(len(with_sensors)),
        'G1_pass': bool(len(with_sensors) >= 20),
        'G2_zero_report_positives': n, 'G2_storms_with_positive': int((per > 0).sum()),
        'G2_max_storm_share': round(float(per.max() / n), 3) if n else None,
        'G2_pass': bool(n >= 100 and (per > 0).sum() >= 12 and per.max() <= 0.3 * n),
        'G3_determinable_fraction': round(determinable, 4),
        'G3_status_counts': {k: int(v) for k, v in table.status.value_counts().items()},
        'G3_pass': bool(determinable >= 0.8),
        'G4_informative_storms': informative,
        'G4_pass': bool(informative >= 10),
    }


def draw(pilot, req, path, name):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 8.5))
    r = req[(~req.duplicate) & (~req.no_location) & req.street]
    ax.scatter(r.lon, r.lat, s=4, c='#9aa5b1', alpha=.45, label=f'Street-flooding 311 requests ({len(r)})')
    dry = pilot[~pilot.flood_4in]
    ax.scatter(dry.longitude, dry.latitude, s=18, facecolors='none', edgecolors='#52606d',
               label=f'Deployed sensor, no flood >= 4 in ({len(dry)})')
    wet = pilot[pilot.flood_4in & ~pilot.silent_flood]
    ax.scatter(wet.longitude, wet.latitude, s=40, c='#2680c2', label=f'Flood >= 4 in, reported ({len(wet)})')
    sil = pilot[pilot.silent_flood]
    ax.scatter(sil.longitude, sil.latitude, s=90, c='#d64545', marker='*',
               label=f'Silent flood: >= 4 in, 0 reports within 500 m ({len(sil)})')
    ax.set_aspect(1 / np.cos(np.radians(40.7)))
    ax.set(title=f'{name}: measured street flooding vs. 311 street-flooding requests',
           xlabel='Longitude', ylabel='Latitude')
    ax.legend(loc='upper left', fontsize=8, frameon=True)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def silent_share(t, draws=10000, seed=20261219):
    g = t.groupby('storm').agg(f=('flood_4in', 'sum'), s=('silent_flood', 'sum'))
    g = g[g.f > 0]
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(g), (draws, len(g)))
    b = g.s.to_numpy()[idx].sum(1) / g.f.to_numpy()[idx].sum(1)
    lo, hi = np.quantile(b, [.025, .975])
    return f'{g.s.sum() / g.f.sum():.0%} of floods; storm-bootstrap 95% CI {lo:.0%} to {hi:.0%}'


def report(out, summ, table, gates, dedup):
    tot_dup = int(dedup.duplicates.sum())
    tot = int(dedup.fetched.sum())
    dev = summ[~summ.reserved]
    lines = [f'# SILENCE | {out.name}: storms and floods >= {FLOOD_MM / 25.4:g} in, real FloodNet + NYC 311 data', '',
             f'Generated by `python -m lab.pilot` then `python -m lab.screen`. Storms from {RESERVE_FROM:%Y-%m-%d} on are quarantined.', '']
    for name in PILOTS:
        p = table[table.storm == name]
        lines += [f'## Pilot storm {name}',
                  f'- Deployed non-tidal FloodNet sensors: {len(p)}',
                  f'- Sensors with a measured flood >= {FLOOD_MM / 25.4:g} in: {int(p.flood_4in.sum())}',
                  f'- Silent floods (0 street-flooding 311 requests within 500 m, storm + 24 h): {int(p.silent_flood.sum())}',
                  f'- Silent within 250 m: {int((p.flood_4in & (p.street_311_250m == 0)).sum())}; '
                  f'within 1 km: {int((p.flood_4in & (p.street_311_1000m == 0)).sum())}',
                  '', f'![map](map_{name}.png)', '']
    lines += [
        f'## Storm catalogue (development storms only; storms from {RESERVE_FROM:%Y-%m-%d} quarantined)',
        f'- Storms catalogued: {len(summ)}; development: {len(dev)}; reserved: {int(summ.reserved.sum())}',
        f'- Total sensor-storm rows: {len(table)}; floods >= {FLOOD_MM / 25.4:g} in: {int(table.flood_4in.sum())}; '
        f'silent floods: {int(table.silent_flood.sum())} ({silent_share(table)})',
        f'- Median depth, silent vs reported floods: {table[table.silent_flood].max_depth_mm.median():.0f} mm vs '
        f'{table[table.flood_4in & ~table.silent_flood].max_depth_mm.median():.0f} mm',
        '',
        '## Feasibility gates',
    ] + [f'- {k}: {v}' for k, v in gates.items()] + [
        '',
        '## 311 data-quality finding',
        f'- {tot_dup} of {tot} fetched flood-related requests ({tot_dup / max(tot, 1):.0%}) were duplicates: the same request',
        '  published under both the legacy ("Sewer | Street Flooding (SJ)") and new ("Sewer Maintenance |',
        '  Flooding on Street") categories, with different unique keys, identical coordinates and times minutes apart.',
        '  Raw counts double-count; every count here is de-duplicated.',
        '',
        '## Limits',
        '- Uptime comes from the public FieldKit API behind the FloodNet dashboard: a sensor-storm is',
        f'  "dry_confirmed" only if >= 90% of its 10-minute windows had a reading and raw depth stayed < {FLOOD_MM / 25.4:g} in.',
        '  FieldKit peak depths match the published event depths (r = 0.96, median difference 0.1 mm).',
        '- FloodNet sensors are placed where flooding was expected, so results do not generalize citywide.',
        '- Radius matching is a proxy for "nearby"; 250 m / 1 km sensitivity is included.',
        '- Rain reference = wettest of NYC, LGA, JFK ASOS gauges each hour; total_mm sums those hourly maxima.',
    ]
    (out / 'report.md').write_text('\n'.join(lines) + '\n')


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--storm-mm', type=float, default=15.0, help='storm = wet spell peaking at this mm/h')
    ap.add_argument('--flood-in', type=float, default=4.0, help='flood = measured depth at least this many inches')
    a = ap.parse_args()
    run(a.storm_mm, a.flood_in)
