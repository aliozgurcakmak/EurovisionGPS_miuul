"""Rebuild political-affinity networks; positive points are observed associations, not causal politics."""
import numpy as np
import pandas as pd
import networkx as nx
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score,adjusted_rand_score
from threadpoolctl import threadpool_limits
from .revision import OUT,raw_votes,updates

def graph_at(v,cut):
    a=v[v.Year<=cut].copy()
    a=a[~a['From'].isin(['Rest of World','Rest of the World','World','WLD']) & ~a.Country.isin(['Rest of World','Rest of the World','World','WLD'])]
    countries=sorted(set(a['From'])|set(a.Country))
    present={y:set(g['From'])|set(g.Country) for y,g in a.groupby('Year')}
    years={c:set(y for y,p in present.items() if c in p) for c in countries}
    sums=a.groupby(['From','Country']).Points.sum().to_dict()
    directed=nx.DiGraph();directed.add_nodes_from(countries)
    undirected=nx.Graph();undirected.add_nodes_from(countries)
    records=[]
    for i,c in enumerate(countries):
        for k in countries[i+1:]:
            n=len(years[c]&years[k])
            if not n:continue
            w1=sums.get((c,k),0)/n*np.log1p(n);w2=sums.get((k,c),0)/n*np.log1p(n)
            rel=np.sqrt(w1*w2)
            if w1:directed.add_edge(c,k,weight=w1)
            if w2:directed.add_edge(k,c,weight=w2)
            if rel:undirected.add_edge(c,k,weight=rel)
            records.append([cut,c,k,n,w1,w2,rel])
    com=nx.community.louvain_communities(undirected,weight='weight',seed=42)
    com=sorted([sorted(s) for s in com],key=lambda s:(-len(s),s))
    labels={c:i+1 for i,s in enumerate(com) for c in s}
    pr=nx.pagerank(directed,weight='weight')
    out=pd.DataFrame({'Cutoff':cut,'Country':countries,'Community':[labels[c] for c in countries],'PageRank':[pr[c] for c in countries],'IncomingInfluence':[directed.in_degree(c,weight='weight') for c in countries],'OutgoingInfluence':[directed.out_degree(c,weight='weight') for c in countries]})
    rel=pd.DataFrame(records,columns=['Cutoff','Country_A','Country_B','CoParticipation_Years','A_to_B','B_to_A','MutualAffinity'])
    return out,rel,dict(Cutoff=cut,Nodes=len(countries),DirectedEdges=directed.number_of_edges(),MutualEdges=undirected.number_of_edges(),Communities=len(com),Modularity=nx.community.modularity(undirected,[set(x) for x in com],weight='weight'))
def all_votes():
    return pd.concat([raw_votes(),updates()],ignore_index=True)
def network_features(v,years):
    parts=[]
    for y in sorted(set(years)):
        d,_,_=graph_at(v,y-1); d['Year']=y
        d['NetworkRank']=d.PageRank.rank(pct=True)
        d['NetworkInfluence']=d.IncomingInfluence.rank(pct=True)
        parts.append(d[['Year','Country','NetworkRank','NetworkInfluence']])
    return pd.concat(parts,ignore_index=True)
def main():
    v=all_votes()
    out=[];edges=[];stats=[];ks=[];friends=[]
    prev=None
    for y in [2024,2025,2026]:
        d,r,s=graph_at(v,y)
        if prev is not None:
            both=prev.merge(d,on='Country');s['ARI_vs_Previous']=adjusted_rand_score(both.Community_x,both.Community_y)
        prev=d
        out.append(d);edges.append(r);stats.append(s)
        rows=pd.concat([r.rename(columns={'Country_A':'Country','Country_B':'Partner'}),r.rename(columns={'Country_A':'Partner','Country_B':'Country'})])
        friends.append(rows.sort_values('MutualAffinity',ascending=False).drop_duplicates('Country')[['Cutoff','Country','Partner','MutualAffinity']])
        x=StandardScaler().fit_transform(r[['A_to_B','B_to_A','MutualAffinity']])
        with threadpool_limits(limits=1):
            for k in range(2,10):
                model=KMeans(n_clusters=k,n_init=10,random_state=42).fit(x)
                ks.append(dict(Cutoff=y,k=k,WCSS=model.inertia_,Silhouette=silhouette_score(x,model.labels_)))
    pd.concat(out).to_csv(OUT/'network_countries_2024_2026.csv',index=False)
    pd.concat(edges).to_csv(OUT/'network_affinities_2024_2026.csv',index=False)
    pd.concat(friends).to_csv(OUT/'network_best_friends_2024_2026.csv',index=False)
    pd.DataFrame(stats).to_csv(OUT/'network_summary_2024_2026.csv',index=False)
    pd.DataFrame(ks).to_csv(OUT/'network_kmeans_2024_2026.csv',index=False)
    annual=v.groupby(['Year','Stage','Vote']).Points.sum().reset_index()
    annual.to_csv(OUT/'voting_totals_by_year.csv',index=False)
    print(pd.DataFrame(stats).to_string(index=False))
if __name__=='__main__':main()
