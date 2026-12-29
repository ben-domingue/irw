"""
irw_discover.py
===============
Discovery-only pipeline for finding candidate datasets to contribute to the
Item Response Warehouse (IRW). No scoring, no validation, no coercion — its one
job is to cast a wide net across open-data repositories and hand you a clean,
deduplicated list of candidates to review by hand.

Three things this does that a naive search doesn't:
  - SOURCES   : queries 5 repositories, not 1 (breadth = recall)
  - PAGINATION: walks every page per source, so you don't miss results
  - DEDUP     : merges by DOI across sources, falls back to title
  - EXCLUDE   : automatically skips datasets already in the IRW, or already
                logged as a genuinely-ambiguous human_review row in a past
                batch. The exclusion set is fetched live from the IRW
                dictionary Google Sheet, metadata/biblio.csv, the data sources of
                data/ build scripts (not every DOI they mention), plus every doi
                column found under human_review/*.csv on every run
                (_load_auto_exclusions()); paper DOI, data DOI and the
                deposit behind a repository URL all count (#3573) —
                no local file to maintain. (The processing-queue "to be
                processed" sheet was dropped from this check 2026-07-14 --
                it's a manually maintained tab other contributors use, not
                something this pipeline's own good/worth_retrying candidates
                ever land in, so treating it as an exclusion source no
                longer made sense. The "human eye" tab of that same queue
                sheet was deprecated entirely 2026-08-12 in favor of
                human_review/*.csv, which is what's now used for exclusion
                instead.)

Run:
    python irw_discover_updated.py "self-efficacy scale" "reading assessment"
    python irw_discover_updated.py --all "questionnaire"   # disable relevance filter
    python irw_discover_updated.py --since 2026-07-01 "personality scale"  # only hits published/created on or after this date
"""

from __future__ import annotations

import os
import sys
import re
import csv
import glob
import time
import argparse
from dataclasses import dataclass, asdict

import requests

from dryad_auth import dryad_headers

from doi_hygiene import is_article_object, strip_supplement_suffix

UA = {"User-Agent": "irw-discovery-scout/1.0 (research; contact itemresponsewarehouse@stanford.edu)"}

# Source connectors raise this to signal a hard block (e.g. an AWS WAF
# bot-challenge) rather than a transient error -- retrying within this run
# won't help. discover() catches it, stops calling that source for the rest
# of the run (across all remaining queries/terms), and logs it once instead
# of eating a wasted, silently-failing request per query. See dataverse
# 2026-08-14 WAF block (BATCH_LOG.md) for the incident that prompted this.
class SourceBlocked(Exception):
    pass


# Source connectors raise this when a query did NOT complete -- a proxy or
# connection failure, a timeout, a 5xx, a malformed response. Distinct from
# SourceBlocked in scope: a block is permanent for the run (stop asking), an
# unavailability is per-query (the next term may well succeed), so discover()
# keeps calling the source but records that THIS query never got an answer
# from it.
#
# The reason this exists at all: every connector used to swallow these with a
# bare `except Exception: print(...); return`, which ends the generator exactly
# the way "no more results" does. Callers could not tell "searched, found
# nothing" from "never actually searched", so irw_discover_monthly.py logged
# `0 candidates` for a term whose sources were all unreachable and advanced its
# --since watermark past a window nobody ever queried. That is a permanent,
# invisible hole in coverage -- it cost the 2026-09-02 monthly sweep 88 of its
# 125 terms when the outbound proxy went down mid-run (see BATCH_LOG.md), and
# is the same failure shape as PR #1625. Anything that stops a connector short
# is now raised, not printed: an incomplete search is never evidence of an
# empty one.
class SourceUnavailable(Exception):
    pass


_blocked_sources: set[str] = set()

# {query: {short source name, ...}} -- sources that raised SourceUnavailable
# (or were already blocked) while running that query, i.e. did not search it.
_unsearched_by_query: dict[str, set[str]] = {}


def blocked_sources() -> set[str]:
    """Short names (as in SOURCE_MAP / --sources) of every source that hit a
    hard block so far in this process.

    Callers that record what they searched MUST subtract this before writing
    that record down: a source that WAF-challenged every request was not
    actually searched, and any bookkeeping that treats it as searched (an
    incremental --since watermark, a seen-key ledger) will silently skip that
    window forever. See irw_discover_monthly.py's log rows for the consumer,
    and BATCH_LOG.md's 2026-08-17 entry for the run where this went wrong."""
    return {name.replace("from_", "", 1) for name in _blocked_sources}


def unsearched_sources(query: str) -> set[str]:
    """Short names of every source that failed to complete `query` in this
    process -- transient transport failures plus any source already hard-
    blocked when the query ran.

    Same contract as blocked_sources(), but per-query: a caller writing down
    what it searched for one term MUST subtract this, or an incremental
    --since watermark will advance past a window that was never queried."""
    return set(_unsearched_by_query.get(query, ()))

# ---------------------------------------------------------------------------
# RELEVANCE FILTER (tiered)
# ---------------------------------------------------------------------------
# IRW membership is STRUCTURAL (person x item x ordinal response), not topical,
# and a title can't reveal structure — so this filter's job is RECALL: let real
# data through and only block the obvious noise. The triage stage does the
# precision work (content gate + format validator).
#
# How matching works:
#   * a title with ANY strong or construct term  -> PASS
#   * ambiguous terms ("test", "scale", "survey") do NOT pass on their own,
#     because alone they match geology surveys, stress tests, soil scales, etc.
#     They only add confidence alongside a strong/construct term.
#
# To tune: add the construct words for the domains you care about, or move a
# word between tiers. To turn the filter off entirely, run with --all.

STRONG_TERMS = [          # psychometric structure/method — rarely outside the field
    "item response", "item-level", "item response theory", "irt", "rasch",
    "psychometric", "questionnaire", "likert", "self-report", "factor analysis",
    "latent trait", "test battery", "item bank", "polytomous", "dichotomous",
    "construct validity", "measurement invariance", "response data",
    "reaction time", "response latency", "curriculum-based measurement",
]
CONSTRUCT_TERMS = [       # things the IRW actually measures (its construct_type tags)
    # education / ability
    "ability", "aptitude", "achievement", "proficiency", "numeracy", "literacy",
    "vocabulary", "reading comprehension", "grammar", "arithmetic", "spelling",
    "intelligence", "cognitive", "working memory", "knowledge test",
    "phonological awareness", "reading fluency", "mathematics achievement",
    "science achievement",
    # executive function / cognitive control
    "executive function", "inhibitory control", "cognitive flexibility",
    "task switching", "set shifting", "processing speed",
    # personality / clinical
    "personality", "big five", "depression", "anxiety", "well-being", "wellbeing",
    "self-esteem", "mood", "affect", "temperament", "psychopathology",
    "quality of life", "fear of missing out",
    # attitudes / other
    "attitude", "partisanship", "preference",
]
AMBIGUOUS_TERMS = [       # match too much alone; only count WITH a term above
    "test", "scale", "survey", "assessment", "rating", "inventory",
    "responses", "measure", "score", "battery",
]

