"""Zippto Night Owl Analytics: live dashboard. Run with: streamlit run dashboard/app.py"""
from itertools import count
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from scipy import stats

DATA = Path(__file__).parent / "data"
LAUNCH_WEEK = 9
STORE_NIGHT_COST = 2300
NIGHT_STORES_PER_CITY = 4
BLUE, AMBER, RED, GREEN = "#3987e5", "#c98500", "#e5484d", "#199e70"
chart_ids = count()
GROUP_COLOR = {"Control": AMBER, "Free Delivery": BLUE}
BANDS = {
    "Night (12-4 AM)": range(0, 4),
    "Morning (6-11 AM)": range(4, 12),
    "Afternoon (12-4 PM)": range(12, 17),
    "Evening (5-9 PM)": range(17, 22),
    "Late (10-11 PM)": range(22, 24),
}
NIGHT = "Night (12-4 AM)"

st.set_page_config(page_title="Zippto Night Owl Analytics", page_icon="🌙", layout="wide")
st.markdown(
    """<style>
    .block-container {padding-top: 2.6rem; padding-bottom: 2rem;}
    div[data-testid="stMetric"] {background: #13233F; border: 1px solid #26395C; border-radius: 8px; padding: 12px 16px;}
    </style>""",
    unsafe_allow_html=True,
)


@st.cache_data
def load():
    orders = pd.read_parquet(DATA / "orders_by_hour.parquet")
    orders["week"] = (orders["date"] - pd.Timestamp("2026-08-03")).dt.days // 7 + 1
    hour_to_band = {h: band for band, hours in BANDS.items() for h in hours}
    orders["band"] = pd.Categorical(orders["hour"].map(hour_to_band), categories=list(BANDS))
    for col in ("city", "store", "group"):
        orders[col] = orders[col].astype(str)
    repeats = pd.read_parquet(DATA / "repeat_customers.parquet").astype({"place": str, "group": str})
    return orders, repeats, pd.read_parquet(DATA / "experiment_sums.parquet"), pd.read_csv(DATA / "assigned.csv")


def rupees(value, decimals=2):
    """Format with Indian digit grouping, e.g. -₹6,31,513.43."""
    if pd.isna(value):
        return "n/a"
    whole, _, frac = f"{abs(value):.{decimals}f}".partition(".")
    head, tail = whole[:-3], whole[-3:]
    parts = []
    while head:
        parts.insert(0, head[-2:])
        head = head[:-2]
    return ("-" if value < 0 else "") + "₹" + ",".join([*parts, tail]) + (f".{frac}" if frac else "")


def lakh(value):
    return ("-" if value < 0 else "") + f"₹{abs(value) / 1e5:,.2f} L"


def percent(value, decimals=2):
    return "n/a" if pd.isna(value) else f"{value * 100:.{decimals}f}%"


def repeat_table(places, bands):
    """Share of customers with 2+ orders in the selected weeks, bands and groups, for each city or store."""
    mask = sum(1 << list(BANDS).index(band) for band in bands)
    rows = repeats[(repeats["bands"] == mask) & (repeats["first"] == week_pick[0]) & (repeats["last"] == week_pick[1])]
    rows = rows[rows["place"].isin(places) & rows["group"].isin(group_pick or GROUP_COLOR)]
    return rows.groupby("place")[["customers", "repeaters"]].sum()


def repeat_rate(bands):
    # Each customer orders in one city only, so city counts can be added up.
    total = repeat_table(city_pick or cities, bands).sum()
    return total["repeaters"] / total["customers"] if total["customers"] else np.nan


def summarise(df, by):
    out = df.groupby(by, observed=True)[["orders", "gmv", "cm", "on_time", "refund_gmv"]].sum()
    return out.assign(
        aov=out["gmv"] / out["orders"], margin=out["cm"], margin_per_order=out["cm"] / out["orders"],
        on_time=out["on_time"] / out["orders"], refund_rate=out["refund_gmv"] / out["gmv"],
    )


def average(df, column):
    return df[column].sum() / df["orders"].sum()


def show(fig, height=320, legend=False, horizontal=False):
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=8, b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        showlegend=legend, legend=dict(orientation="h", y=1.12, x=0), bargap=0.35, font=dict(color="#F5F7FA", size=13),
    )
    fig.update_xaxes(gridcolor="#26395C", zerolinecolor="#A9B6CC")
    fig.update_yaxes(gridcolor="#26395C", zerolinecolor="#A9B6CC", **({"showgrid": False} if horizontal else {}))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, key=f"chart_{next(chart_ids)}")


