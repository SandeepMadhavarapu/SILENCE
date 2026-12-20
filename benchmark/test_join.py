import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import pandas as pd
from lab.data import build
from lab.sources import map_requests

class Join(unittest.TestCase):
    def test_review(self):
        q=pd.DataFrame(dict(complaint_type=['a'],descriptor=['b']))
        with self.assertRaises(ValueError): map_requests(q,q.assign(flood=2))
        self.assertEqual(map_requests(q,q.assign(flood=1)).flood.item(),1)

    def test_join(self):
        with TemporaryDirectory() as temp:
            p=Path(temp)
            def put(name,body): (p/(name+'.csv')).write_text(body)
            put('sites','site,area,block,lat,lon,elevation,impervious,group\ns,A,B,40,-74,10,0.4,g')
            put('storms','storm,start,end,requests_complete\nW,2020-01-02T00:00Z,2020-01-02T00:02Z,1')
            put('requests','id,time,area,flood\nx,2020-01-02T00:00Z,A,0\ny,2020-01-02T00:02Z,A,1')
            put('history','area,storm,expected,base,asof\nA,W,5,0.3,2020-01-01T00:00Z')
            put('rain','site,storm,rain_mm\ns,W,21')
            a='site,time,depth_mm,online,qc\ns,2020-01-02T00:00Z,0,1,1'
            put('minute',a)
            self.assertEqual(build(p).status.item(),'unknown')
            put('minute',a+'\ns,2020-01-02T00:01Z,101,1,1')
            x=build(p)
            self.assertEqual(x.depth.item(),101)
            self.assertEqual(x.reports.item(),0)
            self.assertEqual(x.other.item(),1)
            put('history','area,storm,expected,base,asof\nA,W,5,0.3,2020-01-02T00:00Z')
            with self.assertRaises(ValueError): build(p)
