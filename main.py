# ============================================================
# 서울시 대기오염 심각성 알리기 프로젝트
# (고등학생 환경 캠페인용 Streamlit 웹앱)
#
# 필요 라이브러리 (기능별로 구분)
# ------------------------------------------------------------
# streamlit        -> 웹앱 UI 구성 (화면, 사이드바, 버튼, 탭 등) - 필수
# pandas           -> CSV 데이터 불러오기 및 가공(평균, 필터링 등)
# plotly.express    -> 인터랙티브 그래프(선 그래프, 막대 그래프 등) 시각화
# ------------------------------------------------------------
# 설치 명령어 (터미널에서 실행):
#   pip install streamlit pandas plotly
# 실행 명령어:
#   streamlit run app.py
# ============================================================

import os                       # 파일 경로 처리
import streamlit as st          # 웹앱 UI 제작
import pandas as pd             # 데이터 처리
import plotly.express as px     # 그래프 시각화

# 현재 스크립트(main.py)가 위치한 폴더를 기준으로 데이터 파일 경로를 고정
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "data.csv")


# ------------------------------------------------------------
# 0. 기본 설정
# ------------------------------------------------------------
st.set_page_config(
    page_title="숨 막히는 서울, 2023 대기오염 리포트",
    page_icon="🌫️",
    layout="wide",
)

# 대한민국 환경기준 & WHO 권고기준 (연평균 / 일평균, 단위: ㎍/㎥, ppm)
KR_STANDARD = {
    "미세먼지농도(㎍/㎥)": {"연평균": 50, "일평균": 100, "나쁨": 81, "매우나쁨": 151},
    "초미세먼지농도(㎍/㎥)": {"연평균": 15, "일평균": 35, "나쁨": 36, "매우나쁨": 76},
}
WHO_STANDARD = {
    "미세먼지농도(㎍/㎥)": {"연평균": 15, "일평균": 45},
    "초미세먼지농도(㎍/㎥)": {"연평균": 5, "일평균": 15},
}

SEASON_ORDER = ["봄", "여름", "가을", "겨울"]
SEASON_COLOR = {"봄": "#7CB342", "여름": "#29B6F6", "가을": "#FB8C00", "겨울": "#5C6BC0"}

POLLUTANT_INFO = {
    "미세먼지농도(㎍/㎥)": "미세먼지 (PM10)",
    "초미세먼지농도(㎍/㎥)": "초미세먼지 (PM2.5)",
    "이산화질소농도(ppm)": "이산화질소 (NO₂)",
    "오존농도(ppm)": "오존 (O₃)",
    "일산화탄소농도(ppm)": "일산화탄소 (CO)",
    "아황산가스농도(ppm)": "아황산가스 (SO₂)",
}


# ------------------------------------------------------------
# 1. 데이터 불러오기
# ------------------------------------------------------------
@st.cache_data
def load_data():
    df = pd.read_csv(DATA_PATH, encoding="utf-8-sig")
    df["측정일시"] = pd.to_datetime(df["측정일시"], format="%Y%m%d")
    df["월"] = df["측정일시"].dt.month
    # 자치구(행정동) 데이터만 추림 (도로변/배경 측정소는 별도 표기용으로 남겨둠)
    df["구분"] = df["측정소명"].apply(lambda x: "자치구" if x.endswith("구") else "기타 측정소")
    # 계절 구분 (한국 기준: 봄 3~5월, 여름 6~8월, 가을 9~11월, 겨울 12,1,2월)
    season_map = {
        12: "겨울", 1: "겨울", 2: "겨울",
        3: "봄", 4: "봄", 5: "봄",
        6: "여름", 7: "여름", 8: "여름",
        9: "가을", 10: "가을", 11: "가을",
    }
    df["계절"] = df["월"].map(season_map)
    return df


df = load_data()
gu_list = sorted(df.loc[df["구분"] == "자치구", "측정소명"].unique())


# ------------------------------------------------------------
# 2. 헤더 & 인트로
# ------------------------------------------------------------
st.title("🌫️ 숨 막히는 서울, 2023년 대기오염 리포트")
st.markdown(
    """
> 안녕하세요, 저는 대기오염 문제의 심각성을 알리고 싶은 고등학생입니다.  
> 우리가 매일 숨 쉬는 서울의 공기, 정말 안전할까요?  
> **서울시 25개 자치구 2023년 실측 데이터**로 함께 확인해봐요.
"""
)
st.divider()


# ------------------------------------------------------------
# 3. 사이드바 - 사용자 선택
# ------------------------------------------------------------
st.sidebar.header("🔍 살펴보고 싶은 항목 선택")

selected_pollutant = st.sidebar.selectbox(
    "오염물질 선택",
    options=list(POLLUTANT_INFO.keys()),
    format_func=lambda x: POLLUTANT_INFO[x],
    index=1,  # 기본값: 초미세먼지
)