def bar(labels, values, fmt, colors=BLUE, horizontal=False, height=320, texts=True):
    values = list(values)
    text = [fmt(v) for v in values]
    common = dict(marker_color=colors, text=text if texts else None, textposition="outside", cliponaxis=False,
                  customdata=text, hovertemplate="%{" + ("y" if horizontal else "x") + "}: %{customdata}<extra></extra>")
    labels = [str(v) for v in labels]
    fig = go.Figure(go.Bar(x=values, y=labels, orientation="h", **common) if horizontal else go.Bar(x=labels, y=values, **common))
    axis = dict(showticklabels=False, showgrid=False)
    low, high = min(0, *values), max(0, *values)
    pad = (high - low or 1) * 0.2
    axis["range"] = [low - (pad if low < 0 else 0), high + (pad if high > 0 else 0)]
    if horizontal:
        fig.update_xaxes(**axis)
        fig.update_yaxes(autorange="reversed", type="category")
    else:
        fig.update_yaxes(**axis)
        fig.update_xaxes(type="category")
    show(fig, height, horizontal=horizontal)


def sign_colors(values):
    return [RED if v < 0 else GREEN for v in values]


def compare_means(free, control, n_free, n_control):
    """Welch's t-test from (total, sum of squares). Customers with no orders count as zero."""
    def moments(sums, n):
        mean = sums[0] / n
        return mean, (sums[1] - n * mean**2) / (n - 1)

    (m1, v1), (m0, v0) = moments(free, n_free), moments(control, n_control)
    se = np.sqrt(v1 / n_free + v0 / n_control)
    dof = se**4 / ((v1 / n_free) ** 2 / (n_free - 1) + (v0 / n_control) ** 2 / (n_control - 1))
    half = stats.t.ppf(0.975, dof) * se
    return dict(free=m1, control=m0, diff=m1 - m0, low=m1 - m0 - half, high=m1 - m0 + half,
                p=2 * stats.t.sf(abs((m1 - m0) / se), dof))


def p_text(p):
    return "< 0.0001" if p < 0.0001 else f"{p:.4f}"


orders, repeats, experiment_sums, assigned = load()
cities = sorted(orders["city"].unique())

st.title("ZIPPTO: NIGHT OWL ANALYTICS")
st.caption("Night Operations  |  Business Performance  |  Unit Economics  |  A/B Experiment")

f1, f2, f3, f4 = st.columns([1.2, 1.5, 1.6, 1.1])
city_pick = f1.multiselect("City", cities, placeholder="All cities")
band_pick = f2.multiselect("Hour band (IST)", list(BANDS), placeholder="All hours")
week_pick = f3.slider("Week (night delivery launched in week 9, on 28 Sep 2026)", 1, 16, (LAUNCH_WEEK, 16))
group_pick = f4.multiselect("Experiment group", ["Control", "Free Delivery"], placeholder="Both groups")

base = orders[orders["week"].between(*week_pick)]
if city_pick:
    base = base[base["city"].isin(city_pick)]
view = base[base["group"].isin(group_pick)] if group_pick else base
all_hours = view
if band_pick:
    view = view[view["band"].isin(band_pick)]
night = all_hours[all_hours["band"] == NIGHT]
night_orders = night["orders"].sum()
day = all_hours[all_hours["band"] != NIGHT]

overview, operations, economics, experiment = st.tabs(
    ["Executive overview", "Night operations", "Unit economics", "Experiment analysis"]
)

