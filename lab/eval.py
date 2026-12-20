import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score
from sklearn.model_selection import GroupKFold,LeaveOneGroupOut
from .models import predict,bayes

def split(d,mode):
    col={'storm':'storm','sensor':'site','space':'block','time':'storm'}[mode]
    if mode=='time':
        order=d.sort_values('start').storm.unique()
        for i in range(max(2,len(order)//2),len(order)):
            yield d[d.storm.isin(order[:i])],d[d.storm==order[i]]
        return
    cv=LeaveOneGroupOut() if mode=='storm' else GroupKFold(n_splits=min(5,d[col].nunique()))
    for a,b in cv.split(d,groups=d[col]):
        assert not set(d.iloc[a][col])&set(d.iloc[b][col])
        yield d.iloc[a],d.iloc[b]

def score(d,kind,mode):
    pieces=[]
    for a,b in split(d,mode):
        if a.y.nunique()<2: raise ValueError('Insufficient training classes')
        test=b.drop(columns=['depth','y','status'])
        if kind in ['joint','spatial']: p=bayes(a,test,kind=='spatial')
        else: p=predict(a,test,kind)
        pieces.append(b.assign(p=p))
    return pd.concat(pieces).sort_index()

def ranking(d,k=10,low=0):
    rows=[]
    for storm,g in d.groupby('storm'):
        c=g[g.reports<=low].sort_values(['p','site'],ascending=[False,True])
        top=c.head(k)
        positives=int(c.y.sum())
        recall=top.y.sum()/positives if positives and len(c)>k else np.nan
        rows.append(dict(storm=storm,candidates=len(c),positives=positives,recall=recall,false=int((1-top.y).sum())))
    return pd.DataFrame(rows).set_index('storm')

def paired(a,b):
    if set(zip(a.storm,a.site))!=set(zip(b.storm,b.site)): raise ValueError('Unequal cohorts')
    delta=(ranking(a).recall-ranking(b).recall).dropna().to_numpy()
    if not len(delta): return None
    rng=np.random.default_rng(20261219)
    lo,hi=np.quantile(rng.choice(delta,(10000,len(delta))).mean(axis=1),[.025,.975])
    return dict(n=len(delta),gain=float(delta.mean()),lower=float(lo),upper=float(hi),wins=float((delta>0).mean()))

def metrics(d):
    bins=d.groupby(np.minimum((10*d.p).astype(int),9)).agg(pred=('p','mean'),observed=('y','mean'),n=('y','size'))
    r=ranking(d)
    return dict(recall=r.recall.mean(),recall_low=ranking(d,low=1).recall.mean(),
        average_precision=average_precision_score(d.y,d.p),brier=((d.p-d.y)**2).mean(),
        false_per_storm=r.false.mean(),ece=np.average(abs(bins.pred-bins.observed),weights=bins.n)),bins

def selective(cal,test,alpha=.1):
    # Split conformal using a separate calibration cohort. No conditional guarantee.
    if set(cal.storm)&set(test.storm): raise ValueError('Calibration leakage')
    s=np.where(cal.y==1,1-cal.p,cal.p)
    if not len(s) or not 0<alpha<1: raise ValueError('Bad calibration')
    q=np.sort(np.r_[s,np.inf])[int(np.ceil((len(s)+1)*(1-alpha)))-1]
    zero=test.p<=q
    one=(1-test.p)<=q
    return np.where(zero^one,one.astype(int),-1)

def eig(p,sensitivity=1,specificity=1):
    from scipy.special import entr
    def entropy(x): return entr(x)+entr(1-x)
    return entropy(p*sensitivity+(1-p)*(1-specificity))-p*entropy(sensitivity)-(1-p)*entropy(specificity)

def diagnose(raw,d,comparison):
    r=ranking(d.assign(p=0.))
    n=r.positives.sum()
    return {'G1':bool(raw.storm.nunique()>=20),
            'G2':bool(n>=100 and (r.positives>0).sum()>=12 and r.positives.max()<=.3*n),
            'G3':bool(raw.status.isin(['complete','offline']).mean()>=.8),
            'G4':bool(raw.storm.nunique()>=5 and ((r.candidates>=20)&(r.positives>=2)).sum()>=10),
            'G5':bool(comparison and comparison['gain']>=.02 and comparison['wins']>=.5)}
