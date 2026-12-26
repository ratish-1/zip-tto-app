create table raw as select * from read_csv('orders.csv',types={'created_at':'VARCHAR'});
create table stores as from 'stores.csv';
create table assignment as from 'experiment_assignment.csv';
create table normalized as
select r.* exclude(city), s.city, r.city<>s.city corrected,
cast(replace(replace(created_at,'Z',''),'T',' ') as timestamp)
+ if(ends_with(created_at,'Z'),interval 330 minute,interval 0 minute) as ist
from raw r join stores s using(store_id);
create table clean as from normalized qualify row_number() over(partition by order_id order by source_system,created_at)=1;
create table delivered as
select d.*, coalesce(-r.gmv,0) refund, hour(d.ist) as hr, d.ist::date as dt,
if(hour(d.ist)<4,'Night','Day') as band,
(d.delivered_minutes<=d.promised_minutes)::int timely,
experiment_group
from clean d left join clean r on r.order_id=d.order_id||'-R' and r.status='REFUNDED'
join assignment a on d.customer_id=a.customer_id
where d.status='DELIVERED' and not d.is_test;
create table post as
with base as (select d.*,1+(dt-date '2026-09-28')//7 as wk,
0.22*(gmv-discount)+delivery_fee revenue, rider_cost_per_order rider,
if(band='Night',2300.0/count(*) over(partition by store_id,dt,band),0) store_cost
from delivered d join 'cost_rider_by_hour.csv' c on c.hour=d.hr where dt>=date '2026-09-28')
select *,revenue-rider-7 as variable_cm,revenue-rider-7-store_cost as cm from base;
create table idle as
select s.city,s.store_id,dt,1+(dt-date '2026-09-28')//7 wk,2300 as cost
from stores s cross join (select date '2026-09-28'+i::int dt from range(56) t(i)) dates
anti join (select distinct store_id,dt from post where band='Night') p using(store_id,dt)
where s.night_enabled;