with overview:
    if view.empty:
        st.info("No orders match these filters. Night orders only exist from week 9 onwards.")
    else:
        k = st.columns(6)
        k[0].metric("Delivered orders", f"{view['orders'].sum():,}")
        k[1].metric("GMV", lakh(view["gmv"].sum()))
        k[2].metric("Average order value", rupees(average(view, "gmv")))
        k[3].metric("Margin per order", rupees(average(view, "cm")))
        k[4].metric("Repeat rate", percent(repeat_rate(band_pick or list(BANDS))), help="Customers with 2 or more orders in this selection")
        k[5].metric("On-time rate", percent(average(view, "on_time")))
        if len(night) and len(all_hours):
            k = st.columns(6)
            k[0].metric("Night orders", f"{night_orders:,}")
            k[1].metric("Night share of orders", percent(night_orders / all_hours["orders"].sum()))
            k[2].metric("Night AOV", rupees(average(night, "gmv")))
            k[3].metric("Night margin per order", rupees(average(night, "cm")))
            k[4].metric("Night repeat rate", percent(repeat_rate([NIGHT])))
            k[5].metric("Night margin", lakh(night["cm"].sum()))
            st.caption("The second row always shows night orders (12-4 AM), whatever hour band is selected.")

        left, right = st.columns([1.6, 1])
        with left:
            st.subheader("Orders per day")
            daily = view.groupby("date")["orders"].sum()
            fig = go.Figure(go.Scatter(x=daily.index, y=daily, mode="lines", line=dict(color=BLUE, width=2),
                                       hovertemplate="%{x|%d %b}: %{y:,} orders<extra></extra>"))
            fig.update_yaxes(rangemode="tozero")
            show(fig)
        with right:
            st.subheader("Margin per order by hour band")
            by_band = summarise(all_hours, "band")
            bar(by_band.index, by_band["margin_per_order"], rupees, sign_colors(by_band["margin_per_order"]), horizontal=True)

        st.subheader("Drill down: city, then store, then day")
        d1, d2, d3 = st.columns([1, 1, 1.2])
        drill_city = d1.selectbox("Drill into city", ["All cities", *sorted(view["city"].unique())], key="drill_city")
        drill = view if drill_city == "All cities" else view[view["city"] == drill_city]
        stores = ["All stores", *sorted(drill["store"].unique())] if drill_city != "All cities" else ["All stores"]
        drill_store = d2.selectbox("Drill into store", stores, key="drill_store", disabled=drill_city == "All cities")
        metric_names = {
            "Orders": ("orders", lambda v: f"{v:,.0f}"), "GMV": ("gmv", lakh), "Average order value": ("aov", rupees),
            "Margin per order": ("margin_per_order", rupees), "Total margin": ("margin", lakh),
            "Repeat rate": ("repeat_rate", percent), "On-time rate": ("on_time", percent),
            "Refund rate": ("refund_rate", percent),
        }
        if drill_store != "All stores":
            del metric_names["Repeat rate"]  # not meaningful within a single day
        metric = d3.selectbox("Metric", list(metric_names), index=3, key="drill_metric")
        level = "city"
        if drill_city != "All cities":
            level = "store"
        if drill_store != "All stores":
            level, drill = "date", drill[drill["store"] == drill_store]
        table = summarise(drill, level)
        if level != "date":
            counts = repeat_table(table.index, band_pick or list(BANDS))
            table["repeat_rate"] = counts["repeaters"] / counts["customers"]
        column, fmt = metric_names[metric]
        signed = column in ("margin", "margin_per_order")
        labels = [d.strftime("%d %b") for d in table.index] if level == "date" else table.index
        bar(labels, table[column], fmt, sign_colors(table[column]) if signed else BLUE, texts=level != "date")
        with st.expander("See the numbers"):
            shown = pd.DataFrame({name: table[col].map(f) for name, (col, f) in metric_names.items()})
            shown.index = list(labels)
            st.dataframe(shown, width="stretch")

with operations:
    if night.empty:
        st.info("There were no night orders in these weeks. Night delivery started in week 9.")
    else:
        st.caption("Night orders only (12-4 AM IST). Follows the city, week and group filters, not the hour band.")
        k = st.columns(6)
        k[0].metric("Night orders", f"{night_orders:,}")
        k[1].metric("On-time rate", percent(average(night, "on_time")))
        k[2].metric("Late orders", f"{night_orders - night['on_time'].sum():,}")
        k[3].metric("Refund rate", percent(night["refund_gmv"].sum() / night["gmv"].sum()), help="Refunded GMV as a share of night GMV")
        k[4].metric("Repeat rate", percent(repeat_rate([NIGHT])))
        k[5].metric("Average order value", rupees(average(night, "gmv")))
        a, b = st.columns([1.6, 1])
        with a:
            st.subheader("Night orders per day")
            daily = night.groupby("date")["orders"].sum()
            fig = go.Figure(go.Scatter(x=daily.index, y=daily, mode="lines", line=dict(color=BLUE, width=2),
                                       hovertemplate="%{x|%d %b}: %{y:,} orders<extra></extra>"))
            fig.update_yaxes(rangemode="tozero")
            show(fig)
        with b:
            st.subheader("On-time rate: night vs day")
            bar(["Night", "Day"], [average(night, "on_time"), average(day, "on_time")], percent, [BLUE, AMBER])
        st.subheader("Orders by hour (blue = night)")
        by_hour = all_hours.groupby("hour")["orders"].sum().reindex(range(24), fill_value=0)
        bar([f"{h:02d}" for h in range(24)], by_hour, lambda v: f"{v:,}", [BLUE if h < 4 else AMBER for h in range(24)], height=260)
        by_city = summarise(night, "city")
        for col, (title, name, fmt) in zip(st.columns(3), [
            ("Night orders by city", "orders", lambda v: f"{v:,.0f}"), ("On-time rate by city", "on_time", percent),
            ("Refund rate by city", "refund_rate", percent)]):
            with col:
                st.subheader(title)
                bar(by_city.index, by_city[name], fmt, horizontal=True, height=240)