# TRANSLATED STRONG/CONSTRUCT TERMS.
# Every discovery batch is supposed to run each English term in 8 more
# languages (see SKILL.md Step 1), but this filter reads the *title* of the
# hit, and a Spanish/German/Chinese repository record has a Spanish/German/
# Chinese title. With an English-only vocabulary the gate discarded almost
# every non-English hit before triage ever saw it -- the only ones that got
# through were titles carrying a Latin-script instrument name ("Rosenberg").
# That silently nullified ~1,200 non-English queries run in 2026-06/07.
# These are deliberately the same tier as STRONG/CONSTRUCT: translations of
# generic ambiguous words ("test", "escala", "問卷") are NOT here, for the
# same reason AMBIGUOUS_TERMS aren't.
TRANSLATED_TERMS_LATIN = [
    # A trailing "*" is a stem (see _matcher): it matches the inflections the
    # entry was always meant to cover. Entries written as stems before
    # 2026-10-29 could never match anything -- the trailing word boundary made
    # them unreachable -- so starring them is a fix, not a widening.
    #
    # The "raw data" / "primary data" entries are a 2026-10-29 addition, and
    # only in these languages: a deposit titled "Primärdaten zu ..." or "Ruwe
    # data van ..." is announcing itself as primary response data, which is
    # exactly what the gate should let through. The ENGLISH equivalents are
    # deliberately NOT in STRONG_TERMS, because "raw data" is a routine title
    # phrase in every field we don't want (sequencing, telemetry, sensor
    # runs), whereas the repositories serving these four languages are
    # overwhelmingly social-science. Found while measuring why 38% of
    # PsychArchives' researchData records were being dropped on their titles.
    # es
    "respuesta al ítem", "psicométric*", "cuestionario*", "autoinforme",
    "análisis factorial", "rendimiento académico", "comprensión lectora",
    "vocabulario", "competencia lingüística", "razonamiento", "habilidad espacial",
    "autoestima", "depresión", "ansiedad", "bienestar", "personalidad",
    "motivación", "resiliencia", "calidad de vida", "soledad", "agotamiento",
    "inteligencia", "aptitud", "conocimientos previos", "alfabetización",
    "datos brutos", "datos crudos", "datos primarios",
    # de
    "itemantwort*", "psychometri*", "fragebogen*", "selbstbericht",
    "faktorenanalyse", "schulleistung*", "leseverständnis", "wortschatz",
    "sprachkompetenz", "denkaufgaben", "räumliches vorstellungsvermögen",
    "selbstwertgefühl", "depressiv*", "angst", "wohlbefinden", "persönlichkeit",
    "motivation", "resilienz", "lebensqualität", "einsamkeit", "burnout",
    "intelligenz", "kompetenzmessung", "leistungstest*",
    "primärdaten", "rohdaten",
    # fr
    "réponse à l'item", "psychométri*", "questionnaire", "auto-évaluation",
    "analyse factorielle", "rendement scolaire", "compréhension écrite",
    "vocabulaire", "compétence linguistique", "raisonnement", "capacité spatiale",
    "estime de soi", "dépression", "anxiété", "bien-être", "personnalité",
    "motivation", "résilience", "qualité de vie", "solitude", "épuisement",
    "intelligence", "aptitude",
    "données brutes", "données primaires",
    # nl
    "itemrespons*", "psychometri*", "vragenlijst*", "zelfrapportage",
    "factoranalyse", "schoolprestatie*", "begrijpend lezen", "woordenschat",
    "taalvaardigheid", "redeneer*", "ruimtelijk inzicht", "zelfwaardering",
    "depressie*", "angst", "welbevinden", "persoonlijkheid", "motivatie",
    "veerkracht", "levenskwaliteit", "eenzaamheid", "burn-out", "intelligentie",
    "vaardigheidstoets*", "leerlingtoets*",
    "ruwe data", "primaire data",
    # pt (2026-12-26, with id/tr/pl: first searches in these languages)
    "questionário*", "psicométric*", "escala de", "autorrelato", "análise fatorial",
    "depressão", "ansiedade", "autoestima", "bem-estar", "personalidade",
    "motivação", "resiliência", "qualidade de vida", "solidão", "esgotamento",
    "inteligência", "satisfação", "autoeficácia", "estresse", "letramento",
    "desempenho escolar", "compreensão leitora", "dados brutos",
    "dados primários", "respostas ao", "respondentes",
    # id
    "kuesioner", "angket", "psikometri*", "skala likert", "kecemasan", "depresi",
    "kesejahteraan psikologis", "motivasi", "kepuasan", "kepribadian",
    "efikasi diri", "resiliensi", "kualitas hidup", "kesepian", "literasi",
    "kecerdasan emosional", "hasil belajar", "minat beli", "responden",
    "data mentah", "data primer", "tabulasi data", "data penelitian",
    # tr
    "anket*", "ölçeği", "ölçeğinin", "psikometrik", "depresyon", "kaygı", "öz yeterlik",
    # pl
    "kwestionariusz*", "ankiet*", "psychometrycz*", "skala depresji", "skala lęku",
    # ru
    "опросник*", "анкет*", "психометрич*", "тревожност*", "депресси*",
]
# Scripts with no word boundaries (\b never fires between two CJK/Arabic
# characters, so these must be matched as bare substrings).
TRANSLATED_TERMS_NOBOUNDARY = [
    # zh
    "项目反应", "心理测量", "问卷", "自评", "因素分析", "学业成就", "成就测验",
    "阅读理解", "词汇", "语言能力", "推理", "空间能力", "自尊", "抑郁", "焦虑",
    "幸福感", "人格", "动机", "心理韧性", "生活质量", "孤独", "倦怠", "智力",
    "认知测验", "学生评估", "量表信效度",
    # ja
    "項目反応", "心理測定", "質問紙", "自己報告", "因子分析", "学業成績",
    "学力テスト", "読解力", "語彙", "言語能力", "推論", "空間能力", "自尊感情",
    "抑うつ", "不安", "幸福感", "性格", "動機づけ", "レジリエンス", "生活の質",
    "孤独感", "バーンアウト", "知能", "認知テスト",
    # ko
    "문항반응", "심리측정", "설문", "자기보고", "요인분석", "학업성취",
    "성취도 검사", "읽기 이해", "어휘", "언어 능력", "추론", "공간 능력",
    "자아존중감", "우울", "불안", "행복", "성격", "동기", "회복탄력성",
    "삶의 질", "외로움", "소진", "지능", "인지 검사",
    # ar
    "استجابة المفردة", "القياس النفسي", "استبيان", "التقرير الذاتي",
    "التحليل العاملي", "التحصيل الدراسي", "الفهم القرائي", "المفردات",
    "الكفاءة اللغوية", "الاستدلال", "القدرة المكانية", "تقدير الذات",
    "الاكتئاب", "القلق", "الرفاهية", "الشخصية", "الدافعية", "المرونة النفسية",
    "جودة الحياة", "الوحدة", "الاحتراق النفسي", "الذكاء",
]

# EXCLUSIONS: clinical/epidemiology study language. A construct word like
# "depression" pulls in huge amounts of MEDICAL research that studies the
# outcome without measuring it via item responses (e.g. "aspirin and risk of
# depression"). A title with any of these is blocked even if it names a
# construct, because it's a study ABOUT a condition, not item-response data.
EXCLUDE_TERMS = [
    "risk of", "cross-sectional", "case-control", "cohort study",
    "odds ratio", "hazard ratio", "relative risk", "prevalence", "incidence",
    "mortality", "meta-analysis", "systematic review", "biomarker",
    "comorbidit", "all-cause", "etiology", "aetiology", "pathogenesis",
    "association between",
]

# WIDELY-USED INSTRUMENTS — named scales used across thousands of studies.
# An instrument name is the highest-precision signal there is: a title saying
# "PHQ-9" or "Rosenberg" is almost certainly real item-response data. These
# pass on their own and also catch acronym-only titles (TROG, WAIS) that the
# construct terms miss. Add the instruments for the constructs you care about.
INSTRUMENT_TERMS = [
    # personality
    "big five inventory", "bfi", "neo-pi", "neo-ffi", "ipip", "hexaco",
    "eysenck personality", "epq", "16pf", "mbti", "dark triad", "sd3",
    "dirty dozen",
    # depression
    "beck depression", "bdi", "phq-9", "phq", "ces-d", "hamilton depression",
    "madrs", "geriatric depression", "gds",
    # anxiety
    "gad-7", "state-trait anxiety", "stai", "beck anxiety", "bai",
    "hospital anxiety and depression", "hads",
    # affect / well-being / life satisfaction
    "panas", "positive and negative affect", "satisfaction with life", "swls",
    "warwick-edinburgh", "wemwbs", "ryff",
    # self-esteem / stress / resilience / burnout / loneliness
    "rosenberg", "rses", "perceived stress scale", "pss", "brief cope",
    "connor-davidson", "cd-risc", "maslach burnout", "mbi", "ucla loneliness",
    # cognitive ability / intelligence
    "raven's progressive matrices", "progressive matrices", "wechsler", "wais",
    "wisc", "icar", "stanford-binet",
    # executive function tasks
    "stroop", "trail making", "flanker", "stop signal", "n-back",
    "brixton", "wisconsin card sorting", "tower of london", "tower of hanoi",
    "behavior rating inventory of executive function", "brief-a",
    # educational achievement / reading
    "woodcock-johnson", "dibels", "aimsweb", "kaufman assessment", "kabc",
    "dynamic indicators of basic early literacy",
    # values / language / large-scale assessments
    "schwartz values", "portrait values", "peabody picture vocabulary", "ppvt",
    "test for reception of grammar", "trog",
    "pisa", "timss", "pirls", "naep",
]

# Compile word-boundary matchers so short acronyms are safe (e.g. "irt" won't
# match inside "shirt", "bai" won't match inside "bait").
#
# A term ending in "*" is a STEM: it keeps the leading boundary and drops the
# trailing one, so "psychometri*" fires on psychometrisch, psychometrie and
# psychométrique. Without this the trailing \b made every stem entry in the
# vocabulary unreachable -- `\bpsychometri\b` cannot match "psychometrische",
# because the boundary has to fall between "i" and "s", which are both word
# characters. A dozen entries were written as stems and so had never matched
# anything in their lives: psychometri (in four languages), psicométric,
# depressiv, itemantwort, itemrespons, redeneer. Measured 2026-10-29 while
# asking why German-titled PsychArchives deposits fared worst at this gate;
# "Psychometrische Analyse eines Fragebogens" was being dropped.
#
# Stems must be at least 5 characters, which is what keeps the
# short-acronym guarantee above intact: a 3-letter stem would match inside
# unrelated words exactly as "bai" would match "bait".
def _matcher(terms):
    parts = []
    for t in terms:
        if t.endswith("*"):
            stem = t[:-1]
            if len(stem) < 5:
                raise ValueError(
                    f"stem {t!r} is too short to be safe as a prefix match")
            parts.append(re.escape(stem))
        else:
            parts.append(re.escape(t) + r"\b")
    return re.compile(r"\b(?:" + "|".join(parts) + r")")

_RE_INSTRUMENT = _matcher(INSTRUMENT_TERMS)
_RE_STRONG     = _matcher(STRONG_TERMS)
_RE_CONSTRUCT  = _matcher(CONSTRUCT_TERMS)
_RE_EXCLUDE    = _matcher(EXCLUDE_TERMS)
_RE_TRANS_LAT  = _matcher(TRANSLATED_TERMS_LATIN)
# No \b here on purpose -- see TRANSLATED_TERMS_NOBOUNDARY.
_RE_TRANS_NB   = re.compile(
    "|".join(re.escape(t) for t in TRANSLATED_TERMS_NOBOUNDARY))

# Supplementary-file titles: journal papers upload individual tables, figures,
# and data sheets as repository items. These are never standalone datasets and
# reliably have no downloadable tabular file. Block them unconditionally.
_RE_SUPPLEMENTARY = re.compile(
    r"^(?:table\s+\d+[_\s]|data\s+sheet\s+\d+[_\s]|"
    r"supplementary\s+(?:file|material|table|figure|data)\b|"
    r"figure\s+\d+[_\s]|appendix\s*\d*[_:\s])"
    # DataCite-specific: SAGE/Springer supplemental files named "sj-ext-N-jrnl-doi"
    r"|^sj-[a-z]+-\d+-"
    # Anything flagged mid-title as supplemental material for a paper
    r"|\bsupplemental\s+material\s+for\b"
    # Software/package files accidentally filed as datasets (.tar, version strings)
    r"|_\d+\.\d+\.\d+\.tar$",
    re.IGNORECASE
)


# Repositories that mint a DOI per version (Mendeley, figshare, Dryad) are
# collapsed by canonical_doi, so one deposit is one candidate. It and norm_doi
# live in reserved.py so the reserved-source guard and discovery normalize DOIs
# the same way.
from reserved import canonical_doi, hit_is_reserved, norm_doi  # noqa: E402,F401


