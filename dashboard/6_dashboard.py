# Dashboard: xu thế và dự đoán chủ đề nghiên cứu CS & Engineering 2026
# Chạy: streamlit run 6_dashboard.py

from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ---------- Cấu hình ----------
DIR = Path(__file__).resolve().parent.parent / "outputs"   # thư mục chứa các file csv
PREDICT_T = 11                 # mốc dự đoán thật

GREEN, GREEN_L, GREY = "#2f9e44", "#d3f9d8", "#ced4da"
GROUP_COLORS = {"Đang lên thật": "#2b8a3e", "Ngách chất lượng": "#1098ad",
                "Trào lưu": "#f59f00", "Đang nguội": "#adb5bd"}
GROUP_NOTE = {"Đang lên thật": "tăng nhanh, được trích dẫn nhiều", "Ngách chất lượng": "tăng chậm, được trích dẫn nhiều",
              "Trào lưu": "tăng nhanh, ít được trích dẫn", "Đang nguội": "tăng chậm, ít được trích dẫn"}
ALL_TOPICS = "Tất cả chủ đề trong nhóm"

st.set_page_config(page_title="Dashboard chủ đề nghiên cứu 2026", layout="wide")
st.markdown("""
<style>
.stApp {background:#f1f5f2;}
header[data-testid="stHeader"] {display:none;}
.block-container {padding:1.4rem 2.2rem 2rem 2.2rem; max-width:1400px;}
[class*="st-key-card"] {background:#fff; border-radius:16px; padding:16px 20px;
                        box-shadow:0 2px 12px rgba(27,94,32,.07);}
.t {font-size:15px; font-weight:600; color:#212529; margin:0;}
[data-testid="stHorizontalBlock"] {align-items:stretch;}
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] {height:100%;}
[data-testid="stColumn"] [data-testid="stLayoutWrapper"]:has(> [class*="st-key-card"]) {height:100%;}
[data-testid="stColumn"] [class*="st-key-card"] {height:100%;}
.s {font-size:12.5px; color:#868e96; margin:2px 0 6px 0;}
.sec {font-size:19px; font-weight:700; color:#1b5e20; margin:18px 0 4px 0;}
.gname {font-size:15px; font-weight:700; text-align:center; margin:0;}
.gnote {font-size:12px; color:#868e96; text-align:center; margin:0;}
/* nút chọn nhóm: màu xanh lá khi được chọn (2 kiểu selector cho các bản Streamlit khác nhau) */
button[data-variant="segmented_control"][aria-checked="true"],
[data-testid="stBaseButton-segmented_controlActive"] {
    background:#2f9e44 !important; color:#fff !important; border-color:#2f9e44 !important;}
button[data-variant="segmented_control"] *, [data-testid^="stBaseButton-segmented_control"] * {color:inherit !important;}
</style>""", unsafe_allow_html=True)


# ---------- Dữ liệu (chỉ đọc các file kết quả nhỏ) ----------
@st.cache_data
def load():
    ts = pd.read_csv(f"{DIR}/topic_summary.csv")
    tm = pd.read_csv(f"{DIR}/topic_month.csv")
    tm = tm[tm["topic"].isin(ts["topic"])]                      # bỏ cụm Hỗn hợp
    tp = pd.read_csv(f"{DIR}/topic_top_papers.csv")
    pred = pd.read_csv(f"{DIR}/predictions.csv")
    bt = pd.read_csv(f"{DIR}/backtest.csv")
    pred = pred[(pred["T"] == PREDICT_T) & pred["chosen"]]     # dự đoán thật của phương pháp được chọn
    ts = ts.merge(pred[["topic", "prob", "rank"]], on="topic", how="left")
    ts = ts.merge(tm.groupby("topic")["n"].sum().rename("n_papers"), on="topic")
    tm = tm.merge(ts[["topic", "group"]], on="topic")
    tp = tp.merge(ts[["topic", "group"]], on="topic")
    return ts, tm, tp, pred["model"].iloc[0], bt


ts, tm, tp, chosen_model, bt = load()


def style(fig, h, legend=False):
    fig.update_layout(height=h, margin=dict(l=4, r=4, t=4, b=4), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(size=11.5, color="#495057"), showlegend=legend,
                      legend=dict(orientation="h", y=-0.15, x=0, title=None))
    fig.update_xaxes(showgrid=False, zeroline=False)
    fig.update_yaxes(gridcolor="#f1f3f5", zeroline=False)
    return fig


