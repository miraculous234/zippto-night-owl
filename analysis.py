"""Unit economics, experiment readout, bonus. Usage: python analysis.py"""
import duckdb, pathlib, numpy as np, pandas as pd
from scipy import stats
con=duckdb.connect(); con.execute(pathlib.Path('sql/01_clean.sql').read_text())
f=con.execute('select * from fact_orders').df(); e=con.execute('select * from experiment').df()
cu=pd.read_csv('data/customers.csv')
L=pd.Timestamp('2026-09-28')
f['var_margin']=f.net_revenue-f.rider_cost-f.packaging_cost
f['margin']=f.var_margin-f.night_store_cost
f['margin_after_refund']=f.margin-f.refund_amt
f['band']=pd.cut(f.order_hour,[-1,3,11,16,21,23],labels=['00-04 Night','04-12 Morning','12-17 Afternoon','17-22 Evening','22-24 Late'])
post=f[f.since_launch]
cols=['gmv','discount','delivery_fee','net_revenue','rider_cost','packaging_cost','night_store_cost','margin','margin_after_refund']
for keys,name in [(['band'],'margin_by_band'),(['city','band'],'margin_by_city_band'),(['is_night','experiment_group'],'margin_by_group')]:
    g=post.groupby(keys,observed=True)
    t=g[cols].mean().round(2); t.insert(0,'orders',g.size()); t.to_csv(f'outputs/{name}.csv'); print('\n',t.to_string())

# user-level table for every assigned user (zeros included)
u=e.merge(cu,on='customer_id')
def agg(d,p):
    g=d.groupby('customer_id').agg(orders=('order_id','size'),gmv=('gmv','sum'),margin=('var_margin','sum'),margin_ref=('margin_after_refund','sum'))
    return g.add_prefix(p)
for d,p in [(post[post.is_night],'n_'),(post[~post.is_night],'d_'),(post,'a_'),(f[~f.since_launch],'pre_')]:
    u=u.merge(agg(d,p),left_on='customer_id',right_index=True,how='left')
u=u.fillna({c:0 for c in u.columns if c[:2] in('n_','d_','a_') or c.startswith('pre_')})
u['converted']=(u.n_orders>0).astype(float)
T=u[u.experiment_group=='free_delivery']; C=u[u.experiment_group=='control']

def row(name,a,b):
    a,b=np.asarray(a,float),np.asarray(b,float)
    d=a.mean()-b.mean(); se=np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))
    return dict(metric=name,free=a.mean(),control=b.mean(),diff=d,ci_low=d-1.96*se,ci_high=d+1.96*se,lift_pct=100*d/b.mean() if b.mean() else np.nan,p_value=2*stats.norm.sf(abs(d/se)))
print('\nRANDOMISATION')
chi=stats.chisquare([len(T),len(C)]); print('sample ratio',len(T),len(C),chi.pvalue)
city_p=stats.chi2_contingency(pd.crosstab(u.city,u.experiment_group))[1]; print('city balance p',city_p)
u['tenure']=(L-pd.to_datetime(u.signup_date)).dt.days
T=u[u.experiment_group=='free_delivery']; C=u[u.experiment_group=='control']
bal=pd.DataFrame([row(c,T[c],C[c]) for c in ['tenure','pre_orders','pre_gmv','pre_margin']]); print(bal.round(4).to_string(index=False))
bal.to_csv('outputs/experiment_balance.csv',index=False)

res=[row('Night conversion (share of users with a night order)',T.converted,C.converted),
 row('Night orders per assigned user',T.n_orders,C.n_orders),
 row('Night orders per converted user',T[T.converted==1].n_orders,C[C.converted==1].n_orders),
 row('Night AOV (user average)',(T.n_gmv/T.n_orders)[T.converted==1],(C.n_gmv/C.n_orders)[C.converted==1]),
 row('Night variable margin per user (Rs, 8 wk)',T.n_margin,C.n_margin),
 row('Day orders per assigned user',T.d_orders,C.d_orders),
 row('All orders per assigned user',T.a_orders,C.a_orders),
 row('Total variable margin per user (Rs, 8 wk)',T.a_margin,C.a_margin),
 row('Total margin after refunds and store cost per user (Rs)',T.a_margin_ref,C.a_margin_ref)]
