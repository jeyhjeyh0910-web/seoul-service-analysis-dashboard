#######################
# Import libraries
import streamlit as st
import pandas as pd
import altair as alt
import plotly.express as px

#######################
# Page configuration
st.set_page_config(
    page_title="Seoul Commercial Dashboard",
    page_icon="🏬",
    layout="wide",
    initial_sidebar_state="expanded"
)

#######################
# Base CSS (layout spacing only; theme colors는 아래에서 동적으로 주입)
st.markdown("""
<style>
[data-testid="block-container"]{
  padding-left:2rem; padding-right:2rem;
  padding-top:1rem;  padding-bottom:0rem;
  margin-bottom:-7rem;
}
[data-testid="stVerticalBlock"]{ padding-left:0rem; padding-right:0rem; }
/* 공통: 차트 하단 여백 조금 줄이기 */
.block-container .element-container{ margin-bottom:0.7rem; }
</style>
""", unsafe_allow_html=True)

#######################
# Load data
df_reshaped = pd.read_csv('서울시 상권분석서비스(추정매출-상권)_2024년.csv', encoding='cp949')

#######################
# Sidebar
with st.sidebar:
    def pick_col(cands):
        return next((c for c in cands if c in df_reshaped.columns), None)

    # 자동 컬럼 매핑
    COL_YEAR     = pick_col(['기준_년_코드','기준년도','연도','year','기준_년분기_코드'])
    COL_QUARTER  = pick_col(['기준_분기_코드','기준_분기','분기','quarter'])
    COL_GU       = pick_col(['자치구','행정구','시군구','구군'])
    COL_AREA     = pick_col(['상권_코드_명','상권명','상권명_코드','상권_명'])
    COL_INDUSTRY = pick_col(['서비스_업종_코드_명','서비스_업종_중분류_명','업종_중분류명','업종명'])
    COL_SALES    = pick_col(['당월_매출_금액','추정매출액','추정매출','매출금액','총매출'])
    COL_CNT      = pick_col(['당월_매출_건수','매출건수','거래건수'])
    COL_STORES   = pick_col(['점포수','사업체수'])

    st.markdown("### 📊 상권 대시보드")
    st.caption("필터를 선택하면 본문 시각화가 동기화됩니다.")

    # ---- 테마 선택 ----
    theme = st.selectbox("색상 테마", ["dark", "light"], index=0)
    st.session_state["theme"] = theme

    # ---- 시점 ----
    if COL_YEAR:
        years = sorted(pd.Series(df_reshaped[COL_YEAR]).dropna().unique())
        sel_year = st.selectbox("연도/분기 코드", years, index=len(years)-1 if years else 0)
    else:
        sel_year = None

    if COL_QUARTER:
        qvals = sorted(pd.Series(df_reshaped[COL_QUARTER]).dropna().unique())
        sel_quarter = st.multiselect("분기", qvals, default=qvals)
    else:
        sel_quarter = None

    # ---- 공간 ----
    if COL_GU:
        gu_vals = sorted(pd.Series(df_reshaped[COL_GU]).dropna().unique())
        sel_gus = st.multiselect("자치구", gu_vals, default=gu_vals)
    else:
        sel_gus = None

    # 상권 (자치구 연동)
    if COL_AREA:
        df_area_opt = df_reshaped.copy()
        if COL_GU and sel_gus:
            df_area_opt = df_area_opt[df_area_opt[COL_GU].isin(sel_gus)]
        area_vals = sorted(pd.Series(df_area_opt[COL_AREA]).dropna().unique())
        sel_areas = st.multiselect(
            "상권",
            area_vals,
            default=area_vals if len(area_vals) <= 50 else area_vals[:50]
        )
        st.caption("※ 상권이 많으면 최초 50개만 기본 선택.")
    else:
        sel_areas = None

    # 업종
    if COL_INDUSTRY:
        inds = sorted(pd.Series(df_reshaped[COL_INDUSTRY]).dropna().unique())
        sel_inds = st.multiselect("업종(중분류)", inds, default=inds)
    else:
        sel_inds = None

    # ---- 지표 선택 ----
    metric_options, metric_map = [], {}
    if COL_SALES:
        metric_options.append("추정매출액(당월_매출_금액)")
        metric_map["추정매출액(당월_매출_금액)"] = ("col", COL_SALES)
    if COL_CNT:
        metric_options.append("매출건수")
        metric_map["매출건수"] = ("col", COL_CNT)
    if COL_SALES and COL_CNT:
        metric_options.append("객단가(매출/건수)")
        metric_map["객단가(매출/건수)"] = ("derived", "AOV")
    if COL_SALES and COL_STORES:
        metric_options.append("점포당 매출(매출/점포수)")
        metric_map["점포당 매출(매출/점포수)"] = ("derived", "REV_PER_STORE")

    sel_metric = st.selectbox("지표", metric_options if metric_options else ["추정매출액(당월_매출_금액)"])
    st.session_state["metric_choice"] = sel_metric
    st.session_state["metric_spec"] = metric_map.get(sel_metric, ("col", COL_SALES))

    agg_level = st.radio("집계 단위", ["상권", "자치구"], horizontal=True)
    st.session_state["agg_level"] = agg_level

    unit = st.radio("표시 단위", ["원", "백만원", "억원"], horizontal=True, index=2 if COL_SALES else 0)
    st.session_state["unit"] = unit
    st.session_state["log_scale"] = st.checkbox("로그 스케일", value=False)

    # ---- 필터 적용 ----
    fdf = df_reshaped.copy()
    if COL_YEAR and sel_year is not None:
        fdf = fdf[fdf[COL_YEAR] == sel_year]
    if COL_QUARTER and sel_quarter:
        fdf = fdf[fdf[COL_QUARTER].isin(sel_quarter)]
    if COL_GU and sel_gus:
        fdf = fdf[fdf[COL_GU].isin(sel_gus)]
    if COL_AREA and sel_areas:
        fdf = fdf[fdf[COL_AREA].isin(sel_areas)]
    if COL_INDUSTRY and sel_inds:
        fdf = fdf[fdf[COL_INDUSTRY].isin(sel_inds)]

    st.session_state["filtered_df"] = fdf
    st.session_state["filter_values"] = {
        "year": sel_year, "quarters": sel_quarter,
        "gus": sel_gus, "areas": sel_areas, "industries": sel_inds
    }
    st.caption(f"현재 행 개수: **{len(fdf):,}**")

    # 버튼
    cbtn = st.columns(2)
    with cbtn[0]:
        if st.button("필터 초기화", use_container_width=True):
            for k in ["filtered_df","filter_values","metric_choice","metric_spec","agg_level","unit","log_scale","theme"]:
                if k in st.session_state: del st.session_state[k]
            st.experimental_rerun()
    with cbtn[1]:
        st.download_button(
            "현재 데이터 CSV 다운로드",
            data=fdf.to_csv(index=False).encode("utf-8-sig"),
            file_name="filtered_seoul_commercial_2024.csv",
            mime="text/csv",
            use_container_width=True
        )

