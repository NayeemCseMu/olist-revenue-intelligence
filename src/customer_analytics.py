"""Customer features, business-rule RFM and diagnostic K-means comparison."""
from pathlib import Path
import sqlite3
import pandas as pd
from sklearn.cluster import MiniBatchKMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

ROOT=Path(__file__).resolve().parents[1]
def main():
 with sqlite3.connect(ROOT/'data'/'olist.db') as c:
  q="""SELECT customer_unique_id, order_id, order_purchase_timestamp, order_total_value
  FROM master_orders WHERE order_status='delivered'"""
  d=pd.read_sql_query(q,c,parse_dates=['order_purchase_timestamp'])
 snapshot=d.order_purchase_timestamp.max()+pd.Timedelta(days=1)
 x=d.groupby('customer_unique_id').agg(recency_days=('order_purchase_timestamp',lambda s:(snapshot-s.max()).days),frequency=('order_id','nunique'),monetary_gmv=('order_total_value','sum'),first_purchase=('order_purchase_timestamp','min'),last_purchase=('order_purchase_timestamp','max')).reset_index()
 # Quantile ranking is intentionally transparent; high score is favorable in every dimension.
 x['r_score']=pd.qcut(x.recency_days.rank(method='first',ascending=False),4,labels=[1,2,3,4]).astype(int)
 x['f_score']=pd.qcut(x.frequency.rank(method='first'),4,labels=[1,2,3,4]).astype(int)
 x['m_score']=pd.qcut(x.monetary_gmv.rank(method='first'),4,labels=[1,2,3,4]).astype(int)
 x['rfm_score']=x[['r_score','f_score','m_score']].sum(axis=1)
 x['rfm_segment']=pd.cut(x.rfm_score,[0,5,7,9,12],labels=['At risk / low value','Potential loyalist','Loyal','Champions']).astype(str)
 z=StandardScaler().fit_transform(x[['recency_days','frequency','monetary_gmv']].assign(monetary_gmv=lambda a:__import__('numpy').log1p(a.monetary_gmv)))
 # Silhouette diagnostics use a reproducible sample to keep the project runnable on laptops.
 sample_idx=__import__('numpy').random.RandomState(42).choice(len(x),size=min(1000,len(x)),replace=False); z_sample=z[sample_idx]
 candidates=[]
 for k in range(2,7):
  labels=MiniBatchKMeans(n_clusters=k,random_state=42,n_init=1,batch_size=256).fit_predict(z_sample)
  candidates.append((k,silhouette_score(z_sample,labels)))
 best_k,best_s=max(candidates,key=lambda a:a[1]); final=MiniBatchKMeans(n_clusters=best_k,random_state=42,n_init=1,batch_size=512).fit(z_sample); x['kmeans_cluster']=final.predict(z)
 out=ROOT/'outputs'; out.mkdir(exist_ok=True); x.to_csv(out/'customer_segments.csv',index=False)
 pd.DataFrame(candidates,columns=['k','silhouette_score']).to_csv(out/'tables'/'customer_cluster_quality.csv',index=False)
 segment_summary=x.groupby('rfm_segment',observed=True).agg(customers=('customer_unique_id','count'),historical_gmv=('monetary_gmv','sum'),average_gmv=('monetary_gmv','mean')).reset_index()
 segment_summary.to_csv(out/'tables'/'rfm_segment_summary.csv',index=False)
 print({'customers':len(x),'repeat_customer_rate':round((x.frequency>=2).mean(),4),'best_k':best_k,'silhouette':round(best_s,4)})
if __name__=='__main__': main()