@dataclass
class Hit:
    source: str
    title: str
    url: str
    doi: str = ""
    published: str = ""
    # The search term(s) that returned this hit, set by discover() (irw#4100).
    query: str = ""


# Joins the terms when several return one deposit. No logged query contains it.
QUERY_SEP = " | "


def join_queries(*values) -> str:
    """Union of QUERY_SEP-joined term strings, first seen first."""
    terms = [t.strip() for v in values for t in (v or "").split(QUERY_SEP)]
    return QUERY_SEP.join(dict.fromkeys(t for t in terms if t))


def is_relevant(h: Hit, enabled: bool, query: str = "") -> bool:
    """Relevant if the title names an instrument, or carries a strong/construct
    signal — and isn't clinical/epi study language. Word-boundary matched so
    short acronyms don't match inside other words. Ambiguous words don't pass.
    Named instruments override the exclusion gate: a validation study of the
    PHQ-9 in a clinical cohort still has the item-response data we want.

    `query` is the search term that surfaced this hit. A title that contains
    the very term we searched for is relevant by construction, and checking
    that is strictly better than widening the global vocabulary: it only
    admits "fatigue" for the fatigue query, not for every query. Without it
    the filter silently contradicted the search list -- measured 2026-08-25,
    87 of the 125 standing terms in irw_discover_monthly.TERM_LIST produced
    titles this function dropped, including 9 of the 15 weekly high-yield
    terms (grit, self-efficacy, resilience, procrastination, perceived
    stress, loneliness, life satisfaction, growth mindset, work engagement).
    The pipeline was searching for "grit" and discarding datasets titled
    "Grit" before triage ever saw them."""
    if not enabled:
        return True
    # figshare (and some DataCite records) carry HTML in the title, e.g.
    # "<p>Rasch analysis results for the Rasch model ...</p>". The
    # supplementary-file patterns below are anchored at "^", so the leading
    # "<p>" made every one of them unreachable and figure/table supplements
    # sailed through the gate to die at triage as no_usable_file.
    title = re.sub(r"<[^>]+>", " ", h.title).strip()
    # Supplementary file naming convention — never a standalone dataset, always
    # blocked regardless of content or instrument mentions.
    if _RE_SUPPLEMENTARY.search(title):
        return False
    text = title.lower()
    # Named instrument always passes — validation studies have the data.
    if _RE_INSTRUMENT.search(text):
        return True
    # Epi/medical study language blocks everything else.
    if _RE_EXCLUDE.search(text):
        return False
    if (_RE_STRONG.search(text) or _RE_CONSTRUCT.search(text)
            or _RE_TRANS_LAT.search(text) or _RE_TRANS_NB.search(title)):
        return True
    # The searched-for term itself, matched whole so "hope" does not fire
    # inside "hopeless" and a two-word term must appear as a phrase.
    q = (query or "").strip().lower()
    if len(q) >= 3:
        if re.search(r"(?<!\w)" + re.escape(q) + r"(?!\w)", text):
            return True
    return False


# ---------------------------------------------------------------------------
# Source connectors — each yields Hit objects, paginating to exhaustion.
# ---------------------------------------------------------------------------

def from_dataverse(query: str, max_pages: int = 5, per: int = 50):
    start = 0
    for _ in range(max_pages):
        try:
            r = requests.get(
                "https://dataverse.harvard.edu/api/search",
                params={"q": query, "type": "dataset", "per_page": per, "start": start},
                headers=UA, timeout=30)
            if r.headers.get("x-amzn-waf-action") == "challenge":
                raise SourceBlocked(
                    f"dataverse.harvard.edu is behind an AWS WAF JS "
                    f"bot-challenge (HTTP {r.status_code}, empty body) -- "
                    "site-wide, not query-specific; no header/retry fixes "
                    "this, needs Harvard to allowlist or the challenge to "
                    "lift")
            r.raise_for_status()
            data = r.json().get("data", {})
            items = data.get("items", [])
        except SourceBlocked:
            raise
        except Exception as e:
            raise SourceUnavailable(f"[dataverse] {e}") from e
        if not items:
            return
        for it in items:
            yield Hit("dataverse", it.get("name", ""), it.get("url", ""),
                      norm_doi(it.get("global_id", "")), it.get("published_at", ""))
        start += per
        if start >= data.get("total_count", 0):
            return
        time.sleep(0.5)


def from_zenodo(query: str, max_pages: int = 5, per: int = 25):
    query = query.replace("-", " ")   # Zenodo returns 400 on hyphenated queries
    for page in range(1, max_pages + 1):
        try:
            r = requests.get(
                "https://zenodo.org/api/records",
                params={"q": query, "size": per, "page": page, "type": "dataset"},
                headers=UA, timeout=30)
            r.raise_for_status()
            hits = r.json().get("hits", {}).get("hits", [])
        except Exception as e:
            raise SourceUnavailable(f"[zenodo] {e}") from e
        if not hits:
            return
        for h in hits:
            md = h.get("metadata", {})
            # Zenodo's InvenioRDM migration dropped links["html"]; the record
            # page is now links["self_html"]. Reading the old key yielded an
            # empty url for every hit, which made resolve_data_files() find no
            # files and retire the candidate as "no_tabular_file" -- 1,508 rows
            # (25% of the pool) in the 2026-08-27 repo sweep, silently.
            links = h.get("links", {})
            url = links.get("self_html") or links.get("html") or ""
            if not url and h.get("id"):
                url = f"https://zenodo.org/records/{h['id']}"
            yield Hit("zenodo", md.get("title", ""), url,
                      norm_doi(h.get("doi", "")), md.get("publication_date", ""))
        time.sleep(0.5)


def from_osf(query: str, max_pages: int = 5, per: int = 50):
    url = "https://api.osf.io/v2/nodes/"
    params = {"filter[tags]": query, "page[size]": per}
    for _ in range(max_pages):
        # OSF 502s intermittently on deep pages (page>=4) of broad tag queries.
        # Without a retry that one page cost the whole term: "depression" lost
        # osf on the 2026-09-21, -28 and -29 weekly runs, every time at page 4.
        for attempt in range(4):
            try:
                r = requests.get(url, params=params, headers=UA, timeout=30)
                if r.status_code >= 500 and attempt < 3:
                    time.sleep(5 * (attempt + 1))
                    continue
                r.raise_for_status()
                body = r.json()
                break
            except requests.Timeout:
                if attempt < 3:
                    time.sleep(5 * (attempt + 1))
                    continue
                raise SourceUnavailable("[osf] timeout after 4 attempts")
            except Exception as e:
                raise SourceUnavailable(f"[osf] {e}") from e
        for node in body.get("data", []):
            a = node.get("attributes", {})
            yield Hit("osf", a.get("title", ""),
                      node.get("links", {}).get("html", ""),
                      "", a.get("date_created", ""))
        nxt = body.get("links", {}).get("next")
        if not nxt:
            return
        url, params = nxt, {}
        time.sleep(0.5)


def from_dryad(query: str, max_pages: int = 5, per: int = 50):
    for page in range(1, max_pages + 1):
        try:
            r = requests.get(
                "https://datadryad.org/api/v2/search",
                params={"q": query, "per_page": per, "page": page},
                headers=dryad_headers(UA), timeout=30)
            r.raise_for_status()
            sets = r.json().get("_embedded", {}).get("stash:datasets", [])
        except Exception as e:
            raise SourceUnavailable(f"[dryad] {e}") from e
        if not sets:
            return
        for d in sets:
            yield Hit("dryad", d.get("title", ""),
                      f"https://datadryad.org/dataset/{d.get('identifier','')}",
                      norm_doi(d.get("identifier", "")),
                      d.get("publicationDate", ""))
        time.sleep(0.5)


def from_figshare(query: str, max_pages: int = 5, per: int = 50):
    for page in range(1, max_pages + 1):
        try:
            r = requests.post(
                "https://api.figshare.com/v2/articles/search",
                json={"search_for": query, "page_size": per, "page": page,
                      "item_type": 3},  # 3 = dataset
                headers=UA, timeout=30)
            r.raise_for_status()
            arts = r.json()
        except Exception as e:
            raise SourceUnavailable(f"[figshare] {e}") from e
        if not arts:
            return
        for a in arts:
            yield Hit("figshare", a.get("title", ""), a.get("url_public_html", ""),
                      norm_doi(a.get("doi", "")), a.get("published_date", ""))
        time.sleep(0.5)


def from_gesis(query: str, max_pages: int = 5, per: int = 25):
    """GESIS Vitrine API — Elasticsearch-backed social/behavioral science archive."""
    for page in range(max_pages):
        try:
            r = requests.get(
                "https://api.vitrine.gesis.org/search/gesis-soda/_search",
                params={"q": query, "size": per, "from": page * per},
                headers=UA, timeout=30)
            r.raise_for_status()
            data = r.json()
            hits = data.get("hits", {}).get("hits", [])
        except Exception as e:
            raise SourceUnavailable(f"[gesis] {e}") from e
        if not hits:
            return
        for h in hits:
            s = h.get("_source", {})
            title_obj = s.get("title", {})
            title = title_obj.get("en") or title_obj.get("pref", "")
            handles = s.get("handles", [])
            doi = handles[0].get("notation", "") if handles else ""
            url = handles[0].get("url", "") if handles else ""
            pubs = s.get("publications", [{}])
            published = pubs[0].get("startDate", "") if pubs else ""
            yield Hit("gesis", title, url, norm_doi(doi), published)
        total = data.get("hits", {}).get("total", {}).get("value", 0)
        if (page + 1) * per >= total:
            return
        time.sleep(0.5)


