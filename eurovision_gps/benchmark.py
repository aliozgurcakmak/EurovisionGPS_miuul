"""Time-ordered model comparison. Test-year outcomes never choose that year's recommended model."""
from .revision import *
from .network_update import all_votes,network_features
from sklearn.ensemble import RandomForestRegressor,ExtraTreesRegressor,GradientBoostingRegressor,RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import ParameterGrid

# small fixed grid, decided before scoring target-year outcomes
BASE=['MarketPct','MarketRR','FanPct','FanRR','PastShare','PastTop5','PastQual']
FEAT={'signals':BASE,'signals_network':BASE+['NetworkRank','NetworkInfluence'],'market_history':['MarketPct','MarketRR','PastShare','PastTop5']}
ALG=['Ridge','CatBoost','RandomForest','ExtraTrees','GradientBoosting','CatBoost_Ridge']
CFG=[(a,b) for a in ALG for b in FEAT]
def estimator(alg):
    if alg=='Ridge':return make_pipeline(SimpleImputer(strategy='median',keep_empty_features=True),StandardScaler(),Ridge(alpha=8))
    if alg=='CatBoost':return CatBoostRegressor(depth=3,iterations=150,learning_rate=.06,random_seed=42,thread_count=1,verbose=False,allow_writing_files=False)
    if alg=='RandomForest': e=RandomForestRegressor(n_estimators=150,min_samples_leaf=4,max_features=.8,random_state=42,n_jobs=1)
    if alg=='ExtraTrees':e=ExtraTreesRegressor(n_estimators=150,min_samples_leaf=3,max_features=.9,random_state=42,n_jobs=1)
    if alg=='GradientBoosting':e=GradientBoostingRegressor(n_estimators=100,max_depth=2,learning_rate=.05,random_state=42,loss='huber')
    return make_pipeline(SimpleImputer(strategy='median',keep_empty_features=True),e)
def predictions(t,x,cfg,target):
    alg,features=cfg
    cols=FEAT[features]
    if alg=='CatBoost_Ridge':
        return model_predict(model_fit(t,cols,target,(3,150,8)),x,cols)
    if alg=='MarketBaseline':return np.maximum(x.MarketRR.to_numpy(),1e-5)
    if alg=='FanBaseline':return np.maximum(x.FanRR.to_numpy(),1e-5)
    m=estimator(alg);m.fit(t[cols],t[target]);return np.maximum(m.predict(x[cols]),1e-5)
def predict_stage(h,x,cfg,stage,budgets):
    p=x.copy()
    if stage=='f':
        t=final_train(h)
        for target,col,total in zip(['JuryShare','TeleShare'],['Pred_Jury','Pred_Tele'],budgets):
            q=predictions(t,x,cfg,target);p[col]=q/q.sum()*total
        p['Pred_Points']=p.Pred_Jury+p.Pred_Tele
    else:
        t=shares(h[h.Stage!='f']);q=predictions(t,x,cfg,'TotalShare');p['Pred_Points']=q/q.sum()*budgets[0]
    p=p.sort_values(['Pred_Points','Country'],ascending=[False,True])
    p['Pred_Rank']=np.arange(1,len(p)+1)
    return p
def metric(p,a):
    z=p.merge(a[['Country','Actual_Rank','Actual_Points']],on='Country',suffixes=('','_truth'))
    # p may already carry historical labels; only use explicitly passed truth.
    rc='Actual_Rank_truth' if 'Actual_Rank_truth' in z else 'Actual_Rank';pc='Actual_Points_truth' if 'Actual_Points_truth' in z else 'Actual_Points'
    k=3 if p.Stage.iloc[0]=='f' else 10
    return dict(Hits=len(set(p[p.Pred_Rank<=k].Country)&set(a[a.Actual_Rank<=k].Country)),Winner=int(p.iloc[0].Country==a.sort_values('Actual_Rank').iloc[0].Country),RankMAE=float(abs(z.Pred_Rank-z[rc]).mean()),MAE=float(abs(z.Pred_Points-z[pc]).mean()),RMSE=float(np.sqrt(np.mean((z.Pred_Points-z[pc])**2))),Spearman=float(spearmanr(z.Pred_Rank,z[rc]).statistic),Common=len(z))
