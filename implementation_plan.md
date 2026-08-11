# RVS 학술지 10개년(2016 H2–2026 H1) 서지 분석 포스터 — 통합 실행 계획서

> **프로젝트 목표**: Research in Vestibular Science(RVS) 최근 10년간(vol.15 no.3–vol.25 no.2) 수록 논문을 체계적으로 분석하여, 학술지의 질적 성장 궤적·연구 트렌드 변화·국제 동기화 수준을 정량적으로 입증하고, 편집위원회를 위한 전략적 제언을 포함하는 학술대회 포스터를 완성한다.

---

## 확정 사항 (사용자 피드백 반영)

| 항목 | 결정 |
|------|------|
| **분석 범위** | ~~vol.20–24 (2021~2025) 5개년~~ → ~~vol.15–24 (2016~2025) 10개년~~ → **vol.15 no.3–4 + vol.16–24(전체) + vol.25 no.1–2, 즉 2016년 하반기~2026년 상반기 10년 롤링 윈도우로 최종 확정(2026-08-10)**. 확정 사유는 아래 참고 |
| **Pillar 3 분석 깊이** | 저자 소속·전공 정보 **전수 조사** |
| **영향력 지표 수집** | e-rvs.org에서 **View 수 / Download 수 / CrossRef 피인용 수** 직접 수집 |

> [!NOTE]
> **5개년→10개년 확장 배경**: 실제 수집(paper_extractor) 후 QA 결과, Pillar 2가 강조하려던 신흥 키워드(PPPD·전정편두통·AI·VR 등)가 5개년(115편) 기준 각 0~4회밖에 등장하지 않아 트렌드 주장의 근거가 되기 어려웠다. 10개년으로 확장해도 **2021–2025 구간 자체의 등장 횟수는 그대로**(과거 데이터를 더한다고 최근 구간 표본이 늘지 않음)이므로 근본적인 희소성 문제는 남아있다 — 대신 논문 모수가 249편으로 늘어 Pillar 1(LOE)·Pillar 3(다기관)·Pillar 4(Citation Age) 등 다른 축의 통계적 안정성이 개선되고, "과거엔 없던 개념이 최근 등장"이라는 정성적 대비가 뚜렷해지는 효과가 있다.
>
> **vol.15↔vol.25 맞교환 배경**: 가장 오래된 vol.15(2016) no.1–2(12편)는 사이트의 구형 페이지 템플릿을 사용해 참고문헌이 JavaScript로 사후 로딩되는 구조라 정적 크롤링으로 수집 불가능했다. 마침 vol.25(2026)는 no.1–2(10편)까지만 발행되어 있어(no.3–4는 미발행), 이 둘을 맞바꿔 "2016년 하반기~2026년 상반기"의 10년 롤링 윈도우로 최종 확정 — 데이터 결측(참고문헌·소속기관 12편 전량)을 해소하면서 논문 총량(247편)은 거의 그대로 유지했다. 2016·2026 두 해는 4호 중 2호만 포함되지만, Phase 2 추이 분석을 연도 단위가 아닌 분기(호) 단위로 집계하므로 별도 처리가 필요 없다. 상세 경과는 `paper_extractor/crawling_pipeline_plan.md` §7 참고.

---

## 1. 원시 데이터 현황 및 수집 전략

### 1-1. 데이터 소스 현황

#### 1차 소스: e-rvs.org 웹사이트 (구조화 데이터)

e-rvs.org에서 **이미 구조화된 형태로** 제공하는 데이터:

| 데이터 항목 | 제공 페이지 | 구조화 수준 |
|---|---|---|
| 논문 제목 | `current.php`, `view.php` | ✅ 완전 구조화 |
| 저자 목록 + ORCID | `current.php` 필터, `view.php` | ✅ 완전 구조화 |
| 저자 소속·전공과 | `view.php` 개별 논문 | ✅ 완전 구조화 |
| Article Category | `current.php` 필터 (Review/Original/Case Report 등) | ✅ 완전 구조화 |
| Keywords | `current.php` 필터, `view.php` | ✅ 완전 구조화 |
| DOI | 각 논문별 링크 | ✅ 완전 구조화 |
| Abstract | `view.php` | ✅ 전문 제공 |
| **View 수** | `current.php`, `view.php` | ✅ **웹에서만 가능** |
| **Download 수** | `current.php`, `view.php` | ✅ **웹에서만 가능** |
| **CrossRef 피인용 수** | `view.php` | ✅ **웹에서만 가능** |
| Funding 정보 | `current.php` 필터, `view.php` | ✅ 완전 구조화 |
| 참고문헌 리스트 | `view.php` (저자·연도·저널·DOI 분리) | ✅ 완전 구조화 |

> [!IMPORTANT]
> **핵심 발견**: e-rvs.org `view.php` 페이지에서 참고문헌이 저자·연도·저널명·DOI까지 모두 구조화된 HTML로 제공됩니다. PDF에서 참고문헌을 파싱하는 것보다 **정확도가 훨씬 높고** 작업량이 크게 줄어듭니다.

#### 2차 소스: PDF 파일 (보조 활용)

| 볼륨 | 연도 | 파일 형태 | 비고 |
|------|------|-----------|------|
| vol20 | 2021 | 개별 논문 PDF (27편) | `rvs-20-{호}-{시작쪽}.pdf` |
| vol21 | 2022 | 개별 논문 PDF (21편) | `rvs-21-{호}-{시작쪽}.pdf` |
| vol22 | 2023 | 개별 논문 PDF (22편) | `rvs-22-{호}-{시작쪽}.pdf` |
| vol23 | 2024 | 호별 통합 PDF (4개) | `rvs_v23n{호}_full.pdf` |
| vol24 | 2025 | 호별 통합 PDF (4개) | `rvs_v24n{호}_full.pdf` |

> [!NOTE]
> 웹 크롤링으로 대부분의 데이터를 확보하므로, vol23~24 통합 PDF 분리 작업은 **불필요**합니다. PDF는 초록 내 연구 설계 키워드 세분화(Prospective/Retrospective 구분) 또는 Sample Size 추출 등 보조 목적으로만 활용합니다.

### 1-2. 웹 크롤링 우선 데이터 수집 파이프라인

데이터 수집을 **웹 크롤링**(Track A, 주축)과 **PDF 텍스트 추출**(Track B, 보조) 두 경로로 구성합니다.

```
[Track A: e-rvs.org 웹 크롤링] ← 1순위 (주축)
  Step 1. Issue 페이지 수집 (40개 페이지)
    URL: https://www.e-rvs.org/articles/current.php?vol={15~24}&no={1~4}
    수집 항목:
      ├── 논문 목록 (제목, DOI, view.php number)
      ├── Article Category (Review / Original / Case Report 등)
      ├── View 수 / Download 수
      ├── 저자 목록 + ORCID
      ├── Keywords 목록
      └── Funding 정보
       ↓
  Step 2. 논문 상세 페이지 수집 (약 250편 × view.php)
    URL: https://www.e-rvs.org/journal/view.php?number={id}
    수집 항목:
      ├── Abstract 전문
      ├── 저자 소속 기관·전공과 (상세)
      ├── 참고문헌 전체 목록 (저자, 연도, 저널명, DOI)
      ├── CrossRef 피인용 수
      └── Funding 상세
       ↓
  Step 3. 보조 페이지 수집 (선택)
    ├── category.php → Article Category 전체 집계
    ├── author_index.php → 저자 인덱스
    ├── mostcited.php → 최다 피인용 논문
    └── metrics.php → 학술지 전체 메트릭스

[Track B: PDF 텍스트 추출] ← 2순위 (보조)
  대상: 웹에서 확보 불가한 데이터만 선별 추출
    ├── 초록 내 연구 설계 키워드 (retrospective, prospective, randomized 등)
    │   → Original Article 내부 세분화 (Pillar 1 2차 분류)
    └── 본문 내 대상자 수(Sample Size) 추출 (선택적 보조 지표)

[통합] → Track A 데이터를 기반으로 DOI 키 정제 → Track B 보조 데이터 병합
       → 최종 정제 데이터베이스 (CSV/JSON)
```

