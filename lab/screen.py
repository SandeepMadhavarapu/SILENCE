"""G5 screen on real data: does reporting context help find silent floods?

Exploratory. Gates G2-G4 did not pass, so this is not a confirmatory test and the
latest five storms stay untouched. Question: among sensor-storms with ZERO street-flooding
311 requests within 500 m and a known outcome (flooded, or confirmed online and dry),
does adding reporting context to an environment-only model put more measured floods in
each storm's top 10?

Environment features (known before reports arrive):
  radar_total_mm, radar_peak_mm_h, radar_peak3_mm_h   NOAA MRMS radar-gauge rainfall at the sensor's
                                  1 km cell (peak3 = wettest hour in the surrounding 3x3 cells)
  prior_flood_rate, log_prior_n   the sensor's own flood history in EARLIER storms only
  height_delta_in                 sensor's lowest-point height delta (FloodNet metadata)
Reporting features:
  log1p street-flooding requests 500 m - 1 km away ("reports nearby but not here")
  log1p catch-basin / broad requests within 500 m
  log1p citywide street-flooding requests in the storm
Leave-one-storm-out logistic regression; Recall@10 per storm; paired storm bootstrap.
"""
import json

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .eval import paired, ranking
from .ingest import RAW
from .paths import report_dir

RADAR = ['radar_total_mm', 'radar_peak_mm_h', 'radar_peak3_mm_h']
HISTORY = ['prior_flood_rate', 'log_prior_n', 'height_delta_in']
ENV = RADAR + HISTORY
REPORTING = ['log_ring_311', 'log_broad_311', 'log_city_311']
MODELS = {'gauge_rain_only': ['rain_total_mm', 'rain_peak_mm_h'],
          'radar_rain_only': RADAR,
          'history_only': ['prior_flood_rate', 'log_prior_n'],
          'environment_gauge': ['rain_total_mm', 'rain_peak_mm_h'] + HISTORY,
          'environment': ENV,
          'environment+reporting': ENV + REPORTING}


def features(t):
    t = t[t.determinable].copy()
    t['y'] = t.flood_4in.astype(int)
    t['site'] = t.sensor_id
    t['reports'] = t.street_311_500m
    t = t.sort_values('start')
    order = {s: i for i, s in enumerate(t.storm.drop_duplicates())}
    t['k'] = t.storm.map(order)
    # sensor history from strictly earlier storms (no look-ahead)
    g = t.groupby('sensor_id')
    t['prior_n'] = g.cumcount()
    t['prior_floods'] = g.y.cumsum() - t.y
    t['prior_flood_rate'] = (t.prior_floods + 0.5) / (t.prior_n + 1)
    t['log_prior_n'] = np.log1p(t.prior_n)
    path = RAW / 'floodnet/sensors.csv'
    if path.exists():
        meta = pd.read_csv(path, usecols=['sensor_id', 'lowest_point_height_delta_inches'])
        t = t.merge(meta, on='sensor_id', how='left')
    else:
        t['lowest_point_height_delta_inches'] = np.nan
    h = t.lowest_point_height_delta_inches
    t['height_delta_in'] = h.fillna(h.median() if h.notna().any() else 0.0)
    t['log_ring_311'] = np.log1p(t.street_311_1000m - t.street_311_500m)
    t['log_broad_311'] = np.log1p(t.broad_311_500m)
    return t


