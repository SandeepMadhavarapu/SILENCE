"""Separate chronological development calibration and evaluation, without confirmation rows."""
from .models import predict
from .eval import selective,ranking,eig
import numpy as np

def calibration(d,out):
    order=d.sort_values('start').storm.unique()
    n=len(order)//4
    if n<1: raise ValueError('Insufficient storms')
    train=d[d.storm.isin(order[:-2*n])]
    cal=d[d.storm.isin(order[-2*n:-n])].copy()
    evaluation=d[d.storm.isin(order[-n:])].copy()
    for frame in [cal,evaluation]:
        frame['p']=predict(train,frame.drop(columns=['y','depth']),'proxy')
    result=selective(cal,evaluation)
    accepted=result!=-1
    evaluation['class_or_abstain']=result
    evaluation[['storm','site','p','class_or_abstain','y']].to_csv(out/'abstention.csv',index=False)
    ranking(evaluation.assign(p=eig(evaluation.p))).to_csv(out/'entropy-budget.csv')
    ranking(evaluation).to_csv(out/'probability-budget.csv')
    return dict(coverage=float(accepted.mean()),selective_error=float((result[accepted]!=evaluation.y.to_numpy()[accepted]).mean()) if accepted.any() else None)
