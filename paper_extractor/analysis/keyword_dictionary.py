"""키워드 사전 문서 생성 — 10개년(2016 H2-2026 H1, 247편) 수집 과정에서
실제 등장한 저자 키워드 전수(476종, junk 1종 제외)를 빈도와 함께 정리한다.

분류는 규칙 기반(질환명 접미사·검사명 패턴 등)이다 — 476종을 전부 수작업
대조하지는 않았고, 상위 빈도 구간과 각 카테고리를 표본 검토했다(방법론은
analysis/output/keyword_taxonomy/keyword_dictionary_methodology.md 참고). 분류 자체가
연구 목적은 아니고 어디까지나 "이 저널이 10년간 다룬 키워드 어휘의 전체
지형"을 한눈에 보여주기 위한 참고 자료다.
"""
import re
import sqlite3
from pathlib import Path

from analysis.data import DEFAULT_DB_PATH
from analysis.pillar2_keywords import BUCKETS
from crawler.normalize.keyword_dict import _fold, is_junk_keyword

OUTPUT_DIR = Path(__file__).resolve().parent / "output" / "keyword_taxonomy"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# 파일 docstring에서 실제 원문 HTML 대조로 확인한, 원저널 사이트가 그 자체로
# 개별 등록해 둔 저정보 일반어(크롤러가 쪼갠 게 아니라 원본이 이렇다).
GENERIC_LOW_INFO = {
    "Age", "Position", "Risk", "Factors", "Criteria", "Head", "Injury",
    "Behavior", "Compensation", "Sleep", "Diagnosis", "Orthostatic",
}

DISEASE_TERMS = {
    "Benign paroxysmal positional vertigo", "Meniere disease", "Vestibular neuritis",
    "Vestibular neuronitis", "Persistent postural-perceptual dizziness", "Vestibular migraine",
    "Central vertigo", "Bilateral vestibulopathy", "Migraine disorders", "Migraine",
    "Ramsay Hunt syndrome", "Cogan syndrome", "Miller Fisher syndrome", "Horner syndrome",
    "Anti-GQ1b antibody syndrome", "Opsoclonus-myoclonus syndrome", "Raymond syndrome",
    "Postural orthostatic tachycardia syndrome", "Postconcussional syndrome",
    "Nerve compression syndrome", "Neurovascular compression syndrome",
  "Superior semicircular canal dehiscence syndrome", "Acute vestibular syndrome",
    "Acoustic neuroma", "Vestibular schwannoma", "Meningioma", "Brain neoplasms",
    "Mucosa-associated lymphoid tissue lymphoma", "Leukemia", "Polycythemia vera",
    "Labyrinthitis", "Herpes zoster oticus", "Encephalitis", "Meningitis",
    "Meningoencephalitis", "Hashimoto's encephalitis", "Wernicke encephalopathy",
    "Chronic otitis media", "Cholesteatoma", "Scrub typhus", "Varicella-zoster virus infection",
    "Listeria monocytogenes", "SARS-CoV-2", "COVID-19", "COVID-19 vaccines",
    "Multiple sclerosis", "Neuromyelitis optica", "Neuromyelitis optica spectrum disorder",
    "Myasthenia gravis", "Parkinson disease", "Parkinsonian syndromes",
    "Spinocerebellar ataxia", "Spinocerebellar ataxia type 28", "Friedreich ataxia",
    "Cerebellar ataxia", "Cerebellar diseases", "Cerebellar dysfunction",
    "Autoimmune inner ear disease", "Autoimmune thyroiditis", "Inner ear disease",
    "Labyrinth diseases", "Semicircular canal dehiscence", "Perilymphatic fistula",
    "Dural arteriovenous fistula", "Fistula", "Idiopathic intracranial hypertension",
    "Intracranial hypotension", "Foramen magnum stenosis", "Arnold-Chiari malformation",
    "Vestibular paroxysmia", "Vestibulopathy", "Peripheral vestibulopathy",
    "Peripheral vestibular nerve disorder", "Central vestibulopathy",
    "Acute peripheral vestibulopathy", "Acute unilateral vestibulopathy",
    "Chronic unilateral vestibulopathy", "Inferior vestibular neuritis",
    "Acute vestibular neuritis", "Chronic subjective dizziness", "Psychogenic dizziness",
    "Vestibular epilepsy", "Epileptic vertigo", "Cervical vertigo", "Traumatic vertigo",
    "Posttraumatic vertigo", "Postoperative vertigo", "Postprandial dizziness",
    "Orthostatic dizziness", "Peripheral dizziness", "Peripheral vertigo",
    "Central origin vertigo", "Central positional nystagmus", "Brainstem vertigo",
    "Visual vertigo", "Balance disorder", "Iatrogenic disease", "Demyelinating diseases",
    "Neurodegenerative disorders", "Cardiovascular diseases", "Ischemic stroke",
    "Cerebral infarction", "Brain ischemia", "Brain concussion", "Diffuse axonal injury",
    "Traumatic brain injury", "Vertebrobasilar insufficiency", "Vertebrobasilar dolichoectasia",
    "Arterial dissection", "Vertebral artery dissection", "Dissection",
    "Rotational vertebral artery compression", "Vascular compression", "Neurovascular compression",
    "Floccular infarction", "Mesodiencephalic infarction", "Isolated infarcts of the pons",
    "Vestibular nucleus infarction", "Central nervous system venous angioma",
    "Systemic lupus erythematous", "IgA vasculitis", "Vasculitis", "Sarcoidosis",
    "Relapsing polychondritis", "Thrombosis", "Hemorrhage", "Superficial siderosis",
    "Deafness", "Fluctuating hearing loss", "Hearing fluctuation", "Facial paralysis",
    "Hemifacial spasm", "Hemiparesis", "Diplopia", "Skew deviation", "Ocular flutter",
    "Ocular motility disorder", "Ocular torsion", "Oculomotor abnormalities",
    "Oculomotor nerve palsy", "Abducens nerve palsy", "Internuclear ophthalmoplegia",
    "Ophthalmoplegia", "Eye abnormalities", "Eye manifestation", "Gaze palsy",
    "Autoimmune", "Autonomic dysfunction", "Primary dysautonomias", "Syncope",
    "Acute arterial hypotension", "Hypotension", "Intracanalicular mass",
    "Pneumocephalus", "Pneumolabyrinth", "Traumatic pneumolabyrinth", "Skull fractures",
    "Penetrating injury", "Diffuse axonal injury", "Hypoxic brain damage",
    "Organophosphate poisoning", "Thiamine deficiency", "Genetic studies", "Genetics",
    "Orthostatic hypotension", "Orthostatic intolerance", "Orthostatic headache",
    "Brain stem infarctions", "Ischemia", "Cardiac arrhythmia", "Ossification",
    "Ototoxicity", "Posttraumatic migraine", "Snake bites",
}

