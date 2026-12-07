import pandas as pd, numpy as np
from pathlib import Path
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from xgboost import XGBRegressor
p=Path(__file__).parent
f=p/'nfl_combine_career_data.csv'
if not f.exists(): f=p/'files'/f.name
d=pd.read_csv(f)
groups={'QB':'QB','RB':'RB','FB':'RB','WR':'WR','TE':'TE','OT':'OL','OG':'OL','G':'OL','C':'OL','OL':'OL','DT':'DL','DL':'DL','DE':'EDGE','EDGE':'EDGE','OLB':'LB','ILB':'LB','LB':'LB','CB':'DB','S':'DB','SAF':'DB','DB':'DB'}
d['pos_group']=d.pos.map(groups); d=d[d.pos_group.notna() & d['season.x'].between(2000,2019) & d['pick'].notna() & d['w_av'].notna()].copy()
d['ht_in']=d.ht.str.extract(r'^(\d+)-\d+$')[0].astype(float)*12+d.ht.str.extract(r'^\d+-(\d+)$')[0].astype(float)
cols=['ht_in','wt','forty','bench','vertical','broad_jump','cone','shuttle']
a=d[d['season.x']<=2015].copy(); b=d[d['season.x']>=2016].copy()
for c in cols:
 m=a.groupby('pos_group')[c].mean(); s=a.groupby('pos_group')[c].std().replace(0,np.nan)
 for x in (a,b):
  x[c+'_miss']=x[c].isna().astype(int); x[c+'_z']=((x[c]-x.pos_group.map(m))/x.pos_group.map(s)).fillna(0)
for x in (a,b): x['log_pick']=np.log(x['pick'])
features=[c+s for c in cols for s in ['_z','_miss']]
rows=[]
for label,fs in [('Combine only',features),('Draft only',['log_pick']),('Combine + draft',features+['log_pick'])]:
 X=pd.get_dummies(a[fs+['pos_group']],columns=['pos_group'],dtype=float); T=pd.get_dummies(b[fs+['pos_group']],columns=['pos_group'],dtype=float).reindex(columns=X.columns,fill_value=0)
 for name,model in [('Ridge',Ridge(alpha=1)),('Random forest',RandomForestRegressor(n_estimators=500,min_samples_leaf=5,random_state=707,n_jobs=2)),('XGBoost',XGBRegressor(n_estimators=300,max_depth=3,learning_rate=.03,subsample=.8,colsample_bytree=.8,random_state=707,n_jobs=2))]:
  model.fit(X,a.w_av); pred=model.predict(T); rows.append([name,label,len(a),len(b),mean_squared_error(b.w_av,pred)**.5,mean_absolute_error(b.w_av,pred),r2_score(b.w_av,pred)])
r=pd.DataFrame(rows,columns=['Model','Features','Train N','Test N','RMSE','MAE','R2']); print(r.to_string(index=False)); r.to_csv(p/'ist707_regression_results.csv',index=False)
