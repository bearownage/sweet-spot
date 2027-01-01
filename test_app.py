import unittest
from datetime import date
from refresh import eligible,replay
class Tests(unittest.TestCase):
    def test_windows(self):
        for day,start in enumerate([1020]*5+[720]*2,4):
            d=date(2027,1,day)
            assert not eligible(d,start)
            assert eligible(d,start+1)
    def test_maps(self):
        data=list(replay())
        assert len(data)==12
        r=next(x for x in data if x['time']=='7:55pm')
        assert r['choices']['1'][0]['seats']==['F9']
        assert r['choices']['2'][0]['seats']==['C14','C15']
