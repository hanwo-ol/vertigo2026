# 웹 크롤링 우선 데이터 수집 파이프라인 — 설계 계획서

> 상위 문서: [`implementation_plan.md`](../implementation_plan.md) 1-2절("웹 크롤링 우선 데이터 수집 파이프라인")의 실행 설계를 구체화한 하위 계획서입니다.
> 이 문서는 (1) 관계형 스키마 설계, (2) 수집의 안정성·윤리성 확보, (3) 수집 이후 서지분석 확장 방향까지 포함하여 `paper_extractor/` 모듈 구현의 청사진 역할을 합니다.

---

## 0. 왜 이 문서가 필요한가

기존 `implementation_plan.md`는 **무엇을 수집할지**(Track A/B, 페이지별 수집 항목)를 정의했습니다. 이 문서는 그 위에 세 가지가 빠져 있다는 문제의식에서 출발합니다.

| 빠져 있던 것 | 문제 | 이 문서의 대응 |
|---|---|---|
| 수집 데이터를 **어떤 구조**로 저장할지 | 논문 1편에 저자 N명, 저자 1명에 소속 M개 → 평면 테이블(flat CSV) 저장 시 데이터 왜곡·중복 발생 | §2. 관계형 스키마 설계 |
| 수집 행위 자체의 **안정성·윤리성** | 짧은 시간 대량 요청 → IP 차단, 대상 서버(학회 인프라) 부하 | §3. 수집 안정성·윤리 프로토콜 |
| 수집 **이후**의 분석 확장 여지 | 4대 Pillar 분석 이후 추가 연구(네트워크 분석, 상관 검증)를 염두에 두지 않으면 스키마를 나중에 뜯어고쳐야 함 | §5. 서지분석 연구 확장 방향과 스키마 연결 |

---

## 1. 수집 아키텍처 개정 — Track A/B/C 3-트랙 구조

기존 계획의 Track A(웹 크롤링)·Track B(PDF)에 **Track C(공식 학술 API 연계)**를 추가합니다. HTML 파싱은 사이트 레이아웃 변경에 취약하므로, DOI가 확보되는 즉시 공식 API로 교차 검증·보강합니다.

```
[Track A: e-rvs.org HTML 크롤링] — 주축 (1순위)
  수집 전용: e-rvs.org에서만 얻을 수 있는 값
    View 수 / Download 수 / Article Category / Keywords(원문 표기)
    저자 소속·전공과(게재 당시 시점, 원문 그대로) / Funding 원문

       ↓ DOI 확보 시 자동 트리거

[Track C: 공식 API 연계] — 검증·보강 (신규, 1순위)
  ├── CrossRef REST API (api.crossref.org/works/{doi})
  │     용도: 피인용 수(is-referenced-by-count) 교차검증, 저자 ORCID,
  │           funder 정보(funder.name, award), 참고문헌 DOI 재확인
  ├── PubMed E-utilities (NCBI eutils, esearch/efetch)
  │     용도: MEDLINE 색인 여부, MeSH 키워드(정규화된 통제어휘),
  │           초록 원문 대조
  └── ORCID Public API (선택)
        용도: 저자 대표 소속 이력 정규화 참고

[Track B: PDF 텍스트 추출] — 보조 (2순위, 기존과 동일)
  Abstract 내 연구 설계 키워드 / Sample Size 등 웹·API로 얻을 수 없는 항목만

[통합] DOI를 키로 Track A ⋈ Track C ⋈ Track B → §2 스키마에 적재
```

> [!IMPORTANT]
> **원칙**: Track A(HTML)는 "e-rvs.org에만 있는 값"을 수집하는 역할로 한정하고, ORCID·피인용 수·Funder 정보처럼 **공식 API가 더 정형화된 형태로 제공하는 값**은 API를 신뢰 소스(source of truth)로 삼습니다. 두 값이 불일치하면 API 값을 우선하고 불일치 건은 로그로 남겨 수작업 검토합니다.

---

## 2. 관계형 데이터 스키마 설계

논문–저자는 N:M, 저자–소속/전공과는 논문마다 달라질 수 있는(예: 전임 병원 이동) 시점 종속 데이터이므로, 단일 평면 테이블이 아닌 아래 6개 테이블로 정규화합니다. 저장소는 **SQLite**(파일 하나로 이식 가능, 관계 무결성 보장, pandas `read_sql`로 즉시 분석 전환 가능)를 권장하며, 분석 단계에서는 필요한 뷰를 CSV로 export합니다.

### 2-1. ER 개요

```
papers ─┬───< paper_authors >───┬─ authors
        │                       │
        ├───< paper_keywords >──── keywords
        │
        ├───< paper_funding >──── funders (정규화 사전)
        │
        └───< references (paper_id = 인용 주체)
```

### 2-2. 테이블 정의

**`papers`** — 논문 원장 테이블
| 컬럼 | 타입 | 설명 |
|---|---|---|
| `paper_id` | PK, INTEGER | e-rvs.org `view.php?number=` 값 (원자적이고 안정적인 사이트 고유 ID) |
| `doi` | TEXT UNIQUE | Track A/C 통합 키. 없으면 NULL 허용 후 후속 보강 |
| `title` | TEXT | |
| `category` | TEXT | Review / Original / Case Report 등 |
| `abstract` | TEXT | |
| `volume`, `issue` | INTEGER | |
| `pub_year`, `pub_month` | INTEGER | |
| `view_count`, `download_count` | INTEGER | 수집 시점 스냅샷 |
| `crossref_citation_count` | INTEGER | Track C 값 우선, Track A 값은 `erv_citation_count_raw`로 별도 보관 |
| `collected_at` | TIMESTAMP | 수집 시각(지표는 시간에 따라 변하므로 스냅샷 시점 기록 필수) |

**`authors`** — 저자 마스터 (사람 단위, 소속과 분리)
| 컬럼 | 타입 | 설명 |
|---|---|---|
| `author_id` | PK, TEXT | ORCID 있으면 ORCID, 없으면 `이름+최초등장논문ID` 해시로 대체 생성 |
| `orcid` | TEXT NULL | |
| `name_raw` | TEXT | 최초 등장 시 표기 |
| `name_normalized` | TEXT | 동명이인/표기 통일용 (정규화 사전 적용) |

**`paper_authors`** — 논문×저자 매핑 (요청하신 핵심 테이블)
| 컬럼 | 타입 | 설명 |
|---|---|---|
| `paper_id` | FK → papers | |
| `author_id` | FK → authors | |
| `author_order` | INTEGER | 저자 순서(1=제1저자) — 이번 분석에서는 이 순서 값만으로 충분하다고 판단 |
| `affiliation_raw` | TEXT | **게재 당시** 소속 원문 (저자가 이후 이직해도 이 값은 불변) |
| `affiliation_normalized` | TEXT | 정규화 사전 적용 결과 |
| `department_raw` / `department_normalized` | TEXT | 전공과 원문/정규화 |
| PK | (`paper_id`, `author_order`) | 복합키 |