> [!TIP]
> **웹 크롤링 우선 전략의 장점**:
> 1. vol23~24 통합 PDF 분리 작업이 **완전히 불필요** → 작업량 대폭 감소
> 2. Article Category, Keywords, 참고문헌이 **사전 구조화** → 파싱 오류 최소화
> 3. View/Download/CrossRef 수는 **웹에서만 수집 가능** → 영향력 분석의 유일한 소스
> 4. 참고문헌의 연도·저널·DOI가 HTML로 분리 → Pillar 4(Citation Age) 정확도 극대화

**기술 스택**:

| 용도 | 도구 | 우선순위 |
|------|------|----------|
| 웹 크롤링 (주축) | Python: `requests` + `BeautifulSoup4` | 1순위 |
| 텍스트 파싱/정규화 | Python: `re`, `pandas` | 1순위 |
| 데이터 통합·정제 | Python: `pandas` merge/join | 1순위 |
| PDF 텍스트 추출 (보조) | Python: `PyMuPDF`(`fitz`) 또는 `pdfplumber` | 2순위 |

---

## 2. 분석 체계 — 4대 척도(Four Pillars) + 영향력 분석

전체 분석은 "RVS 학술지의 질적 성장을 다면적으로 입증"한다는 하나의 서사(Narrative) 아래, 4개의 상호 보완적 축 + 영향력 지표 분석으로 구성합니다.

---

### Pillar 1. 연구의 질적 성장 — 증거 수준(Level of Evidence) 진화

**측정 대상**: 연구 방법론의 고도화 추이

| 분류 | 연구 디자인 예시 | LOE 등급 |
|------|-----------------|----------|
| Tier 1 (높음) | RCT, Systematic Review, Meta-analysis | I–II |
| Tier 2 (중간) | Prospective Cohort, Retrospective Cohort, Cross-sectional | III |
| Tier 3 (낮음) | Case Series, Case Report, Letter/Editorial | IV–V |

**분석 방법**:
1. **1차 분류 (웹 크롤링)**: e-rvs.org `current.php` Article Category 필터에서 직접 수집 → Review Article / Original Article / Case Report / Brief Communication / Video Report / Letter 등 **자동 분류 완료**
2. **2차 세분화 (웹 Abstract + PDF 보조)**: `view.php`에서 수집한 Abstract 내 연구 설계 키워드(`"retrospective"`, `"prospective"`, `"randomized"`, `"cohort"`, `"systematic review"`, `"meta-analysis"`) 규칙 기반 분류 → Original Article 내부의 Prospective/Retrospective 구분
3. **보조 지표**: 평균 대상자 수(Sample Size) 추출 가능 시 연도별 추이 병행 (PDF 본문에서 선별 추출)

**산출물**: 연도별 Article Category 비율 변화 **누적 막대 그래프(Stacked Bar Chart)**

**핵심 메시지**: *"RVS는 증례 공유의 장을 넘어, 근거 기반 의학(EBM) 창출의 허브로 진화하고 있다."*

---

### Pillar 2. 연구 주제의 진화 — 질환 스펙트럼 및 신기술 접목 추이

**측정 대상**: 임상 관심사의 이동과 기술 융합 현황