# Publishers already covered by other connectors — skip their DataCite records
# to avoid duplicate candidates (DOI dedup catches exact matches, but publisher
# filtering avoids pulling in thousands of Zenodo/Figshare records we already have).
_DATACITE_SKIP = {
    "zenodo", "figshare", "dryad data", "harvard dataverse",
    "open science framework", "osf", "mendeley data",
    # PsychArchives, as DataCite labels it (publisher string checked against
    # prefix 10.23668 on 2026-10-29). Before from_psycharchives existed this
    # was the ONLY route by which its records reached us, and all 35 of them
    # died because DataCite's record carries no file list and no usable
    # licence for a DSpace item -- see that connector's docstring.
    "leibniz institute for psychology", "zpid", "psycharchives",
}

# Which _DATACITE_SKIP publisher strings belong to which connector. When that
# connector is BLOCKED, its publishers stop being duplicates and become the only
# way to see that repository at all -- so the skip lifts and DataCite backfills
# it. This is what saves a run like 2026-08-17, where Harvard's site-wide WAF
# challenge made dataverse unreachable while DataCite still indexed 321 Harvard
# Dataverse hits for "personality" alone. Restores itself automatically: nothing
# is blocked next run, nothing is un-skipped.
_DATACITE_FALLBACK_FOR = {
    "dataverse":       {"harvard dataverse"},
    "zenodo":          {"zenodo"},
    "figshare":        {"figshare"},
    "dryad":           {"dryad data"},
    "mendeley":        {"mendeley data"},
    "osf":             {"open science framework", "osf"},
    "scholars_portal": {"scholars portal", "scholars portal dataverse"},
    "surf":            {"surf"},
    "aussda":          {"aussda", "austrian social science data archive"},
    "psycharchives":   {"leibniz institute for psychology", "zpid",
                        "psycharchives"},
}


# DOI prefixes for repositories that surface through DataCite (labelled
# `dataverse`) but that no connector here can actually reach, so every
# candidate from them is a guaranteed dead end. Unlike _DATACITE_SKIP, these
# are NOT duplicates of a dedicated connector and there is nothing to back
# fill -- they are dropped at discovery so they never consume a triage slot
# or get burned into repo_triage_seen_keys.csv on a verdict that reflects the
# connector rather than the dataset.
#
# Measured cost of not doing this: the 2026-08-31 weekly run triaged 60
# candidates and 49 of them (82%) were 10.3886, all no_usable_file. The
# 2026-08-29 non-Latin prefilter produced 180 `resolve_error:FileListUnreachable`
# rows, all of them these two prefixes. See TODO.md.
#
#   10.3886 -- openICPSR. Landing page is a real dataset but files are behind
#              an authenticated ICPSR download; there is no open API.
#   10.6141 -- SRDA, Taiwan's Survey Research Data Archive (Academia Sinica).
#              Not a Dataverse despite the label; access is registration-gated,
#              which would likely make it license-blocked even if reachable.
#
# If either ever gets a working connector, drop its prefix here and the
# candidates come back on the next run (they are not in the seen-keys ledger).
_UNREACHABLE_DOI_PREFIXES = ("10.3886/", "10.6141/")


def _unreachable_repo(doi: str) -> bool:
    """True if `doi` belongs to a repository no connector can fetch files from."""
    return bool(doi) and doi.lower().startswith(_UNREACHABLE_DOI_PREFIXES)


def _effective_datacite_skip() -> set[str]:
    """_DATACITE_SKIP minus the publishers whose own connector is blocked.

    Note this is evaluated per query, not once per run: a source that blocks on
    query 1 has its DataCite backfill active from query 2 on. Only if DataCite
    is ordered BEFORE the blocked source in --sources does the very first query
    miss the backfill, which costs one query's worth of that publisher."""
    skip = set(_DATACITE_SKIP)
    for src in blocked_sources():
        skip -= _DATACITE_FALLBACK_FOR.get(src, set())
    return skip


def from_datacite(query: str, max_pages: int = 5, per: int = 25):
    """DataCite REST API — aggregates datasets from ICPSR, UK Data Service, DANS,
    and hundreds of other repositories not covered by the other connectors."""
    skip = _effective_datacite_skip()
    if skip != _DATACITE_SKIP:
        print(f"  [datacite] backfilling for blocked source(s): "
              f"{', '.join(sorted(_DATACITE_SKIP - skip))}", flush=True)
    for page in range(1, max_pages + 1):
        try:
            r = requests.get(
                "https://api.datacite.org/dois",
                params={"query": query, "resource-type-id": "dataset",
                        "page[size]": per, "page[number]": page},
                headers=UA, timeout=30)
            r.raise_for_status()
            data = r.json()
            items = data.get("data", [])
        except Exception as e:
            raise SourceUnavailable(f"[datacite] {e}") from e
        if not items:
            return
        for item in items:
            a = item.get("attributes", {})
            publisher = a.get("publisher", "").lower()
            if any(s in publisher for s in skip):
                continue
            titles = a.get("titles", [{}])
            title = titles[0].get("title", "") if titles else ""
            doi = a.get("doi", "")
            url = a.get("url", "") or f"https://doi.org/{doi}"
            published = str(a.get("publicationYear", ""))
            # Strip version suffixes (e.g. 10.3886/icpsr21661.v3) for cleaner dedup
            doi_norm = re.sub(r"\.v\d+$", "", norm_doi(doi))
            yield Hit("datacite", title, url, doi_norm, published)
        meta = data.get("meta", {})
        if page >= meta.get("totalPages", 1):
            return
        time.sleep(0.5)



def from_mendeley(query: str, max_pages: int = 5, per: int = 25):
    """Mendeley Data, via DataCite's index of its DOI prefix 10.17632.

    Mendeley's own search API needs OAuth, but every Mendeley deposit is
    registered with DataCite under prefix 10.17632, which is queryable with no
    key. Measured actionable rate is the highest of any source wired up here --
    5 good + 21 worth_retrying out of 117 candidates on 2026-08-25 (22%),
    against PLOS ONE's ~1% good -- which is why it gets a dedicated connector
    rather than being left to the generic DataCite sweep, where its records
    compete with every other publisher's for the same page budget.

    Two Mendeley-specific details:

    * **Versioned and unversioned DOIs are both returned.** A deposit appears
      as 10.17632/abc123.1 and again as 10.17632/abc123. `norm_doi` strips a
      `.v3`-style suffix but not Mendeley's bare `.1`, so without the extra
      strip here every deposit arrives twice and each version is triaged
      separately.
    * Only the base DOI resolves to the landing page used downstream, so the
      stripped form is what is yielded.
    """
    seen = set()
    for page in range(1, max_pages + 1):
        try:
            r = requests.get(
                "https://api.datacite.org/dois",
                params={"query": query, "prefix": "10.17632",
                        "resource-type-id": "dataset",
                        "page[size]": per, "page[number]": page},
                headers=UA, timeout=30)
            r.raise_for_status()
            data = r.json()
            items = data.get("data", [])
        except Exception as e:
            # Deliberately raises SourceUnavailable, not SourceBlocked, unlike
            # the connectors that talk to a repository directly. This one's
            # transport IS DataCite, so hard-blocking here would block
            # from_datacite too -- and _DATACITE_FALLBACK_FOR["mendeley"] would
            # then be pointing the backfill at the very host that just failed.
            # Per-query is the right scope: the failure is recorded against
            # this term without taking DataCite out of the run.
            raise SourceUnavailable(f"[mendeley] {e}") from e
        if not items:
            return
        for item in items:
            a = item.get("attributes", {})
            titles = a.get("titles", [{}])
            title = titles[0].get("title", "") if titles else ""
            doi = norm_doi(a.get("doi", ""))
            # Mendeley versions its DOIs as `<base>.1`, `<base>.2`; the base
            # DOI is the stable identity and the only form that resolves.
            doi = re.sub(r"\.\d+$", "", doi)
            if not doi or doi in seen:
                continue
            seen.add(doi)
            slug = doi.split("/")[-1]
            url = f"https://data.mendeley.com/datasets/{slug}"
            published = str(a.get("publicationYear", ""))
            yield Hit("mendeley", title, url, doi, published)
        meta = data.get("meta", {})
        if page >= meta.get("totalPages", 1):
            return
        time.sleep(0.5)

def _dataverse_connector(name: str, base_url: str):
    """Generate a Dataverse-compatible source function for a given instance."""
    def fn(query: str, max_pages: int = 5, per: int = 50):
        start = 0
        for _ in range(max_pages):
            try:
                r = requests.get(
                    f"{base_url}/api/search",
                    params={"q": query, "type": "dataset", "per_page": per, "start": start},
                    headers=UA, timeout=30)
                r.raise_for_status()
                data = r.json().get("data", {})
                items = data.get("items", [])
            except Exception as e:
                raise SourceUnavailable(f"[{name}] {e}") from e
            if not items:
                return
            for it in items:
                yield Hit(name, it.get("name", ""), it.get("url", ""),
                          norm_doi(it.get("global_id", "")), it.get("published_at", ""))
            start += per
            if start >= data.get("total_count", 0):
                return
            time.sleep(0.5)
    fn.__name__ = f"from_{name}"
    return fn


from_scholars_portal = _dataverse_connector(
    "scholars_portal", "https://dataverse.scholarsportal.info")
from_surf            = _dataverse_connector("surf", "https://dataverse.nl")
from_aussda          = _dataverse_connector("aussda", "https://data.aussda.at")


_PSYCHARCHIVES_REST = "https://www.psycharchives.org/rest"

# dc.type values that mark a PsychArchives record as primary response data.
# The repository also holds articles, preprints, preregistrations, code and
# -- confusingly for us -- `test`, which is ZPID's Open Test Archive:
# instrument documentation and blank questionnaires, i.e. item TEXT with no
# responses attached. Those are valuable (444 records, 164 of them CC-BY-SA
# 4.0) but they belong to the itemtext pipeline and its rights register, not
# to a response-data sweep, so this connector does not surface them.
_PSYCHARCHIVES_DATA_TYPES = {"researchdata", "dataset"}

# Searched in order; a record found by both is yielded once.
_PSYCHARCHIVES_FIELDS = ("dc.title", "dc.description.abstract")

_RE_PSYCHARCHIVES_DOI = re.compile(r"(10\.\d{4,9}/[^\s\"\'<>]+)")