selected_gu = st.sidebar.multiselect(
    "비교할 자치구 선택 (선 그래프용)",
    options=gu_list,
    default=["강남구", "영등포구", "은평구"],
)

st.sidebar.markdown("---")
st.sidebar.caption(
    "데이터 출처: 서울시 일별 평균 대기오염도(2023) · "
    "기준값: 대한민국 환경기준 & WHO 대기질 권고기준(2021)"
)


# ------------------------------------------------------------
# 4. 핵심 지표 (충격 요법 - KPI)
# ------------------------------------------------------------
gu_df = df[df["구분"] == "자치구"].copy()
target = selected_pollutant
unit = "㎍/㎥" if "㎍" in target else "ppm"

year_avg = gu_df[target].mean()
worst_row = gu_df.loc[gu_df[target].idxmax()]
bad_days = None

col1, col2, col3, col4 = st.columns(4)
col1.metric(f"2023년 서울 평균 {POLLUTANT_INFO[target]}", f"{year_avg:.1f} {unit}")

if target in WHO_STANDARD:
    who_annual = WHO_STANDARD[target]["연평균"]
    ratio = year_avg / who_annual
    col2.metric("WHO 연평균 권고기준 대비", f"{ratio:.1f}배 초과" if ratio > 1 else f"{ratio:.1f}배")
else:
    col2.metric("WHO 권고기준", "해당 없음")

col3.metric(
    f"최악의 날 ({worst_row['측정일시'].strftime('%m월 %d일')}, {worst_row['측정소명']})",
    f"{worst_row[target]:.1f} {unit}",
)

if target in KR_STANDARD:
    bad_threshold = KR_STANDARD[target]["나쁨"]
    bad_days = (gu_df[target] >= bad_threshold).sum()
    col4.metric("전국 기준 '나쁨' 이상 관측 건수", f"{bad_days:,}건")
else:
    col4.metric("한국 환경기준", "해당 없음")

st.divider()


# ------------------------------------------------------------
# 5. 월별 추이 그래프
# ------------------------------------------------------------
st.subheader(f"📈 {POLLUTANT_INFO[target]} 월별 변화 추이")

monthly = gu_df.groupby("월", as_index=False)[target].mean()
fig_month = px.line(
    monthly,
    x="월",
    y=target,
    markers=True,
    labels={target: f"{POLLUTANT_INFO[target]} ({unit})", "월": "월"},
)
fig_month.update_xaxes(dtick=1)

if target in KR_STANDARD:
    fig_month.add_hline(
        y=KR_STANDARD[target]["연평균"],
        line_dash="dash",
        line_color="orange",
        annotation_text="한국 연평균 기준",
    )
if target in WHO_STANDARD:
    fig_month.add_hline(
        y=WHO_STANDARD[target]["연평균"],
        line_dash="dot",
        line_color="red",
        annotation_text="WHO 연평균 권고기준",
    )

st.plotly_chart(fig_month, use_container_width=True)
st.caption("겨울철(11~3월)에 미세먼지·초미세먼지 농도가 뚜렷하게 높아지는 경향을 확인할 수 있어요.")


# ------------------------------------------------------------
# 5-1. 계절별 비교
# ------------------------------------------------------------
st.subheader(f"🍃☀️🍂❄️ 계절별 {POLLUTANT_INFO[target]} 비교")

season_col1, season_col2 = st.columns(2)

# (1) 계절별 서울 평균 막대그래프
season_avg = (
    gu_df.groupby("계절", as_index=False)[target]
    .mean()
    .assign(계절=lambda d: pd.Categorical(d["계절"], categories=SEASON_ORDER, ordered=True))
    .sort_values("계절")
)
fig_season_bar = px.bar(
    season_avg,
    x="계절",
    y=target,
    color="계절",
    color_discrete_map=SEASON_COLOR,
    text_auto=".1f",
    labels={target: f"{POLLUTANT_INFO[target]} ({unit})", "계절": "계절"},
)
fig_season_bar.update_layout(showlegend=False)
season_col1.plotly_chart(fig_season_bar, use_container_width=True)

# (2) 계절별 분포(박스플롯) - 계절 안에서도 편차가 큰지 확인
fig_season_box = px.box(
    gu_df.assign(계절=lambda d: pd.Categorical(d["계절"], categories=SEASON_ORDER, ordered=True)),
    x="계절",
    y=target,
    color="계절",
    color_discrete_map=SEASON_COLOR,
    labels={target: f"{POLLUTANT_INFO[target]} ({unit})", "계절": "계절"},
)
fig_season_box.update_layout(showlegend=False)
season_col2.plotly_chart(fig_season_box, use_container_width=True)

