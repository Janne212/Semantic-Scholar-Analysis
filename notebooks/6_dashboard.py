import json
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "outputs")
INFO_FILE = DIR / "run_info.json"
INFO = json.loads(INFO_FILE.read_text(encoding="utf-8")) if INFO_FILE.exists() else {}
DATA_PATH = ROOT / INFO.get("input_csv", "data/2026_CS_engineering_research_papers.csv")
HORIZON, TOP_FRAC = INFO.get("horizon", 3), INFO.get("top_frac", 0.2)
SHOW_TITLES = True

GREEN = "#2f9e44"
GROUP_COLORS = {"Đang lên thật": "#1b5e20", "Ngách chất lượng": "#40c057",
                "Trào lưu": "#b2f2bb", "Đang nguội": "#74c0fc"}
ALL_TOPICS = "Tất cả chủ đề trong nhóm"

st.set_page_config(page_title="Dashboard chủ đề nghiên cứu 2026", layout="wide")
st.markdown("""
<style>
.stApp {background:#f1f5f2;}
header[data-testid="stHeader"] {display:none;}
.block-container {padding:1.4rem 2.2rem 2rem 2.2rem; max-width:1500px;}
[class*="st-key-card"] {background:#fff; border-radius:16px; padding:18px 20px;
                        box-shadow:0 2px 12px rgba(27,94,32,.08);}
[data-testid="stHorizontalBlock"] {align-items:stretch;}
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] {height:100%;}
[data-testid="stColumn"] [data-testid="stLayoutWrapper"]:has(> [class*="st-key-card"]) {height:100%;}
[data-testid="stColumn"] [class*="st-key-card"] {height:100%;}
.t {font-size:18px; font-weight:700; color:#1b5e20; margin:0 0 4px 0;}
.kv {font-size:34px; font-weight:800; color:#1b5e20; line-height:1.1;}
.kl {font-size:16px; font-weight:400; color:#495057;}
html, body, [class*="st-"] {font-size:16px;}
button[data-variant="segmented_control"][aria-checked="true"],
[data-testid="stBaseButton-segmented_controlActive"] {
    background:#2f9e44 !important; color:#fff !important; border-color:#2f9e44 !important;}
button[data-variant="segmented_control"] *, [data-testid^="stBaseButton-segmented_control"] * {color:inherit !important;}
</style>""", unsafe_allow_html=True)


def to_month(m):
    return f"2026-{int(m):02d}" if str(m).isdigit() else str(m)


@st.cache_data
def load(folder, stamp):
    ts = pd.read_csv(f"{folder}/topic_summary.csv")
    tm = pd.read_csv(f"{folder}/topic_month.csv")
    tm = tm[tm["topic"].isin(ts["topic"])]
    tm["month"] = tm["month"].map(to_month)
    tp = pd.read_csv(f"{folder}/topic_top_papers.csv")
    pred = pd.read_csv(f"{folder}/predictions.csv")
    pred["T"] = pred["T"].map(to_month)
    bt = pd.read_csv(f"{folder}/backtest.csv")
    pred_all = pred.copy()
    pred = pred[(pred["T"] == pred["T"].max()) & pred["chosen"]]
    ts = ts.merge(pred[["topic", "prob", "rank"]], on="topic", how="left")
    ts = ts.merge(tm.groupby("topic")["n"].sum().rename("n_papers"), on="topic")
    tm = tm.merge(ts[["topic", "group"]], on="topic")
    tp = tp.merge(ts[["topic", "group"]], on="topic")
    return ts, tm, tp, pred_all, pred["model"].iloc[0], bt


@st.cache_data(persist="disk", show_spinner="Đang đọc dữ liệu bài báo (lần đầu hơi lâu)...")
def load_papers(data_path, folder, groups, stamp):
    df = pd.read_csv(data_path, usecols=["paperId", "publicationDate", "source"], low_memory=False)
    df["month"] = pd.to_datetime(df["publicationDate"], errors="coerce").dt.strftime("%Y-%m")
    df["type"] = df["source"].eq("arxiv").map({True: "Preprint", False: "Đã publish"})
    cl = pd.read_csv(f"{folder}/clusters.csv", usecols=["paperId", "cluster"])
    df = df.merge(cl, on="paperId", how="left")
    df["group"] = df["cluster"].map(groups)
    counts = df["type"].value_counts()
    monthly = df.dropna(subset=["group"]).groupby(["month", "type", "group"]).size().reset_index(name="n")
    return len(df), counts, monthly


