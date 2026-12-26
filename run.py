from check import sql, db
import numpy as np, pandas as pd
from scipy.stats import norm, binomtest, chi2_contingency
from pathlib import Path

out = Path("results")
out.mkdir(exist_ok=True)
queries = [
    "select count(*) delivered from delivered",
    "select city,round(sum(gmv-refund),2) net_gmv from post group by city order by 2 desc",
    "select 100*avg((band='Night')::int) night_pct from post",
    "select band,avg(gmv) aov from post group by band",
    "select band,100*avg(timely) on_time from post group by band",
    "select band,(sum(cm)-if(band='Night',(select coalesce(sum(cost),0) from idle),0))/count(*) cm_order from post group by band",
    "select city,(sum(cm)-coalesce((select sum(cost) from idle i where i.city=p.city),0))/count(*) cm_order from post p where band='Night' group by city order by 2 limit 1",
    "select 100*avg((n>=2)::int) repeat_pct from (select customer_id,count(*) n from post where band='Night' group by customer_id)",
    "select band,100*sum(refund)/sum(gmv) refund_pct from post group by band",
    "select count(*)-count(distinct order_id) duplicates from raw",
    "select count(*) utc_rows from raw where ends_with(created_at,'Z')",
    """with x as (select a.experiment_group,count(p.order_id)/count(distinct a.customer_id) f from assignment a left join post p on p.customer_id=a.customer_id and p.band='Night' group by 1), y as (select max(f) filter(experiment_group='free_delivery') free_rate,max(f) filter(experiment_group='control') paid_rate from x) select *,100*(free_rate/paid_rate-1) lift from y""",
]
questions = [s.strip() for s in open("questions.md") if s[0].isdigit()]
rows = []
for i, q in enumerate(queries):
    x = sql(q).round(6)
    ans = " | ".join(" ".join(map(str, z)) for z in x.values.tolist())
    print(i + 1, ans)
    rows.append([questions[i], ans, q])
pd.DataFrame(rows, columns=["Question", "Answer", "DuckDB SQL after model.sql"]).to_csv(
    out / "answers.csv", index=False
)
econ = sql(
    """select city,band,case when hr<4 then '00-04' when hr<6 then '04-06' when hr<22 then '06-22' else '22-24' end hour_band,count(*) n,sum(gmv) gmv,sum(discount) discount,sum(delivery_fee) fees,sum(revenue) revenue,sum(rider) rider,7*count(*) packaging,sum(store_cost) fixed,sum(cm) margin,avg(cm) per_order from post group by all order by 1,3"""
)
econ.to_csv(out / "economics.csv", index=False)
assert sql("select count(*) from idle").iat[0, 0] == 0
assert np.isclose(econ.fixed.sum(), 16 * 56 * 2300)
assert sql("select count(distinct customer_id) from assignment").iat[0, 0] == 42000
print(
    sql(
        "select band,count(*),avg(gmv),avg(discount),avg(delivery_fee),avg(revenue),avg(rider),avg(store_cost),sum(cm) from post group by band"
    )
    .round(3)
    .to_string(index=False)
)
print(econ[econ.band == "Night"].round(2).to_string(index=False))
u = (
    sql(
        """with pre as (select customer_id,count(*) baseline,sum(gmv) spend from delivered where dt<'2026-09-28' group by 1)
select a.customer_id,a.experiment_group,c.city,baseline,spend from assignment a join 'customers.csv' c using(customer_id) left join pre using(customer_id)"""
    )
    .fillna(0)
    .set_index("customer_id")
)
assert len(u) == 42000 and u.index.is_unique
p = sql("select customer_id,band,wk,gmv,cm,variable_cm,delivery_fee from post")
night = p[p.band == "Night"]
print(
    "SRM, city p",
    binomtest(21098, 42000).pvalue,
    chi2_contingency(pd.crosstab(u.city, u.experiment_group))[1],
)
print(night.groupby("wk").size())


def agg(data):
    return (
        data.groupby("customer_id")
        .agg(
            freq=("gmv", "size"),
            sales=("gmv", "sum"),
            allocated=("cm", "sum"),
            variable=("variable_cm", "sum"),
        )
        .reindex(u.index, fill_value=0)
    )


