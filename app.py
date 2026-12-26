import os, time, re
import streamlit as st
import altair as alt
import pandas as pd
import numpy as np
from insights import (
    summary,
    scenario,
    forecast,
    cohort,
    make_pdf,
    local,
    support,
    generate,
)

st.set_page_config(page_title="Zippto • Night Owl", page_icon="🌙", layout="wide")
teal, blue, red = "#009681", "#5278ed", "#df5c4c"
st.markdown(
    """<style>
[data-testid=stMainBlockContainer]{padding:3.8rem 4% 5rem;max-width:1520px}
[data-testid=stMetric]{border:1px solid #8999af46;border-radius:15px;padding:14px 17px;background:#8093bc09}
[data-testid=stMetricValue]{font-weight:670;letter-spacing:-.04em;font-size:clamp(1.45rem,2vw,2rem)}
h1,h2,h3{letter-spacing:-.04em}
.brand{font:bold italic 32px system-ui;letter-spacing:-1.7px;color:#008d80;margin-bottom:1rem}
.banner{background:linear-gradient(115deg,#112640,#154b58);color:white;padding:23px 28px;border-radius:18px;margin-bottom:16px}
.banner b{color:#99efd6;letter-spacing:2px;font-size:11px}.banner h2{color:white;padding:8px 0;font-size:clamp(23px,3vw,34px)}
.banner span{color:#d1e5ea;font-size:14px}
[data-testid=stSidebar] [role=radiogroup] label{padding:4px 8px;border-radius:8px}
[data-testid=stSidebar] [role=radiogroup] label:has(input:checked){background:#28b99924}
@media(max-width:640px){.banner{padding:17px}[data-testid=stMetric]{padding:9px 15px}}
</style>""",
    unsafe_allow_html=True,
)


@st.cache_data
def load():
    return pd.read_parquet("results/cells.parquet"), pd.read_parquet(
        "results/profiles.parquet"
    )


allx, profiles = load()
night = allx[allx.band == "Night"]
pages = [
    "Overview",
    "Financials",
    "Cities",
    "Customers",
    "Experiment",
    "Forecast",
    "Simulator",
    "Ask Zippto",
    "Data quality",
    "Reports",
]
st.sidebar.markdown('<div class="brand">◔ Zippto</div>', unsafe_allow_html=True)
page = st.sidebar.radio("Night Owl", pages, label_visibility="collapsed")
i = pages.index(page)
st.sidebar.divider()
x = allx
b = profiles
if i in [0, 1, 2, 3, 5, 6, 7, 9]:
    st.sidebar.caption("FILTERS   /   Empty includes all")
    for k, label in [
        ("city", "City"),
        ("experiment_group", "Experiment group"),
        ("band", "Hour band"),
        ("wk", "Launch week"),
    ]:
        if i in [5, 6] and k != "city" or i == 3 and k in ["band", "wk"]:
            continue
        sel = st.sidebar.multiselect(
            label,
            sorted(x[k].unique().tolist()),
            default=["Night"] if k == "band" else [],
            key=k,
        )
        if sel:
            x = x[x[k].isin(sel)]
            if k in b:
                b = b[b[k].isin(sel)]
if i in [3, 5, 6]:
    x = x[x.band == "Night"]
if x.empty:
    st.warning("No orders match. Clear a filter.")
    st.stop()