def run(k=10, seed=20261219, name='pilot'):
    out = report_dir('DEVELOPMENT', name)
    t = pd.read_csv(out / 'sensor_storm_table.csv')
    summ = pd.read_csv(out / 'storm_summary.csv').set_index('storm')
    starts = summ.start
    t['start'] = t.storm.map(starts)
    t = features(t)
    t['log_city_311'] = np.log1p(t.storm.map(summ.street_311))
    t = t.dropna(subset=RADAR)  # storms whose radar hours are missing from the archive
    preds = {m: [] for m in MODELS}
    for storm in t.storm.unique():
        train, test = t[t.storm != storm], t[t.storm == storm]
        if train.y.nunique() < 2:
            continue
        for name, cols in MODELS.items():
            model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
            p = model.fit(train[cols], train.y).predict_proba(test[cols])[:, 1]
            preds[name].append(test.assign(p=p))
    scored = {m: pd.concat(v, ignore_index=True) for m, v in preds.items()}
    keep = ['storm', 'sensor_id', 'p']
    pd.concat([scored['environment'][keep].rename(columns={'p': 'p_env'}).set_index(['storm', 'sensor_id']),
               scored['environment+reporting'][keep].rename(columns={'p': 'p_env_311'}).set_index(['storm', 'sensor_id'])],
              axis=1).reset_index().to_csv(out / 'predictions.csv', index=False)
    cand = {m: d[d.reports == 0] for m, d in scored.items()}
    rows = []
    for name, d in cand.items():
        r = ranking(d, k=k)
        rows.append(dict(model=name, storms_scored=int(r.recall.notna().sum()),
                         recall_at_10=float(r.recall.mean()),
                         average_precision=float(average_precision_score(d.y, d.p)) if d.y.any() else None,
                         candidates=len(d), positives=int(d.y.sum())))
    table = pd.DataFrame(rows)
    comp = {f'{a} vs environment': paired(cand[a], cand['environment'])
            for a in ['environment+reporting', 'history_only', 'radar_rain_only', 'environment_gauge']}
    comp['environment vs radar_rain_only'] = paired(cand['environment'], cand['radar_rain_only'])
    base = cand['environment'].groupby('storm').y.mean()
    table.to_csv(out / 'screen_g5.csv', index=False)
    (out / 'screen_g5.json').write_text(json.dumps(dict(
        note='Exploratory: gates G2-G4 not met. Latest five storms untouched.',
        k=k, random_top10_expected=random_recall(cand['environment'], k),
        candidate_flood_rate=float(base.mean()), models=rows, paired=comp), indent=2))
    lift(cand['environment+reporting'], cand['environment'], out)
    per = pd.DataFrame({m: ranking(cand[m], k=k).recall for m in ['environment', 'environment+reporting']}).dropna()
    d = per['environment+reporting'] - per['environment']
    c = comp['environment+reporting vs environment']
    lines = ['', '## G5 screen: does reporting context find silent floods? (exploratory)',
             'Gates G2-G4 were not met, so this is a screen, not a confirmatory test.', '',
             '| Model | Recall@10 per storm | Average precision |', '|---|---|---|']
    lines += [f"| {r['model']} | {r['recall_at_10']:.3f} | {r['average_precision']:.3f} |" for r in rows]
    lines += [f'| random inspection | {random_recall(cand["environment"], k):.3f} | - |', '',
              f"- Reporting context vs environment: +{c['gain']:.3f} Recall@10 "
              f"(paired storm bootstrap 95% CI {c['lower']:.3f} to {c['upper']:.3f}); "
              f"{int((d > 0).sum())} storms better, {int((d < 0).sum())} worse, {int((d == 0).sum())} tied.",
              f"- Radar vs gauge rainfall in the environment model: "
              f"{comp['environment_gauge vs environment']['gain'] * -1:+.3f} Recall@10 for radar "
              f"(95% CI {-comp['environment_gauge vs environment']['upper']:.3f} to "
              f"{-comp['environment_gauge vs environment']['lower']:.3f}).",
              '- Preregistered G5 rule (gain >= 0.02 AND better in at least half of informative storms): '
              + ('PASS' if c['gain'] >= 0.02 and c['wins'] >= 0.5 else 'FAIL'),
              '', '![recall](silent_flood_recall.png)', '']
    rep = out / 'report.md'
    text = rep.read_text() if rep.exists() else ''
    text = text.split('\n## G5 screen')[0].rstrip('\n') + '\n'  # replace, never stack, earlier screens
    rep.write_text(text + '\n'.join(lines))
    print(table.to_string(index=False))
    print('random Recall@10:', round(random_recall(cand['environment'], k), 3))
    print(json.dumps(comp, indent=1))
    return table, comp


def random_recall(d, k):
    """Expected Recall@k of a random inspection order, over the same storms ranking() scores."""
    g = d.groupby('storm').agg(n=('y', 'size'), pos=('y', 'sum'))
    g = g[(g.n > k) & (g.pos > 0)]
    return float((k / g.n).mean())


def lift(a, b, out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    ks = range(1, 31)
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    for d, label, color in [(b, 'Environment only', '#52606d'), (a, 'Environment + reporting context', '#d64545')]:
        tot = d.y.sum()
        found = [sum(g.sort_values(['p', 'site'], ascending=[False, True]).head(kk).y.sum()
                     for _, g in d.groupby('storm')) / tot for kk in ks]
        ax.plot(list(ks), found, label=label, color=color, lw=2)
    rnd = [sum(min(kk, len(g)) / len(g) * g.y.sum() for _, g in b.groupby('storm')) / b.y.sum() for kk in ks]
    ax.plot(list(ks), rnd, '--', color='#9aa5b1', label='Random inspection order')
    ax.set(xlabel='Sensors inspected per storm', ylabel='Share of silent floods found',
           title='Finding floods nobody reported (leave-one-storm-out)', ylim=(0, 1))
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(out / 'silent_flood_recall.png', dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    import sys
    run(name=sys.argv[1] if len(sys.argv) > 1 else 'pilot')