v = agg(night)
v["conversion"] = 100 * (v.freq > 0)
v["day"] = agg(p[p.band == "Day"]).freq
v["all_variable"] = agg(p).variable
v["baseline"] = u.baseline
v["baseline_spend"] = u.spend
print(v.groupby(v.freq > 0).day.mean())
for k in range(1, 9):
    v["w" + str(k)] = agg(night[night.wk == k]).freq
v["late_minus_early"] = v[["w5", "w6", "w7", "w8"]].sum(axis=1) - v[
    ["w1", "w2", "w3", "w4"]
].sum(axis=1)
results = []
for name, num, den in [(x, v[x], pd.Series(1, index=v.index)) for x in v] + [
    ("AOV", v.sales, v.freq),
    ("CM/order", v.allocated, v.freq),
    ("orders/buyer", v.freq, (v.freq > 0).astype(int)),
]:
    means = []
    var = 0
    for group in ["control", "free_delivery"]:
        mask = u.experiment_group == group
        a, b = num[mask], den[mask]
        m = a.sum() / b.sum()
        means.append(m)
        var += ((a - m * b) / b.mean()).var() / len(a)
    d = means[1] - means[0]
    se = np.sqrt(var)
    results.append(
        [name, *means, d, d - 1.96 * se, d + 1.96 * se, 2 * norm.sf(abs(d / se))]
    )
r = pd.DataFrame(
    results, columns=["metric", "control", "free", "delta", "lo", "hi", "p"]
)
print(r.round(5).to_string(index=False))
r.to_csv(out / "experiment.csv", index=False)
# Aggregate measures and anonymous purchase counts for exact filtered repeat rates.
db.execute(
    """copy (select city,band,wk,experiment_group,store_id,hr,count(*) n,sum(gmv) gmv,sum(cm) cm,sum(timely) timely,sum(refund) refunds,sum(discount) discounts,sum(delivery_fee) fees,sum(rider) rider,sum(store_cost) fixed,sum(revenue) revenue from post group by all) to 'results/cells.parquet' (format parquet)"""
)
# Only frequency profiles across weeks and bands, no source identifiers.
db.execute(
    """copy (with profiles as (select city,experiment_group,customer_id,
list(wk+if(band='Night',8,0) order by wk+if(band='Night',8,0)) pattern_list from post group by all)
select city,experiment_group,pattern_list,count(*) buyers from profiles group by all) to 'results/profiles.parquet' (format parquet)"""
)
print(
    sql(
        "select experiment_group,min(delivery_fee),max(delivery_fee),count(*) from post where band='Night' group by all"
    )
)
print(sql("select count(distinct customer_id) from post where band='Night'"))
print(sql("select count(*) from raw where is_test"))
weekly = night.groupby("wk").size()
scores = {
    k: (weekly - weekly.shift().rolling(k).mean()).iloc[4:].abs().mean()
    for k in [1, 2, 3, 4]
}
best = min(scores, key=scores.get)
forecast = weekly.tail(best).mean()
print(scores, forecast)
pd.DataFrame(
    {
        "week_start": pd.date_range("2026-11-23", periods=4, freq="7D"),
        "expected_night_orders": forecast,
        "window": best,
        "backtest_MAE": scores[best],
    }
).to_csv(out / "forecast.csv", index=False)
# Pre-treatment city assignment, including users with no purchases
city_tests = []
for city, idx in u.groupby("city").groups.items():
    for metric in ["freq", "conversion", "variable", "day"]:
        z = v.loc[idx, metric].groupby(u.loc[idx, "experiment_group"])
        a, b = z.mean().loc[["control", "free_delivery"]]
        se = np.sqrt((z.var() / z.size()).sum())
        city_tests.append(
            [
                city,
                metric,
                a,
                b,
                b - a,
                b - a - 1.96 * se,
                b - a + 1.96 * se,
                2 * norm.sf(abs(b - a) / se),
            ]
        )
pd.DataFrame(
    city_tests, columns=["city", "metric", "control", "free", "delta", "lo", "hi", "p"]
).to_csv(out / "cities.csv", index=False)