st.sidebar.caption(
    "Week 1 starts 28 September. Change appearance in ⋮ → Settings → Theme."
)
titles = [
    "Delivery performance",
    "Where the money goes",
    "City performance",
    "Who came back?",
    "Did free delivery work?",
    "Four weeks ahead",
    "Test a night shift",
    "Ask Zippto",
    "From raw rows to orders",
    "Reports & downloads",
]
sub = [
    "Compare volume and contribution, then drill down to individual stores.",
    "Follow each rupee from basket value to contribution.",
    "Compare order density and margins by location.",
    "Track repeat night purchases by first observed week.",
    "42,000 assigned users · Full pilot including non-buyers",
    "Night demand · Same coverage and pricing mix assumed",
    "Night orders · Eight weeks of observed demand as the starting point",
    "Explore business results or get help with a delivery issue.",
    "16 weeks · 3 August to 22 November 2026",
    "Download a filtered summary or the complete analysis.",
]
st.markdown(
    f'<div class="banner"><b>NIGHT OWL &nbsp; / &nbsp; {page.upper()}</b><h2>{titles[i]}</h2><span>{sub[i]}</span></div>',
    unsafe_allow_html=True,
)
scope = "\n".join(
    label + "   " + ", ".join(map(str, sorted(x[key].unique())))
    for key, label in [
        ("city", "Cities"),
        ("band", "Hours"),
        ("wk", "Weeks"),
        ("experiment_group", "Group"),
    ]
)
if i not in [4, 8]:
    st.caption(
        "28 Sep – 22 Nov 2026  ·  IST  ·  Night 00:00–04:00  ·  "
        + scope.replace("\n", "  /  ")
    )
n = x.n.sum()
cm = x.cm.sum() / n


def display(values):
    for j, (key, val) in enumerate(values.items()):
        if j % 3 == 0:
            cols = st.columns(3)
        cols[j % 3].metric(key, val)


def chart(c):
    st.altair_chart(
        c.configure_view(stroke=None).properties(height=280), use_container_width=True
    )


def bars(df, key, value):
    chart(
        alt.Chart(df.reset_index())
        .mark_bar(cornerRadiusEnd=4)
        .encode(
            x=alt.X(value + ":Q"),
            y=alt.Y(key + ":N", sort="-x", title=None),
            color=alt.condition(alt.datum[value] < 0, alt.value(red), alt.value(teal)),
            tooltip=[key, value],
        )
    )


def trend(df):
    chart(
        alt.Chart(df)
        .mark_line(point=True, strokeWidth=3)
        .encode(
            x=alt.X("wk:O", title="Launch week"),
            y="Orders:Q",
            color=alt.Color(
                "Series:N",
                scale=alt.Scale(range=[teal, blue, red, "#986ad3"]),
                legend=alt.Legend(orient="top"),
            ),
            tooltip=["wk", "Series", "Orders"],
        )
    )


def grid(df):
    st.dataframe(df, use_container_width=True)


def download(df, name):
    st.download_button("Download CSV", df.to_csv(), name + ".csv", "text/csv")


if i in [0, 7, 9]:
    codes = set(x.wk + 8 * (x.band == "Night"))
    counts = b.pattern_list.map(lambda z: sum(int(j) in codes for j in z))
    repeat = 100 * b.buyers[counts >= 2].sum() / b.buyers[counts >= 1].sum()
    metrics = {
        "Orders": f"{n:,}",
        "GMV": f"₹{x.gmv.sum():,.0f}",
        "AOV": f"₹{x.gmv.sum()/n:,.2f}",
        "Margin / order": f"₹{cm:,.2f}",
        "Repeat": f"{repeat:.2f}%",
        "On time": f"{100*x.timely.sum()/n:.2f}%",
    }
if i == 0:
    display(metrics)
    st.caption(
        "Repeat counts buyers with at least two deliveries in this selection. Store costs are allocated before filtering."
    )
    a, d = st.columns(2)
    with a, st.container(border=True):
        st.subheader("Weekly orders")
        g = x.groupby(["wk", "experiment_group"]).n.sum().reset_index()
        trend(g.rename(columns={"experiment_group": "Series", "n": "Orders"}))
    with d, st.container(border=True):
        st.subheader("Contribution per order · ₹")
        bars(summary(x, "city"), "city", "CM/order")
    st.subheader("Performance alerts")
    if cm < 0:
        st.error(
            f"This selection lost ₹{-x.cm.sum():,.0f}. Test different fee and staffing assumptions in Simulator."
        )
    else:
        st.success(f"Positive contribution of ₹{x.cm.sum():,.0f}.")
    if x.timely.sum() / n < 0.8:
        st.warning(
            "Fewer than 80% were on time. This is a dashboard monitoring threshold."
        )
    if x.refunds.sum() / x.gmv.sum() > 0.025:
        st.warning("Refunds exceed the 2.5% monitoring threshold.")
    st.subheader("Drill down")
    dim = st.radio(
        "Group by",
        ["city", "store_id", "hr", "wk", "experiment_group"],
        horizontal=True,
    )
    table = summary(x, dim)
    grid(table)
    download(table, "delivery")