> [!NOTE]
> 소속·전공과를 `authors` 테이블이 아닌 `paper_authors`에 둔 이유: 동일 저자라도 논문마다 소속이 다를 수 있어(전임/파견/복수소속) 이는 저자의 고정 속성이 아니라 **논문-저자 관계의 속성**입니다. 이렇게 분리해야 Pillar 3(다학제 협력)의 "논문 게재 시점 기준" 소속 통계가 정확해집니다.

> [!NOTE]
> **`role`(교신저자 등) 구분 제외 결정**: 당초 `role`(`first`/`co`/`corresponding`) 컬럼을 별도로 두려 했으나, 이번 분석 범위(4대 Pillar + 서지분석 확장)에서는 제1저자/공동저자 구분 없이 "저자 전원"을 균등하게 취급하기로 결정. `author_order`만으로 제1저자(1) 식별은 가능하므로 정보 손실은 없고, `view.php`의 교신저자 표기(예: 저자명 옆 `*`)를 텍스트 패턴으로 추론하는 파싱 복잡도를 없앨 수 있음. 추후 필요 시 `paper_authors`에 컬럼을 추가하는 방식으로 확장 가능(스키마 마이그레이션 비용 낮음).

**`references`** — 참고문헌 (Pillar 4 Citation Age 계산용)
| 컬럼 | 타입 | 설명 |
|---|---|---|
| `ref_id` | PK, AUTOINCREMENT | |
| `paper_id` | FK → papers | 인용한 논문(citing paper) |
| `cited_authors`, `cited_year`, `cited_journal`, `cited_doi` | TEXT/INTEGER | `view.php` 구조화 HTML에서 직접 파싱 |
| `citation_age` | INTEGER (계산 컬럼) | `papers.pub_year - cited_year` |

**`keywords`** / **`paper_keywords`** — 주제어 동시출현 분석용 정션 테이블
| 테이블 | 컬럼 | 설명 |
|---|---|---|
| `keywords` | `keyword_id` PK, `keyword_normalized` | 동의어 통합(예: "BPPV"="양성 발작성 두위현훈") |
| `paper_keywords` | `paper_id`, `keyword_id` | N:M 매핑 → 동시출현 행렬은 이 테이블의 self-join으로 산출 |

**`funders`** / **`paper_funding`** — 연구비 지원과 영향력 상관분석용
| 테이블 | 컬럼 | 설명 |
|---|---|---|
| `funders` | `funder_id` PK, `funder_name_raw`, `funder_name_normalized`, `funder_type` | `funder_type` ∈ {국가연구비, 학술재단, 대학내부연구비, 기타} — 정규화 사전으로 분류 |
| `paper_funding` | `paper_id`, `funder_id`, `grant_number` | N:M (한 논문이 복수 기관 지원을 받을 수 있음) |

> [!TIP]
> `funder_type` 분류 사전은 CrossRef API의 `funder.name`(Funder Registry ID 포함)을 1차 소스로 삼고, e-rvs.org 원문 텍스트를 보조로 사용하면 수작업 분류 부담이 줄어듭니다.

---

## 3. 수집 안정성·윤리 프로토콜

### 3-1. 접근 정책 사전 점검 결과

`https://www.e-rvs.org/robots.txt` 확인 결과 **404 Not Found** — robots.txt 파일 자체가 게시되어 있지 않습니다. 즉 명시적 크롤링 제한 규칙은 없으나, **이는 "제한이 없다"는 뜻이 아니라 "학회 측이 크롤러 트래픽을 별도로 통제할 준비가 되어 있지 않을 수 있다"는 뜻으로 해석**해야 합니다. 착수 전 체크리스트 결과는 다음과 같이 확정되었습니다.

- [x] `e-rvs.org` 하단/`about` 메뉴의 이용약관(Terms of Use) 페이지 수작업 확인 → **별도 이용약관 페이지 없음**. robots.txt(404)에 이어 이용약관도 게시되어 있지 않아, 공식적으로 명시된 접근 제한 정책이 사이트 전체에 존재하지 않는 것으로 확인. 다만 이는 "명시적 허용"이 아니라 "정책 부재"이므로 §3-2의 보수적 요청 프로토콜(지연·저속·단일 연결)은 그대로 유지.
- [x] 대량 수집 목적(학술 연구용, 비영리)을 학회 사무국에 사전 고지 → **별도 고지 절차 없이 진행**. 공식 채널(문의 이메일 등)이 별도로 확인되지 않아 사전 고지는 생략하고, 대신 §3-2 프로토콜(연락처를 포함한 User-Agent, 낮은 요청 빈도)로 문제 발생 시 학회 측이 즉시 식별·연락할 수 있도록 최소한의 안전장치만 확보.
- [x] 수집 데이터의 사용 범위 확정 → **원문(Abstract·본문 등) 재배포는 하지 않음**. **통계적 분석 용도로 사용**하며, **분석 결과(통계·그래프·해석)는 학술대회 포스터 등으로 공유·발표**함. 즉 raw 데이터 자체는 비공개로 유지하되, 이로부터 도출된 집계·해석 결과물은 공개 발표 대상.

### 3-2. 요청 프로토콜 설계

| 항목 | 설정값 | 근거 |
|---|---|---|
| 요청 간 지연(delay) | 2–4초 랜덤 지터(jitter) | 고정 간격은 봇 패턴으로 탐지되기 쉬움 |
| 동시 연결 수 | 1 (순차 처리) | 총 수집 대상이 issue 20페이지 + 논문 상세 ~100편 수준으로 병렬화 불필요, 서버 부하 최소화가 우선 |
| User-Agent | 연구 목적·연락처 명시 (예: `RVS-Bibliometric-Research/1.0 (mailto:연구자 이메일)`) | 문제 발생 시 서버 관리자가 식별·연락 가능하도록 |
| 재시도 정책 | 429/5xx 응답 시 exponential backoff (최대 5회, 기본 대기 10s→160s) | 일시적 서버 부하와 영구 차단을 구분 |
| 로컬 캐싱 | 원본 HTML을 `raw_html/`에 저장 후 파싱은 로컬 캐시에서 수행 | 파서 로직 수정 시 재요청 없이 재파싱 가능 → 서버 요청 총량 최소화 |
| 수집 시간대 | 가능하면 심야/새벽(KST 00:00–06:00) | 학회 홈페이지 트래픽이 낮은 시간대에 부하 집중을 피함 |
| 감사 로그 | 요청 URL, 응답코드, 응답시간, 재시도 횟수를 `crawl_log` 테이블/파일에 기록 | 문제 발생 시 원인 추적, 수집 재현성 확보 |

