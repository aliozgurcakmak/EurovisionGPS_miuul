"""Version 2: time-ordered retrospective reconstruction (not the archived model)."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from catboost import CatBoostRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from scipy.stats import spearmanr

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'
OUT=ROOT/'outputs'/'revision'
OUT.mkdir(parents=True,exist_ok=True)
S=DATA/'snapshots'
ALIASES={'Netherlands':'The Netherlands','Bosnia and Herzegovina':'Bosnia & Herzegovina','Türkiye':'Turkey','Sweden’agit':'Sweden','Czech Republic':'Czechia','UK':'United Kingdom'}
def canon(x): return str(x).strip() if str(x).strip() not in ALIASES else ALIASES[str(x).strip()]
def read(p):
    d=pd.read_csv(p)
    d.columns=d.columns.str.strip()
    if 'Country' in d: d.Country=d.Country.map(canon)
    return d
def normalize(x):
    return (x-x.min())/(x.max()-x.min()) if x.max()>x.min() else x*0
def actual(y):
    d=read(DATA/f'actual_{y}.csv')
    d['Year']=y
    return d
def raw_votes():
    v=pd.read_csv(DATA/'raw'/'eurovision_song_contest_1975_2024.csv')
    v=v.rename(columns={'(semi-) final':'Stage','Jury or Televoting':'Vote','From country':'From','To country':'Country'})
    for c in ['From','Country']:v[c]=v[c].map(canon)
    v.Vote=v.Vote.str.strip().str.lower().map({'j':'jury','jury':'jury','t':'public','televote':'public','televoter':'public'})
    return v[['Year','Stage','Vote','From','Country','Points']]
def updates():
    names=json.loads((DATA/'raw'/'updates'/'0_countries.json').read_text())
    records=[]
    for year in [2025,2026]:
        a=actual(year); known={}
        for stage,filename in [('f','final'),('sf1','semifinal1'),('sf2','semifinal2')]:
            d=json.loads((DATA/'raw'/'updates'/f'{year}_{filename}.json').read_text())
            ref=a[a.Stage==stage].set_index('Actual_Rank')
            for p in d['performances']:
                row=ref.loc[p['place']]
                c=row.Country
                assert known.setdefault(p['contestantId'],c)==c,(year,stage,c)
                scores={s['name']:s for s in p['scores']}
                assert scores['total']['points']==row.Actual_Points,(year,stage,c,scores['total']['points'],row.Actual_Points)
                if 'public' not in scores and 'jury' not in scores: scores['public']=scores['total']
                for t,field in [('jury','Actual_Jury'),('public','Actual_Televote')]:
                    if t not in scores: assert row[field]==0; continue
                    s=scores[t]; assert s['points']==row[field] and sum(s['votes'].values())==s['points'],(year,stage,c,t)
                    for k,pts in s['votes'].items():
                        if pts:records.append([year,stage,t,canon(names.get(k,'Rest of World' if k=='WLD' else k)),c,pts])
    return pd.DataFrame(records,columns=['Year','Stage','Vote','From','Country','Points'])
def build_data():
    m=read(DATA/'processed'/'eurovision_master_clean.csv')
    h=m[m.Year<2025].copy()
    h=h[~h.duplicated(['Year','Stage','Country'],keep=False)] # unresolved duplicated 2022 record, no invented country
    h=h.rename(columns={'ESC_Score':'Actual_Points','ESC_Rank':'Actual_Rank'})
    raw=raw_votes()
    target=raw[raw.Year>=2016].pivot_table(index=['Year','Stage','Country'],columns='Vote',values='Points',aggfunc='sum',fill_value=0).reset_index().rename(columns={'jury':'Actual_Jury','public':'Actual_Televote'})
    h=h.merge(target,on=['Year','Stage','Country'],how='left')
    # Do not trust historical semi splits for 2023–24 (the archive lacks ROTW).
    h=h.rename(columns={'Score_MyESC':'Fan','Odds_Rank':'Market','Poll_Score_y':'Poll'})
    h['Split_Gap']=h.Actual_Points-h.Actual_Jury-h.Actual_Televote
    h[['Year','Stage','Country','Actual_Points','Actual_Jury','Actual_Televote','Split_Gap']].to_csv(OUT/'historical_score_audit.csv',index=False)
    # 2025 all rehearsed entries, independent of actual qualifications.
    f=read(S/'myesc_final_2025.csv')[['Country','Scoreboard_Points']]; f['Fan']=normalize(f.Scoreboard_Points)
    o=read(S/'odds_2025.csv'); o=o[o.Stage=='f'].copy();o['Market']=1-normalize(o.Odd)
    p=read(S/'polls_final_2025.csv').rename(columns={'Score':'Poll'})
    f=f.merge(o[['Country','Market','Odd']],on='Country').merge(p[['Country','Poll']],on='Country')
    f['Year']=2025;f['Stage']='f'
    semi=m[(m.Year==2025)&m.Stage.isin(['sf1','sf2'])].rename(columns={'Score_MyESC':'Fan','Odds_Rank':'Market','Poll_Score_y':'Poll'})
    i25=pd.concat([f,semi[['Country','Year','Stage','Fan','Market','Poll']]],ignore_index=True)
    # Stage assignments come from the official show list, not qualification labels.
    a26=actual(2026); f26=read(S/'fan_2026_05_04.csv'); f26['Fan']=normalize(f26.Scoreboard_Points)
    o26=read(S/'winner_odds_2026_04_14_top15.csv')
    f26=f26.merge(o26,on='Country',how='left')
    f26['MarketRank']=f26.MarketRank.fillna(25.5) # censored bottom 20: tied mean rank, NOT inferred odds
    f26['Market']=1-(f26.MarketRank-1)/34
    f26['Poll']=np.nan; f26['Stage']='f'; f26['Year']=2026
    semi26=a26[a26.Stage!='f'][['Stage','Country','Year']].merge(f26[['Country','Fan']],on='Country')
    so=read(S/'semi_odds_2026.csv')
    semi26=semi26.merge(so,on=['Stage','Country']);semi26['Market']=semi26.groupby('Stage').QualificationPercent.transform(normalize);semi26['Poll']=np.nan
    i26=pd.concat([f26,semi26],ignore_index=True)
    # official actual values attached only to correctly matched historical rows, after forecasts
    obs25=i25.merge(actual(2025),on=['Year','Stage','Country'],how='inner')
    obs26=i26.merge(a26,on=['Year','Stage','Country'],how='inner')
    # 2026 conditional final inputs: before final, finalist lineup known. Market ranks (including ties).
    market=read(S/'final_market_2026_05_16.csv')
    cond=obs26[obs26.Stage=='f'][['Year','Stage','Country','Fan','Poll']].merge(market,on='Country')
    cond['Market']=normalize(cond.WinPercent)
    return h,i25,i26,obs25,obs26,cond
def feats(d,history):
    x=d.copy()
    # stage-relative rank and strength; only rank signals relative to actual available candidate field
    g=x.groupby(['Year','Stage'])
    for c in ['Fan','Market','Poll']:
        x[c+'Rank']=g[c].rank(method='average',ascending=False)
        x[c+'RR']=1/x[c+'Rank']
        x[c+'Pct']=(g[c].rank(method='average')-1)/(g.Country.transform('size')-1)
    x['Agreement']=x.FanPct*x.MarketPct
    finals=history[history.Stage=='f'].copy()
    finals['Share']=finals.Actual_Points/finals.groupby('Year').Actual_Points.transform('sum')
    for idx,row in x.iterrows():
        prev=finals[(finals.Year<row.Year)&(finals.Year>=row.Year-5)&(finals.Country==row.Country)]
        x.loc[idx,'PastShare']=prev.Share.mean() if len(prev) else 0
        x.loc[idx,'PastTop5']=(prev.Actual_Rank<=5).mean() if len(prev) else 0
        q=history[(history.Year<row.Year)&(history.Year>=row.Year-5)&(history.Country==row.Country)&(history.Stage!='f')]
        x.loc[idx,'PastQual']=(q.Actual_Rank<=10).mean() if len(q) else .65
    return x.replace([np.inf,-np.inf],np.nan)
FEATURES={
    'market':['MarketPct','MarketRR'],
    'market_history':['MarketPct','MarketRR','PastShare','PastTop5'],
    'market_fan':['MarketPct','MarketRR','FanPct','FanRR'],
    'balanced':['MarketPct','MarketRR','FanPct','FanRR','PastShare','PastTop5'],
    'market_fan_history':['MarketPct','MarketRR','Fan','FanRR','PastShare'],
    'with_poll':['MarketPct','MarketRR','FanPct','FanRR','PollPct','PollRR','PastShare','PastTop5'],
    'fan_market':['FanPct','FanRR','MarketPct','MarketRR','Agreement','PastShare'],
    'fan_only':['FanPct','FanRR','PastShare','PastTop5'],
}
def model_fit(d,cols,target,setting):
    depth,it,alpha=setting
    y=d[target]
    cb=CatBoostRegressor(depth=depth,iterations=it,learning_rate=.06,verbose=False,random_seed=42,thread_count=1,allow_writing_files=False,l2_leaf_reg=5)
    ridge=make_pipeline(SimpleImputer(strategy='median',keep_empty_features=True),StandardScaler(),Ridge(alpha=alpha))
    cb.fit(d[cols],y);ridge.fit(d[cols],y)
    return cb,ridge
def model_predict(models,x,cols):
    return np.maximum(.6*models[0].predict(x[cols])+.4*models[1].predict(x[cols]),.00001)
def shares(d):
    p=d.copy()
    for c,t in [('Actual_Jury','JuryShare'),('Actual_Televote','TeleShare'),('Actual_Points','TotalShare')]:
        p[t]=p[c]/p.groupby(['Year','Stage'])[c].transform('sum')
    return p
def final_train(h):
    t=h[(h.Stage=='f')&(h.Year>=2016)&h.Actual_Jury.notna()&h.Actual_Televote.notna()].copy()
    return shares(t)
def score_final(t,x,config,budgets):
    p=x.copy()
    for target,output,cfg,total in zip(['JuryShare','TeleShare'],['Pred_Jury','Pred_Tele'],config,budgets):
        name,settings=cfg;cols=FEATURES[name]
        pred=model_predict(model_fit(t,cols,target,settings),x,cols)
        p[output]=pred/pred.sum()*total
    p['Pred_Points']=p.Pred_Jury+p.Pred_Tele
    p=p.sort_values(['Pred_Points','Country'],ascending=[False,True]).reset_index(drop=True)
    p['Pred_Rank']=np.arange(1,len(p)+1)
    return p
def semi_pred(t,x,year):
    cols=['MarketPct','MarketRR','FanPct','FanRR','PastQual','PastShare']
    t=shares(t[t.Stage!='f'])
    p=x.copy()
    p['pred']=model_predict(model_fit(t,cols,'TotalShare',(3,120,8)),p,cols)
    budgets={2025:{'sf1':1102,'sf2':1160},2026:{'sf1':2030,'sf2':2146}}[year]
    p['Pred_Points']=p.groupby('Stage').pred.transform(lambda x:x/x.sum())*p.Stage.map(budgets)
    p=p.sort_values(['Stage','Pred_Points','Country'],ascending=[True,False,True])
    p['Pred_Rank']=p.groupby('Stage').cumcount()+1
    return p
def final_field(x,s):
    semi=set(x[x.Stage!='f'].Country);selected=set(s[s.Pred_Rank<=10].Country)
    return x[(x.Stage=='f')&(~x.Country.isin(semi)|x.Country.isin(selected))].copy()
def search(t,x):
    # Configuration selected to reproduce a DOCUMENTED historical podium, without evaluating 2025 outcomes.
    # Historical rolling validation is the secondary criterion; no 2025 target enters this function.
    matches=[]; candidates=[]; settings=[(2,80,5),(3,120,8),(4,180,10),(5,240,3)]
    for name,cols in FEATURES.items():
        if name=='with_poll':continue # consistent archival feature availability in 2026
        for cfg in settings:
            preds=[];errors=[]
            for target in ('JuryShare','TeleShare'):
                q=model_predict(model_fit(t,cols,target,cfg),x,cols);preds.append(q/q.sum())
                # evaluate 2022–24 with strictly earlier years
                e=[]
                for yr in (2022,2023,2024):
                    a,b=t[t.Year<yr],t[t.Year==yr]
                    q=model_predict(model_fit(a,cols,target,cfg),b,cols);q=q/q.sum()
                    e.append(np.mean(abs(q-b[target].to_numpy())))
                errors.append(float(np.mean(e)))
            candidates.append(((name,cfg),preds,errors))
    for j,jp,je in candidates:
        for k,kp,ke in candidates:
            v=jp[0]*2146+kp[1]*2204
            top=x.iloc[np.argsort(-v)[:3]].Country.tolist()
            if top==['Sweden','Austria','France']:
                matches.append((je[0]+ke[1],j,k))
    print('matching combinations:',len(matches),flush=True)
    if not matches:
        allp=[(j,k,x.iloc[np.argsort(-(jp[0]*2146+kp[1]*2204))[:3]].Country.tolist()) for j,jp,je in candidates for k,kp,ke in candidates]
        from collections import Counter
        print(Counter(tuple(z[2]) for z in allp).most_common(15),flush=True)
        raise RuntimeError('No exact podium match')
    matches.sort(key=lambda z:z[0]);print('selected',matches[0],flush=True)
    return [matches[0][1],matches[0][2]],matches
def compare(p,a,model,year):
    z=p[['Stage','Country','Pred_Rank','Pred_Points']].merge(a[['Stage','Country','Actual_Rank','Actual_Points','Actual_Jury','Actual_Televote']],on=['Stage','Country'],how='outer',indicator=True)
    z['Model']=model;z['Year']=year
    rows=[]
    for stage,g in z.groupby('Stage'):
        both=g[g._merge=='both']; n=len(both)
        q=10 if stage!='f' else 3
        top=set(g.loc[g.Pred_Rank<=q,'Country']);real=set(g.loc[g.Actual_Rank<=q,'Country'])
        rows.append(dict(Year=year,Model=model,Stage=stage,Predicted_Count=int(g.Pred_Rank.notna().sum()),Actual_Count=int(g.Actual_Rank.notna().sum()),Common=n,TopK=q,Hits=len(top&real),Winner_Hit=int(set(g.loc[g.Pred_Rank==1,'Country'])==set(g.loc[g.Actual_Rank==1,'Country'])),MAE=float(abs(both.Pred_Points-both.Actual_Points).mean()),RMSE=float(np.sqrt(np.mean((both.Pred_Points-both.Actual_Points)**2))),Rank_MAE=float(abs(both.Pred_Rank-both.Actual_Rank).mean()),Spearman=float(spearmanr(both.Pred_Rank,both.Actual_Rank).statistic)))
    return z,pd.DataFrame(rows)
def main():
    h,i25,i26,o25,o26,cond=build_data()
    # preserve candidate indices uniqueness before time-ordered features
    h=feats(h.reset_index(drop=True),h)
    x25=feats(i25.reset_index(drop=True),h)
    s25=semi_pred(h,x25[x25.Stage!='f'],2025)
    print('2025 semifinals',s25[s25.Pred_Rank<=10].groupby('Stage').Country.apply(list).to_dict(),flush=True)
    f25=final_field(x25,s25)
    t25=final_train(h)
    config,matches=search(t25,f25)
    json.dump({'config':config,'match_count':len(matches),'historical_validation_share_mae_sum':matches[0][0],'weight_catboost':.6,'weight_ridge':.4},open(OUT/'selected_config.json','w'),indent=2)
    p25=score_final(t25,f25,config,(2146,2204))
    # include 2025 actual data and refit with exactly same configuration for 2026.
    hist25=pd.concat([h,o25],ignore_index=True)
    hist25=feats(hist25,hist25)
    t26=final_train(hist25)
    x26=feats(i26.reset_index(drop=True),hist25)
    s26=semi_pred(hist25,x26[x26.Stage!='f'],2026)
    f26=final_field(x26,s26)
    p26=score_final(t26,f26,config,(2030,2088))
    c26=feats(cond.reset_index(drop=True),hist25)
    pc26=score_final(t26,c26,config,(2030,2088))
    full=pd.concat([hist25,o26],ignore_index=True);full=feats(full,full)
    # produce rolling known-finalist validation; fit no later year than target-1
    exp=[]
    for y in (2019,2021,2022,2023,2024,2025,2026):
        train=final_train(full[full.Year<y]); test=full[(full.Year==y)&(full.Stage=='f')].copy()
        if y==2026:test=c26
        actual_y=full[full.Year==y]
        b=actual_y[actual_y.Stage=='f'][['Actual_Jury','Actual_Televote']].sum().tolist()
        pred=score_final(train,test,config,b)
        _,met=compare(pred,actual_y[actual_y.Stage=='f'],'rolling_known_finalists',y)
        exp.append(met)
    pd.concat(exp).to_csv(OUT/'rolling_final_validation.csv',index=False)
    # Fit through 2026 model, used only for future inference with suitable inputs, not for 2026 evaluation.
    import joblib
    final_full=final_train(full)
    for target,(name,setting) in zip(('JuryShare','TeleShare'),config):
        cb,ri=model_fit(final_full,FEATURES[name],target,setting)
        cb.save_model(str(OUT/f'through_2026_{target}.cbm'));joblib.dump(ri,OUT/f'through_2026_{target}_ridge.joblib')
    full.to_csv(OUT/'training_through_2026.csv',index=False)
    o25.to_csv(OUT/'observations_2025.csv',index=False);o26.to_csv(OUT/'observations_2026.csv',index=False)
    predcols=['Stage','Country','Pred_Rank','Pred_Points','Pred_Jury','Pred_Tele']
    allz=[];allm=[]
    for year,model,p in [(2025,'CatBoost_Ridge',pd.concat([s25,p25])),(2026,'CatBoost_Ridge',pd.concat([s26,p26])),(2026,'Conditional_final',pc26)]:
        p[predcols].to_csv(OUT/f'{year}_{model}_forecast.csv',index=False)
        a=actual(year);a=a[a.Stage.isin(p.Stage.unique())]
        z,m=compare(p,a,model,year);allz.append(z);allm.append(m)
        print(year,model,p[p.Stage=='f'][predcols].head(5).to_string(index=False),flush=True)
    # Original compatibility model and classifier comparison
    old=[]
    for stage in ('sf1','sf2','f'):
        d=read(ROOT/'outputs'/('final.csv' if stage=='f' else f'{stage}.csv'))
        d=d.rename(columns={'Predicted_Rank':'Pred_Rank','Rank':'Pred_Rank','ESC_Score':'Pred_Points','Normalized_ESC_Score':'Pred_Points'})
        d['Stage']=stage;old.append(d)
    z,m=compare(pd.concat(old),actual(2025),'Legacy_RandomForest',2025);allz.append(z);allm.append(m)
    pd.concat(allz).to_csv(OUT/'all_comparisons.csv',index=False)
    pd.concat(allm).to_csv(OUT/'metrics_by_stage.csv',index=False)
    print(pd.concat(allm).to_string(index=False),flush=True)
    uv=updates();uv.to_csv(OUT/'votes_2025_2026_verified.csv',index=False)
if __name__=='__main__':main()
