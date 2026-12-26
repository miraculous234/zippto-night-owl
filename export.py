"""Dashboard data, fee scenario by city, and a covariate-adjusted lift. Usage: python export.py"""
import duckdb, pathlib, numpy as np, pandas as pd
con=duckdb.connect(); con.execute(pathlib.Path('sql/01_clean.sql').read_text())
f=con.execute('select * from fact_orders').df()
cu=pd.read_csv('data/customers.csv'); e=pd.read_csv('data/experiment_assignment.csv')
u=e[['customer_id','experiment_group']].merge(cu,on='customer_id')
print('order city != customer city', (f.merge(cu,on='customer_id',suffixes=('','_c')).eval('city!=city_c')).sum())
f['hour_band']=pd.cut(f.order_hour,[-1,3,11,16,21,23],labels=['00-04 Night','04-12 Morning','12-17 Afternoon','17-22 Evening','22-24 Late']).astype(str)
f['day_night']=np.where(f.is_night,'Night','Day'); f['period']=np.where(f.since_launch,'Since launch','Before launch')
f['order_date']=f.order_date.dt.strftime('%Y-%m-%d'); f['week_start']=f.week_start.dt.strftime('%Y-%m-%d')
# compact files for the Streamlit dashboard
d=f[['customer_id','store_id','city','order_date','week_start','order_hour','hour_band','gmv','refund_amt','net_revenue','rider_cost','packaging_cost','night_store_cost','on_time','since_launch','experiment_group']].copy()
d['customer_id']=d.customer_id.str[1:].astype('int32')
d.to_parquet('dashboard/orders.parquet',compression='zstd',index=False)
u[['customer_id','experiment_group','city']].assign(customer_id=u.customer_id.str[1:].astype('int32')).to_parquet('dashboard/users.parquet',index=False)
p=f[f.since_launch&f.is_night]
nu=u.groupby(['city','experiment_group']).size()
out=[]
for c in ['Bengaluru','Gurugram','Hyderabad','Mumbai']:
    k=p[(p.city==c)&(p.experiment_group=='control')]
    orders=len(k)/nu[c,'control']*(nu[c,'control']+nu[c,'free_delivery'])
    var=(k.net_revenue-k.rider_cost-k.packaging_cost).mean(); store=4*56*2300
    now=p[p.city==c]; now_total=(now.net_revenue-now.rider_cost-now.packaging_cost).sum()-store
    out.append(dict(city=c,actual_8wk=now_total,all_pay_25_8wk=orders*var-store,all_pay_25_per_order=var-store/orders,orders_per_store_night=orders/224,breakeven_orders=2300/var,fee_for_breakeven=25+store/orders-var))
s=pd.DataFrame(out).round(1); s.to_csv('outputs/fee_scenario.csv',index=False); print(s.to_string(index=False)); print(s[['actual_8wk','all_pay_25_8wk']].sum())
# adjusted lift (tenure + pre-launch orders)
n=p.groupby('customer_id').size(); pre=f[~f.since_launch].groupby('customer_id').size()
u['y']=u.customer_id.map(n).fillna(0); u['pre']=u.customer_id.map(pre).fillna(0)
u['ten']=(pd.Timestamp('2026-09-28')-pd.to_datetime(u.signup_date)).dt.days
X=np.column_stack([np.ones(len(u)),u.experiment_group=='free_delivery',u.ten-u.ten.mean(),u.pre-u.pre.mean()]).astype(float)
b=np.linalg.lstsq(X,u.y,rcond=None)[0]; print('adjusted diff',b[1],'lift',100*b[1]/u[u.experiment_group=='control'].y.mean())

