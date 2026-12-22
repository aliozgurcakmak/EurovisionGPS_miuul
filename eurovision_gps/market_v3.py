"""Dated Eurovision market backtests (v3). No target-year outcome in model selection."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.metrics import brier_score_loss, log_loss
from catboost import CatBoostRegressor, CatBoostClassifier
from .revision import canon, actual

ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'data'/'market_v3'
O=ROOT/'outputs'/'market_v3'
YEARS=[2022,2023,2024,2025,2026]
EARLY={2022:'2022-05-07',2023:'2023-03-16',2024:'2024-05-06',2025:'2025-05-12',2026:'2026-05-10'}
# Common freeze before the first voting show in each edition.
SEMI={2022:('2022-05-09','2022-05-06'),2023:('2023-05-07','2023-05-07'),2024:('2024-05-04','2024-05-04'),2025:('2025-05-12','2025-05-10'),2026:('2026-05-10','2026-05-10')}
BUDGET={2022:(2320,2320),2023:(2146,2204),2024:(2146,2204),2025:(2146,2204),2026:(2030,2088)}
SF_BUDGET={2022:(2204,2436),2023:(1102,1160),2024:(1102,1160),2025:(1102,1160),2026:(2030,2146)}
ALIASES={'FYR Macedonia':'North Macedonia','Macedonia':'North Macedonia','Moldavia':'Moldova','The Netherlands':'The Netherlands'}
def country(x): return canon(ALIASES.get(str(x).strip(),str(x).strip()))
def inputs():
    h=pd.read_csv(D/'historical_results.csv')
    names=json.loads((ROOT/'data/raw/updates/0_countries.json').read_text())
    h['Country']=h.code.map(names).map(country)
    assert not h.Country.eq('nan').any()
    h=h.rename(columns={'year':'Year','stage':'Stage','rank':'Actual_Rank','points':'Actual_Points','jury':'Actual_Jury','public':'Actual_Televote'})
    # In the source a televote-only round has a single score named total.
    single=h.Actual_Jury.isna()&h.Actual_Televote.isna()
    assert h.loc[single,'Year'].ge(2023).all() and h.loc[single,'Stage'].ne('f').all()
    h.loc[single,'Actual_Jury']=0;h.loc[single,'Actual_Televote']=h.loc[single,'Actual_Points']
    cols=['Year','Stage','Country','Actual_Rank','Actual_Points','Actual_Jury','Actual_Televote']
    h=pd.concat([h[cols],actual(2025)[cols],actual(2026)[cols]],ignore_index=True)
    assert not h.duplicated(['Year','Stage','Country']).any()
    assert np.allclose(h.Actual_Points,h.Actual_Jury+h.Actual_Televote)
    for t,c in [('JuryShare','Actual_Jury'),('TeleShare','Actual_Televote'),('TotalShare','Actual_Points')]:
        h[t]=h[c]/h.groupby(['Year','Stage'])[c].transform('sum')
    h['Qualified']=h.Actual_Rank.le(10).astype(int)
    m=pd.read_csv(D/'dated_odds.csv');m.country=m.country.map(country)
    m['Position']=m.groupby(['year','date','market']).cumcount()+1
    assert not m.duplicated(['year','date','market','country']).any()
    assert m.pct.between(0,100).all()
    og=pd.read_csv(D/'ogae.csv');og.country=og.country.map(country)
    archive=pd.read_csv(D/'decimal_archive.csv');archive.Country=archive.Country.map(country)
    archive['Implied']=1/archive.Odd
    archive['NormalizedWithinStage']=archive.Implied/archive.groupby(['Year','Stage']).Implied.transform('sum')
    return h,m,og,archive
def history_features(x,h):
    # Source is prior year's result only, not the target year's voting graph.
    rows=[]
    for y,c in zip(x.Year,x.Country):
        prior=h[(h.Year<y)&(h.Year>=y-5)&(h.Country==c)]
        fp=prior[prior.Stage=='f'];sp=prior[prior.Stage!='f']
        rows.append([fp.TotalShare.mean() if len(fp) else 0,
                     fp.JuryShare.mean() if len(fp) else 0,
                     fp.TeleShare.mean() if len(fp) else 0,
                     sp.Qualified.mean() if len(sp) else .65,
                     len(fp),len(sp)])
    x[['PastShare','PastJury','PastTele','PastQual','PastFinals','PastSemis']]=rows
    return x
def build_features(h,m,og):
    rows=[]
    for y in YEARS:
        for key,market,date in [('early','winner',EARLY[y]),('late','final',None),('semi','sf1',SEMI[y][0]),('semi','sf2',SEMI[y][1])]:
            z=m[(m.year==y)&(m.market==market)]
            if date is None:date=z.date.max()
            z=z[z.date==date].copy()
            assert len(z)>0
            z=z.rename(columns={'country':'Country','year':'Year','pct':'OddsPct','date':'AsOf'})
            z['Stage']=market if key=='semi' else 'f';z['Mode']=key
            z['MarketP']=z.OddsPct/100
            if key!='semi':z['MarketP']=z.MarketP/z.MarketP.sum()
            z['LogP']=np.log(z.MarketP.clip(lower=.00001))
            z['RR']=1/z.Position
            z['RankPct']=1-(z.Position-1)/(len(z)-1)
            z['Censored']=z.censored.astype(int)
            # Reference: earliest dated same market. Late compares early full-field snapshot.
            old=m[(m.year==y)&(m.market==('winner' if key=='late' else market))&(m.date<date)]
            if len(old):
                old=old[old.date==old.date.min()][['country','pct','date']].rename(columns={'country':'Country','pct':'PriorPct','date':'PriorDate'})
                z=z.merge(old,on='Country',how='left')
            else:z['PriorPct']=np.nan;z['PriorDate']=None
            z['Days']=(pd.to_datetime(z.AsOf)-pd.to_datetime(z.PriorDate)).dt.days
            z['Slope']=(z.OddsPct-z.PriorPct)/z.Days
            z['LogChange']=np.log((z.OddsPct+.1)/(z.PriorPct+.1))
            z['MomentumMissing']=z.PriorPct.isna().astype(int)
            f=og[og.year==y][['country','points']].rename(columns={'country':'Country','points':'OGAE'})
            z=z.merge(f,on='Country',how='left')
            # Published OGAE positive-point table: unlisted = zero published points (not imputed votes).
            z.OGAE=z.OGAE.fillna(0);z['FanShare']=z.OGAE/f.OGAE.sum()
            z['LogFan']=np.log1p(z.OGAE);z['FanRank']=z.OGAE.rank(method='average',ascending=False)
            z['FanRR']=1/z.FanRank
            if key=='semi':
                w=m[(m.year==y)&(m.market=='winner')&(m.date<=EARLY[y])]
                w=w[w.date==w.date.max()][['country','pct']].rename(columns={'country':'Country','pct':'WinnerPct'})
                z=z.merge(w,on='Country',how='left');z['LogWinner']=np.log(z.WinnerPct.clip(lower=.05))
            z=history_features(z,h)
            rows.append(z)
    x=pd.concat(rows,ignore_index=True)
    x=x.merge(h,on=['Year','Stage','Country'],how='left',validate='many_to_one')
    # Full early competition field and pre-final field may include non-finalists/disqualifications.
    for y in YEARS:
        assert set(x[(x.Year==y)&(x.Mode=='early')].Country)==set(h[h.Year==y].Country)
        for stage in ('sf1','sf2'):
            assert set(x[(x.Year==y)&(x.Stage==stage)].Country)==set(h[(h.Year==y)&(h.Stage==stage)].Country)
        assert set(h[(h.Year==y)&(h.Stage=='f')].Country)<=set(x[(x.Year==y)&(x.Mode=='late')].Country)
    return x

M=['LogP','MarketP','RR','RankPct','Censored']
F=['LogFan','FanShare','FanRR']; H=['PastShare','PastJury','PastTele','PastQual','PastFinals','PastSemis']
T=['Slope','LogChange','MomentumMissing']
SETS={'market':M,'market_ogae':M+F,'market_history':M+H,'market_ogae_history':M+F+H,'market_ogae_momentum':M+F+T,'all':M+F+H+T}
def cols(name,semi=False):
    v=SETS[name].copy()
    if semi and name in ('market_ogae_history','market_ogae_momentum','all'):v+=['LogWinner']
    return v
def fitreg(kind,train,features,target,test):
    if kind=='ridge':model=make_pipeline(SimpleImputer(strategy='median',keep_empty_features=True),StandardScaler(),Ridge(alpha=12))
    elif kind=='forest':model=make_pipeline(SimpleImputer(strategy='median',keep_empty_features=True),RandomForestRegressor(n_estimators=160,min_samples_leaf=5,max_depth=4,random_state=42,n_jobs=1))
    elif kind=='cat':model=CatBoostRegressor(depth=3,iterations=100,learning_rate=.05,l2_leaf_reg=8,verbose=False,thread_count=1,random_seed=42,allow_writing_files=False)
    elif kind=='blend':return .6*fitreg('cat',train,features,target,test)+.4*fitreg('ridge',train,features,target,test)
    else:raise ValueError(kind)
    model.fit(train[features],train[target]);return np.maximum(model.predict(test[features]),.0001)
def fitclass(kind,train,features,test):
    if kind=='market':return test.MarketP.to_numpy()
    if kind=='logistic':model=make_pipeline(SimpleImputer(strategy='median',keep_empty_features=True),StandardScaler(),LogisticRegression(C=.2,max_iter=1000,random_state=42))
    elif kind=='forest':model=make_pipeline(SimpleImputer(strategy='median',keep_empty_features=True),RandomForestClassifier(n_estimators=160,min_samples_leaf=5,max_depth=4,random_state=42,n_jobs=1))
    elif kind=='cat':model=CatBoostClassifier(depth=3,iterations=100,learning_rate=.05,l2_leaf_reg=8,verbose=False,thread_count=1,random_seed=42,allow_writing_files=False)
    elif kind=='blend':return .5*fitclass('market',train,features,test)+.5*fitclass('logistic',train,features,test)
    else:raise ValueError(kind)
    model.fit(train[features],train.Qualified);return model.predict_proba(test[features])[:,1]
def fit_power(train,test,target,feature):
    # Learn concentration and fan blend on preceding years only; each season has equal weight.
    def power(z,alpha,w):
        p=z.MarketP.to_numpy().clip(min=.00001)**alpha;p=p/p.sum()
        fan=(z.FanShare.to_numpy()+.0005)**.65;fan=fan/fan.sum()
        return (1-w)*p+w*fan
    weights=[0.] if feature=='market' else [0.,.15,.3,.45]
    options=[]
    for a in (.20,.30,.40,.50,.60,.75,1.0):
        for w in weights:
            loss=np.mean([np.mean(abs(power(g,a,w)-g[target].to_numpy())) for _,g in train.groupby('Year')])
            options.append((loss,a,w))
    _,a,w=min(options)
    return power(test,a,w)
def final_predict(train,test,cfg,budget):
    p=test.copy(); kind,features=cfg
    for target,field,b in [('JuryShare','Pred_Jury',budget[0]),('TeleShare','Pred_Tele',budget[1])]:
        if kind=='power':pred=np.maximum(p.MarketP.to_numpy(),.00001)**.45
        elif kind=='power_fit':pred=fit_power(train,p,target,features)
        else:pred=fitreg(kind,train,cols(features),target,p)
        p[field]=pred/pred.sum()*b
    p['Pred_Points']=p.Pred_Jury+p.Pred_Tele
    return rank(p,'Pred_Points')
def rank(p,field):
    p=p.sort_values([field,'Position','Country'],ascending=[False,True,True]).copy()
    p['Pred_Rank']=np.arange(1,len(p)+1)
    return p
def final_metrics(p,y,truth):
    a=truth[(truth.Year==y)&(truth.Stage=='f')]
    z=p.drop(columns=['Actual_Rank','Actual_Points','Actual_Jury','Actual_Televote'],errors='ignore').merge(a[['Country','Actual_Rank','Actual_Points','Actual_Jury','Actual_Televote']],on='Country',how='outer')
    both=z.dropna(subset=['Pred_Rank','Actual_Rank'])
    e=both.Pred_Points-both.Actual_Points
    top=lambda k:int(len(set(z[z.Pred_Rank<=k].Country)&set(z[z.Actual_Rank<=k].Country)))
    return dict(Count=len(p),Actual_Count=len(a),Common=len(both),Top3=top(3),Top5=top(5),Top10=top(10),Winner=top(1),Point_MAE=abs(e).mean(),Point_RMSE=np.sqrt(np.mean(e**2)),Rank_MAE=abs(both.Pred_Rank-both.Actual_Rank).mean(),Spearman=spearmanr(both.Pred_Rank,both.Actual_Rank).statistic,Jury_MAE=abs(both.Pred_Jury-both.Actual_Jury).mean(),Tele_MAE=abs(both.Pred_Tele-both.Actual_Televote).mean(),All_Field_MAE=abs(z.Pred_Points.fillna(0)-z.Actual_Points.fillna(0)).mean())
def semi_predict(train,test,cfg,y):
    kind,feature=cfg
    p=test.copy()
    coherent=kind.startswith('coherent_')
    q=fitclass(kind.removeprefix('coherent_'),train,cols(feature,True),p)
    if coherent:
        # A fixed-size qualifier set demands sum P(Q)=10. Shift logits,
        # preserving rankings and requiring no target-year outcomes.
        qq=np.clip(q,.000001,.999999); logits=np.log(qq/(1-qq))
        lo,hi=-40.,40.
        for _ in range(60):
            mid=(lo+hi)/2; v=1/(1+np.exp(-(logits+mid)))
            if v.sum()>10:hi=mid
            else:lo=mid
        q=1/(1+np.exp(-(logits+(lo+hi)/2)))
    p['Pred_Qual_Prob']=q
    # Point forecast is a separately fitted, fixed ridge score-share model.
    s=fitreg('ridge',train,cols('market_ogae_history',True),'TotalShare',p)
    p['Pred_Points']=s/s.sum()*SF_BUDGET[y][int(p.Stage.iloc[0][-1])-1]
    p=rank(p,'Pred_Qual_Prob')
    return p
def semi_metrics(p):
    q=p.Pred_Qual_Prob.clip(.000001,.999999)
    t=p.Qualified.astype(int)
    hit=int(p.loc[p.Pred_Rank<=10,'Qualified'].sum())
    e=p.Pred_Points-p.Actual_Points
    return dict(Hits=hit,Brier=brier_score_loss(t,q),LogLoss=log_loss(t,q,labels=[0,1]),Point_MAE=abs(e).mean(),Spearman=spearmanr(p.Pred_Rank,p.Actual_Rank).statistic)
def predicted_field(x,y,s):
    early=x[(x.Year==y)&(x.Mode=='early')]
    sc=set(s.Country);selected=set(s[s.Pred_Rank<=10].Country)
    return early[(~early.Country.isin(sc))|early.Country.isin(selected)].copy()
def candidates(semi=False):
    if semi:return [('market','market'),('coherent_market','market')]+[(k,f) for k in ['logistic','forest','cat','blend'] for f in SETS]+[(k,f) for k in ['coherent_logistic','coherent_forest','coherent_cat','coherent_blend'] for f in ['market','market_ogae','all']]
    return [('power','market'),('power_fit','market'),('power_fit','market_ogae')]+[(k,f) for k in ['ridge','forest','cat','blend'] for f in SETS]
def main():
    O.mkdir(parents=True,exist_ok=True)
    h,m,og,archive=inputs(); x=build_features(h,m,og);archive.to_csv(O/'decimal_transforms.csv',index=False)
    h.to_csv(O/'reconciled_results.csv',index=False)
    keep=['Year','Stage','Mode','Country','AsOf','OddsPct','MarketP','Position','PriorPct','PriorDate','Slope','LogChange','MomentumMissing','OGAE','FanShare','PastShare','PastJury','PastTele','PastQual','Actual_Rank','Actual_Points','Actual_Jury','Actual_Televote']
    x[keep].to_csv(O/'features_audit.csv',index=False)
    validation=[]; predictions={}; metrics=[]; selected=[]
    # Each run caches historical-fold predictions. 2023–24 choose 2025; 2023–25 choose 2026.
    for y in YEARS[1:]:
        print('fold',y,flush=True)
        tr=x[(x.Year<y)&(x.Mode=='semi')];te=x[(x.Year==y)&(x.Mode=='semi')]
        for cfg in candidates(True):
            ps=pd.concat([semi_predict(tr,g,cfg,y) for _,g in te.groupby('Stage')])
            predictions[('semi',y,cfg)]=ps
            for stage,g in ps.groupby('Stage'):
                validation.append(dict(Mode='semi',Year=y,Stage=stage,Model=cfg[0],Features=cfg[1],**semi_metrics(g)))
        # Timing-specific final evaluation on observed finalists for model selection.
        for mode in ['early','late']:
            tr=x[(x.Year<y)&(x.Mode==mode)&x.Actual_Points.notna()]
            te=x[(x.Year==y)&(x.Mode==mode)]
            if mode=='early':te=te[te.Actual_Points.notna()] # conditional validation only; real early forecasts use semi-predicted field
            for cfg in candidates():
                p=final_predict(tr,te,cfg,BUDGET[y]);predictions[(mode,y,cfg)]=p
                validation.append(dict(Mode=mode,Year=y,Stage='f',Model=cfg[0],Features=cfg[1],**final_metrics(p,y,h)))
    v=pd.DataFrame(validation);v.to_csv(O/'candidate_validation.csv',index=False)
    def select(mode,y):
        a=v[(v.Mode==mode)&(v.Year<y)].copy()
        if mode=='semi':
            g=a.groupby(['Model','Features']).agg(Score=('Brier','mean'),Hits=('Hits','mean')).reset_index().sort_values(['Score','Hits','Model','Features'],ascending=[True,False,True,True])
        else:
            g=a.groupby(['Model','Features']).agg(Score=('Point_MAE','mean'),Rank=('Rank_MAE','mean')).reset_index().sort_values(['Score','Rank','Model','Features'])
        best=g.iloc[0];selected.append(dict(Mode=mode,Year=y,Model=best.Model,Features=best.Features,HistoricalScore=best.Score,ValidationYears=','.join(map(str,sorted(a.Year.unique())))))
        g.to_csv(O/f'leaderboard_{mode}_{y}.csv',index=False)
        return (best.Model,best.Features)
    for y in [2025,2026]:
        cfg=select('semi',y);p=predictions[('semi',y,cfg)].copy()
        base=predictions[('semi',y,('market','market'))].copy()
        for label,ps in [('selected',p),('market',base)]:
            ps['Model']=label;ps.to_csv(O/f'{y}_semi_{label}.csv',index=False)
            for stage,g in ps.groupby('Stage'):metrics.append(dict(Year=y,Mode='semi',Model=label,Stage=stage,**semi_metrics(g)))
        for mode in ['early','late']:
            cfg=select(mode,y)
            for label,setting in [('selected',cfg),('market_power',('power','market'))]:
                if mode=='early':
                    tr=x[(x.Year<y)&(x.Mode==mode)&x.Actual_Points.notna()]
                    test=predicted_field(x,y,p if label=='selected' else base)
                    pf=final_predict(tr,test,setting,BUDGET[y])
                else:pf=predictions[(mode,y,setting)].copy()
                pf['Model']=label
                pf.to_csv(O/f'{y}_{mode}_{label}.csv',index=False)
                metrics.append(dict(Year=y,Mode=mode,Model=label,Stage='f',**final_metrics(pf,y,h)))
                if label=='selected':
                    # Market rank baseline (independent of the points transformation), actual winner market signals.
                    act=h[(h.Year==y)&(h.Stage=='f')]
                    mr=pf.sort_values('OddsPct',ascending=False,kind='stable').Country.tolist()
                    print(y,mode,'chosen',setting,'top3',pf.Country.head(3).tolist(),'actual winner market position',mr.index(act.iloc[0].Country)+1 if act.iloc[0].Country in mr else None,flush=True)
            # Oracle-finalist early scores clearly distinguished from the operational pipeline.
            if mode=='early':
                for label,setting in [('selected',cfg),('market_power',('power','market'))]:
                    pf=predictions[(mode,y,setting)]
                    metrics.append(dict(Year=y,Mode='early_known_finalists_oracle',Model=label,Stage='f',**final_metrics(pf,y,h)))
    # Selection for the next unseen edition uses all completed historical validation folds.
    for mode in ('semi','early','late'):select(mode,2027)
    pd.DataFrame(selected).to_csv(O/'selected_models.csv',index=False);pd.DataFrame(metrics).to_csv(O/'test_metrics.csv',index=False)
    print(pd.DataFrame(metrics).to_string(index=False),flush=True)

if __name__=='__main__':main()
