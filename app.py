# 영업팀 매출 대시보드 - 4단계: 화면 뼈대 + 데이터 + 지표/그래프 + 필터
import streamlit as st  # 웹 화면을 만들어 주는 라이브러리
import pandas as pd     # 표 형태의 데이터를 다루는 라이브러리
from pathlib import Path  # 파일 위치(경로)를 다루는 파이썬 기본 도구 (따로 설치할 필요 없음)

# 페이지 기본 설정 (반드시 다른 st 명령보다 먼저 써야 함)
st.set_page_config(
    page_title="영업팀 지역·기간별 매출 분석",  # 브라우저 탭에 보이는 이름
    layout="wide",                  # 화면을 넓게 사용
)


FILE_NAME = "sales_sample.csv"                          # 읽을 CSV 파일 이름
FILE_PATH = Path(__file__).parent / FILE_NAME           # app.py가 있는 폴더 안의 CSV (어느 컴퓨터에서든 동작)
REQUIRED_COLUMNS = ["date", "region", "category", "sales", "quantity"]  # 수업 기준 필수 열 5개


# CSV 파일을 읽는 함수
@st.cache_data  # 한 번 읽은 결과를 기억해 두고, 화면이 다시 실행돼도 파일을 새로 읽지 않음
def load_data():
    df = pd.read_csv(
        FILE_PATH,               # app.py와 같은 폴더에 있는 파일
        encoding="utf-8-sig",    # 파일 맨 앞의 보이지 않는 표시(BOM)를 제거해 열 이름이 깨지지 않게 함
    )
    return df  # 읽은 표(데이터프레임)를 돌려줌


# [검사 1] 파일이 없으면 안내하고 멈춤
try:
    df = load_data()  # 함수를 실행해서 데이터를 df라는 이름에 저장
except FileNotFoundError:  # 파일을 찾지 못했을 때 생기는 오류
    st.error(
        f"'{FILE_NAME}' 파일을 찾을 수 없습니다.\n\n"
        f"위치: app.py와 같은 폴더에 '{FILE_NAME}' 파일이 있는지 확인해 주세요."
    )
    st.stop()  # 아래 코드를 더 실행하지 않고 여기서 멈춤

# [검사 2] 꼭 필요한 열이 빠졌으면 안내하고 멈춤
missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]  # CSV에 없는 열만 모으기
if missing:  # 빠진 열이 하나라도 있으면
    st.error(
        f"'{FILE_NAME}'에 꼭 필요한 열이 없습니다: {', '.join(missing)}\n\n"
        f"필요한 열: {', '.join(REQUIRED_COLUMNS)}"
    )
    st.stop()

# 검사를 통과한 뒤 date 열을 글자가 아닌 '날짜'로 바꾸기
df["date"] = pd.to_datetime(df["date"])

# 제목과 데이터 기준 안내
st.title("영업팀 지역·기간별 매출 분석")  # 큰 제목
st.caption("데이터 출처: sales_sample.csv | 기준 기간: 2026년 1월 1일~10월 30일")  # 제목 아래 작은 회색 글씨

# ---------------- 왼쪽 사이드바: 필터 ----------------
st.sidebar.header("조건 선택")  # 사이드바 제목

# 1) 지역: 여러 개 선택 (처음에는 모든 지역 선택)
region_list = sorted(df["region"].unique())  # CSV에 있는 지역 이름을 중복 없이 가나다순으로
selected_regions = st.sidebar.multiselect("지역", region_list, default=region_list)

# 2) 카테고리: 드롭다운 (맨 앞의 '전체'가 기본값)
category_list = ["전체"] + sorted(df["category"].unique())  # '전체' + 실제 카테고리 목록
selected_category = st.sidebar.selectbox("카테고리", category_list)  # 첫 번째 항목('전체')이 기본 선택