**분석 방법**:
1. **질환 키워드 트래킹**: 전통 3대 질환(BPPV, Meniere's disease, Vestibular neuritis)과 신흥 질환(PPPD, Vestibular migraine, Central vertigo, Bilateral vestibulopathy) 키워드의 연도별 출현 빈도
2. **디지털 헬스/AI 키워드 트래킹**: `Machine Learning`, `Deep Learning`, `AI`, `Artificial intelligence`, `VR`, `Virtual reality`, `DTx`, `Wearable`, `Mobile App`, `Nystagmus analysis`, `Big data` 등의 출현 시점 및 빈도
3. **키워드 동시 출현(Co-occurrence) 네트워크 분석**: 한 논문 내 키워드 쌍의 동시 등장 빈도 → 초기(2021~2022)와 최근(2024~2025) 네트워크 병렬 비교

> [!NOTE]
> e-rvs.org Most read 페이지에서 확인된 주요 키워드 분포:
> - 상위: Vertigo(9), Dizziness(8), Vestibular system(5), Menière disease(4), Vestibular diseases(4)
> - 주목: Virtual reality(3), Artificial intelligence(1), Big data(1) — 신기술 키워드 진입 확인

**산출물**:
- 주요 키워드 연도별 빈도 **히트맵(Heatmap)** 또는 **꺾은선 추세 그래프**
- 시기별 키워드 **Co-occurrence 네트워크 그래프** (2장 병렬: 초기 vs 최근)

**핵심 메시지**: *"전통적 전정질환 중심에서 PPPD·전정편두통 등 신흥 질환과 AI/디지털 헬스케어 융합 연구로 패러다임이 전환되고 있다."*

---

### Pillar 3. 학제 간 융합 확장 — 다학제 협력 네트워크 (전수 조사)

**측정 대상**: 연구 주체의 다양화 및 융합 정도

**분석 방법** (전수 조사):
1. 전체 논문의 저자 소속 기관 및 전공과 추출 → 기관/과별 분류
2. **정규화 사전(Normalization Dictionary)** 구축:
   - 기관명 통일 (예: "서울대학교병원" = "Seoul National University Hospital" = "SNUH")
   - 과명 통일 (예: "이비인후-두경부외과" = "이비인후과" = "Otorhinolaryngology")
3. 다기관 공동연구(Multi-center) 비중의 연도별 변화
4. 학제 간 공저 비율 추적:
   - 이비인후과–신경과 공저
   - 의학–공학/IT 융합 공저
   - 기초의학–임상의학 공저
5. 공저자 네트워크(Co-authorship Network) 시각화

**산출물**:
- 다기관 연구 비율 변화 **막대 그래프**
- 학제 간 공저 **네트워크 노드 그래프** (중심: 이비인후과/신경과, 주변: 기초의학·공학·재활의학 등)

**핵심 메시지**: *"RVS는 단일 과를 넘어, 다학제 융합 연구의 허브로 자리매김하고 있다."*

---

### Pillar 4. 국제 트렌드 동기화 — 참고문헌 최신성 분석

**측정 대상**: 글로벌 연구 흐름과의 실시간 호흡 정도

**분석 방법**:
1. `view.php`에서 수집한 **구조화된 참고문헌 리스트**에서 출판 연도를 직접 추출 (HTML에서 저자·연도·저널·DOI가 이미 분리되어 있으므로 정확도가 높음)
2. `참고문헌 연식(Citation Age)` = 해당 논문 출판 연도 − 참고문헌 출판 연도
3. 연도별 **평균 참고문헌 연식** 및 **최근 3년 이내 문헌 인용 비율** 추적
4. 참고문헌 인용 반감기(Cited Half-life) 산출

**산출물**: 연도별 평균 Citation Age 추이 **꺾은선 그래프** + 최신 문헌 비율 **보조 축**

**핵심 메시지**: *"RVS 연구진이 인용하는 문헌의 평균 연식이 단축되고 있어, 국내 연구가 글로벌 최신 동향과 지연 없이 동기화되고 있음을 입증한다."*

---

### 영향력 분석 — View·Download·Citation 성과 지표

**데이터 소스**: https://www.e-rvs.org/articles/current.php?vol={vol}&no={no}

각 논문별로 수집 가능한 지표:

| 지표 | 설명 | 활용 |
|------|------|------|
| **View 수** | 논문 페이지 조회 수 | 독자 관심도의 직접적 척도 |
| **Download 수** | PDF 다운로드 수 | 실질적 활용도 측정 |
| **CrossRef 피인용 수** | CrossRef 기반 타 논문 인용 횟수 | 학술적 영향력 측정 |

**분석 방법**:
1. 논문 유형(Article Category)별 평균 View / Download / CrossRef 비교
2. 키워드(토픽)별 평균 영향력 지표 산출 → **"가장 많이 출판된 주제 vs 가장 영향력 있는 주제"** 대비
3. View-to-Citation 전환율 분석 → 어떤 유형의 논문이 조회에서 인용으로 전환되는 비율이 높은지

**산출물**: Article Category별 / 토픽별 영향력 지표 **버블 차트(Bubble Chart)** 또는 **산점도(Scatter Plot)**

**핵심 메시지**: *"가장 많이 출판된 주제는 A이지만, 실제 학술 영향력(피인용·다운로드)이 가장 높은 주제는 B다 — 여기에 전략적 투자가 필요하다."*

---

## 3. 종합 제언 — 편집위원회를 위한 전략적 인사이트

4대 Pillar + 영향력 분석 결과를 종합하여 **3대 실행 제언(Actionable Recommendations)** 도출:

| # | 제언 항목 | 근거 | 예시 |
|---|----------|------|------|
| 1 | **High-Impact Topic 집중 육성** | P1+P2+영향력 | View/Citation이 높은 토픽(예: AI 기반 전정재활 원저) → 기획 종설/Special Issue 기획 |
| 2 | **Research Gap 기반 투고 유도** | P2(키워드 네트워크) | 키워드 네트워크의 고립 노드 = 아직 융합되지 않은 미개척 영역 → Invited Review 위촉 |
| 3 | **국제화 로드맵** | P3+P4 | Scopus/PubMed 등재 요건 충족을 위한 다기관·국제 공동 연구 장려 정책 |

> [!TIP]
> 포스터에서 이 제언 파트는 **별도 강조 박스(Callout Box)**로 시각적 차별화하여 배치합니다. 심사위원(대부분 학회 임원진)이 가장 실질적 가치를 느끼는 구간입니다.

---

## 4. 포스터 레이아웃 설계

```
┌─────────────────────────────────────────────────────────────┐
│  [Title Bar]                                                │
│  Research Trends in Vestibular Science (RVS) 2021–2025:     │
│  A Bibliometric Analysis and Strategic Outlook               │
│  ── One-Line Key Takeaway ──────────────────────────────    │
│  "From Case Reports to Evidence-Based Convergence"          │
├────────────────────┬────────────────────────────────────────┤
│                    │                                        │
│  Introduction      │   ┌──────────────┬──────────────┐     │
│  ─────────────     │   │  Pillar 1    │  Pillar 2    │     │
│  • 배경 & 목적     │   │  LOE 진화    │  주제 트렌드 │     │
│  • 방법론 요약     │   │  [누적 막대] │  [히트맵]    │     │
│  • 데이터셋 개요   │   │              │  [네트워크]  │     │
│  (콤팩트하게)      │   ├──────────────┼──────────────┤     │
│                    │   │  Pillar 3    │  Pillar 4    │     │
│                    │   │  융합 네트워크│  국제 동기화 │     │
│                    │   │  [노드 그래프]│  [꺾은선]   │     │
│                    │   └──────────────┴──────────────┘     │
│                    │                                        │
│                    │   ┌────────────────────────────┐       │
│                    │   │  영향력 분석 (Impact)      │       │
│                    │   │  [버블차트/산점도]         │       │
│                    │   └────────────────────────────┘       │
├────────────────────┴────────────────────────────────────────┤
│  [Footer: Strategic Recommendations]                        │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                  │
│  │ 제언 1   │  │ 제언 2   │  │ 제언 3   │   + QR Code      │
│  │ High-    │  │ Research │  │ 국제화   │   (인터랙티브)   │
│  │ Impact   │  │ Gap 투고 │  │ 로드맵   │                  │
│  └──────────┘  └──────────┘  └──────────┘                  │
└─────────────────────────────────────────────────────────────┘

공간 배분 비율:  도입부 15% │ 4대 분석 + 영향력 55% │ 제언·결론 30%
```

---

## 5. 실행 로드맵

### Phase 1: 데이터 수집 (웹 크롤링 주축 + PDF 보조)

| 단계 | 작업 | 산출물 |
|------|------|--------|
| 1-A1 | e-rvs.org Issue 페이지 크롤링 (vol15~24 × 4호 = 40개 페이지) | 논문 목록 + Article Category + View/Download + Keywords + 저자+ORCID + Funding |
| 1-A2 | e-rvs.org 논문 상세 페이지 크롤링 (약 250편 × view.php) | Abstract + 저자 소속 상세 + 참고문헌 전체(구조화) + CrossRef 피인용 수 |
| 1-A3 | 보조 페이지 크롤링 (category.php, author_index.php, mostcited.php, metrics.php) | 집계 데이터 교차 검증용 |
| 1-B1 | PDF 보조 추출 (Abstract 내 연구 설계 키워드 / Sample Size) | Original Article 세분화 보조 데이터 |
| 1-C | DOI 기준 Track A + Track B 통합 | **통합 데이터베이스 (CSV)** |
| 1-D | 데이터 정규화 (기관명·과명 통일, 키워드 동의어 매핑) | 정제 데이터베이스 |

### Phase 2: 분석 수행

| 단계 | 작업 | 산출물 |
|------|------|--------|
| 2-1 | Pillar 1: LOE 분류 + 연도별 비율 산출 | 누적 막대 그래프 |
| 2-2 | Pillar 2: 키워드 빈도 + Co-occurrence 네트워크 | 히트맵 + 네트워크 그래프 |
| 2-3 | Pillar 3: 저자 소속 전수 분류 + 다기관·학제 간 비율 | 막대 그래프 + 네트워크 |
| 2-4 | Pillar 4: 참고문헌 연도 추출 + Citation Age 산출 | 꺾은선 그래프 |
| 2-5 | 영향력 분석: View/Download/CrossRef × 토픽·유형 | 버블 차트/산점도 |
| 2-6 | 종합 제언 도출 (Pillar 크로스 분석) | 3대 제언 텍스트 |

### Phase 3: 포스터 제작

| 단계 | 작업 | 산출물 |
|------|------|--------|
| 3-1 | 그래프 최종 디자인 (색상 팔레트 통일, 고해상도) | 시각화 에셋 |
| 3-2 | 포스터 레이아웃 배치 및 텍스트 편집 | 포스터 초안 |
| 3-3 | 내부 리뷰 및 수정 | 최종 포스터 |

---

## 6. 기술 스택

| 용도 | 도구 | 우선순위 |
|------|------|----------|
| 웹 크롤링 (주축) | Python: `requests` + `BeautifulSoup4` | 1순위 |
| 텍스트 파싱/정규화 | Python: `re`, `pandas` | 1순위 |
| 키워드 네트워크 분석 | Python: `networkx` | 1순위 |
| 시각화 | Python: `matplotlib`, `seaborn`, `plotly` | 1순위 |
| PDF 텍스트 추출 (보조) | Python: `PyMuPDF` (`fitz`) 또는 `pdfplumber` | 2순위 |
| 토픽 모델링 (선택) | Python: `gensim` (LDA) 또는 `BERTopic` | 선택 |
| 포스터 레이아웃 | PowerPoint / Adobe Illustrator / Figma | — |

---

## Open Questions

1. 포스터 규격(가로×세로)과 학술대회 포스터 투고 가이드라인이 별도로 있습니까?
2. 포스터 언어는 한국어 / 영어 / 혼용 중 어떤 방식을 선호하십니까?
3. QR 코드 인터랙티브 페이지 제작 필요 여부?

---

## Verification Plan

### Automated Tests
- 웹 크롤링 Issue 페이지 논문 수 합계 vs `category.php`/`metrics.php` 집계 수 교차 검증
- `view.php` 참고문헌 파싱 결과 vs 수작업 샘플(10편) 교차 검증 → 정확도 95% 이상
- 웹 크롤링 키워드 vs PDF 키워드 일치율 검증 (무작위 20편)

### Manual Verification
- 각 Pillar 시각화 그래프 초안 → 해석 방향성 및 메시지 적절성 확인
- 포스터 레이아웃 초안 → 시각적 밸런스 및 가독성 피드백
