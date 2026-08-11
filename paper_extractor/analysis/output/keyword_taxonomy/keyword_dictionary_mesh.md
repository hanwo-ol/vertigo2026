# 키워드 사전 — MeSH(국제 표준 온톨로지) 대조

476개 고유 키워드를 PubMed MeSH(Medical Subject Headings)에 대조했다. `term[MeSH Terms]`로 필드를 강제해 진짜 MeSH descriptor/entry term과 정확히 일치하는 경우만 확정 매칭으로 인정했고, 그 결과 **335/476개(70.4%)**가 매칭됐다.

**주의**: 매칭은 표기가 일치한다는 뜻이지 문맥적 의미가 일치한다는 보장은 아니다. 예를 들어 "Head"는 이 저널에서는 저정보 파편(§keyword_dictionary.md의 "일반어" 카테고리)이지만, MeSH에는 해부학 용어 "Head"가 실제로 존재해 매칭됐다 — 아래 통계는 이 한계를 안고 읽어야 한다.

## 1. MeSH가 확인해 준 동의어/이형태 군집

서로 다른 저자 키워드 64개가 같은 MeSH 표준 용어 26개로 모였다. 우리가 수작업 정규화 단계(`keyword_dict.py`)에서 이미 병합한 것도 있지만, 임상적으로 모호하다고 판단해 남겨둔 것들 중 일부를 MeSH가 독립적으로 같은 개념이라고 확인해 준다.

- **Vertigo**: Brainstem vertigo, Central origin vertigo, Dizziness, Peripheral vertigo, Positional vertigo, Vertigo — ⚠️ MeSH는 "Dizziness"를 "Vertigo"의 하위 용어로 보지만, 이 저널은 두 개념을 명확히 구분해 쓴다(Vertigo 52회·Dizziness 37회 각각 최다빈출) — MeSH를 기계적으로 따르면 안 되는 대표 사례.
- **Vestibular Neuronitis**: Acute peripheral vestibulopathy, Acute vestibular neuritis, Vestibular neuritis, Vestibular neuronitis
- **Nystagmus, Pathologic**: Nystagmus, Nystagmus, Pathologic, Periodic alternating nystagmus, Vertical nystagmus
- **therapy**: Disease management, Therapy, Treatment
- **epidemiology**: Epidemiology, Incidence, Prevalence
- **Ocular Motility Disorders**: Internuclear ophthalmoplegia, Ocular motility disorder, Skew deviation
- **Otolithic Membrane**: Otolith, Otolithic membrane, Otoliths
- **Accidental Falls**: Accidental falls, Falls
- **Neuroma, Acoustic**: Acoustic neuroma, Vestibular schwannoma
- **Cerebellar Diseases**: Cerebellar diseases, Cerebellar dysfunction
- **Vestibular Evoked Myogenic Potentials**: Cervical vestibular evoked myogenic potentials, Vestibular evoked myogenic potentials
- **Persistent Postural-Perceptual Dizziness**: Chronic subjective dizziness, Persistent postural-perceptual dizziness
- **Compensation and Redress**: Compensation, Compensation and redress
- **Eye-Tracking Technology**: Eye-tracking, Eye-tracking technology
- **Headache**: Headache, Orthostatic headache
- **Herpes Zoster Oticus**: Herpes zoster oticus, Ramsay Hunt syndrome
- **Ear, Inner**: Inner ear, Labyrinth
- **Labyrinth Diseases**: Inner ear disease, Labyrinth diseases
- **Vestibular Nuclei**: Medial vestibular nucleus, Vestibular nuclei
- **Mesencephalon**: Mesencephalon, Midbrain
- **Mice**: Mice, Mouse
- **Migraine Disorders**: Migraine, Migraine disorders
- **Neuromyelitis Optica**: Neuromyelitis optica, Neuromyelitis optica spectrum disorder
- **Semicircular Canal Dehiscence**: Semicircular canal dehiscence, Superior semicircular canal dehiscence syndrome
- **Vertebrobasilar Insufficiency**: Vertebrobasilar dolichoectasia, Vertebrobasilar insufficiency
- **Vestibular Diseases**: Vestibular diseases, Vestibulopathy

