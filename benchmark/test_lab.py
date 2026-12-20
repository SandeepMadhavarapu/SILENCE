import unittest
import numpy as np
import pandas as pd
from fastapi.testclient import TestClient
from lab.app import app
from lab.data import synthetic,catalogue,utc
from lab.eval import split,ranking,paired,selective,eig
from lab.models import predict
from lab.run import prepare
from lab.extensions import mnar,cusum,synthetic_control,hawkes_silence,corrupt,authorize,tail_probability,bandit

class Lab(unittest.TestCase):
    def setUp(self):
        self.raw=synthetic()
        self.d=prepare(self.raw)
    def test_quarantine(self):
        self.assertFalse(set(self.raw.storm.unique()[-5:]) & set(self.d.storm))
        self.assertTrue((self.d.status=='complete').all())
    def test_split(self):
        for mode,key in [('storm','storm'),('sensor','site'),('space','block'),('time','storm')]:
            for a,b in split(self.d,mode):
                self.assertFalse(set(a[key])&set(b[key]))
                if mode=='time': self.assertLess(a.start.max(),b.start.min())
    def test_perturb(self):
        a,b=next(split(self.d,'storm'))
        for m in ['climatology','rain_rule','environment','raw','static','proxy']:
            np.testing.assert_array_equal(predict(a,b,m),predict(a,b.assign(depth=999,y=1-b.y),m))
    def test_unknown(self):
        bad=self.raw.copy()
        bad.loc[bad.status=='complete','depth']=np.nan
        with self.assertRaises(ValueError): prepare(bad)
    def test_utc(self):
        with self.assertRaises(ValueError): utc(['2020-01-01'])
    def test_catalogue(self):
        r=pd.DataFrame(dict(time=pd.date_range('2020-01-01',periods=80,freq='h',tz='UTC'),mm=0))
        r.loc[[15,17,40],'mm']=20
        self.assertEqual(len(catalogue(r)),2)
        with self.assertRaises(ValueError): catalogue(r.drop(12))
    def test_rank(self):
        d=pd.DataFrame(dict(storm=['a']*12,site=list('abcdefghijkl'),reports=[0]*11+[1],y=[1]+[0]*10+[1],p=[.5]*12))
        self.assertEqual(ranking(d).recall.iloc[0],1)
        self.assertEqual(paired(d,d)['gain'],0)
    def test_select(self):
        with self.assertRaises(ValueError): selective(self.d,self.d)
        a,b=next(split(self.d.assign(p=.2),'storm'))
        self.assertEqual(len(selective(a,b)),len(b))
        self.assertGreater(eig(.5),eig(.01))
    def test_failures(self):
        for mode in ['random','gradual','spatial','delay']:
            q=corrupt(self.d,mode)
            np.testing.assert_array_equal(q.y,self.d.y)
        self.assertEqual(len(bandit(self.d,lambda d:d.reports.mean(),8)),4)
    def test_identification(self):
        self.assertEqual(mnar(2,.25,.5),(4,8))
        self.assertTrue(cusum([-3,-3]))
        a=np.array([[1.,3.],[2.,4.]])
        z,w=synthetic_control(a[:,0],a,a)
        self.assertAlmostEqual(w.sum(),1)
        np.testing.assert_allclose(z,a[:,0],atol=.01)
    def test_optional_math(self):
        with self.assertRaises(PermissionError): authorize('graph',[],.2)
        self.assertAlmostEqual(hawkes_silence([],0,1,1,.2,1),np.exp(-1))
        with self.assertRaises(ValueError): hawkes_silence([1],0,1,1,.2,1)
        self.assertTrue(0<=tail_probability(np.arange(100.),50,60)<=1)
    def test_replay(self):
        c=TestClient(app)
        meta=c.get('/api/storms').json()
        self.assertEqual(meta['source'],'SYNTHETIC')
        s=meta['storms'][0]
        for reveal in [False,True]:
            r=c.get('/api/replay',params=dict(storm=s,reveal=reveal)).json()
            self.assertEqual('depth' in r[0],reveal)
            self.assertEqual('y' in r[0],reveal)
        self.assertEqual(c.get('/api/replay?storm=missing').status_code,404)