def show(fig):
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def title(t, s=None):
    st.markdown(f'<p class="t">{t}</p>' + (f'<p class="s">{s}</p>' if s else ""), unsafe_allow_html=True)


# ---------- Tiêu đề ----------
h = st.columns([4, 1])
h[0].markdown('<div style="font-size:26px;font-weight:700;color:#1b5e20">'
              'Xu thế và dự đoán chủ đề nghiên cứu CS & Engineering 2026</div>', unsafe_allow_html=True)
h[1].markdown('<div style="text-align:right;font-size:14px;font-weight:600;color:#2f9e44;padding-top:8px">'
              'Nhóm 11 - IE313</div>', unsafe_allow_html=True)

# =====================================================================
# PHẦN 1. TỔNG QUAN 4 NHÓM
# =====================================================================
st.markdown('<p class="sec">Tổng quan 4 nhóm chủ đề</p>', unsafe_allow_html=True)

# Hàng 1: vòng tròn số bài theo nhóm | tỷ trọng theo tháng
c = st.columns([1.15, 1.6], gap="small")
with c[0], st.container(key="card_ring"):
    title("Số bài của mỗi nhóm", "năm 2026")
    v = ts.groupby("group")["n_papers"].sum().reindex(GROUP_COLORS)
    fig = go.Figure(go.Pie(labels=v.index, values=v.values, hole=0.65, sort=False, direction="clockwise",
                           marker=dict(colors=list(GROUP_COLORS.values()), line=dict(color="white", width=2)),
                           textinfo="percent", textfont=dict(size=12, color="white"),
                           hovertemplate="%{label}: %{value:,.0f} bài (%{percent})<extra></extra>"))
    fig.add_annotation(text=f"<b>{v.sum() / 1e6:.2f} tr</b>".replace(".", ",") + "<br>bài", showarrow=False,
                       font=dict(size=18, color="#212529"))
    show(style(fig, 230))
    st.markdown("".join(f'<p class="gnote" style="text-align:left;margin:4px 0"><span style="color:{col};font-size:15px">●</span> '
                        f'<b style="color:#495057">{g}</b> ({int((ts["group"] == g).sum())} chủ đề): {GROUP_NOTE[g]}</p>'
                        for g, col in GROUP_COLORS.items()), unsafe_allow_html=True)

with c[1], st.container(key="card_gshare"):
    title("Tỷ trọng bài báo của mỗi nhóm theo tháng", "năm 2026")
    gm = tm.groupby(["group", "month"])["n"].sum().reset_index()
    gm["share"] = gm["n"] / gm.groupby("month")["n"].transform("sum")
    fig = px.line(gm, x="month", y="share", color="group", markers=True, color_discrete_map=GROUP_COLORS,
                  category_orders={"group": list(GROUP_COLORS)})
    fig.update_yaxes(tickformat=".0%", title=None); fig.update_xaxes(tickmode="linear", title=None)
    show(style(fig, 350, legend=True))

# Hàng 2: bản đồ chủ đề | top 10 dự đoán
c = st.columns([1.2, 1], gap="small")
with c[0], st.container(key="card_map"):
    title("Bản đồ chủ đề", "G: tăng trưởng tỷ trọng · C: mức được trích dẫn so với chung")
    fig = go.Figure()
    for g, col in GROUP_COLORS.items():
        d = ts[ts["group"] == g]
        fig.add_scatter(x=d["G"], y=d["C"], mode="markers", name=g, text=d["topic_name"],
                        hovertemplate="<b>%{text}</b><br>G = %{x:.2f}<br>C = %{y:.3f}<extra></extra>",
                        marker=dict(size=12, color=col, line=dict(width=1.5, color="white")))
    fig.add_vline(x=ts["G"].median(), line_dash="dash", line_color=GREY)
    fig.add_hline(y=ts["C"].median(), line_dash="dash", line_color=GREY)
    fig.update_xaxes(type="log", title="Tăng trưởng G (log)")
    fig.update_yaxes(title="Chất lượng C")
    show(style(fig, 400, legend=True))

