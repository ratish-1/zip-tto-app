import pandas as pd
x=pd.read_csv('orders.csv')
assert len(x)==340249 and x.duplicated().sum()==1133
utc=x.created_at.str.endswith('Z')
local=pd.to_datetime(x.created_at.str.rstrip('Z'),format='mixed')
x['dt']=local+pd.to_timedelta(utc*330,unit='m')
assert ((local.dt.hour<4)!=(x.dt.dt.hour<4)).sum()==17710
assert x.groupby('order_id').dt.nunique().max()==1
assert x.duplicated('order_id').sum()==3702
x=x[~x.is_test & (x.status=='DELIVERED')].drop_duplicates('order_id')
assert len(x)==316981
x=x[x.dt>='2026-09-28'].copy()
assert len(x)==173726
x['city']=x.store_id.map(pd.read_csv('stores.csv').set_index('store_id').city)
assert x.groupby('customer_id').city.nunique().max()==1
n=x[x.dt.dt.hour<4]
assert len(n)==29343 and n.groupby('customer_id').size().ge(2).sum()==7687
assert round((.22*(n.gmv-n.discount)+n.delivery_fee-65).sum()-16*56*2300,2)==-631513.43
print('Verified counts, city consistency and night margin.')
