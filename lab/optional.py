"""Opt-in synthetic research probes. No performance claim or automatic promotion."""
import argparse,json
import pandas as pd
import numpy as np
from .extensions import (authorize,bandit,graph_predict,hawkes_silence,tail_probability,topology)
from .data import synthetic
from .run import prepare
from .paths import report_dir
from .eval import split
from .models import predict,features
from scipy.spatial.distance import cdist

def main():
    p=argparse.ArgumentParser()
    p.add_argument('method',choices=['hawkes','tda','graph','evt','bandit'])
    p.add_argument('--approval-file',required=True)
    a=p.parse_args()
    with open(a.approval_file) as f: approvals=json.load(f)
    baseline=pd.read_csv(report_dir('SYNTHETIC','storm')/'metrics.csv').set_index('model')
    authorize(a.method,approvals['approved'],baseline.loc['environment','recall'])
    train,test=next(split(prepare(synthetic()),'storm'))
    if a.method=='hawkes':
        print('Illustrative fixed parameters, no fitted event times',hawkes_silence([-2,-1],0,1,.5,.1,1))
    elif a.method=='tda':
        print(topology(test.loc[test.reports==0,['lat','lon']].to_numpy()))
    elif a.method=='evt':
        print(tail_probability(train.rain.to_numpy(),train.rain.quantile(.9),train.rain.max()))
    elif a.method=='bandit':
        # Training-only synthetic sensitivity audit.
        print(bandit(train,lambda q:np.mean((predict(train,q,'proxy')-q.y)**2)))
    elif a.method=='graph':
        frame=pd.concat([train,test])
        # Within-episode edges only, no physical measurements in X.
        distance=cdist(frame[['lat','lon']],frame[['lat','lon']])
        same=np.equal.outer(frame.storm.to_numpy(),frame.storm.to_numpy())
        adjacency=(distance<.052)&same&(distance>0)
        mask=frame.storm.to_numpy()!=test.storm.iloc[0]
        values=features(frame,'environment')
        values=(values-values[mask].mean(0))/values[mask].std(0)
        y=frame.y.to_numpy().copy()
        y[~mask]=-1
        pr=graph_predict(values,adjacency,y,mask)
        print('One synthetic fold Brier',np.mean((pr[~mask]-test.y.to_numpy())**2))

if __name__=='__main__': main()
