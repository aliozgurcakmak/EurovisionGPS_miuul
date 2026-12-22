"""Separate closed-market diagnostics. Not a prospective backtest."""
import numpy as np
import pandas as pd
from .market_v3 import O,D,inputs,build_features,fitreg,final_predict,final_metrics,country,rank,BUDGET,cols

def main():
    h,m,og,arc=inputs();x=build_features(h,m,og)
    sel=pd.read_csv(O/'selected_models.csv')
    v=pd.read_csv(O/'candidate_validation.csv')
    metrics=[]
    # Freeze announced pre-jury lineup, then substitute the dated May 16 snapshots after jury voting.
    # This is a sensitivity test after part of the outcome was voted, not an equal-cutoff test.
    live=pd.read_csv(D/'live_final_2026.csv');live.country=live.country.map(country)
    train=x[(x.Year<2026)&(x.Mode=='late')&x.Actual_Points.notna()]
    cfg=tuple(sel[(sel.Year==2026)&(sel.Mode=='late')][['Model','Features']].iloc[0])
    for i,(url,g) in enumerate(live.groupby('source')):
        p=x[(x.Year==2026)&(x.Mode=='late')].drop(columns=['OddsPct','Position']).merge(g[['country','pct']].rename(columns={'country':'Country','pct':'OddsPct'}),on='Country')
        p=p.sort_values('OddsPct',ascending=False,kind='stable').reset_index(drop=True)
        p['Position']=np.arange(1,len(p)+1);p['MarketP']=p.OddsPct/p.OddsPct.sum();p['LogP']=np.log(p.MarketP);p['RR']=1/p.Position;p['RankPct']=1-(p.Position-1)/(len(p)-1);p['Slope']=(p.OddsPct-p.PriorPct)/(p.Days+1);p['LogChange']=np.log((p.OddsPct+.1)/(p.PriorPct+.1))
        p['AsOf']='2026-05-16';p['source']=url
        p=final_predict(train,p,cfg,BUDGET[2026]);p['Timing']='After jury voting; before live final; diagnostic only'
        p.to_csv(O/f'2026_live_sensitivity_{i+1}.csv',index=False)
        metrics.append(dict(Year=2026,Mode='live_after_jury',Model=cfg[0],Features=cfg[1],Source=url,**final_metrics(p,2026,h)))
    # The closed archives verify dates by bookmaker (some later than the show) and do not
    # certify a common pre-vote timestamp. Do NOT add to the strict feature table.
    z=pd.read_csv(D/'split_market_archive.csv');z.country=z.country.map(country)
    z=z.rename(columns={'country':'Country','year':'Year'})
    z['SplitP']=z.pct/z.groupby(['Year','market']).pct.transform('sum')
    z['SplitLog']=np.log(z.SplitP.clip(lower=.00001))
    z['BookImplied']=1/z.median_decimal
    z['BookP']=z.BookImplied/z.groupby(['Year','market']).BookImplied.transform('sum')
    z['BookLog']=np.log(z.BookP.clip(lower=.00001));z['SplitRR']=1/z.position
    f=x[(x.Mode=='late')&x.Actual_Points.notna()].copy()
    for y in (2025,2026):
        p=f[f.Year==y].copy()
        for k in ('split_power','split_ridge'):
            pp=p.copy()
            for market,target,field,b in [('jury','JuryShare','Pred_Jury',BUDGET[y][0]),('tele','TeleShare','Pred_Tele',BUDGET[y][1])]:
                q=f.merge(z[z.market==market][['Year','Country','SplitP','SplitLog','BookP','BookLog','SplitRR']],on=['Year','Country'],validate='one_to_one')
                tr=q[q.Year<y];te=q[q.Year==y].set_index('Country').loc[pp.Country].reset_index()
                if k=='split_power':pred=te.BookP.to_numpy()**.45
                else:pred=fitreg('ridge',tr,['SplitLog','BookLog','SplitRR','LogP','LogFan','PastJury','PastTele'],target,te)
                pp[field]=pred/pred.sum()*b
            pp['Pred_Points']=pp.Pred_Jury+pp.Pred_Tele;pp=rank(pp,'Pred_Points')
            pp['Timing']='Closed archive: cutoff unverified, retrospective diagnostic only'
            pp.to_csv(O/f'{y}_{k}_diagnostic.csv',index=False)
            metrics.append(dict(Year=y,Mode='closed_split_archive',Model=k,Features='jury/televote markets; separate shares',Source='Eurovisionworld closed odds archive',**final_metrics(pp,y,h)))
    h.groupby(['Year','Stage']).agg(Entries=('Country','size'),Total=('Actual_Points','sum'),Jury=('Actual_Jury','sum'),Tele=('Actual_Televote','sum'),Mean=('Actual_Points','mean'),SD=('Actual_Points','std'),Max=('Actual_Points','max')).reset_index().to_csv(O/'edition_eda.csv',index=False)
    m.groupby(['year','date','market']).agg(Entries=('country','size'),PercentSum=('pct','sum'),Censored=('censored','sum')).reset_index().to_csv(O/'market_coverage.csv',index=False)
    q=m.merge(h[(h.Stage=='f')&(h.Actual_Rank==1)][['Year','Country','Actual_Points']].rename(columns={'Year':'year','Country':'country'}),on=['year','country'])
    q=q[q.market.isin(['winner','final'])]
    q[['year','date','market','country','Position','pct','Actual_Points','source']].to_csv(O/'winner_market_audit.csv',index=False)
    pd.DataFrame(metrics).to_csv(O/'diagnostic_metrics.csv',index=False)
    print(pd.DataFrame(metrics)[['Year','Mode','Model','Top3','Top10','Point_MAE','Rank_MAE','Spearman']].to_string(index=False))
if __name__=='__main__':main()