with c[1], st.container(key="card_pred"):
    p = bt.set_index("model")
    p_bl = p.filter(like="Baseline", axis=0).iloc[0]
    title("Top 10 chủ đề dự đoán tăng mạnh 12/2026–02/2027",
          f"{chosen_model} · đúng {p_bl['P@R']:.0%} khi kiểm tra ở 08/2026 (ngẫu nhiên {bt['random_baseline'].iloc[0]:.0%})")
    top = ts.nsmallest(10, "rank")
    fig = go.Figure(go.Bar(x=top["prob"], y=top["topic_name"], orientation="h", text=top["prob"].round(2),
                           textposition="outside", cliponaxis=False,
                           marker_color=[GROUP_COLORS[g] for g in top["group"]], customdata=top["group"],
                           hovertemplate="%{y}<br>%{customdata}<br>tăng trưởng hiện tại: %{x:.2f}<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(range=[0, top["prob"].max() * 1.12], title="Tăng trưởng hiện tại (tỷ trọng T11 / T9)")
    show(style(fig, 400))

# =====================================================================
# PHẦN 2. TRA CỨU THEO NHÓM
# =====================================================================
st.markdown('<p class="sec">Tra cứu theo nhóm</p>', unsafe_allow_html=True)

with st.container(key="card_search"):
    group = st.segmented_control("Chọn nhóm", list(GROUP_COLORS), default="Đang lên thật",
                                 format_func=lambda g: f"{g} ({int((ts['group'] == g).sum())})")
    group = group or "Đang lên thật"
    sel = ts[ts["group"] == group].sort_values("G", ascending=False)

    f = st.columns([1.2, 1])
    topic = f[0].selectbox("Chủ đề", [ALL_TOPICS] + sel["topic_name"].tolist())
    query = f[1].text_input("Tìm trong tiêu đề", placeholder="ví dụ: agent, battery, robot")

    c = st.columns([1, 1.6])
    with c[0]:
        if topic == ALL_TOPICS:
            title(f"Chủ đề trong nhóm {group}", "sắp theo G · hạng: hạng dự đoán")
            st.dataframe(sel[["topic_name", "G", "C", "rank"]], hide_index=True, width="stretch", height=390,
                         column_config={"topic_name": st.column_config.TextColumn("Chủ đề", width="medium"),
                                        "G": st.column_config.NumberColumn("G", format="%.2f"),
                                        "C": st.column_config.NumberColumn("C", format="%.3f"),
                                        "rank": st.column_config.NumberColumn("Hạng", format="%d")})
        else:
            r = sel[sel["topic_name"] == topic].iloc[0]
            title(topic, f"G = {r['G']:.2f} · C = {r['C']:.3f} · xu hướng {r['trend'].lower()} · "
                         f"hạng dự đoán {int(r['rank'])}/{len(ts)}")
            st.markdown(f'<p class="s">Từ khóa: {r["keywords"]}'
                        + (f' · <b style="color:#e67700">Lưu ý: {r["flag"]}</b>' if isinstance(r["flag"], str) else "")
                        + "</p>", unsafe_allow_html=True)
            s = tm.pivot(index="topic", columns="month", values="share").fillna(0)
            fig = go.Figure()
            fig.add_scatter(x=s.columns, y=s.mean(), name="Trung bình mọi chủ đề",
                            line=dict(color=GREY, dash="dash", width=2))
            fig.add_scatter(x=s.columns, y=s.loc[r["topic"]], name="Chủ đề này", fill="tozeroy",
                            fillcolor=GREEN_L, line=dict(color=GREEN, width=3, shape="spline"))
            fig.update_yaxes(tickformat=".1%"); fig.update_xaxes(tickmode="linear", title=None)
            show(style(fig, 300, legend=True))

    with c[1]:
        papers = tp[tp["group"] == group]
        if topic != ALL_TOPICS:
            papers = papers[papers["topic_name"] == topic]
        if query:
            papers = papers[papers["title"].str.contains(query, case=False, na=False, regex=False)]
        papers = papers.sort_values("citationCount", ascending=False)
        title(f"Bài báo tiêu biểu ({len(papers)} bài)", "10 bài được trích dẫn nhiều nhất mỗi chủ đề")
        st.dataframe(papers[["title", "topic_name", "month", "citationCount", "url"]], hide_index=True,
                     width="stretch", height=390,
                     column_config={"title": st.column_config.TextColumn("Tiêu đề", width="medium"),
                                    "topic_name": "Chủ đề", "month": "Tháng", "citationCount": "Trích dẫn",
                                    "url": st.column_config.LinkColumn("Link", display_text="Mở")})