with economics:
    if night.empty:
        st.info("There were no night orders in these weeks. Night delivery started in week 9.")
    else:
        costs = {
            "Net revenue": night["net_revenue"].sum(), "Rider": -night["rider_cost"].sum(), "Packaging": -7 * night_orders,
            "Night stores": -night["store_cost"].sum(), "Margin": night["cm"].sum(),
        }
        st.caption("Net revenue = 22% of (GMV - discount) + delivery fee. Night store cost is ₹2,300 per store per night, "
                   "spread over that store-night's orders. Follows the city, week and group filters.")
        k = st.columns(6)
        k[0].metric("Night GMV", lakh(night["gmv"].sum()))
        k[1].metric("Net revenue", lakh(costs["Net revenue"]))
        k[2].metric("Rider cost", lakh(-costs["Rider"]))
        k[3].metric("Packaging cost", lakh(-costs["Packaging"]))
        k[4].metric("Night store cost", lakh(-costs["Night stores"]))
        k[5].metric("Night margin", lakh(costs["Margin"]), f"{rupees(average(night, 'cm'))} per order", delta_color="off")
        a, b = st.columns(2)
        with a:
            st.subheader("From net revenue to margin, per night order")
            fig = go.Figure(go.Waterfall(
                x=list(costs), y=[v / night_orders for v in costs.values()], measure=["relative"] * 4 + ["total"],
                text=[rupees(v / night_orders) for v in costs.values()], textposition="outside", cliponaxis=False,
                connector_line_color="#A9B6CC", increasing_marker_color=GREEN, decreasing_marker_color=AMBER,
                totals_marker_color=RED if costs["Margin"] < 0 else GREEN, hoverinfo="x+text"))
            fig.update_yaxes(showticklabels=False, showgrid=False, range=[min(0, costs["Margin"] / night_orders) - 25, costs["Net revenue"] / night_orders + 20])
            show(fig, 340)
        with b:
            st.subheader("Night margin per order by city")
            by_city = summarise(night, "city").sort_values("margin_per_order")
            bar(by_city.index, by_city["margin_per_order"], rupees, sign_colors(by_city["margin_per_order"]), horizontal=True, height=340)
        st.subheader("Margin per order by hour band and city")
        grid = all_hours.pivot_table(index="band", columns="city", values=["cm", "orders"], aggfunc="sum", observed=True)
        grid = (grid["cm"] / grid["orders"]).rename_axis("Hour band")
        st.dataframe(grid.map(rupees), width="stretch")
        a, b = st.columns(2)
        with a:
            st.subheader("Night margin by week")
            by_week = night.groupby("week")["cm"].sum()
            bar([f"Week {w}" for w in by_week.index], by_week, lambda v: f"{'-' if v < 0 else ''}₹{abs(v) / 1000:.0f}K", sign_colors(by_week))
        with b:
            st.subheader("Rider cost per order by hour")
            rider = all_hours.groupby("hour")[["rider_cost", "orders"]].sum()
            rider = rider["rider_cost"] / rider["orders"]
            bar([f"{h:02d}" for h in rider.index], rider, lambda v: f"₹{v:.0f}", [BLUE if h < 4 else AMBER for h in rider.index])

