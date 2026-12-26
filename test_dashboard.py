from streamlit.testing.v1 import AppTest
from insights import scenario, forecast, support, make_pdf

a = AppTest.from_file("app.py", default_timeout=35).run()
assert not a.exception
assert a.metric[0].value == "29,343" and a.metric[4].value == "85.72%"
a.multiselect[0].select("Hyderabad").run()
assert a.metric[3].value == "₹-52.14"
a.multiselect[0].unselect("Hyderabad").run()
for page in a.sidebar.radio[0].options:
    a.sidebar.radio[0].set_value(page).run()
    print(page, flush=True)
    assert not a.exception
    if page == "Customers":
        assert a.metric[1].value == "7,687"
    if page == "Simulator":
        assert a.metric[0].value == "₹-631,513"
        a.slider[0].set_value(40.0).run()
        assert "-" not in a.metric[0].value
    if page == "Ask Zippto":
        a.chat_input[0].set_value("Why Hyderabad?").run()
        assert "-52.14" in a.text[-1].value
        a.main.radio[0].set_value("Customer support").run()
        a.chat_input[0].set_value("Refund help").run()
        assert "merchant" in a.text[-1].value
assert scenario(10, 1, 0, 100, 0, 80, 2000, 0, 0)[2] is None
assert make_pdf("All", {}, __import__("pandas").DataFrame()).startswith(b"%PDF")

import pandas as pd
from insights import local

data = pd.read_parquet("results/cells.parquet")
night = data[data.band == "Night"]


def ask(q):
    return local(q, night, night, {}, data)


assert "₹-11.52" in ask("increase fee by ₹10")
assert "₹-8.10" in ask("set fee to ₹25")
assert "5,061" in ask("how many orders in Hyderabad")
assert "Mumbai" in ask("compare Bombay and Bangalore") and "Bengaluru" in ask(
    "compare Bombay and Bangalore"
)
assert "DuckDB" in ask("is SQL used")
assert "Hyderabad" in ask("Hyderabad refunds") and "Mumbai" not in ask(
    "Hyderabad refunds"
)
assert "merchant" in support("where is my refund?")
assert "weeks 1 to 8" in ask("week 10 orders")
a.sidebar.radio[0].set_value("Overview").run()
a.multiselect[0].select("Hyderabad").run()
a.sidebar.button[0].click().run()
assert a.metric[0].value == "29,343"

from insights import (
    compare_plans,
    segment_summary,
    city_decisions,
    sensitivity,
    night_trends,
    hindi_guidance,
)
import numpy as np

groups, traits = segment_summary(night)
assert groups.Buyers.sum() == 8968 and groups.loc["One purchase", "Buyers"] == 1281
assert traits.promo_heavy.sum() == 1252 and traits.orders.sum() == 29343
assert "1,252" in ask("customer segments")
assert "64.03" in ask("Hyderabad break-even")
assert "विक्रेता" in hindi_guidance("रिफंड", False, night)
assert "8,968" in hindi_guidance("ग्राहक", True, night)
plans = compare_plans(night)
assert round(plans.loc["Observed", "Contribution"], 2) == -631513.43
assert round(plans.loc["Paid delivery", "Change"], 2) == 393850
assert round(plans.loc["Lower shift cost", "Change"], 2) == 309120
assert plans.loc["Combined", "Orders"] == 33744
assert round(plans.loc["Combined", "Contribution"], 2) == 344899.1
assert sensitivity(night, 25, 0).loc["+0%", "₹25.00"] == round(
    plans.loc["Paid delivery", "Contribution"]
)
assert (
    compare_plans(night, night.fees.sum() / night.n.sum(), 0, 0).Change.abs().max()
    < 0.01
)
assert city_decisions(night).loc["Bengaluru", "Extra orders"] == 361
weekly = pd.read_csv("results/weekly_trends.csv")
for city, g in night.groupby("city"):
    t = night_trends(g)
    ref = weekly[weekly.city == city]
    np.testing.assert_allclose(
        t["Growth %"], ref.growth_pct, atol=0.006, equal_nan=True
    )
    np.testing.assert_allclose(t["Running CM"], ref.running_cm, atol=0.006)
    assert segment_summary(g)[1].orders.sum() == g.n.sum()
    assert round(compare_plans(g).iloc[0].Contribution, 2) == round(g.cm.sum(), 2)
assert night_trends(night[night.wk.isin([1, 3])])["Growth %"].isna().all()