elif i == 1:
    t = x.sum(numeric_only=True)
    display(
        {
            "Net GMV": f"₹{t.gmv-t.refunds:,.0f}",
            "Contribution": f"₹{t.cm:,.0f}",
            "CM per order": f"₹{cm:.2f}",
        }
    )
    bridge = pd.Series(
        {
            "GMV": t.gmv,
            "Discounts": -t.discounts,
            "Goods margin at 22%": 0.22 * (t.gmv - t.discounts),
            "Fees": t.fees,
            "Revenue": t.revenue,
            "Riders": -t.rider,
            "Packaging": -7 * n,
            "Stores": -t.fixed,
            "Contribution": t.cm,
        }
    )
    grid(pd.DataFrame({"Total INR": bridge, "Per order": bridge / n}).round(2))
    st.caption(
        "Revenue = 22% × (GMV − discount) + fees. Refunds reduce net GMV. The supplied contribution formula uses gross GMV."
    )
    st.subheader("Day versus night · matching cities, weeks and groups")
    y = allx[
        allx.city.isin(x.city)
        & allx.wk.isin(x.wk)
        & allx.experiment_group.isin(x.experiment_group)
    ]
    grid(summary(y, "band"))
    st.subheader("Hourly economics · selected hours")
    grid(summary(x, "hr"))
elif i == 2:
    city = summary(x, "city")
    bars(city, "city", "CM/order")
    grid(city)
    st.subheader("Hourly margin heatmap")
    data = summary(x, ["city", "hr"]).reset_index()
    chart(
        alt.Chart(data)
        .mark_rect()
        .encode(
            x="hr:O",
            y="city:N",
            color=alt.Color(
                "CM/order:Q", scale=alt.Scale(domainMid=0, range=[red, "#f9edd8", teal])
            ),
            tooltip=["city", "hr", "Orders", "CM/order"],
        )
    )
    st.subheader("City map")
    coords = {
        "Hyderabad": (17.385, 78.487),
        "Bengaluru": (12.97, 77.59),
        "Mumbai": (19.08, 72.88),
        "Gurugram": (28.46, 77.03),
    }
    points = pd.DataFrame(
        [
            (*coords[k], red if r["CM/order"] < 0 else teal, r.Orders**0.5 * 500)
            for k, r in city.iterrows()
        ],
        columns=["lat", "lon", "color", "radius"],
    )
    st.map(points, color="color", size="radius", zoom=4, height=360)
    st.caption(
        "City centres are approximate. Circle area tracks orders. Red indicates losses and green indicates positive contribution."
    )
    st.subheader("Store detail")
    grid(summary(x, "store_id"))
