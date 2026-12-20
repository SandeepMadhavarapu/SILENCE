"""Offline fixtures for the real-data adapters. No network."""
import pandas as pd

from lab.ingest import hourly, normalize_floodnet, normalize_requests, storms
from lab.pilot import sensor_table

UTC = 'UTC'


def ts(x):
    return pd.Timestamp(x, tz=UTC)


def test_floodnet_inches_and_gmt():
    ev = pd.DataFrame(dict(sensor_id=['a'], flood_start_time=['2023-09-29T12:00:00.000'],
                           flood_end_time=['2023-09-29T13:00:00.000'], max_depth_inches=['4']))
    se = pd.DataFrame(dict(sensor_id=['a'], sensor_name=['A'], date_installed=['2023-01-01T00:00:00.000'],
                           date_removed=[None], tidally_influenced=['No'], borough=['Queens'],
                           census_tract=['1'], latitude=['40.7'], longitude=['-73.9']))
    e, s = normalize_floodnet(ev, se)
    assert e.max_depth_mm.iloc[0] == 101.6
    assert e.start.iloc[0] == ts('2023-09-29 12:00')
    assert not s.tidal.iloc[0]


def test_311_taxonomy_duplicates_removed_and_times_local():
    df = pd.DataFrame(dict(
        unique_key=['1', '2', '3'],
        created_date=['2023-09-29T08:12:34.000', '2023-09-29T08:14:00.000', '2023-09-29T09:30:00.000'],
        complaint_type=['Sewer Maintenance', 'Sewer', 'Sewer'],
        descriptor=['Flooding on Street', 'Street Flooding (SJ)', 'Street Flooding (SJ)'],
        latitude=['40.5749173', '40.5749173', '40.6'], longitude=['-73.9', '-73.9', '-73.95'],
        open_data_channel_type=['ONLINE'] * 3))
    d = normalize_requests(df, ts('2023-09-29 12:00'), ts('2023-09-30 12:00'))
    assert d.time.min() == ts('2023-09-29 12:12:34')  # 08:12 EDT = 12:12 UTC
    assert d.duplicate.tolist() == [False, True, False]
    assert d.street.all()


def test_311_window_excludes_outside():
    df = pd.DataFrame(dict(unique_key=['1'], created_date=['2023-09-29T07:00:00.000'],
                           complaint_type=['Sewer'], descriptor=['Street Flooding (SJ)'],
                           latitude=['40.6'], longitude=['-73.9'], open_data_channel_type=['PHONE']))
    assert normalize_requests(df, ts('2023-09-29 12:00'), ts('2023-09-30')).empty


def test_storm_catalogue_threshold_and_gap():
    t = pd.date_range('2023-01-01', periods=60, freq='h', tz=UTC)
    mm = [0.0] * 60
    mm[20], mm[21] = 20.0, 5.0   # storm
    mm[45] = 3.0                 # light rain, separate spell, below threshold
    h = pd.DataFrame(dict(time=t, mm=mm))
    cat = storms(h)
    assert len(cat) == 1
    assert cat.start.iloc[0] == t[20] and cat.end.iloc[0] == t[22]


def test_hourly_takes_wettest_station():
    raw = pd.DataFrame(dict(station=['NYC', 'LGA', 'NYC'],
                            valid=['2023-01-01 00:51', '2023-01-01 00:51', '2023-01-01 01:51'],
                            p01i=['0.10', '0.50', 'M']))
    h = hourly(raw)
    assert round(h.mm.iloc[0], 2) == 12.7 and h.stations.iloc[0] == 2


