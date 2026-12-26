-- Q1
select count(*) delivered from delivered;

-- Q2
select city,round(sum(gmv-refund),2) net_gmv from post group by city order by 2 desc;

-- Q3
select 100*avg((band='Night')::int) night_pct from post;

-- Q4
select band,avg(gmv) aov from post group by band order by band desc;

-- Q5
select band,100*avg(timely) on_time from post group by band order by band desc;

-- Q6
select band,(sum(cm)-if(band='Night',(select coalesce(sum(cost),0) from idle),0))/count(*) cm_order from post group by band order by band desc;

-- Q7
select city,(sum(cm)-coalesce((select sum(cost) from idle i where i.city=p.city),0))/count(*) cm_order from post p where band='Night' group by city order by 2 limit 1;

-- Q8
select 100*avg((n>=2)::int) repeat_pct from (select customer_id,count(*) n from post where band='Night' group by customer_id);

-- Q9
select band,100*sum(refund)/sum(gmv) refund_pct from post group by band order by band desc;

-- Q10
select count(*)-count(distinct order_id) duplicates from raw;

-- Q11
select count(*) utc_rows from raw where ends_with(created_at,'Z');

-- Q12
with x as (select a.experiment_group,count(p.order_id)/count(distinct a.customer_id) f from assignment a left join post p on p.customer_id=a.customer_id and p.band='Night' group by 1), y as (select max(f) filter(experiment_group='free_delivery') free_rate,max(f) filter(experiment_group='control') paid_rate from x) select *,100*(free_rate/paid_rate-1) lift from y;
