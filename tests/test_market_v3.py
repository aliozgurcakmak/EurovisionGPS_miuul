import unittest
import numpy as np
from eurovision_gps.market_v3 import inputs,build_features,EARLY,SEMI,BUDGET,SF_BUDGET
class MarketTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h,cls.m,cls.og,cls.a=inputs();cls.x=build_features(cls.h,cls.m,cls.og)
    def test_counts_and_budget(self):
        self.assertEqual(len(self.a),608)
        self.assertEqual(len(self.h[self.h.Year<=2024]),480)
        for y in (2025,2026):
            a=self.h[(self.h.Year==y)&(self.h.Stage=='f')]
            self.assertEqual(tuple(a[['Actual_Jury','Actual_Televote']].sum()),BUDGET[y])
            for stage,b in zip(('sf1','sf2'),SF_BUDGET[y]):
                self.assertEqual(self.h[(self.h.Year==y)&(self.h.Stage==stage)].Actual_Points.sum(),b)
    def test_freeze_and_probabilities(self):
        for y in EARLY:
            f=self.x[(self.x.Year==y)&(self.x.Mode=='early')]
            self.assertEqual(f.AsOf.unique().tolist(),[EARLY[y]])
            self.assertAlmostEqual(f.MarketP.sum(),1)
            for stage,date in zip(('sf1','sf2'),SEMI[y]):
                s=self.x[(self.x.Year==y)&(self.x.Stage==stage)]
                self.assertEqual(s.AsOf.unique().tolist(),[date])
                self.assertTrue(9.8<s.MarketP.sum()<10.2)
    def test_history_no_target_year(self):
        x=self.x[(self.x.Year==2025)&(self.x.Country=='Austria')].iloc[0]
        past=self.h[(self.h.Year<2025)&(self.h.Year>=2020)&(self.h.Stage=='f')&(self.h.Country=='Austria')]
        self.assertAlmostEqual(x.PastShare,past.TotalShare.mean())
    def test_restored_records(self):
        for y,stage,c,r,p in [(2022,'sf2','Romania',9,118),(2022,'sf2','San Marino',14,50),(2023,'sf1','Ireland',12,10)]:
            row=self.h[(self.h.Year==y)&(self.h.Stage==stage)&(self.h.Country==c)].iloc[0]
            self.assertEqual((row.Actual_Rank,row.Actual_Points),(r,p))
    def test_no_closed_archive_features(self):
        self.assertNotIn('SplitP',self.x.columns)
        self.assertTrue(self.x.source.str.contains('eurovoix.com').all())
if __name__=='__main__':unittest.main()
