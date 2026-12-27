"""Independent pandas recomputation of key answers (no SQL reuse)."""
import pandas as pd
o=pd.read_csv('data/orders.csv')
utc=o.created_at.str.endswith('Z')
t=pd.to_datetime(o.created_at.str.rstrip('Z'),format='mixed')
o['t']=t.where(~utc,t+pd.Timedelta('330min'))
d=o.drop_duplicates(['order_id','status']); d=d[d.is_test==False]
x=d[d.status=='DELIVERED'].copy()
ref=d[d.status=='REFUNDED']; ref=-ref.set_index(ref.order_id.str[:-2]).gmv
x['ref']=x.order_id.map(ref).fillna(0)
p=x[x.t>='2026-09-28'].copy(); p['night']=p.t.dt.hour<4
cost=pd.read_csv('data/cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
p['m']=0.22*(p.gmv-p.discount)+p.delivery_fee-p.t.dt.hour.map(cost)-7
m=p.groupby('night').m.agg(['sum','size']); m.loc[True,'sum']-=16*56*2300
n=p[p.night]; e=pd.read_csv('data/experiment_assignment.csv')
print('Q1',len(x),'Q3',round(100*p.night.mean(),2),'Q10',len(o)-len(o.drop_duplicates(['order_id','status'])),'Q11',utc.sum())
print('Q4',p.groupby('night').gmv.mean().round(2).to_dict())
print('Q5',p.groupby('night').apply(lambda g:round(100*(g.delivered_minutes<=g.promised_minutes).mean(),2),include_groups=False).to_dict())
print('Q6',(m['sum']/m['size']).round(2).to_dict())
print('Q8',round(100*(n.customer_id.value_counts()>=2).mean(),2))
g=p.groupby('night')[['ref','gmv']].sum(); print('Q9',(100*g.ref/g.gmv).round(3).to_dict())
print('Q12',(n.customer_id.map(e.set_index('customer_id').experiment_group).value_counts()/e.experiment_group.value_counts()).to_dict())
s=pd.read_csv('data/stores.csv').set_index('store_id').city
print('Q2',(p.gmv-p.ref).groupby(p.store_id.map(s)).sum().round(2).sort_values(ascending=False).to_dict())
g=n.groupby(n.store_id.map(s)).m.agg(['sum','size'])
print('Q7',((g['sum']-4*56*2300)/g['size']).round(2).sort_values().to_dict())
