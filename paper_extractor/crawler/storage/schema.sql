-- crawling_pipeline_plan.md §2 관계형 스키마 설계
-- 결정사항: paper_authors.role(교신저자 구분)은 두지 않음. author_order만 사용.
--          단, 교신저자 이메일 등은 부가정보이므로 is_corresponding 플래그만 남김.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS papers (
    paper_id                INTEGER PRIMARY KEY,   -- e-rvs.org view.php?number=
    doi                     TEXT UNIQUE,
    title                   TEXT,
    title_ko                TEXT,
    category                TEXT,
    abstract                TEXT,
    volume                  INTEGER,
    issue                   INTEGER,
    pub_year                INTEGER,
    pub_month               INTEGER,
    pub_date_raw            TEXT,
    firstpage                TEXT,
    lastpage                 TEXT,
    view_count              INTEGER,
    download_count          INTEGER,
    erv_citation_count_raw  INTEGER,   -- Track A(HTML)에서 읽은 Crossref 카운트 (검증용)
    crossref_citation_count INTEGER,   -- Track C(CrossRef API) 값 - 우선 신뢰 소스
    collected_at            TEXT
);

CREATE TABLE IF NOT EXISTS authors (
    author_id       TEXT PRIMARY KEY,   -- ORCID 우선, 없으면 이름 기반 해시
    orcid           TEXT,
    name_raw        TEXT,
    name_normalized TEXT
);

CREATE TABLE IF NOT EXISTS paper_authors (
    paper_id                INTEGER NOT NULL REFERENCES papers(paper_id),
    author_order             INTEGER NOT NULL,
    author_id                TEXT NOT NULL REFERENCES authors(author_id),
    is_corresponding          INTEGER DEFAULT 0,
    PRIMARY KEY (paper_id, author_order)
);

-- 기관 마스터. 소속 문자열에서 정규화된 "기관"만 별도로 관리한다(§QA 후속 논의:
-- 저자 1명이 여러 소속을 가질 수 있고, 소속 원문 안에 같은 대학의 "병원"과
-- "College/School of Medicine"이 함께 나열되는 경우가 많아 이를 대학 단위로
-- 통합하기로 결정. 단, 같은 대학의 서로 다른 캠퍼스/분원 병원(예: Yangsan,
-- Bundang)은 물리적으로 다른 기관이므로 별개로 유지한다).
CREATE TABLE IF NOT EXISTS institutions (
    institution_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    name_canonical   TEXT UNIQUE
);

-- 저자-논문-소속 N:M 매핑. 한 저자가 한 논문에서 여러 기관에 동시 소속될 수 있고
-- (예: 겸임/공동연구기관), 소속 원문 하나(<p class="ai_aff"> 한 항목)가 정규화
-- 규칙에 따라 institution 1개로 귀결되지 않을 수도 있어 N:M으로 설계한다.
CREATE TABLE IF NOT EXISTS paper_author_institutions (
    paper_id                INTEGER NOT NULL,
    author_order             INTEGER NOT NULL,
    institution_id            INTEGER NOT NULL REFERENCES institutions(institution_id),
    affiliation_raw           TEXT,     -- 이 소속 항목(<p class="ai_aff"> 1개)의 원문 전체
    department_raw            TEXT,
    department_normalized     TEXT,
    FOREIGN KEY (paper_id, author_order) REFERENCES paper_authors(paper_id, author_order),
    PRIMARY KEY (paper_id, author_order, institution_id)
);

CREATE TABLE IF NOT EXISTS paper_references (
    ref_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    paper_id      INTEGER NOT NULL REFERENCES papers(paper_id),
    ref_order     INTEGER,
    cited_title   TEXT,
    cited_authors TEXT,
    cited_journal TEXT,
    cited_volume  TEXT,
    cited_issue   TEXT,
    cited_pages   TEXT,
    cited_year    INTEGER,
    cited_doi     TEXT,
    citation_age  INTEGER,  -- papers.pub_year - cited_year, 적재 시점에 계산
    cited_raw_text TEXT     -- citation_reference meta 태그가 없는 항목(웹사이트/소프트웨어 등)의 원문 보존
);

CREATE TABLE IF NOT EXISTS keywords (
    keyword_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    keyword_raw         TEXT UNIQUE,
    keyword_normalized  TEXT
);

CREATE TABLE IF NOT EXISTS paper_keywords (
    paper_id    INTEGER NOT NULL REFERENCES papers(paper_id),
    keyword_id  INTEGER NOT NULL REFERENCES keywords(keyword_id),
    PRIMARY KEY (paper_id, keyword_id)
);

CREATE TABLE IF NOT EXISTS funders (
    funder_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    funder_name_raw        TEXT UNIQUE,
    funder_name_normalized TEXT,
    funder_type            TEXT   -- 국가연구비 / 학술재단 / 대학내부연구비 / 기타
);

CREATE TABLE IF NOT EXISTS paper_funding (
    paper_id           INTEGER NOT NULL REFERENCES papers(paper_id),
    funder_id           INTEGER NOT NULL REFERENCES funders(funder_id),
    grant_number         TEXT,
    funding_text_raw     TEXT,
    PRIMARY KEY (paper_id, funder_id, grant_number)
);

CREATE TABLE IF NOT EXISTS crawl_log (
    log_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    url          TEXT,
    status_code  INTEGER,
    elapsed_ms   INTEGER,
    attempts     INTEGER,
    from_cache   INTEGER,
    fetched_at   TEXT
);
