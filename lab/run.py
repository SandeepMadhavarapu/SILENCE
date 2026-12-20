import argparse,hashlib,json,os
from pathlib import Path
import numpy as np
import pandas as pd
from .data import build,synthetic,utc
from .eval import score,metrics,ranking,paired,diagnose,eig,selective
from .extensions import corrupt
from .source_units import PRIMARY_MM, SENSITIVITY_MM
from .paths import report_dir

def prepare(raw, *, threshold_mm=PRIMARY_MM):
    if threshold_mm not in (PRIMARY_MM, SENSITIVITY_MM):
        raise ValueError('Unsupported study threshold')
    raw=raw.copy()
    raw['start']=utc(raw.start)
    if raw.duplicated(['storm','site']).any() or raw.groupby('storm').start.nunique().max()!=1:
        raise ValueError('Duplicate site or inconsistent dates')
    if raw.storm.nunique()<8: raise ValueError('Too few storms for screening and reservation')
    reserve=raw.sort_values('start').storm.unique()[-5:]
    d=raw[(~raw.storm.isin(reserve))&(raw.status=='complete')].copy()
    if d.empty or d.isna().any().any(): raise ValueError('Missing development fields')
    if not np.isfinite(d.select_dtypes('number')).all().all() or (d[['rain','reports','other','expected','depth']]<0).any().any():
        raise ValueError('Invalid measurement')
    if not d.base.between(0,1,inclusive='neither').all(): raise ValueError('Invalid propensity')
    d['y']=(d.depth>=threshold_mm).astype(int)
    return d

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--input')
    p.add_argument('--mode',choices=['storm','sensor','space','time'],default='storm')
    p.add_argument('--full',action='store_true')
    p.add_argument('--log',action='store_true')
    p.add_argument('--stress',action='store_true')
    args=p.parse_args()
    if args.input:
        p.error('Physical modeling blocked pending audited uptime and time-zone review')
    if args.input and args.full and not Path('configs/approved-full.txt').exists():
        p.error('Review feasibility and record approval in configs/approved-full.txt first')
    if args.input and not args.log: p.error('Real runs require --log')
    raw=build(args.input) if args.input else synthetic()
    d=prepare(raw)
    label='DEVELOPMENT' if args.input else 'SYNTHETIC'
    out=report_dir(label,args.mode)
    out.mkdir(parents=True,exist_ok=True)
    digest=hashlib.sha256(d.to_csv(index=False).encode()).hexdigest()
    if args.log:
        from silence_mapper.tracking import configure_local_tracking
        configure_local_tracking(Path.cwd())
        import mlflow
        mlflow.set_experiment('SILENCE-'+label)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(6,5))
    ax.plot([0,1],[0,1],'--',color='grey')
    results={}
    models=['climatology','rain_rule','environment']+(['xgboost'] if args.full else [])+['raw','static','proxy']
    if args.full: models+=['joint','spatial']
    summary=[]
    for name in models:
        o=score(d,name,args.mode)
        results[name]=o
        m,bins=metrics(o)
        ax.plot(bins.pred,bins.observed,marker='.',label=name)
        summary.append(dict(model=name,**m))
        ranking(o).to_csv(out/(name+'-storms.csv'))
        bins.to_csv(out/(name+'-calibration.csv'))
        if args.log:
            with mlflow.start_run(run_name=name):
                mlflow.log_params(dict(mode=args.mode,model=name,development_sha256=digest,seed=20261219))
                mlflow.log_metrics({k:float(v) for k,v in m.items() if np.isfinite(v)})
                mlflow.log_artifact(str(out/(name+'-storms.csv')))
    ax.set(xlabel='Predicted probability',ylabel='Observed fraction',title=label+' | Development calibration')
    ax.legend(fontsize=7)
    fig.savefig(out/'reliability.png',dpi=140)
    plt.close(fig)
    env=results['environment']
    comparisons={k:paired(o,env) for k,o in results.items()}
    gates=diagnose(raw,d,comparisons['proxy']) if args.mode=='storm' else {}
    if args.mode=='storm':
        sub=results['proxy']
        u=ranking(sub)
        useful=u.index[(u.candidates>=20)&(u.positives>=2)]
        informative=paired(sub[sub.storm.isin(useful)],env[env.storm.isin(useful)]) if len(useful) else None
        gates['G5']=bool(informative and informative['wins']>=.5 and comparisons['proxy']['gain']>=.02)
    o=results[models[-1]].copy()
    ranking(o.assign(p=eig(o.p))).to_csv(out/'information-ranking.csv')
    curves=[]
    for t in np.arange(0,.51,.025):
        accepted=o[(o.p-.5).abs()>=t]
        curves.append([t,len(accepted)/len(o),((accepted.p>=.5)!=accepted.y).mean()])
    pd.DataFrame(curves,columns=['margin','coverage','error']).to_csv(out/'risk-coverage.csv',index=False)
    groups=[]
    for col in ['group','reporting_band']:
        o['reporting_band']=pd.cut(o.base,[0,.33,.67,1]).astype(str)
        for group,x in o.groupby(col):
            groups.append(dict(variable=col,group=group,n=len(x),brier=((x.p-x.y)**2).mean(),positives=x.y.sum()))
    pd.DataFrame(groups).to_csv(out/'subgroups.csv',index=False)
    if args.mode=='storm':
        from .review import calibration
        selective_metrics=calibration(d,out)
        (out/'selective.json').write_text(json.dumps(selective_metrics))
        if args.log:
            with mlflow.start_run(run_name='abstention-and-budget'):
                mlflow.log_metrics({k:v for k,v in selective_metrics.items() if v is not None})
                for f in ['entropy-budget.csv','probability-budget.csv','abstention.csv']:
                    mlflow.log_artifact(str(out/f))
    if args.stress:
        stress=[]
        for mode in ['random','spatial','gradual','delay']:
            sim=corrupt(d,mode)
            altered=score(sim,'proxy',args.mode)
            altered['reports']=results['proxy'].reports
            stress.append(dict(failure=mode,**metrics(altered)[0]))
        pd.DataFrame(stress).to_csv(out/'stress.csv',index=False)
    table=pd.DataFrame(summary)
    table.to_csv(out/'metrics.csv',index=False)
    (out/'comparisons.json').write_text(json.dumps(comparisons,indent=2))
    o['environment']=env.p
    o['proxy']=results['proxy'].p
    o['source']=label
    o.to_json(out/'replay.json',orient='records',date_format='iso')
    cover=raw.groupby(['site','lon','lat']).status.apply(lambda x:(x=='complete').mean()).reset_index()
    fig,ax=plt.subplots()
    fig.colorbar(ax.scatter(cover.lon,cover.lat,c=cover.status,vmin=0,vmax=1),ax=ax)
    ax.set(title=label+' | Complete-window fraction',xlabel='Longitude',ylabel='Latitude')
    fig.savefig(out/'coverage.png')
    plt.close(fig)
    decision='NO SCIENTIFIC DECISION' if not args.input or not gates else ('REVIEW permissions and leakage' if all(gates.values()) else 'HOLD / PIVOT')
    report=f'# {label} | {decision}\n\nDevelopment only. Latest five storms excluded.\n\n{len(d)} eligible development rows, {d.storm.nunique()} storms.\n\n'
    report+='\n'.join(f'- {k} {"PASS" if v else "FAIL"}' for k,v in gates.items())
    report+='\n\n~~~\n'+table.to_string(index=False)+'\n~~~\n\n![Coverage](coverage.png)\n\n![Reliability](reliability.png)\n'
    (out/'report.md').write_text(report)
    print(label,decision,out)

if __name__=='__main__': main()