def _psycharchives_meta(item: dict) -> dict:
    """Flatten DSpace's `[{key, value}]` metadata list.

    Keys repeat (three authors, two abstracts, and -- the one that matters
    here -- two `dc.identifier.uri` values, one handle and one DOI), so this
    keeps a list per key rather than the first value. PsychArchives records
    carry no `dc.identifier.doi` field at all; the DOI is only ever the
    `dx.doi.org` member of that identifier pair."""
    out: dict[str, list[str]] = {}
    for m in item.get("metadata") or []:
        k, v = m.get("key") or "", m.get("value") or ""
        if k:
            out.setdefault(k, []).append(v)
    return out


def _psycharchives_first(md: dict, key: str) -> str:
    vals = md.get(key) or []
    return vals[0] if vals else ""


def from_psycharchives(query: str, max_pages: int = 5, per: int = 50):
    """PsychArchives -- the Leibniz Institute for Psychology (ZPID) repository.

    Added 2026-10-29, after the connector audit Ben asked for against
    daniellakens.blogspot.com's repository comparison. This was not a new
    repository to us so much as a hole we were already paying for: 35 of its
    DOIs had reached `repo_triage_seen_keys.csv` through the DataCite
    connector and every one died, 26 of them as "licence unknown is not
    cc0/cc-by/cc-by-sa" and 23 as `no_usable_file`, for zero shipped tables.
    Both verdicts were about us, not the deposits -- no resolver listed its
    files and nothing read its licence field. Measured at the time: the
    Research Data collection holds 1,051 records, and of the first 400,
    105 are CC-BY 4.0 and 97 CC-BY-SA 4.0 (~52% explicitly open), against
    139 `restrictedAccess` Scientific Use License ones that the licence gate
    skips by itself. It is discipline-specific psychology primary data, which
    is a better prior than anything else we query.

    DSpace 6, so `/rest/filtered-items` is the only search there is -- no
    free-text endpoint, no Solr. That is enough: the metadata filter ANDs,
    so each query runs as `<field> contains <term>` AND `dc.type equals
    researchData`, server-side, once per field in _PSYCHARCHIVES_FIELDS. The
    type filter is approximate (a `code` record leaks through roughly one in
    twenty), hence the second, local type check below.

    `item-count` in the response is the size of the page returned, NOT a
    total, so pagination runs until a short page arrives rather than against
    a count.
    """
    seen_uuids: set[str] = set()
    for field in _PSYCHARCHIVES_FIELDS:
        for page in range(max_pages):
            params = {
                "query_field[]": [field, "dc.type"],
                "query_op[]":    ["contains", "equals"],
                "query_val[]":   [query, "researchData"],
                "expand": "metadata",
                "limit":  str(per),
                "offset": str(page * per),
            }
            try:
                r = requests.get(f"{_PSYCHARCHIVES_REST}/filtered-items",
                                 params=params,
                                 headers={**UA, "Accept": "application/json"},
                                 timeout=45)
                r.raise_for_status()
                items = r.json().get("items") or []
            except Exception as e:
                raise SourceUnavailable(f"[psycharchives] {e}") from e
            if not items:
                break
            for it in items:
                uuid = it.get("uuid") or ""
                if uuid and uuid in seen_uuids:
                    continue
                seen_uuids.add(uuid)
                md = _psycharchives_meta(it)
                dctype = _psycharchives_first(md, "dc.type").strip().lower()
                if dctype.replace(" ", "") not in _PSYCHARCHIVES_DATA_TYPES:
                    continue
                doi = ""
                for uri in md.get("dc.identifier.uri") or []:
                    if "doi.org" in uri:
                        m = _RE_PSYCHARCHIVES_DOI.search(uri)
                        if m:
                            doi = norm_doi(m.group(1))
                            break
                handle = it.get("handle") or ""
                # The item page is the resolver's entry point, and a handle
                # redirects to it, so prefer the form we can read directly.
                url = (f"https://www.psycharchives.org/en/item/{uuid}" if uuid
                       else f"https://hdl.handle.net/{handle}" if handle
                       else (f"https://doi.org/{doi}" if doi else ""))
                title = it.get("name") or _psycharchives_first(md, "dc.title")
                yield Hit("psycharchives", title, url, doi,
                          _psycharchives_first(md, "dc.date.issued")[:10])
            if len(items) < per:
                break
            time.sleep(0.5)


def _dig(obj, *keys, default=None):
    """`obj[k1][k2]...`, treating an explicit JSON `null` as absent.

    `{}.get(k, {})` only substitutes the default when the key is MISSING. When
    a key is present with the value `null` -- which is exactly how OpenAIRE
    reports an empty result set (`{"response": {"results": null}}`) -- it
    returns None, and the next `.get` raises
    `'NoneType' object has no attribute 'get'`. In `from_openaire` that
    exception became a `SourceUnavailable`, so a query that OpenAIRE answered
    with "nothing found" was recorded as "source not searched". It cost 28 of
    the 134 queries in the 2026-10-28 sweep -- not as lost candidates, since
    there were none, but as a wrong account of the run's own coverage.
    """
    for k in keys:
        if not isinstance(obj, dict):
            return default
        obj = obj.get(k)
        if obj is None:
            return default
    return obj


def from_openaire(query: str, max_pages: int = 5, per: int = 25):
    """OpenAIRE — European open research aggregator (EU-funded datasets)."""
    for page in range(1, max_pages + 1):
        try:
            r = requests.get(
                "https://api.openaire.eu/search/datasets",
                params={"keywords": query, "size": per, "page": page, "format": "json"},
                headers=UA, timeout=30)
            r.raise_for_status()
            data = r.json()
            results = _dig(data, "response", "results", "result", default=[])
            total = int(_dig(data, "response", "header", "total", "$",
                             default=0) or 0)
        except Exception as e:
            raise SourceUnavailable(f"[openaire] {e}") from e
        if not results:
            return
        if isinstance(results, dict):      # a single hit comes back unwrapped
            results = [results]
        for res in results:
            md = _dig(res, "metadata", "oaf:entity", "oaf:result", default={})
            t = md.get("title", [])
            if isinstance(t, list) and t:
                title = t[0].get("$", "")
            elif isinstance(t, dict):
                title = t.get("$", "")
            else:
                title = ""
            pids = md.get("pid", [])
            doi = ""
            for p in (pids if isinstance(pids, list) else [pids]):
                if isinstance(p, dict) and p.get("@classid") == "doi":
                    doi = p.get("$", "")
                    break
            url_obj = md.get("url", {})
            url = url_obj.get("$", "") if isinstance(url_obj, dict) else ""
            if not url and doi:
                url = f"https://doi.org/{doi}"
            dates = md.get("dateofacceptance", {})
            published = dates.get("$", "")[:10] if isinstance(dates, dict) else ""
            yield Hit("openaire", title, url, norm_doi(doi), published)
        if page * per >= total:
            return
        time.sleep(0.5)


# Also update skip list so DataCite doesn't duplicate our new Dataverse instances
_DATACITE_SKIP.update({"scholars portal", "scholars portal dataverse", "surf",
                        "aussda", "austrian social science data archive"})


SOURCES = [from_dataverse, from_zenodo, from_osf, from_dryad, from_figshare,
           from_datacite, from_mendeley, from_psycharchives]

# from_surf (DataverseNL) and from_scholars_portal were DROPPED from the
# default set on 2026-10-29 (ben-domingue: "we should kill surf and
# scholars_portal"), after the question the 10-27 sweep raised was finally
# measured. Shipped-table rate per source over all 6,593 rows of
# `leads/*.csv`: mendeley 16.6%, datacite 13.3%, figshare 11.0%, dataverse
# 8.1%, zenodo 4.3%, osf 3.6% -- then scholars_portal 0.8% (1 of 123) and
# surf 0.4% (1 of 279). surf was also the single most expensive connector
# per shipped table: 237 of the 10-27 sweep's 1,332 candidates, 33 of them
# straight HTTP 403, and 59 of its 279 lead rows `blocked_access`.
#
# They stay wired for `--sources surf ...` / `--sources scholars_portal ...`
# and they stay in `_DATACITE_SKIP`, so killing the direct query does not
# re-admit the same records through the DataCite aggregator. Re-measure
# before putting either back; the four `data/*.py` scripts citing
# 10.34894/dataverse.nl are what a 0.4% rate buys over five months.

# Opt-in only -- reachable with `--sources openaire ...`, deliberately NOT in
# SOURCES. OpenAIRE is an aggregator like DataCite (it re-indexes Zenodo,
# figshare, SAGE, national repositories, sciencedb.cn, ...), so folding it
# into the default set would multiply every scheduled run's cost for a large
# fraction of records the dedicated connectors already return. It does reach
# hosts nothing else does, though, which is why it's wired up at all: before
# 2026-08-25 from_openaire() was defined but absent from SOURCES *and*
# SOURCE_MAP, i.e. dead code no run could ever call.
#
# from_gesis() is deliberately still not wired: as of 2026-08-25 the GESIS
# Vitrine endpoint it calls returns HTTP 403 for every query, so it yields
# nothing. Fix the endpoint before adding it here.
OPTIONAL_SOURCES = [from_openaire, from_surf, from_scholars_portal,
                    from_aussda]

SOURCE_MAP = {fn.__name__.replace("from_", ""): fn
              for fn in SOURCES + OPTIONAL_SOURCES}


# ---------------------------------------------------------------------------
# Orchestration
# ---------------------------------------------------------------------------

# IRW dictionary: authoritative list of what is already in the warehouse.
DICT_SHEET_URL = (
    "https://docs.google.com/spreadsheets/d/"
    "1nhPyvuAm3JO8c9oa1swPvQZghAvmnf4xlYgbvsFH99s/export?format=csv&gid=0"
)


_URL_DOI_RX = re.compile(r"10\.\d{4,9}/[^\s\"'<>,;|\]\[(){}&#?]+", re.I)