r=pd.DataFrame(res); r.to_csv('outputs/experiment_results.csv',index=False); print('\n',r.round(4).to_string(index=False))
# per-order night margin with user-clustered CI (ratio estimator)
def ratio(x):
    n=x.n_orders.values; m=x.n_margin.values; R=m.sum()/n.sum(); v=np.var(m-R*n,ddof=1)/len(n)/n.mean()**2; return R,v
a,va=ratio(T);b,vb=ratio(C); print('night var margin per order',a,b,a-b,a-b-1.96*np.sqrt(va+vb),a-b+1.96*np.sqrt(va+vb))

# novelty: weekly lift
w=post[post.is_night].groupby(['week_start','experiment_group']).size().unstack()
w['free_delivery']/=len(T); w['control']/=len(C)
w['lift_pct']=100*(w.free_delivery/w.control-1)
rows=[]
for wk in w.index:
    s=post[post.is_night&(post.week_start==wk)].groupby('customer_id').size()
    x=row(str(wk)[:10],s.reindex(T.customer_id,fill_value=0),s.reindex(C.customer_id,fill_value=0)); rows.append(x)
wk=pd.DataFrame(rows); wk['lift_ci_low']=100*wk.ci_low/wk.control; wk['lift_ci_high']=100*wk.ci_high/wk.control
wk.to_csv('outputs/experiment_weekly.csv',index=False); print('\n',wk[['metric','free','control','lift_pct','lift_ci_low','lift_ci_high','p_value']].round(4).to_string(index=False))
sl=stats.linregress(range(len(wk)),wk.lift_pct); print('lift trend per week',sl.slope,sl.pvalue)

# bonus 1: do night users order more in the day? (diff in diff vs never-night users)
u['night_user']=u.converted==1
u['chg']=u.d_orders/8-u.pre_orders/8
g=u.groupby('night_user')[['pre_orders','d_orders','chg']].mean(); g['users']=u.groupby('night_user').size(); print('\n',g)
print(row('day orders per week change, night users vs others',u[u.night_user].chg,u[~u.night_user].chg))

# bonus 2: 4-week night demand forecast (weekday factor x recent level)
d=post[post.is_night].groupby(['city','order_date']).size().unstack(0).asfreq('D',fill_value=0)
def fc(train,h):
    recent=train.tail(28); fac=recent.groupby(recent.index.dayofweek).mean()/recent.mean()
    idx=pd.date_range(train.index[-1]+pd.Timedelta(days=1),periods=h)
    return pd.DataFrame([fac.loc[i.dayofweek]*train.tail(14).mean() for i in idx],index=idx)
back=fc(d.iloc[:-14],14); act=d.iloc[-14:]
print('\nbacktest MAPE total',float((abs(back.sum(1)-act.sum(1))/act.sum(1)).mean()*100))
fut=fc(d,28); fut.round(0).to_csv('outputs/night_forecast_4w.csv',index_label='date')
print(d.resample('W').sum().to_string()); print(fut.resample('W').sum().round(0))
print('empty store nights',con.execute('select count(*) from store_nights where orders=0').fetchone())
ov=post[post.is_night]; print('night contribution total',ov.margin.sum(),'after refund',ov.margin_after_refund.sum(),'var',ov.var_margin.sum(),'per order var',ov.var_margin.mean(),'after ref',ov.margin_after_refund.mean(), 'day after ref',post[~post.is_night].margin_after_refund.mean())
print('non-launch nights', f[(~f.since_launch)&f.is_night].shape, 'night at non-enabled', (post.is_night&~post.night_enabled).sum())
print('gmv-discount night',(ov.gmv-ov.discount).mean(),'break-even orders/store-night at var', 2300/ov.var_margin.mean())
print(ov.groupby('promo_code',dropna=False)[['gmv','discount','margin']].mean())