SYMPTOM_TERMS = {
    "Vertigo", "Dizziness", "Nystagmus", "Ataxia", "Tinnitus", "Headache",
    "Hearing loss", "Sensorineural hearing loss", "Sudden hearing loss",
    "Sudden sensorineural hearing loss", "Accidental falls", "Falls", "Imbalance",
    "Vomiting", "Fatigue", "Fatigibility", "Vision", "Visual fixation", "Gait",
    "Gait ataxia", "Posture", "Postural balance", "Cerebellar ataxia",
    "Direction-changing nystagmus", "Downbeat nystagmus", "Positional nystagmus",
    "Positional vertigo", "Spontaneous nystagmus", "Hemi-seesaw nystagmus",
    "Head-shaking nystagmus", "Direction changing head-shaking nystagmus",
    "Torsional nystagmus", "Vertical nystagmus", "Periodic alternating nystagmus",
    "Dissociated vertical-torsional nystagmus", "Nystagmus, Pathologic",
    "Apogeotropic direction changing positional nystagm", "Saccadic oscillation",
    "Hemiparesis", "Cognition", "Perception", "Perceptual disorders", "Sarcopenia",
    "Hearing recovery", "Periodic fluctuation",
}

TEST_TERMS = {
    "Vestibular function tests", "Head impulse test", "Video head impulse test",
    "Caloric tests", "Caloric paresis", "Rotatory chair test", "Vestibular evoked myogenic potentials",
    "Cervical vestibular evoked myogenic potentials", "Magnetic resonance imaging",
    "Brain magnetic resonance image", "Endolymphatic hydrops imaging", "Pure-tone audiometry",
    "Positional audiometry", "Auditory threshold", "Auditory brainstem response",
    "Transcranial Doppler", "Positron-emission tomography", "Single photon emission computed tomography",
    "Dizziness handicap inventory", "Eye-tracking", "Eye-tracking technology",
    "Eye movement measurement", "EyeSeeCam", "Frenzel goggles", "Video-oculography",
    "Videonystagmography", "Galvanic vestibular stimulation", "Velocity step test",
  "Adrenergic function test", "Tilt-table test", "Valsalva maneuver", "Bone conduction",
    "Electrophysiology", "Vestibular testing", "Diagnostic accuracy", "Diagnostic criteria",
    "Differential diagnosis", "Histopathology", "Neuroimaging", "Intravenous gadolinium",
    "Head-mounted display", "Inertial senor", "Møller's criteria", "Pulse wave analysis",
    "Supine position", "Suppression", "Three dimensional reconstruction",
}

