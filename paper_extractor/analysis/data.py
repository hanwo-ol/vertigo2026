"""Phase 2 공용 데이터 로더.

crawling_pipeline_plan.md §Phase2 결정: 연도가 아니라 분기(volume×issue)
단위로 집계한다 — vol.15/vol.25가 반년치만 수집된 것과 무관하게 모든 호는
동등하게 완결된 단위이기 때문이다. pub_date_raw 파싱에 다시 의존하지 않고
이미 신뢰성이 검증된 pub_year/issue 컬럼으로 분기 키를 만든다.
"""
import sqlite3
from pathlib import Path

import pandas as pd

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "rvs.db"

TABLES = [
    "papers", "authors", "paper_authors", "institutions", "paper_author_institutions",
    "paper_references", "keywords", "paper_keywords", "funders", "paper_funding",
]


def load_dataframes(db_path: Path = DEFAULT_DB_PATH) -> dict[str, pd.DataFrame]:
    conn = sqlite3.connect(db_path)
    try:
        return {name: pd.read_sql(f"SELECT * FROM {name}", conn) for name in TABLES}
    finally:
        conn.close()


def add_period(df: pd.DataFrame, year_col: str = "pub_year", issue_col: str = "issue") -> pd.DataFrame:
    """정렬용 정수 period와 표시용 period_label("2021 Q1")을 추가한다."""
    df = df.copy()
    df["period"] = df[year_col] * 10 + df[issue_col]
    df["period_label"] = df[year_col].astype("Int64").astype(str) + " Q" + df[issue_col].astype("Int64").astype(str)
    return df


def all_periods(papers: pd.DataFrame) -> pd.DataFrame:
    """papers에 실제 존재하는 모든 분기를 정렬된 순서로 반환 (빈 분기 채우기용)."""
    periods = papers[["period", "period_label"]].drop_duplicates().sort_values("period")
    return periods.reset_index(drop=True)