def _extract_doi_from_url(url: str) -> str | None:
    """Best-effort extraction of a normalised deposit DOI from a data
    repository URL.

    The repository forms matter because the dictionary often records a
    deposit ONLY by its landing page, next to the paper's DOI (#3573):
    `mellat_2022_*` carries 10.1080/19349637.2022.2121239 as its DOI and
    data.mendeley.com/datasets/nr9388gbzf as its URL, so unless the URL is
    turned back into 10.17632/nr9388gbzf the deposit stays discoverable. The
    same goes for the build scripts' API and download URLs
    (zenodo.org/api/records/N/files/..., data.mendeley.com/public-files/...)."""
    if not url:
        return None
    # doi.org resolver
    m = re.search(r'doi\.org/(.+?)(?:\s|$)', url)
    if m:
        return norm_doi(m.group(1))
    # Harvard Dataverse persistent ID
    m = re.search(r'persistentId=doi:(.+?)(?:&|$)', url, re.I)
    if m:
        return norm_doi(m.group(1))
    # OSF project page, any sub-page (/files/osfstorage, /overview,
    # ?view_only=) or the v2 API node URL. Node ids are five characters.
    m = re.search(r'osf\.io/(?:v2/nodes/)?([a-z0-9]{5})(?=[/?#]|$)', url, re.I)
    if m:
        return norm_doi(f'10.17605/osf.io/{m.group(1)}')
    # Zenodo record page (old /record/N and current /records/N) or API URL
    m = re.search(r'zenodo\.org/(?:api/)?records?/(\d+)', url)
    if m:
        return norm_doi(f'10.5281/zenodo.{m.group(1)}')
    # Mendeley Data landing page, public-files download or public-api URL
    m = re.search(r'data\.mendeley\.com/(?:[a-z-]+/)?datasets/([a-z0-9]{10})(?![a-z0-9])',
                  url, re.I)
    if m:
        return norm_doi(f'10.17632/{m.group(1)}')
    # Figshare article page (any subdomain). Real URLs have a variable number
    # of path segments between "articles/" and the numeric ID -- at minimum
    # a type segment ("dataset"), often also a title slug
    # (.../articles/dataset/Some_Title_Here/19158812) -- so anchor on the
    # trailing digits rather than assuming exactly one segment in between.
    m = re.search(r'figshare\.com/articles/.+?(\d+)(?:\.v\d+)?/?(?:[?#]|$)', url)
    if m:
        return norm_doi(f'10.6084/m9.figshare.{m.group(1)}')
    # Anything else that carries a DOI in its path or query (Dryad's
    # /dataset/doi:10.5061/..., other Dataverses, journal SI file links).
    m = _URL_DOI_RX.search(url)
    if m:
        return norm_doi(m.group(0).rstrip("./"))
    return None


def _load_existing_irw_dois() -> set:
    """Fetch DOIs of datasets already in the IRW dictionary Google Sheet."""
    try:
        r = requests.get(DICT_SHEET_URL, timeout=15)
        r.raise_for_status()
        reader = csv.DictReader(r.text.splitlines())
        dois = set()
        for row in reader:
            url_doi = _extract_doi_from_url(row.get("URL (for data)", ""))
            if url_doi:
                dois.add(url_doi)
            paper_doi = norm_doi(row.get("DOI (for paper)", "") or "")
            if "/" in paper_doi and " " not in paper_doi:
                dois.add(paper_doi)
        return dois
    except Exception as e:
        print(f"[warn] Could not fetch IRW dictionary from Google Sheet: {e}",
              file=sys.stderr)
        return set()


def _load_human_review_exclusions() -> set:
    """Load DOIs already logged as a human_review row in a past batch.

    Reads every human_review/*.csv (the permanent archive replacing the old
    "human eye" queue-sheet tab, deprecated 2026-08-12) relative to cwd — the
    pipeline is always run from inside automated_finding/, same assumption
    _load_existing_irw_dois() and everything else here already makes. A file
    without a `doi` column (unlikely, but tolerate it) contributes nothing
    rather than erroring.
    """
    dois = set()
    for path in glob.glob(os.path.join("human_review", "*.csv")):
        try:
            with open(path, newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                if not reader.fieldnames or "doi" not in reader.fieldnames:
                    continue
                # googlesheet_humaneye.csv is the export of the retired "human
                # eye" queue tab. It is NOT a record of decisions: of its 4,833
                # rows only 31 ever got a Decision and 32 an Evaluator -- the
                # tab was retired in 2026-08-12 precisely because nobody could
                # work through it. Excluding all of it turned an unworked
                # backlog into a permanent blocklist, hiding ~2,300 candidates
                # from every future discovery run. Only the rows somebody
                # actually adjudicated count as reviewed; the rest stay
                # discoverable. (The per-batch human_review_*.csv files keep
                # their original exclude-everything semantics.)
                decision_col = next(
                    (c for c in reader.fieldnames if c.startswith("Decision")), None)
                gate = decision_col if os.path.basename(path).startswith(
                    "googlesheet_") else None
                for row in reader:
                    # Only the three real decision values count. Some rows in
                    # that sheet are column-shifted (a title or a source name
                    # landed in the Decision cell), and those are not decisions.
                    if gate and (row.get(gate) or "").strip().lower() not in (
                            "yes", "no", "maybe"):
                        continue
                    d = norm_doi(row.get("doi", "") or "")
                    if "/" in d and " " not in d:
                        dois.add(d)
        except Exception as e:
            print(f"[warn] Could not read {path}: {e}", file=sys.stderr)
    return dois


CONJ_LEDGER = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           os.pardir, "data", "conjoint", "candidates.csv")


def _load_conj_ledger_exclusions(path: str = CONJ_LEDGER) -> set:
    """DOIs already in the conjoint ledger, data/conjoint/candidates.csv.

    Conjoint leads are routed there (irw_retriage_ha.route_conjoints, #2887)
    rather than to human_review/, so without this every run would re-surface
    and re-triage them. Any status counts: todo, built, uploaded and held rows
    are all decided or queued in the conj source."""
    dois = set()
    try:
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                d = norm_doi(row.get("doi", "") or "")
                if "/" in d and " " not in d:
                    dois.add(d)
    except FileNotFoundError:
        pass
    except Exception as e:
        print(f"[warn] Could not read {path}: {e}", file=sys.stderr)
    return dois


_HERE = os.path.dirname(os.path.abspath(__file__))
# Every dictionary file stage_dict_row.py writes, one per source. These are the
# repo's own record of rows this pipeline has STAGED; they reach the dictionary
# Google Sheet only when metadata/02_biblio.R next runs.
STAGED_DICT_FILES = (
    "dictionary_auto.csv", "dictionary_auto_comps.csv",
    "dictionary_auto_nom.csv", "dictionary_auto_sim.csv",
    "dictionary_auto_conj.csv",
)


def _load_staged_dict_exclusions(names=STAGED_DICT_FILES) -> set:
    """DOIs this pipeline has already staged a dictionary row for.

    `_load_existing_irw_dois()` reads the live dictionary SHEET, and a row
    staged by `stage_dict_row.py` only reaches that sheet when
    `metadata/02_biblio.R` next runs. In between -- which can be a week -- a
    deposit this pipeline has already processed is still discoverable, and the
    next sweep re-surfaces it as a fresh candidate. Three of the 106 leads in
    the 2026-10-28 re-triage were exactly that (`10.7910/DVN/EL4KPR` ->
    gries_2011_moral_foundations, `10.7910/DVN/ZXQBC7` -> rimisp_2021_*,
    `10.5281/zenodo.17802433` -> wenzke_2025_*), and only the Write-tool guard
    on an existing `data/*.py` stopped a second script being written for the
    first of them. It is the same shape as the 2026-08-12 double-ship of
    10.7717/peerj.16295, which SKILL.md Step 3 warns about: the seen ledgers
    catch re-discovery within a connector, not a deposit already shipped by
    another route.

    Both DOI columns are read, because a deposit's own DOI lands in
    `DOI (for data)` and a paper's in `DOI (for paper)`.
    """
    dois = set()
    for name in names:
        path = os.path.join(_HERE, name)
        try:
            with open(path, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    for col in ("DOI (for data)", "DOI (for paper)"):
                        d = norm_doi(row.get(col, "") or "")
                        if "/" in d and " " not in d:
                            dois.add(d)
                    url_doi = _extract_doi_from_url(row.get("URL (for data)", ""))
                    if url_doi:
                        dois.add(url_doi)
        except FileNotFoundError:
            continue
        except Exception as e:
            print(f"[warn] Could not read {path}: {e}", file=sys.stderr)
    return dois


BIBLIO_CSV = os.path.join(_HERE, os.pardir, "metadata", "biblio.csv")


def _load_biblio_exclusions(path: str = BIBLIO_CSV) -> set:
    """Paper DOI, data DOI and data-URL deposit DOI of every row in
    metadata/biblio.csv.

    The dictionary sheet has no data-DOI column at all, so a shipped table
    whose deposit is recorded only as `DOI__for_data_` (andreu_sanchez_2023_*,
    10.5281/zenodo.8057093) was invisible to the sheet-only check (#3573).
    biblio.csv is also the committed copy, so it still works when the sheet
    fetch fails."""
    dois = set()
    try:
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                for col in ("DOI__for_paper_", "DOI__for_data_"):
                    d = norm_doi(row.get(col, "") or "")
                    if "/" in d and " " not in d:
                        dois.add(d)
                url_doi = _extract_doi_from_url(row.get("URL__for_data_", "") or "")
                if url_doi:
                    dois.add(url_doi)
    except FileNotFoundError:
        pass
    except Exception as e:
        print(f"[warn] Could not read {path}: {e}", file=sys.stderr)
    return dois


BUILD_SCRIPT_GLOBS = ("*.py", "*.R", "*.r")
# DOI prefixes of data repositories: a deposit under one of these names data,
# never an instrument paper, so a build script mentioning it anywhere counts.
_DATA_REPO_PREFIXES = (
    "10.5281/",   # Zenodo
    "10.17605/",  # OSF
    "10.17632/",  # Mendeley Data
    "10.6084/",   # figshare (incl. journal SI portals)
    "10.7910/",   # Harvard Dataverse
    "10.5061/",   # Dryad
    "10.34894/",  # DataverseNL
    "10.17026/",  # DANS
    "10.15139/",  # Odum / UNC Dataverse
    "10.4121/",   # 4TU.ResearchData
    "10.3886/",   # ICPSR / openICPSR
    "10.11587/",  # AUSSDA
    "10.5683/",   # Borealis (Scholars Portal)
    "10.23668/",  # PsychArchives
    "10.5255/",   # UK Data Service
    "10.4232/",   # GESIS
    "10.6071/",   # UC Merritt / Dryad (UC)
    "10.17639/",  # Nottingham Research Data Management Repository
    "10.33009/",  # LDbase
)
_SCRIPT_URL_RX = re.compile(r"https?://[^\s\"'<>,;|\]\[(){}]+", re.I)
# A header line declaring where a script's data comes from, or the paper its
# table belongs to: "# Source: https://zenodo.org/records/N", "# Data:
# Mendeley Data ... doi", "Dataset (OSF): https://osf.io/abcde", "# Paper:
# https://link.springer.com/article/10.1007/...", "# DOI: 10.29059/...".
# Comment or docstring, any case. "doi:10.x" written inline as a DOI URI
# ("##doi:10.1017/S0007...; a 48-column subset") is a citation, not a label.
_SOURCE_LINE_RX = re.compile(
    r"^\s*(?:#+'?|\"{3}|'{3})?\s*(?:source|data|dataset|deposit|download|"
    r"repository|raw data|data source|paper|doi(?!:10\.))\b[^:\n]{0,40}:", re.I)


def _python_code_strings(text: str) -> str | None:
    """The string literals a Python script's code uses, without comments or
    docstrings; None if it does not parse."""
    import ast
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return None
    # A string standing alone as a statement is a docstring (or a bare
    # comment-string), not something the code reads.
    skip = {id(n.value) for n in ast.walk(tree)
            if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)}
    out = [n.value for n in ast.walk(tree)
           if isinstance(n, ast.Constant) and isinstance(n.value, str)
           and id(n) not in skip]
    return "\n".join(out)


