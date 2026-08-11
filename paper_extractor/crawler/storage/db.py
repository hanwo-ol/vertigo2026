"""crawling_pipeline_plan.md §2 스키마에 대한 적재 유틸리티 (SQLite)."""
import hashlib
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from crawler import config


def get_connection(db_path: Path = config.DEFAULT_DB_PATH) -> sqlite3.Connection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection, schema_path: Path = config.SCHEMA_PATH) -> None:
    conn.executescript(Path(schema_path).read_text(encoding="utf-8"))
    conn.commit()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def make_author_id(name: str, orcid: str | None, fallback_paper_id: int) -> str:
    if orcid:
        return orcid.rstrip("/").split("/")[-1]
    digest = hashlib.sha1(f"{name}|{fallback_paper_id}".encode("utf-8")).hexdigest()[:12]
    return f"anon:{digest}"


def upsert_paper(conn: sqlite3.Connection, paper: dict) -> None:
    paper = dict(paper)
    paper.setdefault("collected_at", _now())
    columns = [
        "paper_id", "doi", "title", "title_ko", "category", "abstract",
        "volume", "issue", "pub_year", "pub_month", "pub_date_raw",
        "firstpage", "lastpage", "view_count", "download_count",
        "erv_citation_count_raw", "crossref_citation_count", "collected_at",
    ]
    values = [paper.get(c) for c in columns]
    placeholders = ",".join("?" for _ in columns)
    update_clause = ",".join(f"{c}=excluded.{c}" for c in columns if c != "paper_id")
    conn.execute(
        f"""INSERT INTO papers ({",".join(columns)}) VALUES ({placeholders})
            ON CONFLICT(paper_id) DO UPDATE SET {update_clause}""",
        values,
    )


def upsert_author(conn: sqlite3.Connection, author_id: str, orcid: str | None, name_raw: str, name_normalized: str | None = None) -> None:
    conn.execute(
        """INSERT INTO authors (author_id, orcid, name_raw, name_normalized)
           VALUES (?, ?, ?, ?)
           ON CONFLICT(author_id) DO UPDATE SET
             orcid=COALESCE(excluded.orcid, authors.orcid),
             name_raw=excluded.name_raw,
             name_normalized=COALESCE(excluded.name_normalized, authors.name_normalized)""",
        (author_id, orcid, name_raw, name_normalized or name_raw),
    )


def link_paper_author(conn: sqlite3.Connection, paper_id: int, author_order: int, author_id: str,
                       is_corresponding: bool = False) -> None:
    conn.execute(
        """INSERT INTO paper_authors (paper_id, author_order, author_id, is_corresponding)
           VALUES (?, ?, ?, ?)
           ON CONFLICT(paper_id, author_order) DO UPDATE SET
             author_id=excluded.author_id,
             is_corresponding=excluded.is_corresponding""",
        (paper_id, author_order, author_id, int(is_corresponding)),
    )


def get_or_create_institution(conn: sqlite3.Connection, name_canonical: str) -> int:
    cur = conn.execute("SELECT institution_id FROM institutions WHERE name_canonical = ?", (name_canonical,))
    row = cur.fetchone()
    if row:
        return row["institution_id"]
    cur = conn.execute(
        "INSERT INTO institutions (name_canonical) VALUES (?)", (name_canonical,)
    )
    return cur.lastrowid


def link_paper_author_institution(conn: sqlite3.Connection, paper_id: int, author_order: int,
                                   institution_id: int, affiliation_raw: str | None,
                                   department_raw: str | None, department_normalized: str | None) -> None:
    conn.execute(
        """INSERT OR IGNORE INTO paper_author_institutions
             (paper_id, author_order, institution_id, affiliation_raw, department_raw, department_normalized)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (paper_id, author_order, institution_id, affiliation_raw, department_raw, department_normalized),
    )


def clear_paper_author_institutions(conn: sqlite3.Connection, paper_id: int) -> None:
    conn.execute("DELETE FROM paper_author_institutions WHERE paper_id = ?", (paper_id,))


def get_or_create_keyword(conn: sqlite3.Connection, keyword_raw: str, keyword_normalized: str | None = None) -> int:
    cur = conn.execute("SELECT keyword_id FROM keywords WHERE keyword_raw = ?", (keyword_raw,))
    row = cur.fetchone()
    if row:
        return row["keyword_id"]
    cur = conn.execute(
        "INSERT INTO keywords (keyword_raw, keyword_normalized) VALUES (?, ?)",
        (keyword_raw, keyword_normalized or keyword_raw),
    )
    return cur.lastrowid


def link_paper_keyword(conn: sqlite3.Connection, paper_id: int, keyword_id: int) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO paper_keywords (paper_id, keyword_id) VALUES (?, ?)",
        (paper_id, keyword_id),
    )


def get_or_create_funder(conn: sqlite3.Connection, funder_name_raw: str,
                          funder_name_normalized: str | None = None, funder_type: str | None = None) -> int:
    cur = conn.execute("SELECT funder_id FROM funders WHERE funder_name_raw = ?", (funder_name_raw,))
    row = cur.fetchone()
    if row:
        return row["funder_id"]
    cur = conn.execute(
        "INSERT INTO funders (funder_name_raw, funder_name_normalized, funder_type) VALUES (?, ?, ?)",
        (funder_name_raw, funder_name_normalized or funder_name_raw, funder_type),
    )
    return cur.lastrowid


def link_paper_funding(conn: sqlite3.Connection, paper_id: int, funder_id: int,
                        grant_number: str | None, funding_text_raw: str | None) -> None:
    conn.execute(
        """INSERT OR IGNORE INTO paper_funding (paper_id, funder_id, grant_number, funding_text_raw)
           VALUES (?, ?, ?, ?)""",
        (paper_id, funder_id, grant_number or "", funding_text_raw),
    )


def add_reference(conn: sqlite3.Connection, paper_id: int, ref: dict, paper_pub_year: int | None) -> None:
    cited_year = ref.get("cited_year")
    citation_age = None
    if paper_pub_year and cited_year:
        citation_age = paper_pub_year - cited_year
    conn.execute(
        """INSERT INTO paper_references
             (paper_id, ref_order, cited_title, cited_authors, cited_journal,
              cited_volume, cited_issue, cited_pages, cited_year, cited_doi, citation_age,
              cited_raw_text)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (paper_id, ref.get("ref_order"), ref.get("cited_title"), ref.get("cited_authors"),
         ref.get("cited_journal"), ref.get("cited_volume"), ref.get("cited_issue"),
         ref.get("cited_pages"), cited_year, ref.get("cited_doi"), citation_age,
         ref.get("cited_raw_text")),
    )


def clear_references(conn: sqlite3.Connection, paper_id: int) -> None:
    conn.execute("DELETE FROM paper_references WHERE paper_id = ?", (paper_id,))


def clear_paper_keywords(conn: sqlite3.Connection, paper_id: int) -> None:
    conn.execute("DELETE FROM paper_keywords WHERE paper_id = ?", (paper_id,))


def clear_paper_funding(conn: sqlite3.Connection, paper_id: int) -> None:
    conn.execute("DELETE FROM paper_funding WHERE paper_id = ?", (paper_id,))


def log_crawl(conn: sqlite3.Connection, url: str, status_code: int, elapsed_ms: int,
              attempts: int, from_cache: bool) -> None:
    conn.execute(
        """INSERT INTO crawl_log (url, status_code, elapsed_ms, attempts, from_cache, fetched_at)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (url, status_code, elapsed_ms, attempts, int(from_cache), _now()),
    )
