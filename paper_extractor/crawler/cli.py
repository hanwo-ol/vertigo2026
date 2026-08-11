"""crawling_pipeline_plan.md §4/§6 파이프라인 진입점.

사용 예:
    python -m crawler.cli init-db
    python -m crawler.cli crawl-issues --vol 20 --no 1          # 단일 호 테스트
    python -m crawler.cli crawl-issues --vol-start 20 --vol-end 24
    python -m crawler.cli crawl-articles --limit 1              # 단일 논문 테스트
    python -m crawler.cli enrich-crossref
    python -m crawler.cli run-all --vol-start 20 --vol-end 20 --issue-start 1 --issue-end 1

주의: crawl-articles는 매 실행마다 해당 논문의 paper_funding을 지우고 텍스트
추출(ACKNOWLEDGMENTS 폴백) 결과로만 다시 채운다. enrich-crossref가 추가한
CrossRef 유래 funder 링크는 이때 함께 지워지므로, crawl-articles를 단독으로
다시 돌린 뒤에는 반드시 enrich-crossref를 마지막에 한 번 더 실행해야 한다
(run-all은 이미 올바른 순서로 실행됨).
"""
import argparse
import logging
import re

from crawler import config
from crawler.enrichment.crossref_client import CrossrefClient
from crawler.fetcher import Fetcher
from crawler.normalize.department_dict import normalize_department
from crawler.normalize.funder_dict import classify_funder_type, extract_funders_from_text, normalize_funder
from crawler.normalize.institution_dict import extract_institutions
from crawler.normalize.keyword_dict import normalize_keyword
from crawler.parsers.article_parser import parse_article_page
from crawler.parsers.issue_parser import parse_issue_page
from crawler.storage import db

logger = logging.getLogger(__name__)


def cmd_init_db(args):
    conn = db.get_connection(args.db)
    db.init_db(conn)
    conn.commit()
    print(f"initialized: {args.db}")


def cmd_crawl_issues(args):
    conn = db.get_connection(args.db)
    db.init_db(conn)
    fetcher = Fetcher(use_cache=not args.no_cache)

    vol_range = [args.vol] if args.vol else range(args.vol_start, args.vol_end + 1)
    issue_range = [args.no] if args.no else range(args.issue_start, args.issue_end + 1)

    total = 0
    for vol in vol_range:
        for no in issue_range:
            url = f"{config.BASE_URL}{config.ISSUE_PATH}?vol={vol}&no={no}"
            cache_key = f"issue_{vol}_{no}"
            result = fetcher.fetch(url, cache_key)
            db.log_crawl(conn, url, result.status_code, result.elapsed_ms, result.attempts, result.from_cache)

            articles = parse_issue_page(result.text, vol, no)
            logger.info("vol=%d no=%d -> %d articles", vol, no, len(articles))
            for a in articles:
                db.upsert_paper(conn, {
                    "paper_id": a["paper_id"],
                    "doi": a["doi"],
                    "title": a["title"],
                    "category": a["category"],
                    "volume": a["volume"],
                    "issue": a["issue"],
                    "view_count": a["view_count"],
                    "download_count": a["download_count"],
                    "erv_citation_count_raw": a["erv_citation_count_raw"],
                })
                total += 1
            conn.commit()

    print(f"crawl-issues done: {total} paper rows upserted")


def _store_article_detail(conn, parsed: dict) -> None:
    paper_id = parsed["paper_id"]

    db.upsert_paper(conn, {
        "paper_id": paper_id,
        "doi": parsed["doi"],
        "title": parsed["title"],
        "title_ko": parsed["title_ko"],
        "category": parsed["category"],
        "abstract": parsed["abstract"],
        "volume": parsed["volume"],
        "issue": parsed["issue"],
        "pub_year": parsed["pub_year"],
        "pub_month": parsed["pub_month"],
        "pub_date_raw": parsed["pub_date_raw"],
        "firstpage": parsed["firstpage"],
        "lastpage": parsed["lastpage"],
        "view_count": parsed["view_count"],
        "download_count": parsed["download_count"],
        "erv_citation_count_raw": parsed["erv_citation_count_raw"],
    })

    db.clear_paper_author_institutions(conn, paper_id)
    for author in parsed["authors"]:
        author_id = db.make_author_id(author["name"], author["orcid"], paper_id)
        db.upsert_author(conn, author_id, author["orcid"], author["name"])
        db.link_paper_author(
            conn, paper_id, author["order"], author_id,
            is_corresponding=author["is_corresponding"],
        )
        for affiliation in author["affiliations"]:
            for institution_name in extract_institutions(affiliation["raw_text"]):
                institution_id = db.get_or_create_institution(conn, institution_name)
                db.link_paper_author_institution(
                    conn, paper_id, author["order"], institution_id,
                    affiliation_raw=affiliation["raw_text"],
                    department_raw=affiliation["department_raw"],
                    department_normalized=normalize_department(affiliation["department_raw"]),
                )

    db.clear_paper_keywords(conn, paper_id)
    for kw in parsed["keywords"]:
        keyword_id = db.get_or_create_keyword(conn, kw, normalize_keyword(kw))
        db.link_paper_keyword(conn, paper_id, keyword_id)

    db.clear_paper_funding(conn, paper_id)
    for f in extract_funders_from_text(parsed["funding_text_raw"]):
        funder_id = db.get_or_create_funder(
            conn, f["funder_name_raw"],
            normalize_funder(f["funder_name_raw"]),
            classify_funder_type(f["funder_name_raw"]),
        )
        db.link_paper_funding(conn, paper_id, funder_id, f["grant_number"], parsed["funding_text_raw"])

    db.clear_references(conn, paper_id)
    for ref in parsed["references"]:
        db.add_reference(conn, paper_id, ref, parsed["pub_year"])