STAMP = max(p.stat().st_mtime for p in DIR.glob("*.csv"))
ts, tm, tp, pred_all, chosen_model, bt = load(str(DIR), STAMP)
n_all, type_counts, monthly = load_papers(str(DATA_PATH), str(DIR), ts.set_index("topic")["group"].to_dict(), STAMP)
share = tm.pivot(index="topic", columns="month", values="share").fillna(0)
names = ts.set_index("topic")["topic_name"]

MONTHS = list(share.columns)
TEST_T, PREDICT_T = pred_all["T"].min(), pred_all["T"].max()
ONE_YEAR = MONTHS[0][:4] == MONTHS[-1][:4]


def label(m):
    return f"T{int(m[5:])}" if ONE_YEAR else f"T{int(m[5:])}/{m[2:4]}"


def mm_yyyy(m):
    return f"{m[5:]}/{m[:4]}"


XLAB = [label(m) for m in MONTHS]


def style(fig, h):
    fig.update_layout(height=h, margin=dict(l=4, r=4, t=4, b=4), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(size=14, color="#343a40"), showlegend=False,
                      hoverlabel=dict(font_size=14))
    fig.update_xaxes(showgrid=False, zeroline=False, title=None)
    fig.update_yaxes(gridcolor="#f1f3f5", zeroline=False, title=None)
    return fig


def show(fig):
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def title(t):
    if SHOW_TITLES:
        st.markdown(f'<p class="t">{t}</p>', unsafe_allow_html=True)


def num(x):
    return f"{int(x):,}".replace(",", ".")


h = st.columns([4, 1])
years = MONTHS[0][:4] if ONE_YEAR else f"{MONTHS[0][:4]}-{MONTHS[-1][:4]}"
h[0].markdown('<div style="font-size:28px;font-weight:800;color:#1b5e20">'
              f'Xu thế và dự đoán chủ đề nghiên cứu CS & Engineering {years}</div>'
              f'<div class="kl">Dữ liệu: {DATA_PATH.name}, {mm_yyyy(MONTHS[0])} - {mm_yyyy(MONTHS[-1])}</div>',
              unsafe_allow_html=True)
h[1].markdown('<div style="text-align:right;font-size:16px;font-weight:700;color:#2f9e44;padding-top:8px">'
              'Nhóm 11 - IE313</div>', unsafe_allow_html=True)

p_bl = bt.set_index("model").filter(like="Baseline", axis=0).iloc[0]
kpis = [(num(n_all), "bài báo"), (len(ts), "chủ đề"),
        (num(type_counts.get("Đã publish", 0)), "bài đã publish"),
        (num(type_counts.get("Preprint", 0)), "bài chỉ mới preprint"),
        (f"{p_bl['P@R']:.0%}", "dự đoán đúng ở mốc kiểm tra")]
for i, (col, (v, lab)) in enumerate(zip(st.columns(5, gap="small"), kpis)):
    with col, st.container(key=f"card_k{i}"):
        st.markdown(f'<div class="kv">{v}</div><div class="kl">{lab}</div>', unsafe_allow_html=True)

c = st.columns([1.7, 1], gap="small")
with c[0], st.container(key="card_month"):
    title("Số bài theo tháng: đã publish (đậm) và preprint (nhạt)")
    order = monthly.groupby("group")["n"].sum().sort_values().index
    months = sorted(monthly["month"].unique())
    fig = go.Figure()
    for t, opacity in [("Đã publish", 1.0), ("Preprint", 0.45)]:
        for g in order:
            d = monthly[(monthly["type"] == t) & (monthly["group"] == g)].set_index("month")["n"].reindex(months, fill_value=0)
            fig.add_bar(x=[label(m) for m in months], y=d.values, offsetgroup=t, legendgroup=t,
                        marker=dict(color=GROUP_COLORS[g], opacity=opacity, line=dict(width=0.5, color="white")),
                        customdata=[[t, g]] * len(months),
                        hovertemplate="<b>%{customdata[0]}</b> · %{x}<br>%{customdata[1]}: %{y:,} bài<extra></extra>")
    fig.update_layout(barmode="relative", bargap=0.25, bargroupgap=0.08)
    show(style(fig, 340))