worst_season = season_avg.loc[season_avg[target].idxmax(), "계절"]
best_season = season_avg.loc[season_avg[target].idxmin(), "계절"]
st.caption(
    f"2023년 서울 전체 기준, **{worst_season}**이 {POLLUTANT_INFO[target]} 평균 농도가 가장 높았고, "
    f"**{best_season}**이 가장 낮았어요. 왼쪽은 계절별 평균값, 오른쪽은 계절 안에서의 일별 편차(분포)를 보여줘요."
)

# (3) 자치구 x 계절 히트맵 - 어느 구가 어느 계절에 특히 심한지 한눈에 보기
season_gu_pivot = gu_df.pivot_table(
    index="측정소명", columns="계절", values=target, aggfunc="mean"
)[SEASON_ORDER]
fig_heatmap = px.imshow(
    season_gu_pivot,
    color_continuous_scale="Reds",
    labels=dict(x="계절", y="자치구", color=f"{POLLUTANT_INFO[target]} ({unit})"),
    aspect="auto",
)
fig_heatmap.update_layout(height=650)
st.plotly_chart(fig_heatmap, use_container_width=True)
st.caption("색이 진할수록 해당 자치구·계절의 평균 농도가 높다는 뜻이에요.")


# ------------------------------------------------------------
# 6. 자치구별 비교 (선택한 구들)
# ------------------------------------------------------------
st.subheader("🏙️ 자치구별 월평균 비교")

if selected_gu:
    compare_df = gu_df[gu_df["측정소명"].isin(selected_gu)]
    compare_monthly = compare_df.groupby(["월", "측정소명"], as_index=False)[target].mean()
    fig_compare = px.line(
        compare_monthly,
        x="월",
        y=target,
        color="측정소명",
        markers=True,
        labels={target: f"{POLLUTANT_INFO[target]} ({unit})", "월": "월", "측정소명": "자치구"},
    )
    fig_compare.update_xaxes(dtick=1)
    st.plotly_chart(fig_compare, use_container_width=True)
else:
    st.info("왼쪽 사이드바에서 비교하고 싶은 자치구를 선택해주세요.")


# ------------------------------------------------------------
# 7. 25개 자치구 연평균 순위
# ------------------------------------------------------------
st.subheader("🏆 자치구별 연평균 순위 (오염이 심한 순)")

rank_df = (
    gu_df.groupby("측정소명", as_index=False)[target]
    .mean()
    .sort_values(target, ascending=False)
)
fig_rank = px.bar(
    rank_df,
    x=target,
    y="측정소명",
    orientation="h",
    color=target,
    color_continuous_scale="Reds",
    labels={target: f"{POLLUTANT_INFO[target]} ({unit})", "측정소명": "자치구"},
)
fig_rank.update_layout(yaxis={"categoryorder": "total ascending"}, height=700)
st.plotly_chart(fig_rank, use_container_width=True)


# ------------------------------------------------------------
# 8. '나쁨' 이상 등급 발생 현황 (미세먼지/초미세먼지 한정)
# ------------------------------------------------------------
if target in KR_STANDARD:
    st.subheader("🚨 '나쁨' 등급 이상 발생 현황 (월별)")
    threshold = KR_STANDARD[target]["나쁨"]
    bad_df = gu_df[gu_df[target] >= threshold]
    bad_monthly = bad_df.groupby("월").size().reindex(range(1, 13), fill_value=0).reset_index()
    bad_monthly.columns = ["월", "나쁨 이상 건수"]

    fig_bad = px.bar(
        bad_monthly,
        x="월",
        y="나쁨 이상 건수",
        labels={"월": "월", "나쁨 이상 건수": "관측 건수(자치구×일)"},
        color="나쁨 이상 건수",
        color_continuous_scale="OrRd",
    )
    fig_bad.update_xaxes(dtick=1)
    st.plotly_chart(fig_bad, use_container_width=True)
    st.caption(
        f"'나쁨' 기준({threshold}{unit}) 이상으로 관측된 건수는 총 {len(bad_df):,}건이에요. "
        "이 날들은 민감군(어린이, 노약자, 호흡기 질환자)에게 실외활동 자제가 권고되는 수준입니다."
    )

st.divider()


# ------------------------------------------------------------
# 9. 마무리 메시지 (캠페인 목적)
# ------------------------------------------------------------
st.subheader("💬 우리가 할 수 있는 일")
st.markdown(
    """
- 🚌 **대중교통 이용**하기 - 자동차 배기가스는 미세먼지·이산화질소의 주요 원인이에요.  
- 🌳 **학교·동네에 나무 심기 캠페인** 참여하기  
- 📱 **에어코리아(airkorea.or.kr)** 등에서 미세먼지 예보를 확인하고 외부활동 계획 세우기  
- 📢 친구들과 가족에게 **오늘 확인한 데이터** 공유하기

작은 관심이 모이면 우리 동네의 공기도 조금씩 나아질 수 있습니다. 🌱
"""
)

st.caption("Made by a high school student who cares about clean air 🌏")
