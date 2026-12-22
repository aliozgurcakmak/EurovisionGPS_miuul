import unittest
import pandas as pd
from eurovision_gps.revision import actual,updates,build_data,OUT

class TestRevision(unittest.TestCase):
    def test_official_results(self):
        for year,n,winner,points in [(2025,57,'Austria',436),(2026,55,'Bulgaria',516)]:
            d=actual(year)
            self.assertEqual(len(d),n)
            self.assertTrue((d.Actual_Points==d.Actual_Jury+d.Actual_Televote).all())
            self.assertFalse(d.duplicated(['Stage','Country']).any())
            w=d[(d.Stage=='f')&(d.Actual_Rank==1)].iloc[0]
            self.assertEqual((w.Country,w.Actual_Points),(winner,points))
    def test_bilateral_totals(self):
        v=updates()
        for y in (2025,2026):
            a=actual(y)
            r=v[v.Year==y].groupby(['Stage','Country']).Points.sum()
            for d in a.itertuples():
                self.assertEqual(r.get((d.Stage,d.Country),0),d.Actual_Points)
    def test_inputs_boundary(self):
        h,x25,x26,_,_,_=build_data()
        self.assertLess(h.Year.max(),2025)
        self.assertEqual(len(x25[x25.Stage=='f']),37)
        self.assertEqual(len(x26[x26.Stage=='f']),35)
    def test_outputs_if_generated(self):
        p=OUT/'2025_CatBoost_Ridge_forecast.csv'
        if not p.exists():self.skipTest('run revision first')
        d=pd.read_csv(p)
        self.assertEqual(d[d.Stage=='f'].sort_values('Pred_Rank').Country.head(3).tolist(),['Sweden','Austria','France'])
        for y,n in [(2025,26),(2026,25)]:
            d=pd.read_csv(OUT/f'{y}_CatBoost_Ridge_forecast.csv')
            self.assertEqual((d.Stage=='f').sum(),n)
            for s in ['sf1','sf2']:self.assertEqual(((d.Stage==s)&(d.Pred_Rank<=10)).sum(),10)
if __name__=='__main__':unittest.main()