############################################
# 🔵 테마 적용: 선택한 theme에 맞춰 전역 스타일/차트 변경
def apply_theme(theme_name: str):
    if theme_name == "dark":
        # Plotly, Altair 전역 테마
        px.defaults.template = "plotly_dark"
        alt.themes.enable("dark")
        # 앱/사이드바/카드 색상 (다크)
        st.markdown("""
        <style>
        [data-testid="stAppViewContainer"]{ background-color:#0e1117; color:#e5e7eb; }
        [data-testid="stSidebar"]{ background-color:#111827; }
        .kpi-card{ background:#1f2937; color:#f3f4f6; border:1px solid #374151; }
        .kpi-head{ color:#cbd5e1; }
        .kpi-main, .kpi-unit{ color:#f9fafb; }
        h1,h2,h3,h4,h5, .stMarkdown p, .stMarkdown span{ color:#e5e7eb; }
        </style>
        """, unsafe_allow_html=True)
    else:
        px.defaults.template = "plotly_white"
        alt.themes.enable("default")
        st.markdown("""
        <style>
        [data-testid="stAppViewContainer"]{ background-color:#ffffff; color:#111111; }
        [data-testid="stSidebar"]{ background-color:#f6f8fb; }
        .kpi-card{ background:#ffffff; color:#111111; border:1px solid #e9e9e9; }
        .kpi-head{ color:#333333; }
        .kpi-main, .kpi-unit{ color:#111111; }
        h1,h2,h3,h4,h5, .stMarkdown p, .stMarkdown span{ color:#111111; }
        </style>
        """, unsafe_allow_html=True)

