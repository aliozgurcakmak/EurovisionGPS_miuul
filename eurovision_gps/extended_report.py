"""Additional diagnostics and final model fit through the 2026 season."""
from .benchmark import *
import joblib

def main():
    h,i25,i26,o25,o26,cond=build_data()
    full=pd.concat([h,o25,o26],ignore_index=True)
    nf=network_features(all_votes(),full.Year.unique())
    full=feats(full,full).merge(nf,on=['Year','Country'],how='left')
    full.to_csv(OUT/'training_with_network_through_2026.csv',index=False)
    r=pd.read_csv(OUT/'benchmark_all_models_rolling.csv')
    s=r[r.Stage!='f'].groupby(['Algorithm','Features']).agg(Hits=('Hits','mean'),RankMAE=('RankMAE','mean'),MAE=('MAE','mean')).reset_index().sort_values(['Hits','RankMAE','MAE'],ascending=[False,True,True])
    f=r[r.Stage=='f'].groupby(['Algorithm','Features']).agg(Hits=('Hits','mean'),RankMAE=('RankMAE','mean'),MAE=('MAE','mean')).reset_index().sort_values(['RankMAE','MAE','Hits'],ascending=[True,True,False])
    s.to_csv(OUT/'through_2026_semis_selection.csv',index=False);f.to_csv(OUT/'through_2026_final_selection.csv',index=False)
    cfgs=[tuple(s.iloc[0][['Algorithm','Features']]),tuple(f.iloc[0][['Algorithm','Features']])]
    for cfg,targets,data in [(cfgs[0],['TotalShare'],shares(full[full.Stage!='f'])),(cfgs[1],['JuryShare','TeleShare'],final_train(full))]:
        alg,features=cfg;cols=FEAT[features]
        for target in targets:
            if alg in ['FanBaseline','MarketBaseline']:continue
            if alg=='CatBoost_Ridge':m=model_fit(data,cols,target,(3,150,8))
            else:m=estimator(alg).fit(data[cols],data[target])
            joblib.dump({'model':m,'features':cols,'algorithm':alg,'cutoff':2026},OUT/f'best_through_2026_{target}.joblib')
    print('through 2026',cfgs)
    # compare jury and public, all predicted/actual finalist overlaps
    rows=[]
    for y in (2025,2026):
        files=[f'{y}_CatBoost_Ridge_forecast.csv',f'{y}_best_history_forecast.csv']
        if y==2026:files.append('2026_Conditional_final_forecast.csv')
        a=actual(y)
        for path in files:
            p=pd.read_csv(OUT/path);p=p[p.Stage=='f'].merge(a[a.Stage=='f'],on=['Country','Stage'])
            rows.append(dict(Year=y,Model=path,Common=len(p),JuryMAE=abs(p.Pred_Jury-p.Actual_Jury).mean(),TeleMAE=abs(p.Pred_Tele-p.Actual_Televote).mean()))
    pd.DataFrame(rows).to_csv(OUT/'jury_televote_metrics.csv',index=False)
    eda=[]
    for y in (2025,2026):
        a=actual(y)
        for stage,p in a.groupby('Stage'):
            eda.append(dict(Year=y,Stage=stage,Entrants=len(p),TotalPoints=p.Actual_Points.sum(),JuryPoints=p.Actual_Jury.sum(),TelePoints=p.Actual_Televote.sum(),Winner=p.loc[p.Actual_Rank==1,'Country'].iloc[0],JuryWinner=p.nlargest(1,'Actual_Jury').Country.iloc[0] if p.Actual_Jury.sum()>0 else '',TeleWinner=p.nlargest(1,'Actual_Televote').Country.iloc[0],JuryTeleSpearman=spearmanr(p.Actual_Jury,p.Actual_Televote).statistic if p.Actual_Jury.sum()>0 else np.nan))
    pd.DataFrame(eda).to_csv(OUT/'official_results_eda.csv',index=False)
    # legacy classification finalists: predicted selected list, not threshold flag
    l=read(ROOT/'outputs'/'classification.csv');a=actual(2025)
    c=[]
    for stage in ('sf1','sf2'):
        actual_set=set(a[(a.Stage==stage)&(a.Actual_Rank<=10)].Country);pred_set=set(l[l.Stage==stage].Country)
        n=len(a[a.Stage==stage]);hits=len(actual_set&pred_set)
        c.append(dict(Year=2025,Model='Legacy DecisionTree',Stage=stage,TP=hits,FP=10-hits,FN=10-hits,TN=n-20+hits,Accuracy=(n-20+2*hits)/n,Precision=hits/10,Recall=hits/10))
    for y in (2025,2026):
        for kind in ('CatBoost_Ridge','best_history'):
            p=pd.read_csv(OUT/f'{y}_{kind}_forecast.csv');a=actual(y)
            for stage in ('sf1','sf2'):
                actual_set=set(a[(a.Stage==stage)&(a.Actual_Rank<=10)].Country);pred_set=set(p[(p.Stage==stage)&(p.Pred_Rank<=10)].Country)
                n=len(a[a.Stage==stage]);hits=len(actual_set&pred_set)
                c.append(dict(Year=y,Model=kind,Stage=stage,TP=hits,FP=10-hits,FN=10-hits,TN=n-20+hits,Accuracy=(n-20+2*hits)/n,Precision=hits/10,Recall=hits/10))
    pd.DataFrame(c).to_csv(OUT/'qualifier_confusion.csv',index=False)
if __name__=='__main__':main()
