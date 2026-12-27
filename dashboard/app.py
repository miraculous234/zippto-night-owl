from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

from ask import HELP, answer

st.set_page_config(page_title="Zippto Night Owl", layout="wide")
HERE = Path(__file__).parent
BANDS = ["00-04 Night", "04-12 Morning", "12-17 Afternoon", "17-22 Evening", "22-24 Late"]

@st.cache_data
def load():
    return pd.read_parquet(HERE / "orders.parquet"), pd.read_parquet(HERE / "users.parquet")

orders, users = load()

st.sidebar.header("Filters")
st.sidebar.caption("Leave a filter empty to include everything.")
period = st.sidebar.radio("Period", ["Since launch", "Before launch", "All 16 weeks"])
cities = st.sidebar.multiselect("City", sorted(users.city.unique()))
bands = st.sidebar.multiselect("Hour band", BANDS)
weeks = st.sidebar.multiselect("Week starting", sorted(orders.week_start.unique()))
groups = st.sidebar.multiselect("Experiment group", ["free_delivery", "control"])

df = orders
if period != "All 16 weeks":
    df = df[df.since_launch == (period == "Since launch")]
for column, chosen in [("city", cities), ("hour_band", bands), ("week_start", weeks), ("experiment_group", groups)]:
    if chosen:
        df = df[df[column].isin(chosen)]

st.title("Zippto Night Owl: are late-night orders making money?")
if df.empty:
    st.warning("No orders match these filters.")
    st.stop()

df = df.assign(margin=df.net_revenue - df.rider_cost - df.packaging_cost - df.night_store_cost)

def summarise(d, by):
    g = d.groupby(by)
    out = g.agg(Orders=("gmv", "size"), GMV=("gmv", "sum"), AOV=("gmv", "mean"),
                Margin_per_order=("margin", "mean"), On_time=("on_time", "mean"))
    per_customer = d.groupby([by, "customer_id"]).size()
    out["Repeat_rate"] = per_customer.ge(2).groupby(level=0).mean()
    out[["On_time", "Repeat_rate"]] *= 100
    return out.reset_index()

k = st.columns(6)
k[0].metric("Orders", f"{len(df):,}")
k[1].metric("GMV", f"₹{df.gmv.sum() / 1e7:,.2f} cr")
k[2].metric("AOV", f"₹{df.gmv.mean():,.2f}")
m = df.margin.mean()
k[3].metric("Margin per order", f"{'-' if m < 0 else ''}₹{abs(m):,.2f}")
k[4].metric("Repeat rate", f"{df.customer_id.value_counts().ge(2).mean():.2%}")
k[5].metric("On time", f"{df.on_time.mean():.2%}")
st.caption("Repeat rate: share of customers in the current filter with 2 or more orders. "
           "Margin excludes refunds, as the cost sheet does.")

LABELS = {"Margin_per_order": "Margin per order (₹)", "Orders": "Orders", "GMV": "GMV (₹)",
          "AOV": "AOV (₹)", "On_time": "On time (%)", "Repeat_rate": "Repeat rate (%)"}
TABLE = {c: st.column_config.NumberColumn(format="%.2f") for c in ["GMV", "AOV", "Margin_per_order", "On_time", "Repeat_rate"]}

def chart(data, x, y, **kwargs):
    fig = px.bar(data, x=x, y=y, labels=LABELS, **kwargs)
    fig.update_xaxes(type="category")
    st.plotly_chart(fig)

overview, drill, experiment, ask = st.tabs(["Overview", "Drill-down", "Experiment", "Ask the data"])

with overview:
    metric = st.selectbox("Metric", list(LABELS), format_func=LABELS.get)
    left, right = st.columns(2)
    with left:
        chart(summarise(df, "hour_band"), "hour_band", metric, title="By hour band")
    with right:
        chart(summarise(df, "city"), "city", metric, title="By city")
    chart(summarise(df, "week_start"), "week_start", metric, title="By week")
    st.subheader("Margin per order (₹) by city and hour band")
    st.dataframe(df.pivot_table(index="city", columns="hour_band", values="margin", aggfunc="mean").round(2))

with drill:
    path = st.radio("Drill into", ["City → store", "Hour band → hour", "Week → day"], horizontal=True)
    top, child = {"City → store": ("city", "store_id"), "Hour band → hour": ("hour_band", "order_hour"),
                  "Week → day": ("week_start", "order_date")}[path]
    choice = st.selectbox("Select", sorted(df[top].unique()), key=top)
    detail = summarise(df[df[top] == choice], child)
    chart(detail, child, "Margin_per_order", title=f"Margin per order within {choice}")
    st.dataframe(detail, hide_index=True, column_config=TABLE)

with experiment:
    st.write("Night orders per assigned user since launch. City, week and experiment group filters apply. "
             "Period and hour band do not, because this tab is always night orders since launch.")
    pool = users[users.city.isin(cities)] if cities else users
    if groups:
        pool = pool[pool.experiment_group.isin(groups)]
    night = orders[orders.since_launch & (orders.hour_band == BANDS[0]) & orders.customer_id.isin(pool.customer_id)]
    if weeks:
        night = night[night.week_start.isin(weeks)]
    if night.empty:
        st.warning("No night orders since launch match these filters.")
    size = pool.experiment_group.value_counts()
    cols = st.columns(len(size))
    for col, (g, n) in zip(cols, size.sort_index().items()):
        col.metric(g, f"{(night.experiment_group == g).sum() / n:.3f}", f"{n:,} users", delta_color="off")
    var = night.net_revenue - night.rider_cost - night.packaging_cost
    table = pd.DataFrame({
        "Night orders": night.groupby("experiment_group").size(),
        "Night AOV (₹)": night.groupby("experiment_group").gmv.mean(),
        "Margin per night order before store cost (₹)": var.groupby(night.experiment_group).mean(),
        "Margin per night order after store cost (₹)": (var - night.night_store_cost).groupby(night.experiment_group).mean(),
        "Margin per assigned user before store cost (₹)": var.groupby(night.experiment_group).sum() / size,
    }).dropna()
    st.dataframe(table.round(2))
    weekly = (night.groupby(["week_start", "experiment_group"]).size() / size).rename("per_user").reset_index()
    weekly.columns = ["week_start", "experiment_group", "per_user"]
    fig = px.line(weekly, x="week_start", y="per_user", color="experiment_group", markers=True,
                  labels={"per_user": "Night orders per assigned user", "week_start": "Week starting"})
    fig.update_xaxes(type="category")
    st.plotly_chart(fig)
    st.info("Across all cities the lift fades from about 37% in week 1 to about 0% in week 8. "
            "Night store cost is shared out over orders, so group differences in it are not caused by the group.")

with ask:
    st.write("Type a question. This is keyword-based, not an AI model. It ignores the sidebar filters "
             "and uses orders since launch unless you say otherwise.")
    question = st.text_input("Your question", placeholder="night margin in Mumbai")
    if question:
        st.success(answer(question, orders, users))
    st.caption(HELP)