def test_silent_flood_logic_and_deployment_filter():
    storm = pd.Series(dict(storm='S1', start=ts('2023-09-29 00:00'), end=ts('2023-09-29 12:00')))
    sensors = pd.DataFrame(dict(
        sensor_id=['wet_silent', 'wet_reported', 'dry', 'tidal', 'late'],
        sensor_name=list('abcde'), borough=['Q'] * 5, census_tract=['1'] * 5,
        installed=[ts('2023-01-01')] * 4 + [ts('2023-10-01')], removed=pd.Series([pd.NaT] * 5, dtype='datetime64[ns, UTC]'),
        tidal=[False, False, False, True, False],
        latitude=[40.70, 40.80, 40.75, 40.60, 40.65], longitude=[-73.9] * 5))
    events = pd.DataFrame(dict(sensor_id=['wet_silent', 'wet_reported', 'tidal'],
                               start=[ts('2023-09-29 03:00')] * 3, end=[ts('2023-09-29 05:00')] * 3,
                               max_depth_mm=[200.0, 150.0, 300.0]))
    req = pd.DataFrame(dict(lat=[40.8001], lon=[-73.9], street=[True], duplicate=[False],
                            no_location=[False], boundary_ambiguous=[False]))
    t = sensor_table(storm, events, sensors, req).set_index('sensor_id')
    assert set(t.index) == {'wet_silent', 'wet_reported', 'dry'}  # tidal and not-yet-installed dropped
    assert t.silent_flood.to_dict() == {'wet_silent': True, 'wet_reported': False, 'dry': False}
    assert t.loc['wet_reported', 'street_311_250m'] == 1


def test_status_rules():
    import numpy as np

    from lab.pilot import add_status
    t = pd.DataFrame(dict(flood_4in=[True, False, False, False, True],
                          uptime=[0.2, 0.95, 0.95, 0.5, 1.0],
                          fk_max_mm=[300.0, 20.0, 150.0, 0.0, np.nan]))
    s = add_status(t).status.tolist()
    # a published flood counts even with poor uptime: a recorded event proves the sensor was up
    assert s == ['flood', 'dry_confirmed', 'conflict', 'unknown', 'flood']


def test_sensor_history_has_no_lookahead():
    from lab.screen import features
    t = pd.DataFrame(dict(
        storm=['A', 'B', 'C'], start=['2023-01-01', '2023-02-01', '2023-03-01'],
        sensor_id=['s'] * 3, determinable=[True] * 3, flood_4in=[True, False, True],
        street_311_500m=[0] * 3, street_311_1000m=[0] * 3, broad_311_500m=[0] * 3))
    f = features(t).set_index('storm')
    assert f.prior_n.tolist() == [0, 1, 2]
    assert f.prior_floods.tolist() == [0, 1, 1]   # storm C sees A's flood only, never its own


def test_mrms_cell_lookup():
    import pytest

    from lab.radar import COLS, LAT0, LON0, ROWS, STEP, cell
    r, c = cell([40.7789], [-73.9692])          # Central Park
    assert 0 <= r[0] < ROWS.stop - ROWS.start and 0 <= c[0] < COLS.stop - COLS.start
    assert abs(LAT0 - (r[0] + ROWS.start) * STEP - 40.7789) <= STEP / 2
    assert abs(LON0 + (c[0] + COLS.start) * STEP + 73.9692) <= STEP / 2
    with pytest.raises(ValueError):
        cell([42.0], [-73.9])                    # outside the NYC crop


def test_storm_hours_are_hour_ending():
    from lab.radar import storm_hours
    h = storm_hours(pd.Timestamp('2023-09-29 10:00', tz='UTC'), pd.Timestamp('2023-09-29 13:00', tz='UTC'))
    assert [x.hour for x in h] == [11, 12, 13]  # covers 10:00-13:00


def test_quarantine_date_matches_primary_reserve():
    import pytest

    from lab.ingest import INTERIM
    from lab.pilot import RESERVE_FROM, variant
    path = INTERIM / 'storms.csv'
    if not path.exists():
        pytest.skip('storm catalogue not built')
    cat = pd.read_csv(path, parse_dates=['start']).sort_values('start')
    assert cat.start.iloc[-5] == RESERVE_FROM          # same five storms stay unseen in every variant
    assert (cat.start >= RESERVE_FROM).sum() == 5
    assert variant(15.0, 4.0) == 'pilot' and variant(5.0, 2.0) == 'expanded-5mm-2in'