### 3-3. 공식 API 우선 원칙 (Track C)

- CrossRef API는 무인증·무료이나 `mailto=` 파라미터를 포함한 **polite pool** 사용을 권장(우선순위 높은 처리 큐 배정).
- PubMed E-utilities는 API key 없이 3 req/s, key 발급 시 10 req/s로 제한 완화. 이번 프로젝트는 논문 ~100편 규모로 요청량이 많지 않아 **API key 미발급, 무인증 3 req/s로 진행**하기로 결정.
- 두 API 모두 공식적으로 대량 요청을 허용하는 인터페이스이므로, **HTML 파싱보다 API 경로가 안전성 면에서 우선**됩니다. Track A는 API가 제공하지 않는 값(View/Download 수, e-rvs 고유 Category 등)에만 사용합니다.

---

## 4. 모듈 구조 (구현 설계)

```
paper_extractor/
├── crawler/
│   ├── fetcher.py          # requests.Session + rate limiter + retry/backoff
│   ├── rate_limiter.py     # 지연/지터 제어
│   └── parsers/
│       ├── issue_parser.py     # current.php → 논문 목록/카테고리/저자/키워드
│       ├── article_parser.py   # view.php → abstract/소속/참고문헌/Funding
│       └── aux_parser.py       # category.php, author_index.php, mostcited.php, metrics.php
├── enrichment/
│   ├── crossref_client.py  # DOI → 피인용수/ORCID/funder/참고문헌 DOI
│   └── pubmed_client.py    # DOI/제목 → MeSH, MEDLINE 색인 여부
├── normalize/
│   ├── institution_dict.py # 기관명 정규화 사전 (§2 affiliation_normalized)
│   ├── keyword_dict.py     # 키워드 동의어 사전
│   └── funder_dict.py      # 연구비 지원기관 유형 분류 사전
├── storage/
│   ├── schema.sql          # §2 테이블 DDL
│   └── db.py                # SQLite 연결/적재 유틸
├── data/
│   ├── raw_html/            # 로컬 캐시 (§3-2)
│   └── processed/           # 분석용 CSV export
└── cli.py                    # 수집 파이프라인 진입점 (issue → detail → enrich → normalize → load)
```

---

## 5. 수집 이후 서지분석 연구 확장 방향

§2 스키마는 아래 세 확장 분석을 염두에 두고 설계되었습니다 — 스키마의 어느 테이블이 어느 분석의 입력이 되는지 명시합니다.

### 5-1. 공동저자·기관 협업 네트워크 분석 (Co-authorship Network)

- **입력**: `paper_authors`(affiliation_normalized, department_normalized) + `papers`
- **방법**: 논문 단위로 소속기관/전공과 쌍을 엣지로 하는 그래프 구성(`networkx`) → 이비인후과–신경과–소아과 등 전공과 간 협업 빈도, 기관 허브(degree/betweenness centrality 상위 노드) 식별
- **산출물(메인 포스터용)**: 노드=**전공과 유형**(개별 기관명 미노출)인 네트워크 그래프. 초기(2021–2022) vs 최근(2024–2025) 병렬 비교로 Pillar 3과 통합 가능
- **산출물(부록용, 선택)**: 노드=**개별 기관명**으로 치환한 버전 — "어느 기관이 협업 허브인가"는 메인 분석의 핵심 주장이 아니므로, 흥미 요소로만 부록(Appendix) 슬라이드/페이지에 배치 (§8-5 결정 참고)

### 5-2. 주제어 동시출현 분석 (Keyword Co-occurrence)

- **입력**: `paper_keywords` self-join (같은 `paper_id`를 공유하는 키워드 쌍)
- **방법**: 연도/권호별 동시출현 행렬 산출 → 이석증(BPPV)·전정신경염·메니에르병·전정재활 등 기존 핵심어와 신흥 키워드(PPPD, AI, VR 등)의 연결 패턴 변화를 시계열로 추적
- **산출물**: Pillar 2 히트맵/네트워크와 동일 데이터 소스를 공유하므로 별도 수집 없이 확장 가능

### 5-3. 연구비 지원과 인용 영향력의 상관관계 검증

- **입력**: `paper_funding`(funder_type) ⋈ `papers`(crossref_citation_count)
- **방법**: 지원기관 유형(국가연구비/학술재단/대학내부연구비/무지원)별 피인용 수 분포 비교. 표본이 논문 ~100편 규모로 크지 않으므로 정규성 가정이 어려운 경우 **비모수 검정**(Mann-Whitney U / Kruskal-Wallis) 우선 고려, 정규성 확인 시 t-test/ANOVA 병행
- **산출물**: 지원 유형별 피인용 수 boxplot/violin plot + 검정 통계량·p-value. "연구비 수혜가 학술 전파력에 유의한 영향을 미치는가"에 대한 실증적 근거

> [!NOTE]
> 세 확장 분석 모두 §2 스키마에 이미 반영된 정규화 테이블(`paper_authors`, `paper_keywords`, `paper_funding`)에서 바로 파생되므로, 원 계획(4대 Pillar)의 수집 단계를 다시 거치지 않고 **동일 데이터베이스에서 추가 쿼리만으로 확장**할 수 있습니다. 이는 이 문서가 스키마 설계를 별도로 다루는 핵심 이유입니다.

---

## 6. 실행 로드맵 (기존 Phase 1 세분화)

| 단계 | 작업 | 산출물 |
|---|---|---|
| 0-A | robots.txt/이용약관 확인, 학회 사무국 고지(선택) | 접근 정책 체크리스트 완료 |
| 0-B | `storage/schema.sql` 작성 및 SQLite 초기화 | 빈 데이터베이스 |
| 1-A1 | Issue 페이지 크롤링 (20개) → `fetcher`+`issue_parser` | `papers`(1차), `paper_authors`(1차), `paper_keywords` |
| 1-A2 | 논문 상세 크롤링 (~100편) → `article_parser` | `papers`(보강), `paper_authors`(소속 보강), `references` |
| 1-C1 | DOI 확보 논문 대상 CrossRef API 조회 | `crossref_citation_count`, ORCID 보강, `paper_funding` 1차 |
| 1-C2 | PubMed API 조회(선택) | MeSH 키워드, MEDLINE 색인 여부 |
| 1-B1 | PDF 보조 추출 (연구설계 키워드/Sample Size) | 보조 컬럼 |
| 1-D | 정규화 사전 적용 (`normalize/*`) | `*_normalized` 컬럼 전체 채움 |
| 1-E | 데이터 품질 검증 (§7) | QA 리포트 |

---

## 7. 검증 계획 (QA)

