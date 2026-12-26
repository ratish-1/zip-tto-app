"""Recreate v1.1 answers from raw files independently, then compare to DuckDB and the published table."""

import json
import numpy as np
import pandas as pd
from pathlib import Path

raw = pd.read_csv("orders.csv")
store = pd.read_csv("stores.csv").set_index("store_id")
arm = pd.read_csv("experiment_assignment.csv").set_index("customer_id")
cost = json.loads(Path("cost_sheet.json").read_text())
rates = pd.read_csv("cost_rider_by_hour.csv").set_index("hour").iloc[:, 0]
utc = raw.created_at.str.endswith("Z")
raw["date"] = pd.to_datetime(
    raw.created_at.str.rstrip("Z"), format="mixed"
) + pd.to_timedelta(utc * 330, unit="m")
unique = raw.drop_duplicates("order_id", keep="last")
x = unique.query("status=='DELIVERED' and not is_test")
total = len(x)
x = x[x.date >= pd.Timestamp("2026-09-28")].copy()
x["city"] = x.store_id.map(store.city)
x["band"] = np.where(x.date.dt.hour < 4, "Night", "Day")
refund = unique.query("status=='REFUNDED'").set_index("order_id").gmv
x["refund"] = -(x.order_id + "-R").map(refund).fillna(0)
x["net"] = x.gmv - x.refund
x["timely"] = x.delivered_minutes <= x.promised_minutes
x["variable"] = (
    cost["gross_margin_on_goods"] * (x.gmv - x.discount)
    + x.delivery_fee
    - x.date.dt.hour.map(rates)
    - cost["packaging_cost_per_order"]
)
night = x[x.band == "Night"]
fixed = (
    store[store.night_enabled].groupby("city").size()
    * 56
    * cost["night_store_cost_per_store_per_night_inr"]
)
cities = night.groupby("city")
margin = (cities.variable.sum() - fixed) / cities.size()
freq = night.customer_id.value_counts()
assert arm.index.is_unique and freq.index.isin(arm.index).all()
f, c = (
    arm.assign(n=freq.reindex(arm.index, fill_value=0))
    .groupby("experiment_group")
    .n.mean()
    .loc[["free_delivery", "control"]]
)
g = x.groupby("band")
net = x.groupby("city").net.sum().sort_values(ascending=False)


def pairs(s):
    return [(k, s[k]) for k in ("Night", "Day")]


expected = [
    [(total,)],
    list(net.items()),
    [(100 * len(night) / len(x),)],
    pairs(g.gmv.mean()),
    pairs(g.timely.mean() * 100),
    pairs((g.variable.sum() - pd.Series({"Night": fixed.sum(), "Day": 0})) / g.size()),
    [(margin.idxmin(), margin.min())],
    [(100 * (freq >= 2).mean(),)],
    pairs(100 * g.refund.sum() / g.gmv.sum()),
    [(len(raw) - len(unique),)],
    [(utc.sum(),)],
    [(f, c, 100 * (f / c - 1))],
]
from check import sql

table = pd.read_csv("results/answers.csv")
assert len(table) == len(expected) == 12
lines = []
for i, (q, want) in enumerate(zip(table.iloc[:, 2], expected), 1):
    actual = sql(q)
    assert actual.shape == (len(want), len(want[0]))
    for a, b in zip(actual.values.tolist(), want):
        for v, w in zip(a, b):
            if isinstance(w, str):
                assert v == w, (i, v, w)
            else:
                np.testing.assert_allclose(v, w, atol=1e-6, rtol=0)
    published = " | ".join(
        " ".join(map(str, z)) for z in actual.round(6).values.tolist()
    )
    assert published == table.Answer[i - 1], i
    lines.append((i, "PASS", published))
assert np.isclose(night.variable.sum() - fixed.sum(), -631513.43, atol=0.005, rtol=0)
pd.DataFrame(
    lines, columns=["Question", "Pandas vs SQL and published answer", "Answer"]
).to_csv("results/audit.csv", index=False)
print("All 12 checks passed")