def cmd_crawl_articles(args):
    conn = db.get_connection(args.db)
    db.init_db(conn)
    fetcher = Fetcher(use_cache=not args.no_cache)

    if args.paper_id:
        paper_ids = [args.paper_id]
    else:
        rows = conn.execute("SELECT paper_id FROM papers ORDER BY paper_id").fetchall()
        paper_ids = [r["paper_id"] for r in rows]
        if args.limit:
            paper_ids = paper_ids[: args.limit]

    for paper_id in paper_ids:
        url = f"{config.BASE_URL}{config.ARTICLE_PATH}?number={paper_id}"
        cache_key = f"article_{paper_id}"
        result = fetcher.fetch(url, cache_key)
        db.log_crawl(conn, url, result.status_code, result.elapsed_ms, result.attempts, result.from_cache)

        parsed = parse_article_page(result.text, paper_id)
        _store_article_detail(conn, parsed)
        conn.commit()
        logger.info(
            "paper_id=%d authors=%d keywords=%d references=%d",
            paper_id, len(parsed["authors"]), len(parsed["keywords"]), len(parsed["references"]),
        )

    print(f"crawl-articles done: {len(paper_ids)} papers processed")


def cmd_enrich_crossref(args):
    conn = db.get_connection(args.db)
    db.init_db(conn)
    client = CrossrefClient()

    query = "SELECT paper_id, doi, pub_year FROM papers WHERE doi IS NOT NULL"
    rows = conn.execute(query).fetchall()
    if args.limit:
        rows = rows[: args.limit]

    updated = 0
    for row in rows:
        work = client.get_work(row["doi"])
        if work is None:
            continue

        conn.execute(
            "UPDATE papers SET crossref_citation_count = ? WHERE paper_id = ?",
            (work["crossref_citation_count"], row["paper_id"]),
        )

        for f in work["funders"]:
            if not f.get("name"):
                continue
            funder_id = db.get_or_create_funder(
                conn, f["name"], normalize_funder(f["name"]), classify_funder_type(f["name"])
            )
            awards = f.get("awards") or [None]
            for award in awards:
                db.link_paper_funding(conn, row["paper_id"], funder_id, award, None)

        for a in work["authors"]:
            if not a.get("orcid") or not a.get("family"):
                continue
            family_lower = a["family"].lower()
            candidates = conn.execute(
                """SELECT au.author_id FROM authors au
                   JOIN paper_authors pa ON pa.author_id = au.author_id
                   WHERE pa.paper_id = ? AND au.orcid IS NULL AND lower(au.name_raw) LIKE ?""",
                (row["paper_id"], f"%{family_lower}%"),
            ).fetchall()
            for c in candidates:
                conn.execute("UPDATE authors SET orcid = ? WHERE author_id = ?", (a["orcid"], c["author_id"]))

        conn.commit()
        updated += 1

    print(f"enrich-crossref done: {updated}/{len(rows)} papers updated")


def cmd_run_all(args):
    cmd_init_db(args)
    cmd_crawl_issues(args)
    cmd_crawl_articles(args)
    cmd_enrich_crossref(args)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="RVS bibliometric crawling pipeline")
    parser.add_argument("--db", default=str(config.DEFAULT_DB_PATH), help="SQLite DB 경로")
    parser.add_argument("--no-cache", action="store_true", help="로컬 HTML 캐시를 쓰지 않고 매번 재요청")
    parser.add_argument("-v", "--verbose", action="store_true")

    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init-db").set_defaults(func=cmd_init_db)

    p = sub.add_parser("crawl-issues")
    p.add_argument("--vol", type=int, help="단일 volume만 수집 (테스트용)")
    p.add_argument("--no", type=int, help="단일 issue만 수집 (테스트용, --vol과 함께 사용)")
    p.add_argument("--vol-start", type=int, default=config.DEFAULT_VOL_START)
    p.add_argument("--vol-end", type=int, default=config.DEFAULT_VOL_END)
    p.add_argument("--issue-start", type=int, default=config.DEFAULT_ISSUE_START)
    p.add_argument("--issue-end", type=int, default=config.DEFAULT_ISSUE_END)
    p.set_defaults(func=cmd_crawl_issues)

    p = sub.add_parser("crawl-articles")
    p.add_argument("--paper-id", type=int, help="단일 논문만 수집 (테스트용)")
    p.add_argument("--limit", type=int, help="처리할 논문 수 제한")
    p.set_defaults(func=cmd_crawl_articles)

    p = sub.add_parser("enrich-crossref")
    p.add_argument("--limit", type=int, help="처리할 논문 수 제한")
    p.set_defaults(func=cmd_enrich_crossref)

    p = sub.add_parser("run-all")
    p.add_argument("--vol", type=int)
    p.add_argument("--no", type=int)
    p.add_argument("--vol-start", type=int, default=config.DEFAULT_VOL_START)
    p.add_argument("--vol-end", type=int, default=config.DEFAULT_VOL_END)
    p.add_argument("--issue-start", type=int, default=config.DEFAULT_ISSUE_START)
    p.add_argument("--issue-end", type=int, default=config.DEFAULT_ISSUE_END)
    p.add_argument("--limit", type=int)
    p.add_argument("--paper-id", type=int)
    p.set_defaults(func=cmd_run_all)

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                         format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    args.func(args)


if __name__ == "__main__":
    main()