- Issue 페이지 논문 수 합계 vs `category.php`/`metrics.php` 집계 수 교차 검증 (기존 계획 유지)
- `references` 파싱 결과 vs 수작업 샘플(10편) 대조 → 정확도 95% 이상 목표
- Track A `erv_citation_count_raw` vs Track C `crossref_citation_count` 불일치율 산출 → 임계치 초과 시 원인(집계 시점 차이 등) 조사
- `paper_authors` 저자 수 합계 vs 논문별 저자 수(육안 확인 10편) 대조 — N:M 매핑 누락/중복 검증
- 정규화 사전 적용 전/후 고유값 개수 비교 (예: 기관명 원문 87종 → 정규화 후 32종) — 정규화 효과 정량 확인

### 7-1. 실행 결과 (2026-08-10, vol.20–24 115편 전수 대상)

| 항목 | 결과 |
|---|---|
| **QA-1 논문 수 교차검증** | `category.php` 필터의 "Publication year" 집계(2021:25 / 2022:19 / 2023:22 / 2024:24 / 2025:25, 합계 115)와 수집된 volume별 논문 수(vol20:25 / vol21:19 / vol22:22 / vol23:24 / vol24:25, 합계 115)가 **volume 단위까지 완전 일치**. `metrics.php`는 총 논문 수가 아니라 View/Download/피인용 시계열이라 이 항목 검증에는 사용 불가로 확인, `category.php` 연도 필터로 대체. |
| **QA-2 참고문헌 정확도** | 10편 샘플 기준 `citation_reference` meta 개수·화면 표시 개수·DB 적재 개수 **완전 일치(0건 누락)**. 검증 중 **실제 버그 발견 및 수정**: KAMJE 플랫폼이 저널 논문이 아닌 참고문헌(웹사이트·소프트웨어 인용 등)에는 meta 태그를 생성하지 않는데, 기존 코드는 meta 목록과 화면 목록을 index로 그대로 zip하고 있어 그런 항목이 하나라도 있으면 **그 이후 모든 참고문헌의 DOI가 한 칸씩 밀려 엉뚱한 문헌에 연결**되고 있었음(예: paper_id=910, 22건 중 10건의 DOI가 오염). 제목 문자열 매칭 기반 정렬로 수정 후 재검증 → 22/22 완전 일치. meta가 없는 항목은 `cited_raw_text` 컬럼에 원문 그대로 보존(스키마에 컬럼 추가). |
| **QA-3 Crossref 카운트 불일치** | 115편 중 Track A(`erv_citation_count_raw`, e-rvs.org 페이지 표시값) 자체가 존재하는 논문은 8편뿐(대부분 미인용 논문은 표시 자체가 없음). 그중 3편(37.5%)에서 Track A < Track C — 모두 사이트 표시값이 CrossRef 실시간 값보다 **낮은 방향으로만** 불일치, 사이트 캐시 갱신 주기 지연으로 설명 가능. plan §1 Track A/C 경계 설계(CrossRef API를 신뢰 소스로 우선)가 올바른 판단이었음을 실측으로 확인. |
| **QA-4 저자 수 대조** | 10편 샘플 전부 `paper_authors` 행 수와 HTML 저자 링크 수(육안 대조 기준) **완전 일치(10/10)**. |
| **QA-5 정규화 효과** | 기관명: 원문 149종 → 정규화 후 133종(10.7% 축소, 시드 사전 몇 건만 반영). 키워드 270종, 펀더 26종은 시드 사전에 실제 수집값과 매칭되는 항목이 아직 없어 축소 0%. → **정규화 사전은 현재 스텁 수준이며, Phase 1-D(정규화 사전 적용) 실작업이 아직 필요함**을 정량적으로 확인. |

**전체 결론**: QA-2에서 드러난 참고문헌 DOI 정렬 버그를 제외하면 파이프라인은 정확하게 동작. 다음 실작업 우선순위는 정규화 사전(기관명/키워드/펀더) 확장.

### 7-2. 정규화 사전 실작업 (2026-08-10)

QA-5에서 정규화 사전이 스텁 수준임이 드러난 뒤, 실제 데이터를 근거로 다시 설계했다.

**기관 정규화 — 스키마 자체를 바꿔야 했음**: 저자 1명이 여러 소속을 가질 수 있는데(전체 261건 중 63건, 24%가 복합 소속) 기존 스키마는 이를 `paper_authors.affiliation_raw`에 세미콜론으로 이어붙이고 있어 기관 단위 집계가 애초에 불가능한 구조였다. `institutions`(마스터) / `paper_author_institutions`(N:M) 테이블을 신설하고, 소속 원문을 `<p class="ai_aff">` 항목 단위로 원자적으로 보존하도록 파서를 고쳤다.

기관명 "같음"의 기준은 사용자와 협의해 확정: (1) 같은 대학의 Hospital과 College/School of Medicine이 한 소속에 같이 나열되면 대학 단위로 통합, (2) 같은 대학의 서로 다른 캠퍼스/분원 병원(예: Pusan National University Hospital vs Yangsan Hospital)은 별개 기관으로 유지. 이 기준에 따라 규칙 기반 추출기(`institution_dict.py`)를 작성 — Department/Institute/Center 같은 하위 조직 단위는 같은 소속에 대학·병원급 기관이 있으면 잡음으로 버리고, 없을 때만 그 자체를 독립 기관으로 인정한다. 세브란스·아산·삼성 같이 대학명이 병원 브랜드명에 드러나지 않는 경우는 별도 매핑(`KNOWN_BRAND_HOSPITALS`)으로 보강.

실제 소속 원문 149종(atomic 분리 후 138종) 전수 검토로 규칙을 검증·수정했다. 발견된 버그: `University of X Y Z` 형태(예: "Hue University of Medicine and Pharmacy")가 토큰 수 제한 정규식 때문에 잘렸고, `the`/`The` 대소문자 차이로 같은 기관("the Catholic University of Korea")이 둘로 갈라졌으며, 정규식에 실수로 넣은 `$` 앵커 때문에 "Chonnam National University Graduate School"류(University 뒤에 부가 텍스트가 붙는 세그먼트)가 통째로 매칭 실패하는 문제가 있었다 — 모두 수정 후 재검증.

**키워드/펀더 정규화**: 실제 270종 키워드·26종 펀더를 전수 검토해 표기 변형(대소문자·하이픈·단복수: "Menière disease"/"Meniere disease", "Vestibular disease"/"diseases"/"disorder" 등)과 원저널 자체의 오탈자(paper_id=1003 "PLabyrinth"→"Pneumolabyrinth", paper_id=969 "Sudden"→"Sudden hearing loss", 둘 다 논문 제목·동시 등록된 다른 키워드로 원의미 확인)를 구분해서 사전에 반영. 펀더는 2017년 정부부처 개편으로 명칭이 바뀐 "Ministry of Science, ICT and Future Planning"/"Ministry of Science and ICT"/"Korea government (MSIP/MSIT)"를 하나로 통합. 임상적으로 모호한 경우(예: "Migraine" vs "Migraine disorders")는 자동 병합하지 않고 그대로 둠.

