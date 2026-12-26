import duckdb
db=duckdb.connect()
db.execute(open('model.sql').read())
def sql(q):return db.sql(q).df()
if __name__=='__main__':
 for q in ["select count(*),sum(corrected),sum(ends_with(created_at,'Z')),sum((hour(created_at::timestamp)<4)<>(hour(ist)<4)) from normalized","select status,is_test,count(*),sum(corrected) from clean group by all","select count(*),min(dt),max(dt),sum(refund>0) from delivered","select city,count(*) from idle group by all","select band,count(*),sum(store_cost),sum(cm),avg(cm),sum(not night_enabled) from post join stores using(store_id) group by all","select experiment_group,count(*) from assignment group by all","select count(*) from (select distinct order_id,ist,city,customer_id,gmv,status,discount,delivery_fee from normalized)"]:
  print(sql(q).to_string(index=False))