ANATOMY_TERMS = {
    "Semicircular canals", "Horizontal canal", "Posterior semicircular canal",
    "Anterior semicircular canal", "Posterior canal", "Vestibule", "Vestibular",
    "Vestibular system", "Vestibulocochlear nerve", "Vestibular nerve", "Vestibular nuclei",
    "Medial vestibular nucleus", "Inferior olivary nucleus", "Solitary tract nucleus",
    "Intermediolateral nucleus", "Cerebellum", "Cerebellar vermis", "Brainstem",
    "Inner ear", "Labyrinth", "Endolymphatic hydrops", "Endolymphatic sac", "Otolith",
    "Otoliths", "Otolith organs", "Otolithic membrane", "Otolin-1", "Light cupula",
    "Cupula dynamics", "Pons", "Ponto-medullary junction", "Midbrain", "Mesencephalon",
    "Area postrema", "Ventrolateral medulla", "Temporal bone", "Frontal lobe",
    "Basilar artery", "Vertebral artery", "Abducens nerve", "Trochlear nerve",
    "Vestibulo-ocular reflex", "Vestibular ocular reflex", "Reflex vestibulo-ocular",
    "Utriculo-ocular reflex", "Vestibulo-cardiovascular reflex", "VOR gain",
    "Velocity-storage", "Smooth pursuit", "Saccades", "Eye movements",
    "Vestibular function", "Vestibular lesion", "Hemispheric dominance",
    "Autonomic nervous system", "Sympathetic nerve", "Parasympathetic nerve",
    "Sympathetic function", "Baroreflex", "Hemodynamics", "Gaze stabilization",
    "Spatial orientation", "Saccular hydrops",
}

TREATMENT_TERMS = {
    "Steroids", "Diuretics", "Carbamazepine", "Dimenhydrinate", "Gentamicin",
    "Aminoglycosides", "Clarithromycin", "Metronidazole", "Cholinesterase inhibitor",
    "Alfa-glucosidase inhibitor", "Antihypertensive agents", "Drug interactions",
    "Polypharmacy", "Medication", "Vaccination", "Ginseng", "Vitamins", "Minerals",
    "Zoledronic acid", "Radiation", "Radiosurgeries", "Surgery", "Ear surgery",
    "Surgical decompression", "Epidural anesthesia", "Middle ear pressure therapy",
    "Immunotherapy", "Rehabilitation", "Vestibular rehabilitation",
    "Vestibular rehabilitation exercise", "Customized vestibular rehabilitation",
    "Customized vestibular rehabilitation exercise", "Customized vestibular exercise",
    "Vestibular compensation", "Compensation and redress", "Physiological adaptation",
    "Virtual reality exposure therapy", "Vestibular substitution device", "Yoga",
    "Therapeutics", "Therapy", "Treatment", "Treatment failure", "Treatment outcome",
    "Treatment failure factors", "Disease management", "Disease prevention", "Prevention",
    "Middle ear pressure therapy",
}

DIGITAL_HEALTH_TERMS = BUCKETS["디지털헬스/AI"]

BASIC_SCIENCE_TERMS = {
    "Mice", "Mouse", "Animal model", "AFG3L2 gene", "Genes", "Gene expression profiling",
    "RNA sequence analysis", "Next generation sequencing", "Ion channel", "Aquaporins",
    "Synaptic transmission", "Neuronal firing", "Spike sorting", "Tetrode electrode",
    "Biomarkers", "Blood platelet", "Calcitonin gene-related peptide", "Otolaryngology",
    "Neuroscience", "Computer simulation", "Theoretical models", "Multimodal integration",
    "Gravity", "Hypergravity", "Weightlessness", "Space flight", "Space medicine",
    "Block design", "Center of pressure", "Biomechanical phenomena",
    "Spatial learning", "Visuospatial memory",
}