**재적재 후 QA-5 재측정 결과**:

| 항목 | 이전(스텁) | 이후(실데이터 기반) |
|---|---|---|
| 기관 | 149종 → 133종 (10.7%) | atomic 138종 → **80종 (42.0%)** |
| 키워드 | 270종 → 270종 (0%) | 270종 → **259종 (4.1%)** |
| 펀더 | 26종 → 26종 (0%) | 26종 → **24종 (7.7%)** |

기관 정규화 결과 다기관 공동연구(한 논문에 2개 이상 기관) 논문이 115편 중 41편(35.7%)으로 집계되어, Pillar 3(§5-1 공동저자·기관 네트워크) 분석에 바로 사용 가능한 상태가 되었다. 국제 공동연구 중 한 소속 문자열에 서로 무관한 기관이 여러 개 나열되는 극히 드문 경우(예: 스페인/호주 다기관 프로그램 1~2건)는 규칙이 첫 번째 대학/병원만 채택하고 나머지를 버리는 한계가 남아 있음을 `institution_dict.py` 모듈 docstring에 명시해 두었다.

### 7-3. 수집 범위 5개년→10개년 확장 (2026-08-10)

Pillar 2가 강조하려던 신흥 키워드(PPPD·전정편두통·AI·VR 등)의 등장 빈도를 실측한 결과, 5개년(115편) 기준 각 0~4회에 불과해 "초기 vs 최근" 트렌드 비교의 근거로 삼기 어렵다는 판단하에 수집 범위를 **vol.15–24 (2016–2025) 10개년**으로 확장하기로 결정(사용자 확정). `implementation_plan.md`의 "확정 사항" 표도 함께 갱신.

**확장 후 재검증 결과**: 10개년 확장 후에도 신흥 키워드 등장 횟수는 거의 그대로였다(PPPD 1→2, AI 1→1, ML 0→0, VR 3→4) — 예상대로 과거 데이터를 더해도 **2021–2025 구간 자체의 표본은 늘지 않기 때문**이다. 대신 논문 모수가 115→249편으로 늘어 Pillar 1·3·4의 통계적 안정성이 개선되었고(다기관 공동연구 41→71편), "과거엔 없던 개념" 정성적 대비의 근거가 되는 기간이 확보되었다.

**확장 과정에서 발견한 버그 3건** (가장 오래된 vol.15(2016) 페이지가 이후 볼륨과 다른 구형 템플릿을 쓰고 있어 드러남):
1. `citation_publication_date` meta가 일부 논문(vol15 no1)은 빈 문자열, 일부(vol15 no2)는 유닉스 타임스탬프 문자열("1465916401")을 그대로 담고 있어 `pub_year`에 10자리 숫자가 그대로 들어가는 버그. `volume = 연도-2001`(vol15=2016, vol24=2025로 실측 검증된 1:1 대응) 폴백과 연도 범위(1990~2035) sanity check를 추가해 수정.
2. 구형 템플릿은 초록이 `<li><dd>` 구조가 아니라 `<ul>` 밖의 `<p>` 태그에 별도로 들어있어 `_parse_abstract`가 `None`을 반환하던 문제. `<p>` 폴백 추가.
3. 구형 템플릿은 저자명이 `<a href=search_result.php>` 링크 없이 평문으로만 존재해 저자 0명으로 파싱되던 문제. `citation_author` meta 태그(순서 보존) 폴백 추가.

**당초 남은 한계**: vol.15의 초반 12편(전체 249편 중 4.8%)은 참고문헌이 정적 HTML이 아니라 페이지 로드 후 JavaScript로 채워지는 구조라, requests 기반 정적 크롤링으로는 원천적으로 수집이 불가능했다(`<ul class="reference"></ul>`가 빈 채로 내려오고, JS가 별도로 채움). §7-4에서 이 문제를 우회 해결했다.

또한 `crawl-articles`를 단독으로 재실행하면 해당 논문의 `paper_funding`을 지우고 텍스트 추출 결과로만 다시 채우기 때문에, 이전에 `enrich-crossref`가 추가한 CrossRef 유래 funder 링크가 사라지는 부작용을 발견했다(`paper_funding` 160→56행으로 감소했다가 재실행으로 복구). `run-all`은 항상 올바른 순서(crawl-articles 다음에 enrich-crossref)로 실행되므로 영향 없으며, `cli.py` 모듈 docstring에 단독 실행 시 주의사항을 명시해 두었다.

### 7-4. vol.15 no.1-2 ↔ vol.25 no.1-2 맞교환 (2026-08-10)

§7-3에서 남긴 "vol.15 구형 템플릿 12편 참고문헌 결측" 한계를, 헤드리스 브라우저 도입 없이 우회 해결했다. 확인해보니:
- 문제의 12편은 정확히 vol.15 **no.1–2**에서만 발생(no.3–4의 15편은 정상 템플릿).
- 마침 vol.25(2026)는 no.1–2까지 10편만 발행되어 있고 no.3–4는 아직 미발행(오늘 2026-08-10 기준, `current.php?vol=25&no=3/4` 응답에 `articleItem` 0건으로 실측 확인) — 원래도 "2026년은 미완결 연도"라 분석 제외 대상이었다.

vol.15 no.1–2(12편, 참고문헌·소속기관 결측)를 DB에서 제거하고 vol.25 no.1–2(10편, 최신 템플릿이라 결측 없음)로 교체 → **범위가 "2016년 하반기~2026년 상반기" 10년 롤링 윈도우로 재확정**되었다(`implementation_plan.md` 확정 사항 표 갱신). 결과: 참고문헌·소속기관 결측 12편 문제 완전 해소, 논문 총량 249→247편(거의 동일), 다기관 공동연구 논문 75편/247편(30.4%).

**트레이드오프**: 2016·2026 두 해는 4호 중 2호만 포함된다. 다만 이는 연도 단위가 아니라 **호(=분기) 단위로 추이를 집계**하면 애초에 문제가 되지 않는다 — 모든 호는 동등한 완결 단위이므로 별도 각주나 예외 처리가 필요 없다. Phase 2 분석은 연도별이 아닌 분기별(호별) 집계를 기본으로 한다(§Phase 2 계획 참고).

**최종 검증**: FK 무결성 오류 0건, 0-author 논문 0건(완전 해소), 0-reference 논문 4건(모두 §7-1에서 이미 확인된 별개 사유의 기존 논문 — Corrigendum 등 원천적으로 참고문헌이 없는 유형).

### 7-5. Phase 2(Pillar 3) 착수 중 발견한 소속기관 파싱 심각한 버그 (2026-08-10)