elif i == 3:
    m = cohort(b)
    buyers = int(m.diagonal().sum())
    repeat = sum(
        w for z, w in zip(b.pattern_list, b.buyers) if sum(v > 8 for v in z) >= 2
    )
    display(
        {
            "Night buyers": f"{buyers:,}",
            "Repeat buyers": f"{repeat:,}",
            "Repeat rate": f"{100*repeat/buyers:.2f}%",
        }
    )
    st.subheader("Weekly retention · % active")
    rows = [
        (f"W{j+1}", f"W{k+1}", int(m[j, j]), round(m[j, k] * 100 / m[j, j], 1))
        for j in range(8)
        if m[j, j]
        for k in range(j, 8)
    ]
    data = pd.DataFrame(rows, columns=["First", "Active", "Buyers", "Percent"])
    base = alt.Chart(data).encode(x="Active:O", y="First:O", tooltip=list(data.columns))
    chart(
        base.mark_rect().encode(
            color=alt.Color("Percent:Q", scale=alt.Scale(range=["#e0f5ef", teal]))
        )
        + base.mark_text().encode(text="Percent:Q", color=alt.value("#102943"))
    )
    st.caption(
        "Rows start at first night purchase. Each cell shows the share who purchased in that week. Blank cells precede entry. Same-week repeat orders count toward repeat rate."
    )
    st.info(
        "Full experiment population • Night buyers averaged 3.439 day orders versus 3.437 for others. The observed difference does not establish causation."
    )
    download(data, "retention")
elif i == 4:
    r = pd.read_csv("results/experiment.csv").set_index("metric")
    display(
        {
            "Night frequency lift": "+14.85%",
            "Variable CM / user": "−₹12.48",
            "Conversion change": "+0.35 pp",
        }
    )
    st.info(
        "The waiver increased frequency while reducing contribution. Conversion was inconclusive. Only the fee was randomized."
    )
    st.caption(
        "Control 20,902 · Waiver 21,098 · Split p = 0.341 · City mix p = 0.492 · Baseline orders p = 0.826"
    )
    w = r.loc[[f"w{j}" for j in range(1, 9)]].reset_index()
    st.subheader("Orders per 100 assigned users")
    t = w.melt(
        id_vars="metric",
        value_vars=["control", "free"],
        var_name="Series",
        value_name="Orders",
    )
    t.Orders *= 100
    trend(t.rename(columns={"metric": "wk"}))
    st.subheader("Incremental orders per 100 users · 95% intervals")
    w[["delta", "lo", "hi"]] *= 100
    base = alt.Chart(w).encode(y="metric:O", tooltip=["metric", "delta", "lo", "hi"])
    chart(
        base.mark_rule(color=teal, strokeWidth=3).encode(x="lo:Q", x2="hi:Q")
        + base.mark_circle(size=90, color=blue).encode(x="delta:Q")
        + alt.Chart(pd.DataFrame({"zero": [0]}))
        .mark_rule(strokeDash=[4, 4])
        .encode(x="zero:Q")
    )
    st.caption(
        "Weeks 5–8 versus 1–4 reduced the effect by 0.0477 orders per user (95% CI −0.0637 to −0.0317). Week 8 spans zero. No post-waiver follow-up is available."
    )
    st.subheader("Full results · free minus control")
    grid(r.round(5))
    download(r, "experiment")
    st.subheader("Exploratory results by assigned city")
    tests = pd.read_csv("results/cities.csv")
    grid(tests[tests.metric == st.selectbox("Outcome", tests.metric.unique())].round(4))
    st.caption(
        "Frequency and variable margin use all assigned users. Conversion is in percentage points. Two-sided normal tests use user-level errors and the delta method for ratios. Subgroups and weeks are unadjusted for multiple comparisons. Shared store allocations can couple outcomes."
    )
