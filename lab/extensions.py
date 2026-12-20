"""Opt-in methods for methodological experiments. Never called by baseline runs."""
import numpy as np
from scipy.optimize import minimize
from scipy.stats import genpareto

def authorize(name,approvals,baseline):
    if name not in approvals or not np.isfinite(baseline):
        raise PermissionError('Record a measured baseline and approval first')

def mnar(mu,low,high):
    if not 0<low<=high<=1 or np.any(np.asarray(mu)<0): raise ValueError('Invalid sensitivity assumptions')
    return np.asarray(mu)/high,np.asarray(mu)/low

def synthetic_control(target_pre,donors_pre,donors_post):
    n=donors_pre.shape[1]
    res=minimize(lambda w:np.mean((target_pre-donors_pre@w)**2),np.ones(n)/n,
        method='SLSQP',bounds=[(0,1)]*n,constraints={'type':'eq','fun':lambda w:w.sum()-1})
    if not res.success: raise ValueError(res.message)
    return donors_post@res.x,res.x

def cusum(residuals,drift=.25,limit=4):
    stat=0
    alerts=[]
    for i,x in enumerate(residuals):
        stat=max(0,stat-x-drift)
        if stat>=limit: alerts.append(i); stat=0
    return alerts

def hawkes_silence(times,start,end,mu,alpha,beta):
    if not (end>=start and mu>0 and 0<=alpha<beta): raise ValueError('Invalid process')
    history=np.asarray(times)
    if np.any(history>=start): raise ValueError('Future events')
    hazard=mu*(end-start)+alpha/beta*np.sum(np.exp(-beta*(start-history)))*(-np.expm1(-beta*(end-start)))
    return np.exp(-hazard)

def tail_probability(train,u,x):
    excess=train[train>u]-u
    if len(excess)<30 or x<u: raise ValueError('Insufficient excesses or invalid query')
    shape,_,scale=genpareto.fit(excess,floc=0)
    return len(excess)/len(train)*genpareto.sf(x-u,shape,scale=scale)

def topology(points):
    from ripser import ripser
    return ripser(points,maxdim=1)['dgms']

def graph_predict(X,adj,y,train_mask,steps=100):
    """Two graph convolutions over train-scaled features. No labels outside the mask."""
    import torch
    torch.manual_seed(20261219)
    A=torch.tensor(adj,dtype=torch.float32)+torch.eye(len(adj))
    D=torch.diag(A.sum(1).rsqrt())
    A=D@A@D
    x=torch.tensor(X,dtype=torch.float32)
    mask=torch.tensor(train_mask,dtype=torch.bool)
    labels=torch.tensor(np.asarray(y)[train_mask],dtype=torch.float32)
    first=torch.nn.Linear(x.shape[1],16)
    second=torch.nn.Linear(16,1)
    opt=torch.optim.Adam([*first.parameters(),*second.parameters()],lr=.01)
    def forward(): return second(A@torch.relu(first(A@x))).flatten()
    for _ in range(steps):
        opt.zero_grad()
        loss=torch.nn.functional.binary_cross_entropy_with_logits(forward()[mask],labels)
        loss.backward()
        opt.step()
    return forward().sigmoid().detach().numpy()

def corrupt(d,mode,seed=20261219):
    """Synthetic service-request perturbation. Physical outcomes never modified."""
    rng=np.random.default_rng(seed)
    q=d.copy()
    if mode=='random': q['reports']=rng.binomial(q.reports,.7)
    elif mode=='spatial': q.loc[q.block==rng.choice(q.block.unique()),['reports','other']]=0
    elif mode=='gradual':
        order=q.start.rank(method='dense',pct=True)
        q['reports']=rng.binomial(q.reports,1-.6*order)
    elif mode=='delay':
        q=q.sort_values('start')
        q['reports']=q.groupby('site').reports.shift().fillna(0).astype(int)
    else: raise ValueError(mode)
    return q.sort_index()

def bandit(training,reward,rounds=40):
    """Offline UCB bandit over synthetic failure modes. No test outcomes permitted."""
    arms=['random','spatial','gradual','delay']
    n=np.zeros(4)
    means=np.zeros(4)
    for t in range(rounds):
        j=t if t<4 else np.argmax(means+np.sqrt(2*np.log(t)/n))
        value=reward(corrupt(training,arms[j],t))
        n[j]+=1
        means[j]+=(value-means[j])/n[j]
    return dict(zip(arms,means))