Pillar 3(다기관 협력 네트워크) 구현·검증 과정에서 표본 대조 중 `paper_author_institutions`가 **0건인 논문이 132편/247편(53%)** 이나 됨을 발견했다 — 지금까지의 모든 QA(§7-1~7-4)가 "논문이 크롤링됐는지"에 집중했고 소속기관 데이터의 완전성을 별도로 대조하지 않아 그동안 놓치고 있었다.

**원인**: `<p class="ai_aff">` 소속 항목에 `<sup>번호</sup>`가 붙는 것은 저자가 2명 이상이고 서로 다른 소속일 때뿐이다. **저자 전원이 같은 소속 하나뿐인 논문은 사이트가 번호를 아예 생략**한다 — 저자 쪽은 `<sup></sup>`(빈 태그), 소속 쪽도 번호 없이 `<p class="ai_aff">텍스트</p>`이거나 드물게 `<sup>a</sup>`(문자) 또는 개행이 섞인 `<sup>\n1</sup>` 같은 변형도 있었다. 기존 코드는 번호가 없으면(`idx`가 falsy) 그 소속을 통째로 버리고 있었다 — 단일저자·단일소속 논문(이 저널에서 압도적으로 흔한 패턴)이 정확히 여기 해당해 과반이 누락된 것이다.

**수정**: 저자의 소속 인덱스가 비어 있는데 그 논문에 소속 항목이 정확히 1개뿐이면, 그 소속 자체의 인덱스 표기(숫자/문자/부재)와 무관하게 유일한 소속으로 연결하도록 `article_parser.py`를 고쳤다. 전체 재적재 후 0-소속 논문이 132편 → 1편(paper_id=900, §7-1에서 이미 확인된 원본 페이지 자체 결측)으로 해소됐다.

**부수 효과**: 소속 데이터가 대량으로 새로 채워지면서 `institution_dict.py`/`department_dict.py`가 미처 못 봤던 표기 변형이 다수 드러나 함께 수정했다 — 로마자 표기 신/구(Chonbuk/Jeonbuk, Gacheon/Gachon), 띄어쓰기(KyungHee/Kyung Hee), 어순(Daegu Catholic/Catholic University of Daegu), 병원명 중복 조합(Nowon Eulji 3가지 변형), 이비인후과 계열 오탈자("Otorhinolayngology")·"&" 표기. 흥미롭게도 "Myongji Hospital"이 소속 대학이 "Seonam University"(~2018년 이전)에서 "Hanyang University"(2019년 이후)로 바뀌어 나타난 것은 버그가 아니라 실제 그 병원의 대학 제휴가 변경된 역사적 사실로 확인되어 그대로 두 개 기관으로 유지했다.

**교훈**: 데이터 파이프라인 QA는 "수집됐는가"뿐 아니라 "수집된 값이 얼마나 비어 있는가"(null/0건 비율)를 반드시 별도로 검사해야 한다 — 이번 버그는 논문·저자·키워드·참고문헌 수는 모두 정상으로 보였기 때문에 §7의 기존 QA를 다 통과하고도 Pillar 3를 실제로 계산해보고 나서야 드러났다.

### 7-6. Pillar 3 전공과 네트워크 차트 — 라벨 겹침 발견·수정 (2026-08-11)

Phase 2 산출물을 실제로 열어 육안 확인(`dataviz` 스킬 7단계)하는 과정에서, `pillar3_department_network.png`의 전반부(2016 Q3–2021 Q1) 패널이 서로 떨어진 두 개의 연결 컴포넌트(10개 전공과 트리 + 3개 전공과 클리크)로 이루어져 있었는데, 라벨이 심하게 겹쳐 읽을 수 없었고 "Emergency Medicine" 라벨은 좌측 축 경계에서 잘렸다.

**원인**: `nx.spring_layout`을 그래프 전체(떨어진 두 컴포넌트 포함)에 한 번에 돌리면, 최종 좌표가 하나의 박스로 재정규화된다 — 컴포넌트끼리 서로 밀어내며 멀어질수록 그 정규화 박스가 커지고, 그 안에서 조밀한 컴포넌트의 내부 상대 간격은 반대로 눌린다. 반면 노드 마커 크기는 포인트(물리) 단위로 고정돼 있어, 눌린 내부 간격에 비해 마커가 상대적으로 커져 겹친다. `scale` 파라미터를 조정해도 좌표 전체가 균일하게 늘어날 뿐 이 비율은 바뀌지 않아 효과가 없었다(직접 확인).

**수정**: `_layout_by_component()`를 새로 작성해 컴포넌트별로 독립적으로 `spring_layout`을 돌려(각자 좌표 박스를 온전히 사용) 겹치지 않도록 가로로 이어 붙였다. 추가로 (1) 허브-리프 크기 격차(74회 vs 1회 출현)를 sqrt 스케일로 압축해 허브가 화면을 지배하지 않게 하고, (2) `ax.margins(0.18)` + 라벨 `clip_on=False`로 축 경계 라벨 잘림을 없앴다.

### 7-7. 키워드 사전 정비 — 원저널 사이트 자체의 메타데이터 오류 발견 (2026-08-11)

`analysis/output/keyword_dictionary.md`(키워드 사전 문서)를 만들기 위해 10개년 저자 키워드 494종 전수를 재검토하다가 두 가지를 확인했다.

1. **표기 변형 미병합**: `keyword_dict.py`가 vol.20–24(115편) 시절에 만들어진 사전이라, 이후 10개년 확장(247편)으로 새로 들어온 표기 변형(발음기호·아포스트로피 변형 "Méniéreʼs disease" 등, 단복수 "Caloric test/tests", 어순 "Pursuit smooth"/"Smooth pursuit" 등 약 15쌍)이 그대로 별개 키워드로 남아 있었다. 개별 유니코드 변형을 일일이 나열하는 대신 발음기호 제거 + 아포스트로피 표준화(`_fold()`)로 접어서 비교하도록 정규화 로직을 다시 짰다. 이 병합으로 Pillar 2 "전통 3대 질환" 버킷이 64편→68편, "디지털헬스/AI" 버킷이 7편→8편으로 늘었다(둘 다 실제로 더 정확한 값 — synthesis.md·impact_by_theme.png 재생성해 반영).
2. **원저널 사이트 자체의 데이터 오류**: paper_id=894의 키워드 목록에 "Keywords"라는 항목이 있어 원문 HTML을 직접 열어 대조했더니, 크롤러 버그가 아니라 사이트 자체가 `<a term=Keywords>Keywords</a>`를 실제로 그렇게 갖고 있었다(라벨 텍스트가 키워드 항목으로 잘못 등록된 사이트 측 실수). 집계 시에만 제외(`is_junk_keyword()`)하고 DB 원본은 그대로 두었다.