with c[1], st.container(key="card_trend"):
    title("Xu hướng của 4 nhóm chủ đề")
    gm = tm.groupby(["group", "month"])["n"].sum().reset_index()
    gm["share"] = gm["n"] / gm.groupby("month")["n"].transform("sum")
    gm["month"] = gm["month"].map(label)
    fig = px.area(gm, x="month", y="share", color="group", color_discrete_map=GROUP_COLORS,
                  category_orders={"group": list(GROUP_COLORS), "month": XLAB},
                  hover_data={"share": ":.1%", "month": True, "group": True})
    fig.update_traces(hovertemplate="%{fullData.name}<br>%{x}: %{y:.1%}<extra></extra>")
    fig.update_yaxes(tickformat=".0%"); fig.update_xaxes(type="category")
    show(style(fig, 340))

c = st.columns([1.3, 1], gap="small")
with c[0], st.container(key="card_map"):
    title("Bản đồ chủ đề: tăng trưởng G và chất lượng C")
    fig = go.Figure()
    for g, col in GROUP_COLORS.items():
        d = ts[ts["group"] == g]
        fig.add_scatter(x=d["G"], y=d["C"], mode="markers", name=g, text=d["topic_name"], customdata=d["group"],
                        hovertemplate="<b>%{text}</b><br>%{customdata}<br>G = %{x:.2f} · C = %{y:.3f}<extra></extra>",
                        marker=dict(size=13, color=col, line=dict(width=1.5, color="#2b8a3e")))
    fig.add_vline(x=ts["G"].median(), line_dash="dash", line_color="#ced4da")
    fig.add_hline(y=ts["C"].median(), line_dash="dash", line_color="#ced4da")
    fig.update_xaxes(type="log")
    show(style(fig, 420))