def _r_code_text(text: str) -> str:
    """An R script with its comments removed (a '#' outside quotes)."""
    lines = []
    for line in text.splitlines():
        q, cut = None, len(line)
        for i, ch in enumerate(line):
            if q:
                if ch == "\\":
                    continue
                if ch == q:
                    q = None
            elif ch in "\"'":
                q = ch
            elif ch == "#":
                cut = i
                break
        lines.append(line[:cut])
    return "\n".join(lines)


def _script_source_text(path: str, text: str) -> str:
    """The parts of a build script that name its data SOURCE: the code (the
    URLs and DOIs it downloads or reads) plus any declared source line.

    Comments and docstrings are otherwise left out, because that is where a
    script cites the instrument's validation paper, the scoring manual or a
    related study -- citations, not data this script built (#3573 follow-up).
    """
    if path.endswith(".py"):
        code = _python_code_strings(text)
        if code is None:          # does not parse: fall back to line rule
            code = "\n".join(l for l in text.splitlines()
                             if not l.lstrip().startswith("#"))
    else:
        code = _r_code_text(text)
    declared = [l for l in text.splitlines() if _SOURCE_LINE_RX.match(l)]
    return code + "\n" + "\n".join(declared)


def _load_build_script_exclusions(root: str | None = None) -> set:
    """DOIs and repository deposits that data/ build scripts take their data
    FROM.

    A build script is the one place a worked deposit is always named by its
    own identifier: the dictionary often records only the PAPER DOI plus a
    landing page, but the script downloads from the deposit
    (`zenodo.org/api/records/14870714/files/...` in
    sanchezgarcia_2025_academic_dishonesty.py, whose dictionary rows carry
    10.1371/journal.pone.0346573). Before #3573 these deposits re-surfaced in
    discovery and only irw_claude_assist.already_worked() (#3424) caught them,
    after they had already been triaged into human_review/.

    Only the source counts (#3573 follow-up). Two signals:

    * Any DOI or URL in the code (download and read calls, URL constants)
      or on a declared "Source:"/"Data:" line -- see _script_source_text().
    * A DATA-REPOSITORY deposit (_DATA_REPO_PREFIXES: Zenodo, OSF, Mendeley,
      figshare, Dataverses, Dryad, ...) anywhere in the script, comments
      included. Older scripts name their source only in a header comment
      ("##https://osf.io/25m8a", "Original deposit: 10.5281/zenodo.3774526",
      "# DOI: 10.6084/m9.figshare.24081459.v1"), and the rest are the same
      data deposited twice (mairean_2024c_*: zenodo.13905610 built,
      zenodo.13905612 the duplicate). A repository deposit is data, never an
      instrument paper.

    A "# Paper:" or "# DOI:" header line counts too: it names the table's
    own paper, which biblio.csv sometimes records under a different DOI or
    not at all (Aspirations_Sonmez_2022: script 10.1504/IJHD.2023.131527,
    biblio 10.1504/IJHD.2023.10055261). A journal DOI the script merely
    mentions elsewhere -- the instrument's validation paper in a comment, a
    citation in the docstring -- is not excluded on this script's account;
    if it is the table's own paper or data DOI, metadata/biblio.csv and the
    dictionary exclude it anyway (_load_biblio_exclusions)."""
    root = root or os.path.join(_HERE, os.pardir, "data")
    dois = set()
    paths = []
    for pat in BUILD_SCRIPT_GLOBS:
        paths += glob.glob(os.path.join(root, "**", pat), recursive=True)
    for path in paths:
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                full = f.read()
        except OSError:
            continue
        dois |= _dois_in(_script_source_text(path, full))
        dois |= {d for d in _dois_in(full)
                 if d.startswith(_DATA_REPO_PREFIXES)}
    return dois


def _dois_in(text: str) -> set:
    """Every DOI in `text`, bare or behind a repository URL."""
    out = set()
    for m in _URL_DOI_RX.finditer(text):
        d = norm_doi(m.group(0).rstrip("./`"))
        if "/" in d:
            out.add(d)
    for m in _SCRIPT_URL_RX.finditer(text):
        url_doi = _extract_doi_from_url(m.group(0))
        if url_doi:
            out.add(url_doi.rstrip("./`"))
    return out


def _load_auto_exclusions() -> set:
    """Load DOIs to exclude: already in the IRW dictionary or biblio.csv,
    the data source of a data/ build script, already staged in this repo's own
    dictionary_auto*.csv, already logged as a human_review row in a past
    batch, or already in the conjoint ledger. Each source contributes paper
    DOIs, data DOIs and the deposit DOI behind any repository URL, so a
    deposit recorded under its paper's DOI is still caught (#3573)."""
    existing = _load_existing_irw_dois()
    biblio = _load_biblio_exclusions()
    scripts = _load_build_script_exclusions()
    reviewed = _load_human_review_exclusions()
    conj = _load_conj_ledger_exclusions()
    staged = _load_staged_dict_exclusions()
    print(f"[exclude] {len(existing)} DOIs already in IRW, "
          f"{len(biblio)} in metadata/biblio.csv, "
          f"{len(scripts)} named as a source by data/ build scripts, "
          f"{len(reviewed)} already logged in human_review/, "
          f"{len(conj)} in the conjoint ledger, "
          f"{len(staged)} staged in dictionary_auto*.csv but not yet in the "
          f"sheet", flush=True)
    return _with_supplement_bases(
        existing | biblio | scripts | reviewed | conj | staged)


def is_excluded(doi: str, exclude: set) -> str:
    """Is this candidate already accounted for? Returns "" (no), "exact", or
    "supplement".

    The exclusion sets hold whatever form the dictionary, the human_review
    archive and the conjoint ledger happen to record, and a journal's
    SUPPLEMENTARY-FILE DOI is not that form: Frontiers and PLOS mint one per
    attached file by appending `.s001`, `.s002`, ... to the article's own DOI.
    A verbatim comparison therefore misses a paper whose data is already in
    IRW under the bare article DOI -- which is how the 2026-10-21 repos sweep
    re-surfaced `10.3389/fpsyt.2022.827519.s001` as a `good` candidate while
    `10.3389/fpsyt.2022.827519` was already live as six `wang2022_*` tables
    (caught by hand, before a script was written -- the SKILL's own
    `10.7717/peerj.16295` incident is what it looks like when nobody catches
    it). So the candidate is tried in both forms, against an exclusion set
    that itself carries both (see `_with_supplement_bases`).

    A "supplement" match is deliberately coarser than an "exact" one: it also
    hides a *different* attached file of an already-ingested paper, e.g. an
    `.s002` holding a second instrument. That is the right default -- the whole
    deposit is triaged together, and shipping one table twice costs more than
    revisiting one paper -- but callers print the count so the coarsening is
    visible rather than silent.
    """
    if not doi:
        return ""
    d = norm_doi(doi)
    if d in exclude:
        return "exact"
    # One deposit, any version: 10.17632/nr9388gbzf.2 vs 10.17632/nr9388gbzf,
    # figshare .v1 vs bare. The exclusion set carries the canonical form too.
    if canonical_doi(d) in exclude:
        return "exact"
    base = strip_supplement_suffix(d)
    if base != d and base in exclude:
        return "supplement"
    return ""


def _with_supplement_bases(exclude: set) -> set:
    """The exclusion set plus the article DOI behind every supplementary-file
    DOI in it, and the version-free form of every repository DOI in it, so
    the match works whichever form each side recorded."""
    extra = {b for b in (strip_supplement_suffix(d) for d in exclude) if b}
    extra |= {canonical_doi(d) for d in exclude}
    return exclude | extra


RUNS_DIR = "runs"