추가로 "Age", "Head", "Injury", "Risk" 등 12종의 저정보 단독 일반어도 크롤러가 쪼갠 게 아니라 사이트가 실제로 그렇게 개별 등록해 둔 것임을 원문 HTML 대조로 확인했다(예: paper_id=827 "Head"·"Injury"가 각각 독립된 `<a>` 태그) — 병합·삭제하지 않고 "일반어(저정보)" 카테고리로 분리 표시했다.

### 7-8. 키워드 분류 방법 3원 확장 — Louvain 커뮤니티 탐지 + MeSH 앵커링 (2026-08-11)

사용자가 `keyword_dictionary.md`의 수작업 10카테고리 분류를 검토하고, "동의어/상하위 개념이 쪼개져 빈도를 잠식한다"(neuritis/neuronitis 계열 등), "카테고리가 상호배타적·위계적이지 않다", "동시출현 관계 정보를 버린다"는 세 가지 구체적 문제를 지적했다. 이에 두 방향을 병행 착수했다.

- **`analysis/keyword_landscape.py`**: 탑다운으로 버킷을 미리 정하지 않고 데이터가 스스로 군집을 드러내게 하는 방향. 전체 10년 키워드 동시출현 그래프(등장 2회 이상, 120노드)에 `networkx` 내장 Louvain 커뮤니티 탐지를 적용해 8개 군집을 찾고, 같은 레이아웃으로 "커뮤니티" 차트와 CiteSpace 방식 "시간 오버레이"(평균 출현 연도 색상화) 차트 두 장을 나란히 만들었다. 부산물로 Zipf 순위-빈도 로그-로그 플롯도 생성 — 대부분 키워드가 1~2회뿐인 게 "우연한 희소성"이 아니라 학술 키워드 분포의 보편적 멱법칙 패턴임을 보여준다.
- **`analysis/mesh_mapping.py` + `mesh_summary.py`**: PubMed E-utils(esearch/esummary, db=mesh, 키 없이 무료·초당 3회 제한)로 476개 키워드를 국제 표준 온톨로지(MeSH)에 대조. `term[MeSH Terms]`로 필드를 강제해 진짜 MeSH 용어와 일치하는 경우만 확정 매칭으로 인정했고(자동 텍스트 매칭의 오탐 방지), 335/476개(70.4%) 매칭됐다. 결과를 `analysis/output/mesh_cache.json`에 캐싱해 재실행 시 네트워크 재호출을 피한다.

**세 방법(수작업/Louvain/MeSH)이 서로를 검증하기도, 어긋나기도 했다** — 자세한 대조는 `analysis/output/keyword_taxonomy_comparison.md` 참고. 핵심만 요약하면:
- MeSH가 "Vestibular neuritis/neuronitis/Acute peripheral vestibulopathy" 4종을 전부 같은 표준 용어로 묶어, 수작업 정규화 때 "임상적으로 모호해 병합 보류"했던 판단을 독립적으로 재확인해 줬다.
- MeSH의 한정어(Qualifier, Y분류) 매칭이 수작업 "일반어(저정보)"/"연구방법론" 카테고리와 상당 부분 겹쳐, 완전히 다른 두 방법이 같은 결론에 도달했다.
- 반면 Louvain은 "전통 3대 질환"(BPPV·메니에르병·전정신경염)을 하나의 군집이 아니라 서로 다른 3개 커뮤니티로 흩어 놓았다 — "같은 질환 분류"와 "같은 연구 맥락에서 공동 언급되는 키워드"가 다른 축임을 보여준다. MeSH도 "Dizziness"를 "Vertigo"의 하위 용어로 취급하는데, 이 저널은 둘을 뚜렷이 구분해 쓴다(각각 최다빈출 키워드) — 국제 표준을 기계적으로 따르면 안 되는 사례로 문서에 명시했다.

**후속 정량 검증(`analysis/keyword_taxonomy_stats.py`, 2026-08-11)**: 사용자가 "Louvain 결과가 seed에 따라 불안정할 수 있다"고 지적해, seed 0~29 30회 반복 후 파티션 간 평균 Adjusted Rand Index(안정성 점수) 0.577을 확인했다 — 중간 수준 재현성. 다만 "전통 3대 질환이 흩어진다"는 핵심 발견 자체는 30회 중 평균 7.8%만 같은 군집에 묶여 시드와 무관하게 안정적으로 재현됨을 확인했다(디지털헬스/AI 버킷은 48.9%로 대조적). 세 분류 체계 간 Adjusted Rand Index/Normalized Mutual Information도 계산했는데, 수작업-MeSH는 예상보다 높게 일치했고(ARI 0.612 — 둘 다 결국 "개념 종류"라는 같은 축을 측정하기 때문), Louvain은 수작업·MeSH 양쪽과 거의 무관했다(ARI 0.04 안팎) — "Louvain은 다른 축을 측정한다"는 정성적 관찰이 숫자로도 확인됐다. sklearn(이미 설치돼 있었음)만으로 계산 가능해 새 의존성 추가 없이 끝났다.

**Leiden 재검증 + Sankey(2026-08-11)**: 사용자가 Louvain 대신 Leiden(known resolution-limit·안정성 약점을 보완하도록 설계된 알고리즘) 재검증과, 세 분류 체계를 한 그림에 담는 Sankey 다이어그램을 요청했다. `python-igraph`/`leidenalg`/`plotly`/`kaleido`를 새로 설치했고(Windows에서 프리빌드 휠로 문제없이 설치됨), 30회 다중시드로 재검증한 결과 Leiden이 Louvain보다 더 안정적이었다(파티션 간 평균 ARI 0.637 vs 0.577). 핵심 발견도 Leiden에서 더 뚜렷하게 재현됐다 — "전통 3대 질환" co-clustering 비율이 Louvain 7.8%에서 Leiden 1.7%로 더 낮아졌다. 이후 `keyword_landscape.py`의 커뮤니티 탐지 기본값을 Louvain에서 Leiden으로 교체하고 관련 차트를 재생성했다. `analysis/keyword_sankey.py`로 96개 키워드(세 체계 모두에 라벨이 있는 것)를 "수작업 카테고리→MeSH 브랜치→Leiden 커뮤니티" 3단 흐름으로 그렸다 — ARI 수치가 예측한 대로, 1→2단은 리본이 정돈되고 2→3단은 심하게 교차하는 패턴이 시각적으로 그대로 드러났다.