## 2. MeSH 한정어(Qualifier, Y분류)로만 매칭된 키워드

다음은 질환명·해부·기법 같은 내용 카테고리가 아니라, MeSH의 한정어(Y분류 — /diagnosis, /therapy, /epidemiology 같은 하위 표목 어휘) 개념으로만 매칭됐다. 흥미롭게도 이 목록은 `keyword_dictionary.md`에서 수작업으로 "일반어(저정보)" 또는 "연구방법론"으로 분류했던 항목들과 상당 부분 겹친다 — 독립적인 방법(국제 표준 온톨로지)이 같은 결론에 도달한 셈이다.

- therapy ← Disease management, Therapy, Treatment (수작업 분류: 치료·중재)
- epidemiology ← Epidemiology, Incidence, Prevalence (수작업 분류: 역학·위험요인·인구집단)
- standards ← Criteria (수작업 분류: 일반어(저정보))
- diagnosis ← Diagnosis (수작업 분류: 일반어(저정보))
- genetics ← Genetics (수작업 분류: 질환명·진단명)
- pathology ← Histopathology (수작업 분류: 검사·진단기법)
- prevention and control ← Prevention (수작업 분류: 치료·중재)
- rehabilitation ← Rehabilitation (수작업 분류: 치료·중재)
- surgery ← Surgery (수작업 분류: 치료·중재)

## 3. MeSH 최상위 카테고리 분포 (한정어 제외)

| MeSH 최상위 | 의미 | 키워드 수 |
|---|---|---|
| C | 질환(Diseases) | 148 |
| E | 분석·진단·치료 기법(Techniques and Equipment) | 43 |
| G | 생물학적 현상(Phenomena and Processes) | 39 |
| A | 해부학(Anatomy) | 32 |
| N | 보건의료(Health Care) | 21 |
| F | 정신의학·심리학(Psychiatry and Psychology) | 21 |
| D | 화학물질·약물(Chemicals and Drugs) | 20 |
| H | 학문분야(Disciplines and Occupations) | 8 |
| L | 정보과학(Information Science) | 7 |
| I | 인문사회(Anthropology, Education, Sociology) | 5 |
| B | 생물(Organisms) | 5 |
| M | 인구집단(Named Groups) | 4 |
| J | 기술·산업(Technology and Food and Beverages) | 4 |
| V | 출판유형 등(Publication Characteristics) | 2 |
| K | 인문학(Humanities) | 2 |
| Z | 지리(Geographic Locations) | 1 |

C(질환)가 압도적 1위인 것은 예상대로다. 다만 한 키워드가 여러 트리 번호(=여러 상위 카테고리)에 동시에 속하는 경우가 있어(예: "Acoustic neuroma"는 C04·C09·C10 세 곳에 모두 속함) 위 합계는 고유 키워드 수(335)보다 크다 — MeSH 자체가 순수 계층구조가 아니라 다중 부모를 허용하는 다축 분류 체계이기 때문이다.

## 4. 결론 — 수작업 분류와 비교했을 때

MeSH 앵커링은 두 가지를 명확히 보여줬다. 첫째, neuritis/neuronitis 계열처럼 표기만 다르고 실질적으로 같은 개념인 경우를 국제 표준이 독립적으로 확인해 줘서 수작업 병합의 신뢰도를 높여준다. 둘째, 다만 온톨로지를 기계적으로 따르면 안 되는 경우도 있다 — Vertigo/Dizziness처럼 MeSH의 계층이 이 분야의 최신 임상 관행과 어긋나는 지점은 사람이 판단해야 한다. 결국 MeSH는 "참고 축"으로 쓰되, 최종 판단은 도메인 지식과 병행해야 한다는 것이 이번 대조의 결론이다.