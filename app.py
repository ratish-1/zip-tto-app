import os, time, re, subprocess, threading
from pathlib import Path
import streamlit as st
import altair as alt
import pandas as pd
import numpy as np
from insights import (
    sensitivity,
    hindi_guidance,
    compare_plans,
    city_decisions,
    segment_summary,
    night_trends,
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
teal, blue, red = "#008b88", "#6951db", "#df5366"
st.markdown(
    """<style>
[data-testid=stMainBlockContainer]{padding:3.8rem 4% 5rem;max-width:1520px}
[data-testid=stMetric]{border:1px solid #8999af46;border-radius:15px;padding:14px 17px;background:#8093bc09}
[data-testid=stMetricValue]{font-weight:670;letter-spacing:-.04em;font-size:clamp(1.45rem,2vw,2rem)}
h1,h2,h3{letter-spacing:-.04em}
.brand{font:bold italic 32px system-ui;letter-spacing:-1.7px;color:#008d80;margin-bottom:1rem}
.banner{background:radial-gradient(circle at 90% 4%,#9d88ff88 0 9%,transparent 9.2% 12%,#b3b1ff30 12.2% 17%,transparent 17.2%),linear-gradient(115deg,#191846,#4b3799 65%,#6553da);color:white;padding:23px 28px;border-radius:18px;margin-bottom:16px}
.banner b{color:#74fddd;letter-spacing:2px;font-size:11px}.banner h2{color:white;padding:8px 0;font-size:clamp(23px,3vw,34px)}
.banner span{color:#f1ecff;font-size:14px}
[data-testid=stSidebar] [role=radiogroup] label{padding:4px 8px;border-radius:8px}
[data-testid=stSidebar] [role=radiogroup] label:has(input:checked){background:#28b99924}
@media(max-width:640px){.banner{padding:17px}[data-testid=stMetric]{padding:9px 15px}}

.stApp{background:linear-gradient(125deg,#ececff,#f2f6ff 55%,#e3f8f5);background-attachment:fixed}
[data-testid=stHeader]{background:transparent}
[data-testid=stSidebar]{background:#e2e3fc}
[data-testid=stMetric],[data-testid=stVerticalBlockBorderWrapper]:has(>div>div>[data-testid=stElementContainer] [data-testid=stVegaLiteChart]){background:#ffffffdf;box-shadow:0 5px 18px #41378b09}
[data-testid=stMetric]{border-top:3px solid #7061d8}
[data-testid=stMetricValue]{color:#272454}
[data-testid=stSidebar] [role=radiogroup] label:has(input:checked){background:#ffffffbf}
.brand{color:#503ab7}
@media(prefers-color-scheme:dark){
.stApp{background:linear-gradient(135deg,#121325,#18223a)}
[data-testid=stSidebar]{background:#1e1c35}
[data-testid=stMetric],[data-testid=stVerticalBlockBorderWrapper]:has([data-testid=stVegaLiteChart]){background:#20243f}
[data-testid=stMetricValue],.brand{color:#e5dcff}
[data-testid=stSidebar] [role=radiogroup] label:has(input:checked){background:#6651d655}}
</style>""",
    unsafe_allow_html=True,
)


@st.cache_resource
def model_lock():
    return threading.Lock()


def explain(question, reference, business):
    binary = Path(os.getenv("OWL_BIN", "/opt/owl/llama-cli"))
    weights = os.getenv("OWL_MODEL", "/opt/owl/mini.gguf")
    # Limit generation to verified clauses. Never interpolate user input into grammar.
    import json

    if not business:
        starts = [
            "Keep your order receipt handy.",
            "Protect your payment details.",
            "Use the merchant's official help channel.",
        ]
        ends = [
            " Share order details only with verified support.",
            " Never send passwords or one-time codes.",
            " Ask for a case number if the issue continues.",
        ]
        if "refund" in reference.lower() or "damaged" in reference.lower():
            starts = [
                "Keep photos of the item and packaging.",
                "Save the receipt and request a review.",
            ]
            ends = [
                " Ask which evidence the merchant needs.",
                " Wait for the merchant to confirm eligibility.",
            ]
    elif "before store costs" in reference:
        starts = ["Store costs erase the gains.", "More orders can dilute fixed costs."]
        ends = [
            " Check the hourly heatmap in Cities.",
            " Use Simulator to test a lower shift cost.",
            " Compare volumes by store.",
        ]
    elif "collected fee" in reference:
        starts = [
            "Higher fees can discourage orders.",
            "The estimate assumes unchanged demand.",
        ]
        ends = [
            " Try a lower order volume in Simulator.",
            " Check the break-even curve before changing prices.",
        ]
    elif re.search("waiver|CFO|habit|experiment", question, re.I):
        starts = [
            "The waiver lift faded over time.",
            "The trial measured pricing effects.",
            "More orders did not guarantee better margins.",
        ]
        ends = [
            " Compare early and late weeks in Experiment.",
            " Test demand after the waiver ends.",
            " Track contribution across all hours.",
        ]
    elif "forecast" in question.lower():
        starts = [
            "The projection assumes similar demand.",
            "The observation window is short.",
        ]
        ends = [
            " Review the interval in Forecast.",
            " Check the forecast again after a price change.",
        ]
    else:
        starts = [
            "Compare daytime and overnight orders.",
            "Check which cities drive the total.",
            "Compare basket value and delivery costs.",
        ]
        ends = [
            " Use Financials for the cost breakdown.",
            " Review weekly volume in Overview.",
            " Open Cities for store details.",
        ]
    grammar = (
        "root ::= ("
        + " | ".join(map(json.dumps, starts))
        + ") ("
        + " | ".join(map(json.dumps, ends))
        + ")"
    )

    role = (
        "Explain the business implication."
        if business
        else "Summarize the safe next step. Never promise an action or a refund."
    )
    text = re.sub(r"[<>|\x00-\x1f]", " ", question)[:160]
    prompt = (
        "<|im_start|>system\nYou explain a reference answer in one simple sentence. Use only facts in the reference. Do not add numbers. "
        + role
        + "<|im_end|>\n<|im_start|>user\nQuestion: "
        + text
        + "\nReference: "
        + reference[:440]
        + "<|im_end|>\n<|im_start|>assistant\n"
    )
    result = subprocess.run(
        [
            str(binary),
            "-m",
            weights,
            "-c",
            "768",
            "-b",
            "128",
            "-t",
            "1",
            "-tb",
            "1",
            "-n",
            "110",
            "-no-cnv",
            "--no-display-prompt",
            "--temp",
            "0",
            "--grammar",
            grammar,
            "--no-escape",
            "-p",
            prompt,
        ],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=35,
        check=True,
        env={"LD_LIBRARY_PATH": str(binary.parent), "LANG": "C.UTF-8"},
    )
    raw = result.stdout.decode("utf8", "ignore").split("[end of text]")[0].strip()
    return raw if raw in {a + b for a in starts for b in ends} else ""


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


def reset_filters():
    for key in ["city", "experiment_group", "band", "wk"]:
        st.session_state[key] = ["Night"] if key == "band" else []


page = st.sidebar.radio("Night Owl", pages, label_visibility="collapsed", key="section")


def jump():
    st.session_state.section = st.session_state.jump_to


st.markdown(
    "<style>@media(min-width:761px){.st-key-jump_to{display:none}} @media(max-width:760px){[data-testid=stMainBlockContainer]{padding-top:3.6rem} [data-testid=stMetricValue]{font-size:1.45rem} .banner h2{font-size:22px}}</style>",
    unsafe_allow_html=True,
)
st.selectbox(
    "Jump to page", pages, index=pages.index(page), key="jump_to", on_change=jump
)
i = pages.index(page)
st.sidebar.divider()
x = allx
b = profiles
if i in [0, 1, 2, 3, 5, 6, 7, 9]:
    st.sidebar.button("Reset filters", on_click=reset_filters, use_container_width=True)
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
    st.info(
        "Full pilot recommendation • End the blanket waiver. Night orders lost ₹21.52 each. Test fewer shifts in Hyderabad and Gurugram before expanding."
    )
    display(metrics)
    with st.expander("How to read the metrics"):
        st.write(
            "GMV is gross merchandise value before discounts and refunds. AOV divides GMV by deliveries. Margin deducts rider, packaging and allocated store costs from revenue. Repeat is the share of buyers with at least two deliveries in the selection. On time means delivered within the promise."
        )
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
    with st.container(border=True):
        st.subheader("When do people order?")
        st.caption(
            "Hourly demand in IST · hover over a point to see order count and margin."
        )
        hourly = summary(x, "hr").reset_index()
        hourly["Hour"] = hourly.hr.map(lambda h: f"{h:02d}:00")
        base = alt.Chart(hourly).encode(
            x=alt.X("Hour:O", axis=alt.Axis(labelAngle=0), title=None),
            y="Orders:Q",
            tooltip=["Hour", "Orders", "CM/order", "AOV"],
        )
        chart(
            base.mark_area(opacity=0.18, color=blue)
            + base.mark_line(point=True, strokeWidth=3, color=blue)
        )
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
    st.subheader("Weekly growth and cumulative contribution")
    progress = night_trends(x)
    st.line_chart(progress["Running CM"], color=blue)
    grid(progress)
    st.caption(
        "Growth compares orders to the previous calendar week if selected. Running contribution sums the selected weeks only."
    )
    download(progress, "weekly-growth")
    with st.expander(
        "SQL results by city · all eight weeks of night orders, both groups"
    ):
        trends = pd.read_csv("results/weekly_trends.csv")
        trends = trends[trends.city.isin(x.city)]
        grid(trends.round(2))
        download(trends, "city-trends")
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
    import pydeck as pdk

    points["name"] = city.index
    points["orders"] = city.Orders.map(lambda v: f"{v:,.0f}").values
    points["unit"] = city["CM/order"].map(lambda v: f"₹{v:,.2f}").values
    points["rgb"] = (
        city["CM/order"]
        .map(
            lambda v: (
                [214, 54, 80, 205]
                if v < -25
                else [220, 116, 49, 200] if v < 0 else [0, 137, 116, 210]
            )
        )
        .tolist()
    )
    view = pdk.ViewState(
        latitude=points.lat.mean(),
        longitude=points.lon.mean(),
        zoom=3.55 if len(points) > 1 else 6,
    )
    layer = pdk.Layer(
        "ScatterplotLayer",
        data=points,
        get_position="[lon,lat]",
        get_fill_color="rgb",
        get_radius="radius",
        radius_min_pixels=7,
        radius_max_pixels=32,
        pickable=True,
    )
    st.pydeck_chart(
        pdk.Deck(
            layers=[layer],
            initial_view_state=view,
            map_style="light",
            tooltip={"text": "{name}\n{orders} orders\n{unit} per order"},
        ),
        height=390,
    )
    st.caption(
        "City centres are approximate. Circle area tracks orders. Hover or tap for details. Red marks losses over ₹25 per order, orange smaller losses and green nonnegative results."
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
    st.subheader("Customer segments")
    st.caption(
        "Night buyers only • Eight weeks ending 22 November 2026. Each buyer belongs to one segment."
    )
    segments, selected = segment_summary(x)
    bars(segments.rename_axis("Segment"), "Segment", "Buyers")
    grid(segments)
    download(segments, "customer-segments")
    with st.expander("How recency, frequency and spend define each group"):
        st.write(
            "Assign the first matching group. One purchase means exactly one delivery. Inactive repeat means multiple orders but none in the last 21 days. High spend covers remaining buyers in the top quarter of net GMV across the pilot. Frequent covers remaining buyers with at least four orders. Other repeat covers the rest."
        )
        st.write(
            "Days since last order measures recency at the end of the pilot. Frequency counts delivered orders. Monetary value uses GMV less refunds. Thresholds are descriptive assumptions, held fixed across filters."
        )
    st.subheader("Overlapping buyer traits")
    display(
        {
            "At least four orders": f"{selected.frequent.sum():,}",
            "Inactive for 21 days": f"{selected.inactive.sum():,}",
            "Frequent discount use": f"{selected.promo_heavy.sum():,}",
        }
    )
    st.caption(
        "These counts overlap. Frequent discount use means two or more orders and item discounts on at least half. This excludes the delivery fee waiver and does not establish dependence."
    )
    with st.expander("Customer value sensitivity"):
        st.write(
            "Estimate future contribution before store costs for one current night buyer over up to six more eight-week periods."
        )
        retention = st.slider("Assumed share retained per period (%)", 0, 100, 60, 5)
        periods = st.slider("Future eight-week periods", 1, 6, 3)
        base = (x.cm.sum() + x.fixed.sum()) / buyers
        value = sum(base * (retention / 100) ** k for k in range(1, periods + 1))
        st.metric(
            "Expected future variable contribution per current buyer", f"₹{value:,.2f}"
        )
        st.caption(
            f"Illustrative customer value, not measured lifetime profit. Assumes ₹{base:.2f} per active buyer per period, constant retention and no reactivation. Excludes acquisition costs and fixed shifts. Repeat rate is not a retention estimate."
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
    st.subheader("Next-week return rate")
    ret = pd.read_csv("results/weekly_retention.csv")
    ret = ret[
        ret.city.isin(x.city)
        & ret.experiment_group.isin(x.experiment_group)
        & (ret.wk < 8)
    ]
    rates = ret.groupby("wk")[["active", "returned"]].sum()
    rates["Returned %"] = (100 * rates.returned / rates.active).round(2)
    grid(rates.rename_axis("Starting week"))
    st.caption(
        "Share of each week’s active buyers who ordered the following week. Week 8 has no follow-up."
    )
    download(rates, "weekly-returns")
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
    st.subheader("Compare operating plans")
    st.caption(
        "Each plan starts from the observed night orders in your cities. Changes below affect this comparison only."
    )
    left, middle, right = st.columns(3)
    paid = left.number_input("Paid fee (₹)", 0.0, 50.0, 25.0, 1.0)
    saving = middle.number_input("Shift cost saving (%)", 0, 50, 15, 1)
    delta = right.number_input("Demand change (%)", -50, 50, 15, 1)
    plans = compare_plans(x, paid, saving, delta)
    bars(plans.round(2), "Plan", "Contribution")
    grid(plans.round(2))
    download(plans.round(2), "night-plans")
    combined = plans.loc["Combined"]
    (st.success if combined.Contribution >= 0 else st.warning)(
        f"Combined plan • ₹{combined.Contribution:,.0f} contribution across {int(combined.Orders):,} orders. Change from observed ₹{combined.Change:+,.0f}."
    )
    st.caption(
        "Paid delivery replaces the average fee for all orders. The other single changes affect shift cost or volume. Combined applies all three. Basket size, item discounts per order, rider costs per order and shift count stay constant. Price response is unknown."
    )
    st.subheader("How sensitive is the result to demand?")
    matrix = sensitivity(x, paid, saving)
    grid(matrix)
    st.caption(
        f"Eight-week contribution in rupees, rounded to whole amounts. Each column is a collected fee. Each row changes order volume from the observed level with {saving}% shift savings."
    )
    download(matrix, "demand-sensitivity")
    st.subheader("Break-even options by city")
    decisions = city_decisions(x)
    grid(decisions)
    st.caption(
        "Each column describes a separate route to break-even at the observed baseline. Minimum orders covers eight weeks. Extra orders assume unchanged unit economics. Saving per shift assumes unchanged volume. Test paid delivery if ₹25 alone covers costs, otherwise test a cheaper shift. Check service quality before rollout."
    )
    download(decisions, "city-options")
    st.divider()
    st.subheader("Custom scenario")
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
    st.subheader("What fee would cover the shift?")
    target = fee - margin / volume
    st.caption(
        f"At {volume:,} orders, the break-even fee is ₹{max(target,0):.2f} per delivery. The dot shows your selection. This curve holds demand fixed."
    )
    fees = np.linspace(0, max(50, target + 5), 101)
    curve = pd.DataFrame({"Fee": fees, "Contribution": margin + (fees - fee) * volume})
    pos = alt.Chart(curve).encode(
        x=alt.X("Fee:Q", title="Fee collected per delivery · ₹"),
        y=alt.Y("Contribution:Q", title="Total contribution · ₹"),
        tooltip=[
            alt.Tooltip("Fee:Q", format=".2f"),
            alt.Tooltip("Contribution:Q", format=",.0f"),
        ],
    )
    zero = (
        alt.Chart(pd.DataFrame({"y": [0]}))
        .mark_rule(color=red, strokeDash=[4, 4])
        .encode(y="y:Q")
    )
    dot = (
        alt.Chart(pd.DataFrame({"Fee": [fee], "Contribution": [margin]}))
        .mark_circle(size=170, color=teal)
        .encode(x="Fee:Q", y="Contribution:Q", tooltip=["Fee", "Contribution"])
    )
    chart(pos.mark_line(color=blue, strokeWidth=3) + zero + dot)
    download(table, "scenario")
elif i == 7:
    mode = st.radio(
        "Choose a conversation",
        ["Business advisor", "Customer support"],
        horizontal=True,
    )
    business = mode == "Business advisor"
    available = bool(os.getenv("OPENAI_API_KEY"))
    engines = ["Quick answers"]
    if Path(os.getenv("OWL_BIN", "/opt/owl/llama-cli")).is_file():
        engines.insert(0, "SmolLM2")
    if available:
        engines.append("OpenAI")
    engine = st.selectbox("Answer engine", engines)
    ai = engine == "OpenAI"
    st.caption(
        {
            "SmolLM2": "SmolLM2 on this server combines verified phrases into a suggested next step. No live order access.",
            "Quick answers": "Instant data lookups and general guidance. No live order access.",
            "OpenAI": "Questions, recent messages and summary data go to OpenAI.",
        }[engine]
        + " Never enter personal details."
    )
    log = st.session_state.setdefault(mode + engine + (scope if business else ""), [])
    prompts = (
        ["CFO summary", "Why Hyderabad?", "Raise fees by ₹10?"]
        if business
        else ["Where is my order?", "Refund help", "Cancel order"]
    )
    st.caption(
        "Hindi quick help • ऑर्डर, मार्जिन, ग्राहक, रिफंड, भुगतान. Hindi replies use local guidance."
    )
    if log:
        suggestions = (
            ["Show customer segments", "Break-even in Mumbai?", "What SQL is used?"]
            if business
            else ["Payment issue", "Talk to an agent", "रिफंड कैसे मिलेगा?"]
        )
        prompts = prompts + suggestions
    q = None
    for col, title in zip(st.columns(3) * (len(prompts) // 3), prompts):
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
            if (
                business
                and log
                and re.search(
                    "there|that city|its margin|its aov|how about|what about|and its",
                    q.lower(),
                )
                and not any(c.lower() in q.lower() for c in night.city.unique())
            ):
                for msg in reversed(log):
                    found = next(
                        (
                            v
                            for v in night.city.unique()
                            if v.lower() in msg["content"].lower()
                        ),
                        None,
                    )
                    if found:
                        lookup += " " + found
                        break
            answer = (
                local(lookup, x, night, metrics, allx, profiles)
                if business
                else support(q)
            )
            source = "Local"
            if re.search(r"[ऀ-ॿ]", q):
                answer = hindi_guidance(q, business, x)
                source = "स्थानीय सहायता"
            elif engine == "SmolLM2":
                source = "Reference"
                if time.monotonic() - st.session_state.get("last_local", -30) < 5:
                    st.caption("Quick answer while the model cools down.")
                elif model_lock().acquire(blocking=False):
                    try:
                        st.session_state.last_local = time.monotonic()
                        with st.spinner("SmolLM2 is writing a short explanation…"):
                            note = explain(q, answer, business)
                        if note:
                            answer += "\n\nSmolLM2 · Suggested next step\n" + note
                        else:
                            st.caption(
                                "The model response could not be verified. Showing the reference only."
                            )
                    except (OSError, subprocess.SubprocessError):
                        st.info("Model unavailable. Showing the reference answer.")
                    finally:
                        model_lock().release()
                else:
                    st.caption("Model busy. Showing the reference answer.")
            if ai and source == "Local":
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
    if business and log:
        st.markdown(
            "[Source queries](https://github.com/ratish-1/zip-tto-app/blob/main/answers.sql) · [Customer and trend SQL](https://github.com/ratish-1/zip-tto-app/blob/main/advanced.sql)"
        )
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
    st.link_button(
        "View all twelve DuckDB queries",
        "https://github.com/ratish-1/zip-tto-app/blob/main/answers.sql",
    )
    st.download_button(
        "Independent audit · CSV", open("results/audit.csv", "rb").read(), "audit.csv"
    )
    st.link_button(
        "Walkthrough and questions",
        "https://github.com/ratish-1/zip-tto-app/blob/main/docs/walkthrough.md",
    )
    st.link_button(
        "Advanced SQL · RFM, retention and weekly trends",
        "https://github.com/ratish-1/zip-tto-app/blob/main/advanced.sql",
    )
    answers = pd.read_csv("results/answers.csv")
    st.download_button(
        "All answers and SQL", answers.to_csv(index=False), "answers.csv"
    )
    for q, a, query in answers.values:
        with st.expander(q):
            st.write(a)
            st.code(query, language="sql")