**"전통 vs 신흥" 버킷 경계를 질환 명명 연도로 재검증(2026-08-11)**: 사용자가 `TRADITIONAL`/`EMERGING` 버킷 구성(임상적 판단으로만 정했던 것)을 Bárány Society ICVD 표준화 연도로 객관화하자고 제안했다. 직접 웹 검색으로 확인해보니 ICVD 문서 연도를 그대로 경계 기준으로 쓰면 모순이 생겼다 — Vestibular migraine(2012)이 BPPV·Meniere(2015)보다 이르고, "ICVD 문서가 아직 없다"고 가정했던 Vestibular neuritis는 실제로는 2022년 문서(가장 최근!)가 있어서, ICVD 연도 기준으로는 지금 버킷 구성이 오히려 뒤집힌다. 근본 원인은 ICVD 프로젝트 자체가 2007년 시작된 최근 사업이라 오래된 질환도 표준화는 이제야 됐기 때문. 대안으로 "각 질환이 독자 질환·증후군으로 처음 명명된 연도"를 조사(Meniere 1874 Charcot / 전정신경염 1909~1952 3단계 / BPPV 1952 / 양측전정병증 1989 Baloh / 전정발작증 1994 Brandt·Dieterich / 전정편두통 1999 Dieterich·Brandt / PPPD 2014~2017)했더니, 전통 3종(1874~1952)과 신흥 쪽(1989년 이후) 사이에 정확히 40년의 공백이 갈려 훨씬 깨끗한 경계가 나왔다. "표준화 지연"(명명 연도 vs ICVD 연도) 계산에서 사용자가 초기에 어림잡은 "전정신경염 133년 차이"는 재계산 결과 부정확해서 바로잡았다 — 실제 최대 지연은 **메니에르병 141년**(1874 명명 → 2015 ICVD)이었다. Central vertigo는 단일 질환이 아니라 해부학적 위치 기준 상위 범주라 이 축에서 제외하고 별도 각주 처리했다(대체 근거로 무관한 개념을 끌어오지 않음). 전체 근거는 `analysis/output/keyword_taxonomy/bucket_boundary_rationale.md`에, 버킷 자체(코드)는 바꾸지 않고 `pillar2_keywords.py` 주석에 근거 문서 링크만 추가했다.

**`analysis/output/` 폴더 구조 정리(2026-08-11)**: Pillar 1~4·영향력 분석·키워드 사전/3원 대조 산출물 28개가 하위 폴더 없이 한 디렉터리에 뒤섞여 있어(사용자 지적), `pillar1/`·`pillar2/`·`pillar3/`·`pillar4/`·`impact/`·`keyword_taxonomy/` 서브폴더로 재편했다(`synthesis.md`는 전체를 종합하는 문서라 최상위에 유지). `analysis/viz.py`에 `output_path(subdir, filename)` 헬퍼와 `save_fig(..., subdir=)` 파라미터를 추가해 앞으로도 서브폴더 지정만으로 정리된 상태를 유지하도록 했다. 각 스크립트의 하드코딩된 `Path("analysis/output/xxx.txt")`도 서브폴더 경로로 맞춰 고쳤고, 전체 스크립트를 재실행해 새 경로에서 문제없이 재생성됨을 확인했다. `analysis/output/README.md`에 폴더별 안내를 추가했다.

**Pillar 2를 수작업/MeSH/Leiden 3축으로 재검증(2026-08-11)**: 사용자가 Pillar 2의 "전통 감소·신흥 증가" 서사를 세 분류법 각각으로 다시 그려보자고 요청. MeSH 축을 위해 `mesh_mapping.py`에 `ds_yearintroduced`(MeSH 시소러스 등재연도) 필드를 추가하고, 이미 캐싱된 uid로 esummary만 재조회(esearch 재실행 불필요)해 335건 중 244건을 백필했다 — 흥미로운 실측: PPPD·Vestibular migraine은 임상적으로는 각각 2017·1999년에 정립됐지만 **MeSH 정식 표목 등재는 올해(2026년)**였다. C09/C10 브랜치 전체로 넓혀 독립적인 MeSH 기반 집합을 만들어보려 했으나, 종양성 질환(Acoustic neuroma 등)이 섞이며 신호가 흐려져 폐기 — 결국 MeSH 축은 기존 6개 질환과 동일한 경계로 수렴해(수작업=MeSH, 이미 `bucket_boundary_rationale.md`에서 확인된 사실) 별도 차트 없이 기존 Pillar 2 차트가 두 축을 대표하는 것으로 정리했다. Leiden 축은 이분법이 안 맞는다는 기존 결론(ARI 0.04)에 따라 억지로 나누지 않고, `keyword_landscape.py`에 `chart_community_temporal_trend()`를 추가해 8개 커뮤니티 각각의 분기별 비중 추이(4분기 이동평균, 논문의 중복 소속 허용)를 그렸다 — 커뮤니티 #0(급성질환+청력손실)이 2020~2021년 급등 후 급락, 커뮤니티 #4(전정기능검사)가 2025~2026년 급등하는 등 "전통 감소·신흥 증가"보다 훨씬 역동적인 그림이 나왔다. 종합은 `analysis/output/keyword_taxonomy/pillar2_three_axis_comparison.md`에 정리했다.

**분기별 추이 차트에 표본수(N) 서브패널 추가(2026-08-11)**: 사용자가 "비중(%)만 보여주면 그 분기 표본이 몇 편인지 모른다"고 지적. 비중만 있는 분기별 추이 차트 전체(`pillar1_loe_trend`·`pillar1_review_share`·`pillar2_traditional_share`·`pillar3_multi_center_trend`·`pillar4_citation_age_trend`·`pillar4_recent_citation_share`·`keyword_landscape_community_trend`, 총 7개)에 x축을 공유하는 N 막대 서브패널을 아래에 추가했다 — 예: `pillar1_review_share`에서 최근 "57%"로 보이던 분기가 실제로는 6~7편 중 3~4편이라는 걸 바로 확인 가능. 누적 카운트 차트(`pillar2_emerging_cumulative`, y축 자체가 이미 N)와 네트워크 차트는 해당 없어 그대로 뒀다.

---

## 8. Open Questions — 전체 결정 완료

1. ~~학회 사무국에 수집 목적을 사전 고지할지 여부~~ → **결정**: 별도 고지 없이 진행, User-Agent에 연락처 명시로 대체 (§3-1)
2. ~~PubMed API key 발급 여부~~ → **결정**: 불필요. 논문 ~100편 규모로 요청량이 적어 무인증 3 req/s로 충분 (§1 Track C)
3. ~~`role`(교신저자 등) 구분 여부~~ → **결정**: 구분하지 않음. 저자 전원을 균등하게 취급하고 `author_order`(1=제1저자)만 사용. 교신저자 표기 텍스트 패턴 추론 로직 불필요 (§2 `paper_authors`)
4. ~~SQLite vs PostgreSQL~~ → **결정**: SQLite로 확정
5. ~~개별 저자·기관명 노출 수준~~ → **결정**: 메인 분석(4대 Pillar + 서지분석 확장)은 전공과·기관 유형 등 **집계/익명 수준**으로만 제시하고, 특정 저자명·기관명을 직접 노출하는 내용(예: 최다 기여 기관/저자 랭킹)은 **부록(Appendix)** 성격의 부가 콘텐츠로만 다룸 (§5-1 참고)