def main():
    h,i25,i26,o25,o26,cond=build_data()
    hist=pd.concat([h,o25,o26],ignore_index=True)
    nf=network_features(all_votes(),hist.Year.unique())
    def prep(d):
        return feats(d.reset_index(drop=True),hist).merge(nf,on=['Year','Country'],how='left')
    hist=prep(hist);x25=prep(i25);x26=prep(i26);cond=prep(cond)
    cfgs=CFG+[('MarketBaseline','signals'),('FanBaseline','signals')]
    results=[]
    for year in [2021,2022,2023,2024,2025,2026]:
        tr=hist[hist.Year<year]
        for stage in ['sf1','sf2','f']:
            t=hist[(hist.Year==year)&(hist.Stage==stage)].copy()
            # known-finalist evaluation, archive rank inputs and no actual result features
            if year==2026 and stage=='f':x=cond
            else:x=t
            a=t[['Country','Actual_Rank','Actual_Points']]
            b=[t.Actual_Jury.sum(),t.Actual_Televote.sum()] if stage=='f' else [t.Actual_Points.sum()]
            for cfg in cfgs:
                p=predict_stage(tr,x,cfg,stage,b)
                results.append(dict(Year=year,Stage=stage,Algorithm=cfg[0],Features=cfg[1],**metric(p,a)))
        print('benchmark year',year,flush=True)
    r=pd.DataFrame(results);r.to_csv(OUT/'benchmark_all_models_rolling.csv',index=False)
    choices=[]; actual_comps=[]; allmetrics=[]
    for year,x,obs in [(2025,x25,o25),(2026,x26,o26)]:
        # select model family by historical rank, semi selection by hits then rank error.
        val=r[r.Year<year]
        sv=val[val.Stage!='f'].groupby(['Algorithm','Features']).agg(Hits=('Hits','mean'),RankMAE=('RankMAE','mean'),MAE=('MAE','mean')).reset_index().sort_values(['Hits','RankMAE','MAE'],ascending=[False,True,True])
        fv=val[val.Stage=='f'].groupby(['Algorithm','Features']).agg(Hits=('Hits','mean'),RankMAE=('RankMAE','mean'),MAE=('MAE','mean')).reset_index().sort_values(['RankMAE','MAE','Hits'],ascending=[True,True,False])
        sv.to_csv(OUT/f'{year}_semis_model_selection.csv',index=False);fv.to_csv(OUT/f'{year}_final_model_selection.csv',index=False)
        scfg=tuple(sv.iloc[0][['Algorithm','Features']]);fcfg=tuple(fv.iloc[0][['Algorithm','Features']])
        choices.append(dict(Year=year,SemiModel=scfg[0],SemiFeatures=scfg[1],Semi_Validation_Hits=sv.iloc[0].Hits,FinalModel=fcfg[0],FinalFeatures=fcfg[1],Final_Validation_RankMAE=fv.iloc[0].RankMAE,Final_Validation_MAE=fv.iloc[0].MAE))
        tr=hist[hist.Year<year]
        ss=[]
        for stage in ['sf1','sf2']:
            b=[obs[obs.Stage==stage].Actual_Points.sum()]
            ss.append(predict_stage(tr,x[x.Stage==stage],scfg,stage,b))
        semi=pd.concat(ss)
        field=final_field(x,semi)
        b=obs[obs.Stage=='f'][['Actual_Jury','Actual_Televote']].sum().tolist()
        f=predict_stage(tr,field,fcfg,'f',b)
        both=pd.concat([semi,f])
        z,m=compare(both,actual(year),'Selected_historical',year);allmetrics.append(m);actual_comps.append(z)
        both[['Stage','Country','Pred_Rank','Pred_Points','Pred_Jury','Pred_Tele']].to_csv(OUT/f'{year}_best_history_forecast.csv',index=False)
        # All model results on the same predicted field; semis show full candidates. Not a model selection criterion.
        for cfg in cfgs:
            pp=predict_stage(tr,field,cfg,'f',b)
            pz,pm=compare(pp,actual(year).query("Stage=='f'"),cfg[0]+'_'+cfg[1],year)
            actual_comps.append(pz);allmetrics.append(pm)
        print('selected',choices[-1],f[['Country','Pred_Points']].head(3).to_dict('records'),flush=True)
    pd.DataFrame(choices).to_csv(OUT/'recommended_models.csv',index=False)
    pd.concat(allmetrics).to_csv(OUT/'benchmark_target_year_metrics.csv',index=False)
    pd.concat(actual_comps).to_csv(OUT/'benchmark_target_year_comparisons.csv',index=False)
if __name__=='__main__':main()
