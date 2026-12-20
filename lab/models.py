import numpy as np
from scipy.special import expit, logit
from scipy.stats import nbinom
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ENV=['rain','elevation','impervious']

def features(d,kind):
    x=d[ENV].to_numpy(float)
    if kind=='environment': return x
    x=np.c_[x,np.log1p(d.reports)]
    if kind=='raw': return x
    x=np.c_[x,d.base]
    if kind=='static': return x
    if kind!='proxy': raise ValueError(kind)
    return np.c_[x,np.log((1+d.other)/(1+d.expected))]

def predict(train,test,kind):
    y=train.y.to_numpy()
    if kind=='climatology': return np.full(len(test),y.mean())
    if kind=='rain_rule': return (test.rain>=30).astype(float).to_numpy()
    if kind=='xgboost':
        from xgboost import XGBClassifier
        model=XGBClassifier(n_estimators=80,max_depth=3,learning_rate=.05,n_jobs=1,random_state=20261219)
        kind='environment'
    else: model=make_pipeline(StandardScaler(),LogisticRegression(max_iter=500))
    return model.fit(features(train,kind),y).predict_proba(features(test,kind))[:,1]

def bayes(train,test,spatial=False,scale=1.0,draws=500):
    """Shared Bernoulli hazard and class-conditional NB2 count likelihood.
    base is an externally stipulated offset, not an identified reporting probability.
    """
    import pymc as pm
    import pytensor.tensor as pt
    from scipy.spatial.distance import cdist
    scaler=StandardScaler().fit(features(train,'environment'))
    x=scaler.transform(features(train,'environment'))
    xt=scaler.transform(features(test,'environment'))
    y=train.y.to_numpy()
    def offset(d):
        return np.minimum(d.base.to_numpy()*scale,.999),np.log((1+d.other.to_numpy())/(1+d.expected.to_numpy()))
    b,v=offset(train)
    bt,vt=offset(test)
    if spatial:
        import pandas as pd
        loc=pd.concat([train,test]).drop_duplicates('site').set_index('site')
        a=loc.index.get_indexer(train.site)
        t=loc.index.get_indexer(test.site)
        xy=loc[['lat','lon']].to_numpy()*[1,.76]
        dist=cdist(xy,xy)
        W=np.zeros_like(dist)
        for i,row in enumerate(dist): W[i,np.argsort(row)[1:5]]=1
        W=np.maximum(W,W.T)
        if np.diag(W).any(): raise ValueError('Co-located sites')
    with pm.Model():
        logits=pm.Normal('bias',0,2)+pt.dot(x,pm.Normal('beta',0,1,shape=x.shape[1]))
        if spatial:
            # Constrained ICAR: remove all component-constant null directions.
            values,vectors=np.linalg.eigh(np.diag(W.sum(axis=1))-W)
            keep=values>1e-9
            if not keep.any(): raise ValueError('No connected sites')
            basis=vectors[:,keep]/np.sqrt(values[keep])
            z=pm.Normal('spatial_z',0,1,shape=int(keep.sum()))
            effect=pm.Deterministic('effect',pt.dot(basis,z))*pm.HalfNormal('sigma',1)
            logits=logits+effect[a]
        pm.Bernoulli('physical',logit_p=logits,observed=y)
        gamma=pm.HalfNormal('gamma',1)
        rate=pm.Normal('rate',0,2,shape=2)
        phi=pm.HalfNormal('phi',3)
        r=pt.sigmoid(logit(b)+gamma*v)
        pm.NegativeBinomial('counts',mu=pt.exp(rate[y])*r,alpha=phi,observed=train.reports.to_numpy())
        idata=pm.sample(draws=draws,tune=draws,chains=2,cores=1,random_seed=20261219,target_accept=.95)
    import arviz as az
    if idata.sample_stats.diverging.sum().item() or az.rhat(idata).to_array().max().item()>1.01:
        raise RuntimeError('Posterior diagnostics failed')
    def samples(k):
        v=idata.posterior[k].values
        return v.reshape((-1,)+v.shape[2:])
    logits=samples('bias')[:,None]+samples('beta')@xt.T
    if spatial: logits+=samples('effect')[:,t]*samples('sigma')[:,None]
    r=expit(logit(bt)+samples('gamma')[:,None]*vt)
    phi=samples('phi')[:,None]
    def ll(k):
        mu=r*np.exp(samples('rate')[:,k,None])
        return nbinom.logpmf(test.reports.to_numpy(),phi,phi/(phi+mu))
    # Integrate joint masses before conditioning on the observed count.
    from scipy.special import logsumexp,log_expit
    return expit(logsumexp(log_expit(logits)+ll(1),axis=0)-logsumexp(log_expit(-logits)+ll(0),axis=0))