def in_runs_dir(path: str) -> str:
    """Put a per-run output file in runs/ unless it already names a directory.

    Every disposable per-run artifact of this pipeline (candidate lists,
    triage/retriage outputs, sanity-check files) lives in `runs/` so the
    top level of automated_finding/ holds only standing records --
    search_terms_log.csv, *_seen_dois.csv, repo_triage_seen_keys.csv,
    license_blocked_candidates.csv, plos_deferred_candidates.csv,
    human_review/. A bare filename ("candidates.csv") is rewritten to
    "runs/candidates.csv"; a path with any directory component (an
    explicit "/tmp/x.csv" or an already-runs/-prefixed name) is honored
    as given.
    """
    if os.path.dirname(path):
        return path
    os.makedirs(RUNS_DIR, exist_ok=True)
    return os.path.join(RUNS_DIR, path)


def resolve_in_path(path: str) -> str:
    """Find a per-run input file, looking in runs/ if it isn't at cwd.

    Lets `irw_batch_updated.py candidates.csv` keep working now that the
    discovery scripts write to runs/candidates.csv."""
    if path and not os.path.exists(path) and not os.path.dirname(path):
        alt = os.path.join(RUNS_DIR, path)
        if os.path.exists(alt):
            return alt
    return path


def resolve_out_path(explicit: str | None, default: str) -> str:
    """Pick a per-run output path in runs/ that will not clobber an
    existing run.

    The scheduled discovery scripts name their output by mode and UTC date,
    so two runs of the same mode on the same day collide -- e.g. a manual
    backlog sweep in the morning and the cron'd monthly run that evening
    (2026-08-16, which lost the morning sweep's 93 triaged rows on main).
    When the default path is taken, append `-2`, `-3`, ... until the name is
    free. An explicit --out is the caller's choice and is returned as-is.
    """
    if explicit:
        return in_runs_dir(explicit)
    default = in_runs_dir(default)
    if not os.path.exists(default):
        return default
    stem, ext = os.path.splitext(default)
    n = 2
    while os.path.exists(f"{stem}-{n}{ext}"):
        n += 1
    path = f"{stem}-{n}{ext}"
    print(f"[out] {default} already exists (earlier run today) -- writing {path}",
          flush=True)
    return path


def _older_than(published: str, since: str) -> bool:
    """Is `published` strictly older than the `since` cutoff?

    Sources disagree on date granularity: most give a full ISO timestamp, but
    DataCite exposes only `publicationYear` ("2026"). A naive string compare
    reads "2026" < "2026-08-03" as True and silently drops every current-year
    DataCite record -- i.e. exactly the recent ones a --since run is looking
    for. So compare at the coarsest granularity the two values share: a
    year-only date is dropped only when its year precedes the cutoff's year.
    Errs toward keeping (triage does the precision work), consistent with the
    existing rule that a missing date isn't evidence a hit is old."""
    p = published[:10]
    if len(p) == 4:
        return p < since[:4]
    return p < since


def discover(queries, exclude: set, relevance_on: bool, sources=None,
             on_hit=None, since: str | None = None) -> list:
    """Discover candidates across all sources for each query.

    on_hit: optional callable(Hit) invoked immediately when a new candidate
    passes all filters — use this to write results incrementally rather than
    waiting for the full run to finish.
    since: optional "YYYY-MM-DD" — drop hits whose `published` date is
    earlier than this. Applied client-side after each source's normal
    (unfiltered) pagination, since not every source API supports a
    date-range query param and `Hit.published` already carries a comparable
    ISO date string for all of them. A hit with no `published` value is
    kept rather than dropped, since a missing date isn't evidence it's old.

    Each hit's `query` names the term that returned it. When a later term
    returns the same deposit its name is added to that hit, after on_hit has
    already fired: a caller that wants every term must read the returned hits.
    """
    import time as _time
    active = sources if sources is not None else SOURCES
    seen, results = {}, []
    n_unreachable = 0
    n_article_objects = 0
    n_supp_excluded = 0
    total = len(queries)
    t0 = _time.time()
    for i, q in enumerate(queries, 1):
        q_new = 0
        q_start = _time.time()
        print(f"[query {i}/{total}] {q}", flush=True)
        unsearched = _unsearched_by_query.setdefault(q, set())
        for src in active:
            short = src.__name__.replace("from_", "", 1)
            if src.__name__ in _blocked_sources:
                # Blocked before this query even started: it did not search
                # this term either, so it belongs in the per-query record.
                unsearched.add(short)
                continue
            src_new = 0
            try:
                for hit in src(q):
                    # Collapse repository version suffixes so one deposit is
                    # one candidate: DataCite indexes every version of a
                    # Mendeley/figshare/Dryad deposit as its own record.
                    key = (canonical_doi(hit.doi) if hit.doi
                           else f"{hit.source}:{hit.title.strip().lower()}")
                    if not key:
                        continue
                    if key in seen:
                        seen[key].query = join_queries(seen[key].query, q)
                        continue
                    # Reserved sources go first, before anything counts or
                    # records the hit. Silent by design (see reserved.py).
                    if hit_is_reserved(hit):
                        continue
                    how = is_excluded(hit.doi, exclude)
                    if how:
                        if how == "supplement":
                            n_supp_excluded += 1
                        continue
                    if _unreachable_repo(hit.doi):
                        n_unreachable += 1
                        continue
                    if is_article_object(hit.doi):
                        n_article_objects += 1
                        continue
                    if not is_relevant(hit, relevance_on, query=q):
                        continue
                    if since and hit.published and _older_than(hit.published, since):
                        continue
                    hit.query = q
                    seen[key] = hit
                    results.append(hit)
                    q_new += 1
                    src_new += 1
                    if on_hit:
                        on_hit(hit)
            except SourceBlocked as e:
                _blocked_sources.add(src.__name__)
                unsearched.add(short)
                print(f"  [{src.__name__:20}] BLOCKED, skipping for rest "
                      f"of run -- {e}", file=sys.stderr, flush=True)
                continue
            except SourceUnavailable as e:
                # Did not complete this query. Keep the source in the run --
                # the next term may succeed -- but never let this term be
                # written down as searched by it.
                unsearched.add(short)
                print(f"  [{src.__name__:20}] UNAVAILABLE for this query, "
                      f"NOT counted as searched -- {e}",
                      file=sys.stderr, flush=True)
                continue
            if src_new:
                print(f"  [{src.__name__:20}] +{src_new}", flush=True)
        elapsed = _time.time() - t0
        searched_n = len(active) - len(unsearched)
        note = (f" | !! {searched_n}/{len(active)} sources actually searched, "
                f"unsearched: {','.join(sorted(unsearched))}") if unsearched else ""
        print(f"  → {q_new} new this query | {len(results)} total | "
              f"{elapsed:.0f}s elapsed{note}", flush=True)
    if n_supp_excluded:
        print(f"[exclude] {n_supp_excluded} hit(s) dropped as a supplementary-"
              f"file DOI of a paper already accounted for (its article DOI is "
              f"in the dictionary, human_review/ or the conjoint ledger). This "
              f"also hides a different attached file of such a paper -- see "
              f"is_excluded().", flush=True)
    if n_unreachable:
        print(f"[discover] dropped {n_unreachable} hit(s) from repositories no "
              f"connector can fetch files from "
              f"({', '.join(p.rstrip('/') for p in _UNREACHABLE_DOI_PREFIXES)}) "
              f"-- see _UNREACHABLE_DOI_PREFIXES", flush=True)
    if n_article_objects:
        print(f"[discover] dropped {n_article_objects} hit(s) whose DOI names "
              f"an article's own TABLE or FIGURE (.tNNN/.gNNN), not a deposit "
              f"-- see is_article_object() in doi_hygiene.py. A .sNNN "
              f"supplementary file is NOT dropped by this and is often the "
              f"real data.", flush=True)
    if _blocked_sources:
        print(f"[discover] sources blocked this run (see BLOCKED lines "
              f"above for why): {', '.join(sorted(_blocked_sources))}",
              file=sys.stderr, flush=True)
    return results


from irw_triage_updated import preflight_deps


def main():
    preflight_deps()
    ap = argparse.ArgumentParser()
    ap.add_argument("queries", nargs="*", default=["item response theory"])
    ap.add_argument("--all", action="store_true", help="disable relevance filter")
    ap.add_argument("--out", default="candidates.csv")
    ap.add_argument("--sources", metavar="NAME", nargs="+",
                    help=f"query only these sources (choices: {', '.join(SOURCE_MAP)})")
    ap.add_argument("--since", metavar="YYYY-MM-DD",
                    help="only keep hits published/created on or after this date")
    args = ap.parse_args()

    queries = args.queries or ["item response theory"]

    if args.sources:
        unknown = set(args.sources) - set(SOURCE_MAP)
        if unknown:
            ap.error(f"Unknown sources: {', '.join(unknown)}. Choices: {', '.join(SOURCE_MAP)}")
        active_sources = [SOURCE_MAP[s] for s in args.sources]
        print(f"Querying sources: {', '.join(args.sources)}")
    else:
        active_sources = None

    exclude = _load_auto_exclusions()

    if exclude:
        print(f"Excluding {len(exclude):,} DOIs already in the IRW dictionary")
    print()

    fieldnames = ["source", "title", "doi", "published", "url", "query"]
    args.out = in_runs_dir(args.out)
    outf = open(args.out, "w", newline="", encoding="utf-8")
    writer = csv.DictWriter(outf, fieldnames=fieldnames)
    writer.writeheader()
    outf.flush()

    hits = []

    def on_hit(h):
        hits.append(h)
        writer.writerow(asdict(h))
        outf.flush()

    discover(queries, exclude, relevance_on=not args.all, sources=active_sources,
             on_hit=on_hit, since=args.since)
    outf.close()

    # The rows above were written as each hit arrived, naming only the first
    # term. Rewrite them now that later terms have been added.
    tmp = args.out + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(asdict(h) for h in hits)
    os.replace(tmp, args.out)

    print(f"{len(hits)} candidates found -> {args.out}")
    for h in hits[:25]:
        print(f"  [{h.source:9}] {h.title[:70]}")


if __name__ == "__main__":
    main()