apply_theme(st.session_state.get("theme", "dark"))
############################################

#######################
# Dashboard Main Panel
col = st.columns((1.5, 4.5, 2), gap='medium')

# ===================== col[0] : KPI(세로) + 도넛 =====================
with col[0]:
    st.subheader("📌 주요 지표")

    # KPI 계산
    total_sales = pd.to_numeric(fdf["당월_매출_금액"], errors="coerce").sum()
    total_count = pd.to_numeric(fdf["당월_매출_건수"], errors="coerce").sum()
    avg_ticket  = total_sales / total_count if total_count else None
    num_areas   = fdf["상권_코드_명"].nunique()

    def fmt_money(v, unit_sel):
        if v is None or pd.isna(v): return "-"
        factor = {"원":1, "백만원":1_000_000, "억원":100_000_000}.get(unit_sel, 1)
        suffix = "" if unit_sel=="원" else f"{unit_sel}"
        return f"{v/factor:,.1f}", suffix

    v_sales, u_sales = fmt_money(total_sales, st.session_state['unit'])

    # ===== 세로형 KPI 카드 =====
    st.markdown(f"""
    <div class="kpi-vert" style="display:flex;flex-direction:column;gap:12px;width:100%">
      <div class="kpi-card">
        <div class="kpi-head">총 매출액</div>
        <div class="kpi-main">{v_sales}</div>
        <div class="kpi-unit">{u_sales}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-head">매출 건수</div>
        <div class="kpi-main">{int(total_count):,}</div>
        <div class="kpi-unit">건</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-head">객단가</div>
        <div class="kpi-main">{f"{avg_ticket:,.0f}" if avg_ticket else "-"}</div>
        <div class="kpi-unit">원/건</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-head">상권 수</div>
        <div class="kpi-main">{num_areas:,}</div>
        <div class="kpi-unit">개</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    # 성별 매출 비중
    gender_sales = {
        "남성": pd.to_numeric(fdf["남성_매출_금액"], errors="coerce").sum(),
        "여성": pd.to_numeric(fdf["여성_매출_금액"], errors="coerce").sum()
    }
    fig_gender = px.pie(values=list(gender_sales.values()),
                        names=list(gender_sales.keys()),
                        hole=0.6, title="성별 매출 비중")
    st.plotly_chart(fig_gender, use_container_width=True)

    # 연령대 매출 비중
    age_cols = ["연령대_10_매출_금액","연령대_20_매출_금액","연령대_30_매출_금액",
                "연령대_40_매출_금액","연령대_50_매출_금액","연령대_60_이상_매출_금액"]
    age_sales = fdf[age_cols].apply(pd.to_numeric, errors="coerce").sum()
    fig_age = px.pie(values=age_sales.values,
                     names=[c.replace("연령대_","").replace("_매출_금액","대") for c in age_cols],
                     hole=0.6, title="연령대 매출 비중")
    st.plotly_chart(fig_age, use_container_width=True)

# ===================== col[1] : 메인 시각화 =====================
with col[1]:
    st.subheader("🗺️ 상권별 매출 & 히트맵")

    # 상권별 매출(Top20)
    area_sales = (
        fdf.groupby("상권_코드_명", as_index=False)["당월_매출_금액"]
        .sum()
        .sort_values("당월_매출_금액", ascending=False)
        .head(20)
    )
    fig_area = px.bar(
        area_sales, x="상권_코드_명", y="당월_매출_금액",
        title="상권별 총 매출액 (Top 20)",
        labels={"상권_코드_명":"상권명","당월_매출_금액":"매출액(원)"},
        text_auto=".2s"
    )
    fig_area.update_layout(xaxis_tickangle=-45)
    st.plotly_chart(fig_area, use_container_width=True)

    st.markdown("---")

    # 요일 히트맵
    weekday_cols = ["월요일_매출_금액","화요일_매출_금액","수요일_매출_금액",
                    "목요일_매출_금액","금요일_매출_금액","토요일_매출_금액","일요일_매출_금액"]
    weekday_sales = (
        fdf[weekday_cols].apply(pd.to_numeric, errors="coerce").sum().reset_index()
    )
    weekday_sales.columns = ["요일","매출액"]
    fig_heat = px.imshow(
        [weekday_sales["매출액"].values],
        labels=dict(x="요일", color="매출액(원)"),
        x=weekday_sales["요일"], y=["매출"],
        aspect="auto", color_continuous_scale="Blues"
    )
    fig_heat.update_traces(
        text=weekday_sales["매출액"].apply(lambda x:f"{x/1e8:.1f}억"),
        texttemplate="%{text}", textfont=dict(color="white" if st.session_state["theme"]=="dark" else "black")
    )
    st.plotly_chart(fig_heat, use_container_width=True)

    st.markdown("---")

    # 시간대별 매출
    time_cols = ["시간대_00~06_매출_금액","시간대_06~11_매출_금액","시간대_11~14_매출_금액",
                 "시간대_14~17_매출_금액","시간대_17~21_매출_금액","시간대_21~24_매출_금액"]
    time_sales = fdf[time_cols].apply(pd.to_numeric, errors="coerce").sum().reset_index()
    time_sales.columns = ["시간대","매출액"]
    fig_time = px.bar(
        time_sales, x="시간대", y="매출액",
        title="시간대별 매출액", text_auto=".2s",
        labels={"시간대":"시간대","매출액":"매출액(원)"}
    )
    st.plotly_chart(fig_time, use_container_width=True)

# ===================== col[2] : 랭킹 & About =====================
with col[2]:
    st.subheader("🏆 Top 상권 / 업종 랭킹")

    top_areas = (
        fdf.groupby("상권_코드_명", as_index=False)["당월_매출_금액"]
        .sum().sort_values("당월_매출_금액", ascending=False).head(10)
    )
    fig_top_areas = px.bar(
        top_areas, x="당월_매출_금액", y="상권_코드_명",
        orientation="h", title="Top 10 상권 매출액",
        labels={"상권_코드_명":"상권명","당월_매출_금액":"매출액(원)"},
        text_auto=".2s"
    )
    st.plotly_chart(fig_top_areas, use_container_width=True)

    st.markdown("---")

    top_inds = (
        fdf.groupby("서비스_업종_코드_명", as_index=False)["당월_매출_금액"]
        .sum().sort_values("당월_매출_금액", ascending=False).head(10)
    )
    fig_top_inds = px.bar(
        top_inds, x="당월_매출_금액", y="서비스_업종_코드_명",
        orientation="h", title="Top 10 업종 매출액",
        labels={"서비스_업종_코드_명":"업종명","당월_매출_금액":"매출액(원)"},
        text_auto=".2s"
    )
    st.plotly_chart(fig_top_inds, use_container_width=True)

    st.markdown("---")
    with st.expander("ℹ️ About"):
        st.markdown("""
- **데이터 출처**: 서울열린데이터광장, 상권분석서비스 (2024년)
- **지표 정의**
  - `당월_매출_금액`: 추정 총매출(원)
  - `당월_매출_건수`: 거래 횟수(건)
  - `상권_코드_명`: 서울시 상권명
  - `서비스_업종_코드_명`: 업종 분류
*모든 시각화는 사이드바 필터와 색상 테마를 반영합니다.*
        """)