with experiment:
    trial = base[(base["band"] == NIGHT)]
    if trial.empty:
        st.info("The experiment started in week 9. Move the week slider to include weeks 9 to 16.")
    else:
        st.caption("Night orders per assigned customer. Follows the city and week filters. Both groups are always shown, "
                   "and every test below is recalculated for your selection.")
        pool = assigned[assigned["city"].isin(city_pick)] if city_pick else assigned
        n = pool.groupby("group")["assigned"].sum()
        trial = trial.assign(before_store=trial["cm"] + trial["store_cost"])
        first, last = max(week_pick[0], LAUNCH_WEEK), week_pick[1]
        sums = experiment_sums[experiment_sums["city"].isin(city_pick or cities)]
        sums = sums.groupby(["metric", "first", "last", "group"])[["total", "squares"]].sum()

        def test(metric, start, end):
            chosen = [sums.loc[(metric, start, end, g)].to_numpy() for g in ("Free Delivery", "Control")]
            return compare_means(*chosen, nf, nc)

        nf, nc = n["Free Delivery"], n["Control"]
        results = {m: test(m, first, last) for m in ("orders", "converted", "cm", "before_store")}
        baskets = trial.groupby("group")[["gmv", "gmv_sq", "orders"]].sum()
        fb, cb = baskets.loc["Free Delivery"], baskets.loc["Control"]
        results["aov"] = compare_means((fb["gmv"], fb["gmv_sq"]), (cb["gmv"], cb["gmv_sq"]), fb["orders"], cb["orders"])
        freq = results["orders"]
        k = st.columns(6)
        k[0].metric("Control customers", f"{nc:,}")
        k[1].metric("Free Delivery customers", f"{nf:,}")
        k[2].metric("Orders per customer lift", f"{(freq['free'] / freq['control'] - 1) * 100:+.2f}%")
        k[3].metric("Control conversion", percent(results["converted"]["control"]))
        k[4].metric("Free Delivery conversion", percent(results["converted"]["free"]))
        k[5].metric("Margin gap per customer", rupees(results["cm"]["diff"]))

        st.subheader("What changed, and is it statistically supported?")
        rows = []
        for label, key, fmt in [
            ("Night orders per customer", "orders", lambda v: f"{v:.4f}"),
            ("Conversion (1+ night order)", "converted", percent), ("Average order value", "aov", rupees),
            ("Margin per customer, all costs", "cm", rupees),
            ("Margin per customer, before store cost", "before_store", rupees)]:
            r = results[key]
            verdict = "Not significant" if r["p"] >= 0.05 else ("Significant increase" if r["diff"] > 0 else "Significant decrease")
            gap = (lambda v: f"{v * 100:+.2f} pp") if key == "converted" else fmt
            rows.append([label, fmt(r["control"]), fmt(r["free"]), gap(r["diff"]), f"{gap(r['low'])} to {gap(r['high'])}", p_text(r["p"]), verdict])
        st.dataframe(pd.DataFrame(rows, columns=["Metric", "Control", "Free Delivery", "Difference", "95% interval", "p-value", "Result (5% level)"]),
                     hide_index=True, width="stretch")
        st.caption("Welch's t-test on assigned customers, counting those with no orders as zero. AOV is tested per order. "
                   "The margin before store cost is the fairer test of the offer, because stores cost the same either way.")

        a, b = st.columns(2)
        with a:
            st.subheader("Lift in orders per customer, by week")
            weekly = pd.DataFrame([{"week": f"Week {w}", **test("orders", w, w)} for w in range(first, last + 1)])
            fig = go.Figure(go.Scatter(
                x=weekly["week"], y=weekly["diff"], mode="markers+lines", marker=dict(size=9, color=BLUE), line=dict(color=BLUE, width=2),
                error_y=dict(type="data", array=weekly["high"] - weekly["diff"], color="#A9B6CC", thickness=1.5),
                hovertemplate="%{x}: %{y:+.4f} orders per customer<extra></extra>"))
            fig.add_hline(y=0, line_color="#A9B6CC", line_dash="dash")
            show(fig)
            st.caption("Bars show 95% intervals. When a bar crosses zero, that week's lift is not significant.")
        with b:
            st.subheader("Margin if every customer had one policy")
            nights = trial["date"].nunique()
            chosen = city_pick or cities
            fig = go.Figure()
            for g in ("Control", "Free Delivery"):
                per_city = trial[trial["group"] == g].groupby("city")["before_store"].sum()
                sizes = assigned.pivot(index="city", columns="group", values="assigned")
                total = [per_city[c] / sizes.loc[c, g] * sizes.loc[c].sum() - NIGHT_STORES_PER_CITY * nights * STORE_NIGHT_COST for c in chosen]
                fig.add_bar(name="Everyone pays ₹25" if g == "Control" else "Free for everyone", x=chosen, y=total, marker_color=GROUP_COLOR[g],
                            text=[lakh(v) for v in total], textposition="outside", cliponaxis=False, hovertemplate="%{x}: %{text}<extra>%{fullData.name}</extra>")
            fig.update_yaxes(showticklabels=False, showgrid=False)
            fig.update_layout(barmode="group")
            show(fig, legend=True)
            st.caption("An estimate: each group's margin per customer scaled to the whole city, minus the full night store cost.")

st.divider()
st.caption("Delivered orders, 3 Aug to 22 Nov 2026, after removing duplicates and test orders. Times are IST. "
           "Night store cost is only defined for night hours. This page runs on totals only and holds no customer records.")
