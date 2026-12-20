"""Radar-based rainfall at each sensor from NOAA MRMS (MultiSensor QPE 1-hour, Pass 2).

MRMS blends radar with gauges on a 0.01 degree (~1 km) grid. Hourly files come from the
NOAA Open Data bucket on AWS. Only a small New York City crop of each hour is kept
(data/raw/mrms/<YYYYmmdd-HH>.npy, mm in the hour ENDING at that time), so the archive is
downloaded once and the full CONUS grids are never stored.
"""
import gzip
import os
import tempfile
import urllib.error
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from .ingest import RAW, _get

BUCKET = 'https://noaa-mrms-pds.s3.amazonaws.com/CONUS/MultiSensor_QPE_01H_Pass2_00.00/'
LAT0, LON0, STEP = 54.995, -129.995, 0.01   # first grid point (north-west), spacing
ROWS = slice(1400, 1460)                    # 40.405 to 40.995 N
COLS = slice(5560, 5640)                    # -74.395 to -73.605 E
CROP = RAW / 'mrms'


def _hour(t):
    """Fetch one hour (ending at t, UTC) and keep the NYC crop."""
    path = CROP / f'{t:%Y%m%d-%H}.npy'
    if path.exists():
        return path
    import pygrib
    name = f'{t:%Y%m%d}/MRMS_MultiSensor_QPE_01H_Pass2_00.00_{t:%Y%m%d-%H}0000.grib2.gz'
    try:
        raw = gzip.decompress(_get(BUCKET + name))
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        CROP.mkdir(parents=True, exist_ok=True)  # hour not in the archive: keep it as missing
        np.save(path, np.full((ROWS.stop - ROWS.start, COLS.stop - COLS.start), np.nan, dtype='float32'))
        return path
    with tempfile.NamedTemporaryFile(suffix='.grib2', delete=False) as f:
        f.write(raw)
    try:
        g = pygrib.open(f.name).message(1)
        if abs(g.latitudeOfFirstGridPointInDegrees - LAT0) > 1e-6 or abs(g.iDirectionIncrementInDegrees - STEP) > 1e-9:
            raise ValueError('MRMS grid changed')
        v = np.asarray(g.values[ROWS, COLS], dtype='float32')
    finally:
        os.unlink(f.name)
    v[v < 0] = np.nan  # MRMS marks missing as negative
    CROP.mkdir(parents=True, exist_ok=True)
    np.save(path, v)
    return path


def fetch(hours, workers=4):
    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(_hour, hours))


def cell(lat, lon):
    r = np.rint((LAT0 - np.asarray(lat)) / STEP).astype(int) - ROWS.start
    c = np.rint((np.asarray(lon) - LON0) / STEP).astype(int) - COLS.start
    if (r < 0).any() or (c < 0).any() or (r >= ROWS.stop - ROWS.start).any() or (c >= COLS.stop - COLS.start).any():
        raise ValueError('Sensor outside the MRMS crop')
    return r, c


def storm_hours(start, end):
    """Hour-ending stamps covering [start, end)."""
    return list(pd.date_range(start + pd.to_timedelta(1, unit='h'), end, freq='h'))


def at_sensors(t, cat):
    """Add radar storm total, peak hour and the 3x3-cell (~3 km) neighbourhood peak per sensor-storm."""
    out = []
    for storm, g in t.groupby('storm', sort=False):
        st = cat[cat.storm == storm].iloc[0]
        hrs = storm_hours(st.start, st.end)
        stack = np.stack([np.load(_hour(h)) for h in hrs])
        r, c = cell(g.latitude, g.longitude)
        point = stack[:, r, c]
        hood = np.nanmax(np.stack([stack[:, np.clip(r + dr, 0, stack.shape[1] - 1), np.clip(c + dc, 0, stack.shape[2] - 1)]
                                   for dr in (-1, 0, 1) for dc in (-1, 0, 1)]), axis=0)
        out.append(pd.DataFrame(dict(
            storm=storm, sensor_id=g.sensor_id.to_numpy(),
            radar_total_mm=np.nansum(point, axis=0), radar_peak_mm_h=np.nanmax(point, axis=0),
            radar_peak3_mm_h=np.nanmax(hood, axis=0),
            radar_missing_h=np.isnan(point).sum(axis=0))))
    return t.merge(pd.concat(out), on=['storm', 'sensor_id'], how='left')


def main():
    from .ingest import INTERIM
    from .pilot import RESERVE_FROM
    cat = pd.read_csv(INTERIM / 'storms.csv', parse_dates=['start', 'end'])
    cat = cat[cat.start < RESERVE_FROM]  # quarantine
    hrs = sorted({h for s in cat.itertuples() for h in storm_hours(s.start, s.end)})
    todo = [h for h in hrs if not (CROP / f'{h:%Y%m%d-%H}.npy').exists()]
    print(f'{len(hrs)} storm hours, {len(todo)} to fetch')
    fetch(todo)
    print('done')


if __name__ == '__main__':
    main()