METHODOLOGY_TERMS = {
    "Multicenter study", "Follow-up studies", "Evidence-Based Medicine",
    "Item response theory", "Principal component analysis", "Rasch analysis",
    "Validity", "Standardization", "Normative data", "Surveys and questionnaires",
    "Outcome and process assessment", "Disability evaluation", "Routinely collected health data",
    "Korea National Health and Nutrition Examination Surveys", "Quality of life",
    "Satisfaction", "Self-efficacy", "Locus of control", "Case reports",
}

EPIDEMIOLOGY_TERMS = {
    "Prevalence", "Incidence", "Epidemiology", "Prognosis", "Recurrence", "Risk factors",
    "Aged", "Athletes", "Pediatrics", "Newborn", "Premature birth", "Women", "Korea",
    "Health insurance", "Hypertension", "Osteoporosis", "Depression", "Anxiety",
  "Dementia", "Obesity", "Nutritional status", "Body composition", "Seasons",
    "Meteorology", "Head trauma", "Golf",
}


def _folded_set(terms: set) -> set:
    return {_fold(t).lower() for t in terms}


# 카테고리 세트를 코드에는 읽기 쉬운 원문 그대로 적어 두고, 매칭은 발음기호·
# 아포스트로피를 접은 형태로 한다 — "Møller's criteria"를 표기 그대로
# 옮겨 적었어도 DB의 실제 값("Møller's criteria", 곡선형 아포스트로피)과
# 어긋나지 않게 하기 위함이다.
_CATEGORY_SETS = [
    ("디지털헬스·신기술", _folded_set(DIGITAL_HEALTH_TERMS)),
    ("일반어(저정보)", _folded_set(GENERIC_LOW_INFO)),
    ("질환명·진단명", _folded_set(DISEASE_TERMS)),
    ("증상·징후", _folded_set(SYMPTOM_TERMS)),
    ("검사·진단기법", _folded_set(TEST_TERMS)),
    ("해부·생리", _folded_set(ANATOMY_TERMS)),
    ("치료·중재", _folded_set(TREATMENT_TERMS)),
    ("기초연구·실험모델", _folded_set(BASIC_SCIENCE_TERMS)),
    ("연구방법론", _folded_set(METHODOLOGY_TERMS)),
    ("역학·위험요인·인구집단", _folded_set(EPIDEMIOLOGY_TERMS)),
]


def _classify(keyword: str) -> str:
    folded = _fold(keyword).lower()
    for category, terms in _CATEGORY_SETS:
        if folded in terms:
            return category

    # 명시적으로 등재되지 않은 나머지는 접미사/패턴으로 최대한 분류하고,
    # 그래도 안 걸리면 "기타"로 남긴다(억지로 분류하지 않는다).
    low = folded
    if re.search(r"syndrome|disease|itis$|pathy$|neuroma|lymphoma|sclerosis|malformation", low):
        return "질환명·진단명"
    if re.search(r"nystagmus|vertigo|dizziness", low):
        return "증상·징후"
    if re.search(r"\btest\b|imaging|audiometry|potential|tomography|posturography|"
                 r"oculography|goggles|questionnaire|inventory|scale\b", low):
        return "검사·진단기법"
    if re.search(r"canal|nucleus|nuclei|nerve|labyrinth|cochle|otolith|membrane|"
                 r"reflex|brainstem|cerebell", low):
        return "해부·생리"
    return "기타"


def build_dictionary(db_path=DEFAULT_DB_PATH) -> list[tuple[str, int, str]]:
    con = sqlite3.connect(db_path)
    cur = con.cursor()
    cur.execute("""
        SELECT k.keyword_normalized, COUNT(DISTINCT pk.paper_id) AS cnt
        FROM keywords k JOIN paper_keywords pk ON pk.keyword_id = k.keyword_id
        GROUP BY k.keyword_normalized
        ORDER BY cnt DESC, k.keyword_normalized
    """)
    rows = [(kw, cnt) for kw, cnt in cur.fetchall() if not is_junk_keyword(kw)]
    con.close()
    return [(kw, cnt, _classify(kw)) for kw, cnt in rows]


