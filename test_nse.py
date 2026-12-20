import unittest
from screen import passes, metrics, D
from intraday import signal, datetime, IST

class TestNSE(unittest.TestCase):
    def test_edges(self):
        self.assertTrue(passes(31,1001,D('2.7'),10))
        for row in [(30,1001,3,11),(31,1000,3,11),(31,1001,2.69,10),(31,1001,3,9.99)]:
            self.assertFalse(passes(*row))

    def test_windows(self):
        r=dict(HIGH_PRICE='102.7',LOW_PRICE='100',TURNOVER_LACS='1000',CLOSE_PRICE='101')
        self.assertEqual(metrics([r]*10+[dict(r,TURNOVER_LACS='100')]*10,20),
                         (101,D('2.7'),10))

    def test_intraday(self):
        start=datetime.datetime(2026,12,21,9,15,tzinfo=IST)
        at=lambda m:start+datetime.timedelta(minutes=m)
        bars=[dict(start=at(i*5),h=c+1,l=99,c=c) for i,c in enumerate([100,100,100,102,103])]
        self.assertEqual(signal(bars,at(19)),'WAIT')
        self.assertIn('LONG_PAPER',signal(bars,at(20)))
        self.assertEqual(signal(bars,at(25)),'NO_NEW_BREAKOUT')
        self.assertEqual(signal(bars[1:],at(20)),'MISSING_OR_DUPLICATE')
        self.assertEqual(signal(bars,at(345)),'CLOSED')