elif i == 5:
    y = x.groupby("wk").n.sum()
    f, scores, k = forecast(y)
    display(
        {
            "Next four weeks": f"{f.Prediction.sum():,.0f}",
            "Selected window": f"{k} week(s)",
            "Validation MAE": f"{scores[k][0]:.1f}",
        }
    )
    past = pd.DataFrame(dict(Week=y.index, Orders=y.values))
    future = pd.concat([past.tail(1), f.rename(columns={"Prediction": "Orders"})])

    def line(z, color):
        return (
            alt.Chart(z)
            .mark_line(point=True, color=color)
            .encode(
                x=alt.X("Week:Q", axis=alt.Axis(tickMinStep=1)),
                y="Orders:Q",
                tooltip=["Week", "Orders"],
            )
        )

    chart(
        alt.Chart(f)
        .mark_area(opacity=0.2, color=teal)
        .encode(x="Week:Q", y="Lower:Q", y2="Upper:Q")
        + line(past, blue)
        + line(future, teal)
    )
    st.caption(
        "Blue shows observed orders. Green shows projected orders for 23 Nov – 20 Dec. Shading is an approximate prediction range using ±1.96 × validation RMSE × √horizon. Only four validation weeks are available, so coverage is uncertain."
    )
    grid(f)
    download(f, "forecast")
    st.subheader("Rolling one-week validation · weeks 5–8")
    grid(
        pd.DataFrame.from_dict(
            scores,
            orient="index",
            columns=["Mean absolute error", "Root mean squared error"],
        )
        .rename_axis("Window in weeks")
        .round(2)
    )
    st.subheader("City forecasts · orders per week")
    rows = []
    for city, g in x.groupby("city"):
        fc, sc, j = forecast(g.groupby("wk").n.sum())
        rows.append([city, j, sc[j][0], *fc.Prediction])
    grid(
        pd.DataFrame(
            rows, columns=["City", "Window", "MAE", "W9", "W10", "W11", "W12"]
        ).round(1)
    )
    st.caption(
        "Each series uses the lowest validation MAE. City totals can differ from the pooled model. Holidays, fee changes and shift closures could invalidate the forecast."
    )
elif i == 6:
    shifts = 224 * x.city.nunique()
    st.caption(
        "Adjust the average fee collected, costs, volume and basket size. Discounts per order and enabled store-nights remain fixed. Double counting refunds is avoided at the default setting."
    )
    a, d = st.columns(2)
    with a:
        fee = st.slider(
            "Average delivery fee · ₹", 0.0, 50.0, float(x.fees.sum() / n), 0.25
        )
        aov = st.slider("Average basket · ₹", 300.0, 800.0, float(x.gmv.sum() / n), 1.0)
        growth = st.slider("Order volume change · %", -50, 50, 0)
    with d:
        rider = st.slider("Rider cost · ₹", 30, 80, 58)
        cost = st.slider("Cost per store-night · ₹", 1000, 3000, 2300, 25)
        exposure = st.slider("Refund amount charged against margin · %", 0, 100, 0)
    volume, margin, be = scenario(
        n,
        shifts,
        fee,
        aov,
        x.discounts.sum() / n,
        rider,
        cost,
        growth,
        exposure / 100 * x.refunds.sum() / n,
    )
    display(
        {
            "Projected contribution": f"₹{margin:,.0f}",
            "Change vs observed": f"₹{margin-x.cm.sum():+,.0f}",
            "Break-even orders / shift": str(be or "Unreachable"),
        }
    )
    (st.error if margin < 0 else st.success)(
        f"{volume:,} orders across {shifts:,} store-nights • ₹{margin/volume:.2f} per order • {volume/shifts:.1f} orders per shift"
    )
    st.caption(
        "One shift represents one enabled store-night. Break-even rounds up. Demand changes independently of price. Refund sensitivity is a stress test beyond the official cost sheet."
    )
    table = pd.DataFrame(
        [
            dict(
                orders=volume,
                fee=fee,
                aov=aov,
                demand_pct=growth,
                rider=rider,
                store_cost=cost,
                refund_exposure=exposure,
                margin=margin,
                break_even=be,
            )
        ]
    )
    download(table, "scenario")