with c[1], st.container(key="card_pred"):
    start, end = pd.Period(PREDICT_T, "M") + 1, pd.Period(PREDICT_T, "M") + HORIZON
    title(f"Top 10 dự đoán tăng mạnh {start.strftime('%m/%Y')} - {end.strftime('%m/%Y')}")
    top = ts.nsmallest(10, "rank")
    fig = go.Figure(go.Bar(x=top["prob"], y=top["topic_name"], orientation="h", text=top["prob"].round(2),
                           textposition="outside", cliponaxis=False,
                           marker=dict(color=[GROUP_COLORS[g] for g in top["group"]], line=dict(width=1, color="#2b8a3e")),
                           customdata=top["group"],
                           hovertemplate="<b>%{y}</b><br>%{customdata}<br>tăng trưởng hiện tại: %{x:.2f}<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(range=[0, top["prob"].max() * 1.15], showticklabels=False)
    show(style(fig, 420))

c = st.columns([1.3, 1], gap="small")
with c[0], st.container(key="card_heat"):
    title("Tỷ trọng theo tháng của 15 chủ đề tăng nhanh nhất")
    order = ts.nlargest(15, "G")["topic"]
    heat = share.loc[order]
    fig = px.imshow(heat.div(heat.max(axis=1), axis=0).values, x=[label(m) for m in heat.columns],
                    y=names.loc[order].values, aspect="auto",
                    color_continuous_scale=["#fff3bf", "#c0eb75", "#40c057", "#1b5e20"])
    fig.update_traces(customdata=(heat * 100).round(2).values,
                      hovertemplate="<b>%{y}</b><br>%{x}: %{customdata}%<extra></extra>")
    fig.update_coloraxes(showscale=False)
    show(style(fig, 420))

with c[1], st.container(key="card_back"):
    title(f"Kiểm tra dự đoán ở mốc {mm_yyyy(TEST_T)}")
    m = bt.melt(id_vars="model", value_vars=["P@R", "AP"], var_name="chỉ số", value_name="giá trị")
    m["model"] = m["model"].str.replace(" (tăng trưởng hiện tại)", "", regex=False)
    fig = px.bar(m, x="chỉ số", y="giá trị", color="model", barmode="group", text=m["giá trị"].round(2),
                 color_discrete_map={"Baseline": "#1b5e20", "Logistic regression": "#74c0fc"})
    fig.update_traces(hovertemplate="%{fullData.name}<br>%{x} = %{y:.2f}<extra></extra>")
    fig.add_hline(y=bt["random_baseline"].iloc[0], line_dash="dash", line_color="#adb5bd",
                  annotation_text="ngẫu nhiên", annotation_position="top right")
    fig.update_yaxes(range=[0, max(0.7, m["giá trị"].max() * 1.15)])
    show(style(fig, 190))
    i = MONTHS.index(TEST_T)
    g_plus = share[MONTHS[i + 1 : i + 1 + HORIZON]].mean(axis=1) / share[MONTHS[i - 2 : i + 1]].mean(axis=1)
    R = int(round(TOP_FRAC * len(g_plus)))
    lines = {"Top thật": (g_plus.nlargest(R).index, "#343a40")}
    for mn, col in [("Baseline", "#1b5e20"), ("Logistic regression", "#74c0fc")]:
        lines[mn] = (pred_all[(pred_all["T"] == TEST_T) & (pred_all["model"] == mn)].nsmallest(R, "rank")["topic"], col)
    months = MONTHS[i - 2 : i + 1 + HORIZON]
    fig = go.Figure()
    for k, (idx, col) in lines.items():
        fig.add_scatter(x=[label(m) for m in months], y=share.loc[idx, months].mean(), name=k, line=dict(color=col, width=3),
                        hovertemplate=f"{k}<br>%{{x}}: %{{y:.2%}}<extra></extra>")
    fig.add_vline(x=2.5, line_color="#adb5bd")
    fig.update_yaxes(tickformat=".1%"); fig.update_xaxes(type="category")
    show(style(fig, 190))

with st.container(key="card_search"):
    title("Tra cứu theo nhóm")
    group = st.segmented_control("Nhóm", list(GROUP_COLORS), default="Đang lên thật", label_visibility="collapsed",
                                 format_func=lambda g: f"{g} ({int((ts['group'] == g).sum())})")
    group = group or "Đang lên thật"
    sel = ts[ts["group"] == group].sort_values("G", ascending=False)
    f = st.columns([1.2, 1])
    topic = f[0].selectbox("Chủ đề", [ALL_TOPICS] + sel["topic_name"].tolist(), label_visibility="collapsed")
    query = f[1].text_input("Tìm", placeholder="Tìm trong tiêu đề bài báo", label_visibility="collapsed")

    c = st.columns([1, 1.6])
    with c[0]:
        if topic == ALL_TOPICS:
            st.dataframe(sel[["topic_name", "G", "C", "rank"]], hide_index=True, width="stretch", height=400,
                         column_config={"topic_name": st.column_config.TextColumn("Chủ đề", width="medium"),
                                        "G": st.column_config.NumberColumn("G", format="%.2f"),
                                        "C": st.column_config.NumberColumn("C", format="%.3f"),
                                        "rank": st.column_config.NumberColumn("Hạng dự đoán", format="%d")})
        else:
            r = sel[sel["topic_name"] == topic].iloc[0]
            st.markdown(f'<div class="kl"><b>{r["group"]}</b> · G <b>{r["G"]:.2f}</b> · C <b>{r["C"]:.3f}</b> · '
                        f'hạng dự đoán <b>{int(r["rank"])}/{len(ts)}</b><br>{r["keywords"]}</div>',
                        unsafe_allow_html=True)
            fig = go.Figure()
            fig.add_scatter(x=XLAB, y=share.mean(), name="Trung bình", line=dict(color="#adb5bd", dash="dash"),
                            hovertemplate="Trung bình<br>%{x}: %{y:.2%}<extra></extra>")
            fig.add_scatter(x=XLAB, y=share.loc[r["topic"]], fill="tozeroy", fillcolor="#d3f9d8",
                            line=dict(color=GREEN, width=3), name=topic,
                            hovertemplate="%{x}: %{y:.2%}<extra></extra>")
            fig.update_yaxes(tickformat=".1%"); fig.update_xaxes(type="category")
            show(style(fig, 320))
    with c[1]:
        papers = tp[tp["group"] == group]
        if topic != ALL_TOPICS:
            papers = papers[papers["topic_name"] == topic]
        if query:
            papers = papers[papers["title"].str.contains(query, case=False, na=False, regex=False)]
        st.dataframe(papers.sort_values("citationCount", ascending=False)[["title", "topic_name", "month", "citationCount", "url"]],
                     hide_index=True, width="stretch", height=400,
                     column_config={"title": st.column_config.TextColumn("Bài báo", width="medium"),
                                    "topic_name": "Chủ đề", "month": "Tháng", "citationCount": "Trích dẫn",
                                    "url": st.column_config.LinkColumn("Link", display_text="Mở")})
