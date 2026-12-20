"""Isolated synthetic software checks. No model promotion."""
import sys
import numpy as np
from .data import synthetic
from .run import prepare
from .models import bayes,predict
from .eval import split
from .extensions import graph_predict,topology

def main():
    d=prepare(synthetic())
    a,b=next(split(d,'storm'))
    b=b.drop(columns=['depth','y','status'])
    for name in sys.argv[1:] or ['xgboost','tda','graph','joint','spatial']:
        print('Checking synthetic',name,flush=True)
        if name=='xgboost': p=predict(a,b,name)
        elif name=='tda':
            diagrams=topology(b[['lat','lon']].to_numpy())
            assert len(diagrams)==2 and diagrams[0].shape[1]==2
            print('PASS',name,flush=True)
            continue
        elif name=='graph':
            x=a[['rain','elevation','impervious']].to_numpy()[:48]
            mask=np.arange(len(x))<32
            adj=np.abs(np.subtract.outer(np.arange(len(x)),np.arange(len(x))))==1
            p=graph_predict(x,adj,a.y.to_numpy()[:48],mask)[~mask]
        elif name in ['joint','spatial']: p=bayes(a,b,spatial=name=='spatial',draws=1200)
        else: raise ValueError(name)
        assert len(p)==(16 if name=='graph' else len(b))
        assert np.isfinite(p).all() and ((p>=0)&(p<=1)).all()
        print('PASS',name,len(p),flush=True)

if __name__=='__main__': main()