elif i == 7:
    mode = st.radio(
        "Choose a conversation",
        ["Business advisor", "Customer support"],
        horizontal=True,
    )
    business = mode == "Business advisor"
    available = bool(os.getenv("OPENAI_API_KEY"))
    ai = available and st.toggle("Use OpenAI for this conversation", value=False)
    st.caption(
        "Local answers use the pilot data and general guidance. No live order access. Never enter personal details."
        + (
            " AI mode sends questions, recent messages and summary data to OpenAI."
            if available
            else " Generative AI is not configured."
        )
    )
    log = st.session_state.setdefault(mode + str(ai) + (scope if business else ""), [])
    prompts = (
        ["CFO summary", "Why Hyderabad?", "Raise fees by ₹10?"]
        if business
        else ["Where is my order?", "Refund help", "Cancel order"]
    )
    q = None
    for col, title in zip(st.columns(3), prompts):
        if col.button(title, use_container_width=True):
            q = title
    if st.button("Clear chat"):
        log.clear()
    q = st.chat_input("Ask a question", max_chars=450) or q
    if q and q.strip():
        if re.search(r"@|\d{6,}", q):
            st.warning("Remove private details and long numbers before asking.")
        else:
            lookup = q
            if business and log and re.search("there|that city|its margin", q.lower()):
                for msg in reversed(log):
                    found = next(
                        (v for v in night.city.unique() if v in msg["content"]), None
                    )
                    if found:
                        lookup += " " + found
                        break
            answer = local(lookup, x, night, metrics) if business else support(q)
            source = "Local"
            if ai:
                if time.time() - st.session_state.get("last_ai", 0) < 6:
                    st.info("AI cooldown • showing local guidance.")
                else:
                    st.session_state.last_ai = time.time()
                    context = (
                        (
                            scope
                            + str(metrics)
                            + summary(x, "city").to_string()
                            + summary(x, "wk").to_string()
                            + " Full pilot night results "
                            + summary(night, "city").to_string()
                            + local("cfo", x, night, metrics)
                        )
                        if business
                        else "Give general customer support guidance only. Do not invent policies, contacts, or access."
                    )
                    try:
                        with st.spinner("Consulting the assistant…"):
                            answer = generate(
                                q, context + " Reference answer " + answer, log
                            )
                        source = "OpenAI"
                    except Exception:
                        st.info("AI unavailable • using local guidance.")
            log.extend(
                [
                    dict(role="user", content=q),
                    dict(role="assistant", content=source + " · " + answer),
                ]
            )
            del log[:-16]
    for msg in log:
        with st.chat_message(msg["role"]):
            st.text(msg["content"])
elif i == 8:
    rows = [
        ["Raw events", 340249, 0],
        ["One record per ID", 336547, 3702],
        ["Exclude tests", 335647, 900],
        ["Exclude cancellations", 326986, 8661],
        ["Link negative refunds", 316981, 10005],
        ["Launch onward", 173726, 143255],
    ]
    grid(pd.DataFrame(rows, columns=["Stage", "Remaining", "Removed or linked"]))
    st.info(
        "Converted 102,224 UTC timestamps to IST. This changed 17,710 day/night classifications. Store IDs resolved 102,359 raw city spellings."
    )
    st.write(
        "Only 1,133 duplicates matched exactly. Normalized source copies account for the remaining 2,569. All 10,005 distinct refunds linked to delivered parents. All 896 enabled store-nights had deliveries."
    )
    st.subheader("AI review")
    st.write(
        "An early AI draft treated sales net of refunds as revenue. The cost sheet specifies 22% of discounted GMV plus fees. Independent pandas checks verify the final counts and night margin."
    )
    st.link_button(
        "Review validation code",
        "https://github.com/ratish-1/zip-tto-app/blob/main/verify.py",
    )
else:
    display(metrics)
    city = summary(x, "city")
    st.download_button(
        "Download selected results · PDF",
        make_pdf(scope, metrics, city),
        "Zippto-selection.pdf",
        "application/pdf",
    )
    download(city, "city-summary")
    st.subheader("Full pilot · independent of filters")
    st.link_button(
        "Read CFO memo and report",
        "https://github.com/ratish-1/zip-tto-app/blob/main/Night-Owl.pdf",
    )
    answers = pd.read_csv("results/answers.csv")
    st.download_button(
        "All answers and SQL", answers.to_csv(index=False), "answers.csv"
    )
    for q, a, query in answers.values:
        with st.expander(q):
            st.write(a)
            st.code(query, language="sql")