CATEGORY_ORDER = [
    "질환명·진단명", "증상·징후", "검사·진단기법", "해부·생리", "치료·중재",
    "디지털헬스·신기술", "역학·위험요인·인구집단", "연구방법론", "기초연구·실험모델",
    "일반어(저정보)", "기타",
]

CATEGORY_NOTE = {
    "일반어(저정보)": "원저널 사이트 원문을 직접 대조해 크롤러가 쪼갠 게 아니라 "
                    "원문 자체가 이렇게 개별 등록해 둔 것임을 확인했다(예: paper_id=827의 "
                    "\"Head\"·\"Injury\").",
    "기타": "위 9개 범주 어디에도 규칙 기반으로 걸리지 않은 나머지 — 오분류를 피하려고 "
          "억지로 분류하지 않고 남겨둔 항목이다.",
}


def generate_markdown(entries: list[tuple[str, int, str]]) -> str:
    total_papers = 247
    by_cat: dict[str, list[tuple[str, int]]] = {c: [] for c in CATEGORY_ORDER}
    for kw, cnt, cat in entries:
        by_cat[cat].append((kw, cnt))

    lines = []
    lines.append("# RVS 10개년 키워드 사전 (2016 H2–2026 H1, 247편)")
    lines.append("")
    lines.append(
        "귀 학회가 지난 10년간 발표한 247편의 논문에 담긴 저자 키워드를 전수 정리했다. "
        f"표기 변형(대소문자·단복수·발음기호 등)을 정리하고 나니 **{len(entries)}개의 "
        "고유 키워드**가 확인됐다 — 이 어휘 목록 자체가 지난 10년간 학회가 다뤄온 연구 지형의 "
        "축약본이라 할 수 있다."
    )
    lines.append("")
    lines.append(
        "분류 방법론은 별도 문서(`keyword_dictionary_methodology.md`)에 정리했다. "
        "빈도는 해당 키워드가 등장한 서로 다른 논문 수(전체 247편 중)다."
    )
    lines.append("")

    lines.append("## 카테고리별 요약")
    lines.append("")
    lines.append("| 카테고리 | 고유 키워드 수 | 비고 |")
    lines.append("|---|---|---|")
    for cat in CATEGORY_ORDER:
        n = len(by_cat[cat])
        if n == 0:
            continue
        note = CATEGORY_NOTE.get(cat, "")
        lines.append(f"| {cat} | {n} | {note} |")
    lines.append("")

    lines.append("## 가장 자주 쓰인 키워드 Top 30")
    lines.append("")
    lines.append("| 순위 | 키워드 | 등장 논문 수 | 비중 | 카테고리 |")
    lines.append("|---|---|---|---|---|")
    top30 = sorted(entries, key=lambda x: (-x[1], x[0]))[:30]
    for i, (kw, cnt, cat) in enumerate(top30, 1):
        pct = cnt / total_papers * 100
        lines.append(f"| {i} | {kw} | {cnt} | {pct:.1f}% | {cat} |")
    lines.append("")

    for cat in CATEGORY_ORDER:
        items = by_cat[cat]
        if not items:
            continue
        items_sorted = sorted(items, key=lambda x: (-x[1], x[0]))
        lines.append(f"## {cat} ({len(items)}개)")
        lines.append("")
        if cat in CATEGORY_NOTE:
            lines.append(f"> {CATEGORY_NOTE[cat]}")
            lines.append("")
        # 표가 너무 길어지지 않도록 4열로 접어서 나열한다(빈도 1인 항목이 많음).
        formatted = [f"{kw} ({cnt})" for kw, cnt in items_sorted]
        lines.append(", ".join(formatted))
        lines.append("")

    return "\n".join(lines)


if __name__ == "__main__":
    entries = build_dictionary()
    md = generate_markdown(entries)
    (OUTPUT_DIR / "keyword_dictionary.md").write_text(md, encoding="utf-8")

    cat_counts: dict[str, int] = {}
    for _, _, cat in entries:
        cat_counts[cat] = cat_counts.get(cat, 0) + 1
    summary = f"총 {len(entries)}개 고유 키워드\n" + "\n".join(
        f"{c}: {n}" for c, n in sorted(cat_counts.items(), key=lambda x: -x[1])
    )
    Path("/tmp/kwdict_summary.txt").write_text(summary, encoding="utf-8")
