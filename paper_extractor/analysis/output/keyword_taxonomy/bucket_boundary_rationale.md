# "전통 vs 신흥 질환" 버킷 경계의 근거 — 명명 연도

Pillar 2의 "전통 3대 질환"(BPPV·메니에르병·전정신경염) vs "신흥 질환"(PPPD·전정편두통·양측전정병증) 버킷 구분은 처음엔 임상적 판단으로 정했다. 여기서는 그 경계를 **"각 질환이 독자적인 질환·증후군으로 처음 명명된 연도"** 하나로 재검증한다 — 문헌 조사로 확인된 사실이며, 아래 표가 유일한 판단 축이다.

## 경계 기준: 명명 연도

| 질환 | 독자 질환·증후군 명명 연도 | 근거 |
|---|---|---|
| Meniere disease | **1874** (Charcot, "Maladie de Menière" 명명) | [Prosper Ménière and his disease, PubMed](https://pubmed.ncbi.nlm.nih.gov/11448308/) |
| Vestibular neuritis/neuronitis | **1909–1952**[^neuritis] | [Acute unilateral vestibulopathy/vestibular neuritis: Diagnostic criteria, PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC9661346/) |
| BPPV | **1952** (Dix & Hallpike, 완전한 임상상 기술 + Dix-Hallpike 검사 확립) | [Benign paroxysmal positional vertigo: Diagnostic criteria](https://journals.sagepub.com/doi/pdf/10.3233/VES-150553), [BPPV history, PMC](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC3144715/) |
| ── **40년 공백** ── | | |
| Bilateral vestibulopathy | **1989** (Baloh, Jacobson, Honrubia, "idiopathic bilateral vestibulopathy" 명명) | [Idiopathic bilateral vestibulopathy, Neurology 1989](https://n.neurology.org/content/39/2/272) |
| Vestibular paroxysmia | **1994** (Brandt & Dieterich, "vestibular paroxysmia" 용어·진단기준 최초 제안) | Brandt et al. 1994 |
| Vestibular migraine | **1999** (Dieterich & Brandt, "vestibular migraine" 용어 최초 사용) | [Vestibular migraine: the most frequent entity of episodic vertigo, J Neurol](https://link.springer.com/article/10.1007/s00415-015-7905-2) |
| PPPD | **2014–2017**[^pppd] | [Persistent Postural-Perceptual Dizziness, Vestibular Disorders Association](https://vestibular.org/article/diagnosis-treatment/types-of-vestibular-disorders/persistent-postural-perceptual-dizziness/) |

**전통 3종은 1874~1952년 사이에, 신흥 3~4종은 1989년 이후에 독자 질환명을 얻었다 — 정확히 40년의 공백이 경계선이 된다.** 이 표가 현재 코드(`pillar2_keywords.py`의 `TRADITIONAL`/`EMERGING`) 버킷 구성을 그대로 뒷받침한다.

[^neuritis]: 세 단계로 나뉜다 — 1909년 Ruttin이 "Neuritis vestibularis"로 최초 명명, 1924년 Nylén이 현재 쓰이는 "vestibular neuritis"로, 1949~1952년 Hallpike·Dix & Hallpike가 "vestibular neuronitis"로 재명명했다. 다른 질환처럼 단일 연도로 못 박기 어려워 범위로 표기한다.

[^pppd]: 1986년 Brandt & Dieterich의 "phobic postural vertigo"가 최초 선행개념이지만, "PPPD"라는 현재 명칭과 진단기준은 2014년 국제 합의 도달, 2017년 정식 발표로 확정됐다. 이 세트에서 명명이 가장 늦다 — "신흥 질환 중에서도 PPPD가 최신"이라는 하위 서사로 쓸 수 있다.

## 제외: Central vertigo

"Central vertigo"는 이 축에서 제외한다. 단일 질환이 아니라 **해부학적 병변 위치(중추성 vs 말초성) 기준의 상위 범주**라 특정 논문·연도로 명명 시점을 특정할 수 없다(Bárány 시대의 전정생리학에 뿌리를 두고 있다는 것만 확인됨 — 하나의 발표로 귀속 불가). 원인별 하위질환(예: 혈관성 중추성 어지럼)의 국제 표준 진단기준은 2022년에야 나왔지만, 이는 "Central vertigo" 자체와는 다른 개념이라 억지로 대체 근거로 쓰지 않는다.

## 참고축 (경계 기준 아님): ICVD 국제 표준화 연도

Bárány Society ICVD(International Classification of Vestibular Disorders) 합의 문서 발행연도는 "언제 개념이 생겼나"가 아니라 **"언제 국제 표준 진단기준이 확정됐나"**를 보여주는 별도 정보다. 명명 연도와 대조하면 "표준화 지연(lag)"이 드러나는데, 질환마다 그 격차가 크게 다르다는 게 그 자체로 흥미로운 관찰이다.

| 질환 | 명명 연도 | ICVD 문서 연도 | 표준화 지연 |
|---|---|---|---|
| Meniere disease | 1874 | 2015 | **141년** |
| Vestibular neuritis/neuronitis | 1909(최초)/1952(현재 용어) | 2022 | 70~113년 |
| BPPV | 1952 | 2015 | 63년 |
| Bilateral vestibulopathy | 1989 | 2017 | 28년 |
| Vestibular paroxysmia | 1994 | 2016 | 22년 |
| Vestibular migraine | 1999 | 2012 | 13년 |
| PPPD | 2014~2017 | 2017 | 0~3년(명명과 표준화가 사실상 동시) |

**가장 큰 지연은 메니에르병(141년)이다** — 가장 잘 알려진 이과 질환 중 하나임에도, 국제 표준 진단기준은 명명 후 141년이 지난 2015년에야 확정됐다. 반대로 PPPD는 명명과 표준화가 사실상 동시에 일어났다 — 최근 질환일수록 "질환 개념 정립"과 "국제 표준화"가 한 번의 합의 과정으로 압축되는 경향을 보여준다.

## 코드 반영 여부

이 문서는 `pillar2_keywords.py`의 `TRADITIONAL`/`EMERGING` 버킷 구성(BPPV·메니에르병·전정신경염 vs PPPD·전정편두통·중추성어지럼·양측전정병증)에 대한 근거 문서다 — 버킷 자체는 바꾸지 않았다. Vestibular paroxysmia는 실제 버킷에는 포함돼 있지 않지만(디지털헬스/AI·신흥질환 어느 쪽에도 없음), 명명 연도가 이 경계 가설을 추가로 뒷받침해서 참고용으로 표에 넣었다.