# 3) 기간: 시작일~종료일 슬라이더 (처음에는 전체 기간)
min_date = df["date"].min().date()  # CSV의 가장 이른 날짜 (.date()로 시간 없이 날짜만)
max_date = df["date"].max().date()  # CSV의 가장 늦은 날짜
start_date, end_date = st.sidebar.slider(
    "기간",
    min_value=min_date,
    max_value=max_date,
    value=(min_date, max_date),  # 값을 2개 주면 '시작~끝' 범위 슬라이더가 됨
    format="YYYY-MM-DD",         # 슬라이더에 날짜를 보여 주는 형식
)

# 세 조건을 모두 만족하는 행만 골라 filtered에 담기
cond_region = df["region"].isin(selected_regions)  # 선택한 지역 중 하나면 True
if selected_category == "전체":
    cond_category = True                            # '전체'면 카테고리는 따지지 않음
else:
    cond_category = df["category"] == selected_category  # 고른 카테고리와 같으면 True
cond_date = (df["date"].dt.date >= start_date) & (df["date"].dt.date <= end_date)  # 기간 안이면 True

filtered = df[cond_region & cond_category & cond_date]  # & = '그리고' → 세 조건이 모두 True인 행만 남김

st.sidebar.write(f"선택 조건: {len(filtered):,}건 / 전체 {len(df):,}건")  # 몇 건이 골라졌는지 표시

# 조건에 맞는 데이터가 하나도 없으면 안내 후 여기서 멈춤 (0으로 나누는 오류 방지)
if len(filtered) == 0:
    st.warning("선택한 조건에 맞는 데이터가 없습니다. 왼쪽에서 조건을 바꿔 주세요.")
    st.stop()

# ---------------- 본문 탭 ----------------
tab_summary, tab_detail = st.tabs(["요약", "상세 데이터"])  # 탭 2개 생성

with tab_summary:  # '요약' 탭 안에 들어갈 내용
    st.subheader("요약")

    # 지표 계산 (filtered 기준)
    total_sales = filtered["sales"].sum()          # 총매출 = sales 열의 합계
    order_count = len(filtered)                    # 주문 건수 = 데이터 행(줄) 개수
    avg_order = round(total_sales / order_count)   # 평균 주문액 = 총매출 ÷ 주문 건수, 원 단위로 반올림

    # 지표 카드 3개를 가로로 나란히 배치
    col1, col2, col3 = st.columns(3)  # 화면을 세로로 3칸 나누기
    col1.metric("총매출", f"{total_sales:,}원")      # :, → 천 단위 쉼표 넣기
    col2.metric("주문 건수", f"{order_count:,}건")
    col3.metric("평균 주문액", f"{avg_order:,}원")

    # 1. 월별 매출 추이 (선 그래프)
    st.subheader("월별 매출 추이")
    month = filtered["date"].dt.strftime("%Y-%m")     # 날짜를 '2026-01' 같은 '연-월' 글자로 바꾸기
    monthly = filtered.groupby(month)["sales"].sum()  # 월별로 묶어서 sales 합계 (월 순서대로 자동 정렬됨)
    st.line_chart(monthly, x_label="월", y_label="매출(원)")

    # 2. 지역별 매출 (막대 그래프)
    st.subheader("지역별 매출")
    by_region = filtered.groupby("region")["sales"].sum().reset_index()  # 지역별 sales 합계를 표로 만들기
    st.bar_chart(
        by_region,
        x="region",       # 가로축: 지역
        y="sales",        # 세로축: 매출 합계
        sort="-sales",    # '-'는 큰 값부터(내림차순) 정렬하라는 뜻
        x_label="지역",
        y_label="매출(원)",
    )

with tab_detail:  # '상세 데이터' 탭 안에 들어갈 내용
    st.subheader("상세 데이터")
    st.dataframe(
        filtered,          # 필터 조건에 맞는 데이터만
        width="stretch",   # 표를 화면 너비에 맞추기
        hide_index=True,   # 맨 왼쪽 행 번호 숨기기
    )
