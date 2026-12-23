"""Covariance family (irw_cov, source = "cov"): correlation tables printed in
CC BY / CC0 open-access articles, read from the article's JATS XML in PubMed Central
(source "article tables", #3582; agent BI batch, 2026-12-22).

Source: Europe PMC full-text XML,
https://www.ebi.ac.uk/europepmc/webservices/rest/<PMCID>/fullTextXML. One article
(PMC9397538, an NIH author manuscript) has no full-text XML at Europe PMC (HTTP 500) and is
read from NCBI PMC instead (efetch, db=pmc), which serves the same JATS <article>; `get`
has that one addition (NCBI_ONLY), and nothing else in the fetch or build code differs
from pmc_article_tables_bh.py.
Each article's <license> is read and must be CC BY (creativecommons.org/licenses/by/
or the words "Creative Commons Attribution (CC BY)" / "Creative Commons Attribution
License", optionally with a version) or CC0; the script stops otherwise (no exceptions in
this batch). An article whose own metadata (<article-meta>) carries a retraction link
(<related-article related-article-type="retraction-forward"> or "retracted-article") is
refused. Links of that kind inside the reference list mark a retracted *cited* paper, not
this article, so they are not read.

Tables built (CONFIGS below), from the vetting pass over the AN screened-only row of
data/covariance/held.csv (27 articles; 22 built as 26 tables): the SMASI minority stress
subscales of sexual minority adolescents, lifetime and past 30 days; PTSD symptoms, sense of
coherence and trauma load of internally displaced women in Cameroon (a p row under each r
row, not read); pet interaction, pet attachment, neuroticism and well-being of Taiwanese pet
owners (a square inside a larger rectangular table); drug use, heart rate variability and
emotion regulation of US college men and women (below and above one diagonal); reflexive
gaze shifts and emotion recognition of English youths with callous-unemotional traits
(Kendall, star columns between the value columns); workload, work-to-family conflict and
job and family satisfaction of Chilean mothers, fathers and adolescents (one family per
case); mindfulness, self-compassion and affect of Dutch adults; the Life Skills Scale
dimensions of Portuguese adolescents (Spearman); the compassion fatigue domains of Indian
nurses (a scene-design viewing experiment, Shen 2026, was built here too and dropped on
2026-12-22, see held.csv); dysfunctional social support, stressors, strain and attitudes of Swiss employees
(two panels, reliabilities on the diagonal); vitality, job resources and work outcomes of
two samples of employed adults; attachment, sadness regulation and depressive symptoms of
German students at two time points (unreported cells blank); English vocabulary and word
concreteness or imageability ratings of Turkish students; personality and attitudes toward
disability of Romanian adults in five vignette groups; trunk and pelvic range of motion
during gait of healthy men ("r = 0.43 *" cells); musculoskeletal pain, health, work
efficacy and sickness absence in the Norwegian HUNT-2 survey; the person-level variables of
a diary study of academics; coping, sense of coherence, burnout and work engagement of
Congolese employees; evaluative ratings of animal images by Portuguese adults; moral
disengagement, guilt and shame of US business students (two Ns); and obsessive beliefs and
symptom dimensions of youths with OCD. The N of each is from the caption, a table note or
the article text, as noted in matrices.csv.

Parsing: as pmc_article_tables_am.py to pmc_article_tables_bh.py (whose build code this
file copies unchanged). Each table is expanded
into a grid (a cell with rowspan/colspan fills every position it spans), so the `rows` and
`cols` indices of a config are grid positions. Cells are read as text. Significance stars
are stripped; nothing else is changed. Unicode minus (U+2212) and an en dash used as a
minus are read as "-", and spaces inside a cell are dropped ("− .371**" -> "-.371",
".77 * **" -> ".77"). For each pair of variables the script reads both cells (row
i/column j and row j/column i): exactly one must hold a number and the other must be empty
or a dash, or both must hold the same number (a part marked `lower_only` / `upper_only`
reads one side only, when the other side prints another sample; here the men and women of
Kwon et al., and the full square of Sharma et al., whose halves must agree). A matrix with
no row or column for a variable has it given as None (here: the tables whose first or last
variable has no column).

Build options kept from AX to BH: `strip`, `diag_extra`, `diag_rx`, `blank`, `cell_n`,
`n_fn`, `diag_n` and `label_dr`, as documented in pmc_article_tables_az.py, `pick`
(pmc_article_tables_aw.py: a cell matching a regex, of which one group is read),
`title` (a block title that must be printed at a named cell), `empty_extra` (more
strings read as an empty cell), `span_fill` (False: a spanned cell's text is kept in
its first position only) and `blank_across_parts` (a pair that no part holds is written
blank); here `strip` (the "r =" before every value of Dallaway et al.), `diag_extra`
("r = 1.0" in Dallaway et al., "--" in Semmer et al.), `diag_rx` (a test-retest r, an
alpha or a root AVE printed on the diagonal), `blank` (a cell printed "<.01" in Kouamen
Tatto Mouandjo et al. and one printed "35*" in Oancea-Matei et al.), `n_fn` (a cell's n
by a rule from the text or a table note: Schrager, Muñoz Centifanti, Iwanski, Tillman and
Cervin et al.), `title` (the panel and block titles of Kwon et al. and Oancea-Matei et
al.), `empty_extra` (a stray "." in Oancea-Matei et al.) and `blank_across_parts` (the
cells Iwanski et al. print as "-") are used.

Printed row labels are checked against the expected labels of each part (`labels`,
or the variable names), after an optional `label_rx` that keeps the name of a label.
Printed column headers are checked too (`col_labels`). The comparison ignores everything
but letters and digits, so a footnote marker ("Physical Health a") does not count unless
it is listed. Variable names are the printed labels without their "j." / "j" numbers and
footnote letters; where two rows carry one label under different block headings (Iwanski
et al.) or the label is printed in two columns (Dallaway et al.), the name joins the two.

Mean, SD and reliability cells are read from the cell a config names; the row label of
each moment is checked the same way as the matrix rows, and the column header is checked
too (`hdr`). They become mean/sd/rel rows, values as printed (the reliabilities printed on
the diagonal of Semmer et al. and Svebak & Halvari are read by `diag_mom`).

Diagonal cells (1, 1.00, 1.000, a dash or blank, or a value `diag_rx` allows) are written
as 1. Values are written in shortest round-trip form of the published
decimal (for example "0.40" -> "0.4", ".80" -> "0.8", "–0.00" -> "-0.0"), i.e. unchanged.

`n` is the matrix N on every row, or the n `n_fn` gives.

Usage: python3 data/covariance/pmc_article_tables_bi.py <out dir>
(set IRW_PMC_XML_DIR=<dir of PMCxxxx.xml> to read saved copies instead of fetching)
"""
import csv
import os
import re
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path


def items(k, stem="item", sep=""):
    return [f"{stem}{sep}{i}" for i in range(1, k + 1)]


def seq(a, b):
    return list(range(a, b + 1))


# --- configs -----------------------------------------------------------------
def mom(stat, label, names, rows, col, hdr_row, hdr, labels=None, label_col=0, label_rx=None):
    """One moment per variable, read from rows[i] of column col of table label; the row
    label (labels[i]) and the column header (row hdr_row) are checked."""
    labels = labels or names
    return [dict(stat=stat, var=v, label=label, row=r, col=col, rx=None, lab=l,
                 label_col=label_col, label_rx=label_rx, comma=False, hdr=(hdr_row, hdr))
            for v, r, l in zip(names, rows, labels)]


def row_mom(stat, label, names, row, cols, lab, hdr_row, hdrs, label_col=0):
    """One moment per variable, read from one row (label `lab`) across columns cols; each
    column header (row hdr_row) is checked."""
    return [dict(stat=stat, var=v, label=label, row=row, col=c, rx=None, lab=lab,
                 label_col=label_col, label_rx=None, comma=False, hdr=(hdr_row, h))
            for v, c, h in zip(names, cols, hdrs)]


def msd(label, names, rows, col, hdr_row, hdr, m_rx, sd_rx, **kw):
    """Mean and SD printed in one cell ("M (SD)" or "M ± SD"), split by two regexes."""
    return [dict(m, rx=rx) for st, rx in (("mean", m_rx), ("sd", sd_rx))
            for m in mom(st, label, names, rows, col, hdr_row, hdr, **kw)]


NUMLAB = r"^(\d+)\."           # "3. <item wording>" -> 3
LEADNUM = r"^(\d+)"             # "6 (R)" -> 6
NUMS = lambda a, b: [str(i) for i in seq(a, b)]
MSD_M, MSD_SD = r"^(-?[\d.]+) \(", r"\(([\d.]+)\)$"          # "3.15 (1.55)"
MSD_PM_M, MSD_PM_SD = r"^(-?[\d.]+) ?± ?", r" ?± ?([\d.]+)$"     # "4.68 ± 2.31", "5.67±2.09"

def lower_sq(pmcid, label, table, n, k, first, hdr_row, hdrs, label_rx=NUMLAB, labels=None, **kw):
    """A lower-triangle (or diagonal-only upper) square: rows first..first+k-1, columns
    1..k, row labels numbered (label_rx) and column headers hdrs."""
    names = items(k)
    return dict(pmcid=pmcid, label=label, table=table, n=n, names=names, label_col=0,
                label_rx=label_rx,
                parts=[dict(names=names, labels=labels or NUMS(1, k), rows=seq(first, first + k - 1),
                            cols=seq(1, k), col_labels=(hdr_row, hdrs))], **kw)


def wording_sq(pmcid, label, table, n, k, full=False, **kw):
    """A square whose row labels and column headers are item content (not copied): each
    row label must equal the column header of the same position; a full square
    (`full`) must be symmetric."""
    names = items(k)
    part = dict(names=names, rows=seq(1, k), cols=seq(1, k), same_labels=(0, 0))
    if full:
        part.update(lower_only=True, asym=[])
    return dict(pmcid=pmcid, label=label, table=table, n=n, names=names, label_col=None,
                parts=[part], **kw)


def square(pmcid, label, table, n, names, rows, cols, hdr_row, hdrs, labels=None, label_col=0,
           label_rx=None, part_kw=None, **kw):
    """One square printed as a lower triangle (rows and columns in the same order); row
    labels (after label_rx) must be `labels` (default: the names) and the column headers
    of row hdr_row must be hdrs."""
    part = dict(names=names, labels=labels or names, rows=rows, cols=cols, col_labels=(hdr_row, hdrs))
    part.update(part_kw or {})
    return dict(pmcid=pmcid, label=label, table=table, n=n, names=names, label_col=label_col,
                label_rx=label_rx, parts=[part], **kw)


def diag_mom(label, names, rows, cols, hdr_row, hdrs, rx, label_rx=None, labels=None, label_col=0):
    """A reliability printed on the diagonal (cell rows[i], cols[i]), split by rx."""
    labels = labels or names
    return [dict(stat="rel", var=v, label=label, row=r, col=c, rx=rx, lab=l, label_col=label_col,
                 label_rx=label_rx, comma=False, hdr=(hdr_row, h))
            for v, r, c, l, h in zip(names, rows, cols, labels, hdrs)]


DOTNUM = r"^\d+\.\s*(.+)$"      # "1. Demand" -> "Demand"
PARNUM = r"^\(\d+\)\s*(.+)$"    # "(1) Global job satisfaction" -> "Global job satisfaction"
PAREN = r"^\(([\d.]+)\)$"        # "(0.83)" -> "0.83"
PAREN_OR_DASH = r"^\((–|[\d.]+)\)$"   # "(–)" or "(0.954)"
LEADNUM_M = r"^([−-]?[\d.]+)"      # "0.54 #" -> "0.54"


PAR = lambda a, b: [f"({i})" for i in seq(a, b)]


def row_msd(label, names, row, cols, lab, hdr_row, hdrs, m_rx, sd_rx, label_col=0):
    """Mean and SD printed in one cell ("M (SD)") along one row, split by two regexes."""
    return [dict(m, rx=rx) for st, rx in (("mean", m_rx), ("sd", sd_rx))
            for m in row_mom(st, label, names, row, cols, lab, hdr_row, hdrs, label_col)]


def pair(a, b):
    return frozenset((a, b))


def nolab(stat, label, names, rows, col, hdr_row, hdr, labels, label_col=0, label_rx=None):
    return mom(stat, label, names, rows, col, hdr_row, hdr, labels=labels, label_col=label_col, label_rx=label_rx)


def sub(xs, idx):
    return [xs[i] for i in idx]


def dmsd(label, names, rows, cols, hdr_row, hdrs, label_rx=None, labels=None, label_col=0):
    """Mean and SD printed on the diagonal as "M (SD)" (cell rows[i], cols[i])."""
    labels = labels or names
    return [dict(stat=st, var=v, label=label, row=r, col=c, rx=rx, lab=l, label_col=label_col,
                 label_rx=label_rx, comma=False, hdr=(hdr_row, h))
            for st, rx in (("mean", MSD_M), ("sd", MSD_SD))
            for v, r, c, l, h in zip(names, rows, cols, labels, hdrs)]

T3RT = r"^0\.\d{3}\*{0,3}$"          # a test-retest r printed on the diagonal ("0.987", "0.667*")
SMA = ["Social marginalization", "Family rejection", "Internalized homonegativity", "Identity management",
       "Homonegative climate", "Intersectionality", "Negative disclosure experiences", "Religion",
       "Negative expectancies", "Homonegative communication", "Work"]
SMA_N = lambda a, b: 101 if "Work" in (a, b) else 346
CAM = ["PCL-5 sum score", "SOC sum score", "SOCC sum score", "LEC-5 non-war self-experienced",
       "LEC-5 non-war witnessed", "LEC-5 non-war learned-about", "Anglophone Crisis self-experienced",
       "Anglophone Crisis witnessed", "Anglophone Crisis learned-about"]
CAM_ROWS = [1, 3, 5, 7, 9, 11, 13, 15, 17]
PET = ["Interactive Care", "Interactive Companionship", "Non-Interactive Companionship", "Pet interaction (Overall)",
       "Anxious attachment", "Avoidance attachment", "Neuroticism", "Self-Growth and Acceptance",
       "Positive Relations with Others", "Purpose in Life"]
PET_T2 = [8, 9, 10, 11, 13, 12, 14, 15, 16, 17]
KWO = ["Drug use", "Resting HRV", "Total DERS", "Impulse", "Strategies", "Awareness", "Non-accept", "Clarity", "Goals",
       "BMI"]
KWO_T1 = [5, 4, 6, 7, 8, 9, 10, 11, 12, 2]
KWO_G = {"men": (102, 2, "Men", "lower_only"), "women": (88, 3, "Women", "upper_only")}
GAZ = ["Anger-fix eye", "Anger-fix mouth", "Fear-fix eye", "Fear-fix mouth", "Happy-fix eye", "Happy-fix mouth",
       "Neutral-fix eye", "Neutral-fix mouth", "ICU total", "Anxiety", "Age"]


def avail_n(task_n):
    """Upper bound of a cell's n from the counts of available data the text gives: the task
    measures (task_n), ICU scores (60), anxiety and age (not given: the sample, 73)."""
    own = dict({v: task_n for v in GAZ[:8]}, **{"ICU total": 60, "Anxiety": 73, "Age": 73})
    return lambda a, b: min(own[a], own[b])


SCH_LAB = ["Mothers\u2019 workload", "Fathers\u2019 workload", "Mothers\u2019 WtoFC", "Fathers\u2019 WtoFC",
           "Mothers\u2019 OJSS", "Fathers\u2019 OJSS", "Mothers\u2019 SWFaL", "Fathers\u2019 SWFaL",
           "Adolescents\u2019 SWFaL"]
SCH = [v.replace("\u2019", "'") for v in SCH_LAB]
LOP = ["SCS Pos", "SCS Neg", "FFMQ-obs", "FFMQ-des", "FFMQ-act", "FFMQ-nonj", "FFMQ-nonr", "CES-D", "PANAS-NA",
       "PANAS-PA"]
LSS = ["Critical Thinking", "Creative Thinking", "Decision-Making and Problem-Solving",
       "Coping with Stress and Emotions", "Interpersonal Relationships and Communication", "Empathy",
       "Self-Awareness", "Self-Esteem", "Teamwork", "Social Responsibility"]
CFS = ["Dissatisfaction and Burnout", "Lack of Emotions and Sensitivity", "Lack of Interest", "Secondary stress",
       "Hopelessness", "Worthlessness", "Overwhelming", "Lack of compassion", "Incompetency",
       "Lack of productivity"]
SHE = ["DMSD", "DMSD_P", "VA", "Immersion", "NC", "Gender", "Age", "MovieFreq", "DMF", "VRExp"]
SHE_T3 = [1, 2, 3, 5, 6, 7, 8, 9, 10, 11]
SEM = ["Language", "Gender", "Neuroticism", "Task", "Social", "Functional", "Dysfunctional", "Work irritation T4",
       "Work irritation T5", "Somatic complaints T4", "Somatic complaints T5", "Job satisfaction T4",
       "Job satisfaction T5", "Intention to quit T4", "Intention to quit T5", "Positive attitude towards life T4",
       "Positive attitude towards life T5"]
SEM_LAB = ["Languagea)", "Genderb)"] + SEM[2:]
SEM_A = [2, 3, 4, 6, 7, 9, 10, 12, 13, 14, 15, 17, 18, 19, 20, 21, 22]
SEM_B = [36, 37, 38, 40, 41, 42, 43, 44, 45]
DEH1 = ["Inner resources", "MAS", "Workplace stress", "Org. support", "Work enjoyment", "Job satisfaction",
        "Work\u2013life balance"]
DEH2 = ["Inner resources", "MAS", "Org. Support", "workplace stress", "Work enjoyment", "Job satisfaction",
        "Extra mile", "Work enthusiasm", "Work efficacy", "Turnover intention"]
DEH2_H = ["1", "2", "2", "4", "5", "6", "7", "8", "9", "10"]      # the third column is headed "2" (as printed)
IWA = ["Attachment Security to Mother", "Attachment Security to Father", "Adaptive Regulation",
       "Maladaptive Deactivation", "Maladaptive Hyperactivation", "Depressive Symptoms (Time Point 1)",
       "Depressive Symptoms (T2)", "Age (T1)", "Age (T2)", "Gender"]
IWA_LAB = IWA[:5] + ["Depressive Symptoms", "Depressive Symptoms"] + IWA[7:]
IWA_ROWS = [3, 4, 6, 7, 8, 10, 13, 15, 16, 17]
IWA_COLS = seq(2, 10) + [None]
IWA_T2 = {"Depressive Symptoms (T2)", "Age (T2)"}
IWA_N = lambda a, b: 307 if {a, b} & IWA_T2 else 1110


def iwa_part(idx):
    return dict(names=sub(IWA, idx), labels=sub(IWA_LAB, idx), rows=sub(IWA_ROWS, idx), cols=sub(IWA_COLS, idx),
                col_labels=(0, [str(i + 1) for i in idx if i < 9]))


ALT_C = ["PPVT-IV", "Overall concreteness", "hi_freq_concrete", "lo_freq_concrete", "hi_conc_concrete",
         "lo_conc_concrete", "hi_image_concrete", "lo_image_concrete", "hi_AoA_concrete", "lo_AoA_concrete"]
ALT_I = ["PPVT-IV", "overall imageability", "hi_freq_image", "lo_freq_image", "hi_conc_image", "lo_conc_image",
         "hi_image_image", "lo_image_image", "hi_AoA_image", "lo_AoA_image"]
NOSP_M, NOSP_SD = r"^([\d.]+)\(", r"\(([\d.]+)\)$"        # "105.71(30.54)"
OAN = ["Agreeability", "Extraversion", "Neuroticism", "Openness to experience", "Intellectual efficiency",
       "Interaction (physical disability)", "Interaction (intellectual disability)", "MAS\u2014emotions",
       "MAS\u2014cognitions", "MAS\u2014behavior", "MAS\u2014overall"]
OAN_G = {"wheelchair": (84, 1, "A Group 1 (wheelchair, N = 84)"), "bionic_eye": (75, 13, "B Group 2 (bionic eye, N = 75)"),
         "bionic_leg": (78, 25, "C Group 3 (bionic leg, N = 78)"),
         "cochlear_implant": (82, 37, "D Group 4 (cochlear implant, N = 82)"),
         "control": (155, 49, "E Group 5 (control group, N = 155)")}
DAL_P = ["Flexion/Extension", "Lateral flexion", "Axial rotation", "Tilt", "Lateral tilt", "Axial rotation", "Tilt",
         "Obliquity", "Axial rotation"]
DAL = [f"{s} ROM {p}" for s, p in zip(3 * ["Trunk-P"] + 3 * ["Trunk-G"] + 3 * ["Pelvic"], DAL_P)]
SVE = ["Neck/shoulder", "Lower back", "Dysphoria", "Upper extremities", "Lower extremities", "Subjective health",
       "Work efficacy", "Absenteeism", "Sex", "Age"]
SVE_LAB = SVE[:8] + ["Sexa", "Age"]
ALPHA2 = r"^(\.\d\d)$"
POE = ["Gender", "Age", "Dyad tenure", "Job control", "Time pressure", "LMX", "Job satisfaction",
       "Emotional exhaustion"]
POE_LAB = ["Gendera"] + POE[1:]
MIT = ["Coping (COP)", "Problem-Focused (COP)", "Seeking Support (COP)", "Sense of Coherence (SOC)",
       "Comprehensibility (SOC)", "Burnout (BO)", "Cynicism (BO)", "Work Engagement (WE)", "Vigour (WE)",
       "Dedication (WE)"]
MIT_H = ["Copping COP"] + MIT[1:]                            # the first header is printed "Copping COP"
POS = ["Valence", "Arousal", "Familiarity", "Similarity to humans", "Cuteness", "Dangerousness", "Edibility",
       "Capacity to feel", "Capacity to think", "Acceptability to kill", "Feelings of care"]
TIL = ["Moral persona", "Propensity to feel guilt", "Propensity to feel shame", "Moral disengagement",
       "Guilt time 1", "Shame time 1", "Guilt time 2", "Shame time 2", "Diffusing and displacing responsibilities",
       "Minimizing and reconstruing actions"]
TIL_LAB = [TIL[0]] + [v + "a" for v in TIL[1:8]] + [v + "b" for v in TIL[8:]]
TIL_N = lambda a, b: 136 if {a, b} & set(TIL[8:]) else 182
AVE = r"^0\.\d\d$"
CER = ["OBQ-CV Responsibility/Threat", "OBQ-CV Perfect./Uncertainty", "OBQ-CV Imp./Control of Thoughts",
       "MCQ-C Metacognitions", "OCI-CV Doubting/Checking", "OCI-CV Obsessing", "OCI-CV Hoarding", "OCI-CV Washing",
       "OCI-CV Ordering", "OCI-CV"]
CER_99 = {"OCI-CV Doubting/Checking", "OCI-CV Obsessing", "OCI-CV Washing", "OCI-CV Ordering"}
CER_N = lambda a, b: 99 if {a, b} & CER_99 else 137


CONFIGS = [
    # --- the AN screened-only row (27 articles), in the order of that row ---
    # Schrager et al. (2018), Tables 4 and 5: correlations among the 11 SMASI subscales, scored
    # on the lifetime and on the past-30-days items (two tables, one sample); lower triangle with
    # a test-retest correlation (N = 15) on the diagonal (not read; "–" for Work); N = 346
    # (text); the Work items were shown only to the 101 participants who had ever worked (Table
    # 2), so cells with Work carry n = 101; M (SD) from Table 3.
    square("PMC5862853", lab, tab, 346, SMA, seq(1, 11), seq(1, 11), 0, NUMS(1, 11), label_rx=DOTNUM,
           diag_rx=T3RT, n_fn=SMA_N,
           moments=msd("Table 3", SMA, seq(2, 12), mc, 0, mh, MSD_M, MSD_SD))
    for lab, tab, mc, mh in (("Table 4", "schrager_2018_smasilifetime11", 3, "Lifetime M (SD)"),
                             ("Table 5", "schrager_2018_smasi30day11", 4, "30 days M (SD)"))
] + [
    # Kouamen Tatto Mouandjo et al. (2026), Table 2: Pearson (table note), upper triangle with
    # no diagonal (the first variable has no column); a p row under each r row (not read); one
    # cell is printed "<.01" (written blank); N = 133 (text); M and SD columns.
    square("PMC13582188", "Table 2", "kouamen_2026_socptsd9", 133, CAM, CAM_ROWS, [None] + seq(4, 11), 0, NUMS(2, 9),
           label_rx=DOTNUM, blank={pair("LEC-5 non-war learned-about", "Anglophone Crisis witnessed"): "<.01"},
           moments=mom("mean", "Table 2", CAM, CAM_ROWS, 1, 0, "M", label_rx=DOTNUM)
           + mom("sd", "Table 2", CAM, CAM_ROWS, 2, 0, "SD", label_rx=DOTNUM)),
] + [
    # Wang et al. (2025), Table 3: the square of variables 7-16 (lower triangle, "-" diagonal);
    # the demographic, pet-keeping and interaction-term rows are printed only against those ten
    # (rectangular) and are not read; N = 232 valid responses (text, Table 1); M and SD from
    # Table 2.
    square("PMC12533447", "Table 3", "wang_2025_petinteraction10", 232, PET, seq(7, 16), seq(2, 11), 0, NUMS(7, 16),
           label_col=1, label_rx=DOTNUM,
           moments=mom("mean", "Table 2", PET, PET_T2, 4, 0, "M", label_col=1)
           + mom("sd", "Table 2", PET, PET_T2, 5, 0, "SD", label_col=1)),
] + [
    # Kwon et al. (2022), Table 2, panel B: men below the diagonal (n = 102) and women above it
    # (n = 88) (table note; Table 1); Spearman for the drug use cells, Pearson otherwise (text);
    # panel A (the full sample) pools the two groups and panel C (drug groups, n not printed)
    # splits the same people another way, so neither is built; M (SD) from Table 1.
    square("PMC9289149", "TABLE 2", "kwon_2022_hrvders10", n, KWO, seq(14, 23), seq(2, 11), 12, NUMS(1, 10),
           label_col=1, group=g, title=(12, 0, "B"), part_kw={side: True},
           moments=msd("TABLE 1", KWO, KWO_T1, mc, 0, mh, MSD_M, MSD_SD))
    for g, (n, mc, mh, side) in KWO_G.items()
] + [
    # Muñoz Centifanti et al. (2021), Study 1, Tables 1 and 2: Kendall's tau (captions), lower
    # triangle with a dash diagonal (the last variable has no column); the stars of the first
    # columns sit in columns of their own, which are not read; ICU total, anxiety and age are
    # printed in both tables with the same values (two tables, one sample); n = 73 (text), with
    # complete eye-gaze data for 61, emotion recognition for 64 and ICU scores for 60, so each
    # cell carries the smaller count of its two variables (an upper bound).
    square("PMC8533769", "Table 1", "munozcentifanti_2021_gazeshift11", 73, GAZ, seq(1, 11),
           [1, 3, 5, 7, 9, 11, 13, 15, 16, 17, None], 0, NUMS(1, 10), label_rx=DOTNUM, n_fn=avail_n(61)),
    square("PMC8533769", "Table 2", "munozcentifanti_2021_emorecog11", 73, GAZ, seq(1, 11),
           [1, 3, 5, 7, 9, 10, 11, 13, 14, 15, None], 0, NUMS(1, 10), label_rx=DOTNUM, n_fn=avail_n(64)),
] + [
    # Schnettler et al. (2025), Table 2: correlations, upper triangle with a 1 diagonal; each
    # case is a family (mother, father and adolescent); N = 516 families (caption); M (SD) column.
    square("PMC11978839", "Table 2", "schnettler_2025_wtofctriad9", 516, SCH, seq(2, 10), seq(2, 10), 1, NUMS(1, 9),
           labels=SCH_LAB, moments=msd("Table 2", SCH, seq(2, 10), 1, 1, "M (SD)", MSD_M, MSD_SD, labels=SCH_LAB)),
] + [
    # López et al. (2016), Table 1: Pearson (text), lower triangle with a dash diagonal (the
    # last variable has no column); N = 1736 (text); Mean and SD columns.
    square("PMC5107192", "Table 1", "lopez_2016_mindfulaffect10", 1736, LOP, seq(1, 10), seq(4, 12) + [None], 0,
           NUMS(1, 9), label_col=1,
           moments=mom("mean", "Table 1", LOP, seq(1, 10), 2, 0, "Mean", label_col=1)
           + mom("sd", "Table 1", LOP, seq(1, 10), 3, 0, "SD", label_col=1)),
] + [
    # Rocha et al. (2026), Table 4: Spearman (caption), lower triangle with a dash diagonal;
    # N = 1807 (text); M and SD from Table 3, Cronbach's alpha from Table 9.
    square("PMC13605295", "Table 4", "rocha_2026_lifeskills10", 1807, LSS, seq(1, 10), seq(1, 10), 0, NUMS(1, 10),
           label_rx=DOTNUM,
           moments=mom("mean", "Table 3", LSS, seq(1, 10), 3, 0, "M") + mom("sd", "Table 3", LSS, seq(1, 10), 4, 0, "SD")
           + mom("rel", "Table 9", LSS, seq(2, 11), 2, 0, "Cronbach\u2019s \u03b1")),
] + [
    # Sharma et al. (2025), Table 5: Pearson (text), a full square with a 1 diagonal whose two
    # halves agree (one cell is starred on one side only); N = 200 (text, Table 2 caption).
    square("PMC12344833", "Table 5", "sharma_2025_compfatigue10", 200, CFS, seq(1, 10), seq(1, 10), 0, CFS,
           part_kw=dict(lower_only=True, asym=[])),
] + [
    # Shen (2026), Table 5, PMC13730926: built here as shen_2026_scenedesign10 and dropped on
    # 2026-12-22 before release (Ben deleted it from the irw_cov draft; the matrix looks
    # implausible as data, see held.csv). Kept commented out so the batch does not rebuild it.
    # square("PMC13730926", "Table 5", "shen_2026_scenedesign10", 360, SHE, seq(1, 10), seq(1, 10), 0, NUMS(1, 10),
    #        label_rx=DOTNUM,
    #        moments=mom("mean", "Table 3", SHE, SHE_T3, 3, 0, "Mean (M)")
    #        + mom("sd", "Table 3", SHE, SHE_T3, 4, 0, "Standard deviation (SD)")),
] + [
    # Semmer et al. (2025), Table 1: lower triangle printed in two panels (columns 1-8, then
    # 9-17), with a reliability in parentheses on the diagonal (rel rows; "--" for language and
    # gender); block headings between the rows; N = 417-468 (table note); M and SD columns.
    dict(pmcid="PMC12213926", label="Table 1", table="semmer_2025_dysfsupport17", n=468, names=SEM, label_col=0,
         label_rx=DOTNUM, diag_rx=PAREN, diag_extra=("--",),
         parts=[dict(names=SEM, labels=SEM_LAB, rows=SEM_A, cols=seq(3, 10) + 9 * [None], col_labels=(0, NUMS(1, 8))),
                dict(names=SEM[8:], rows=SEM_B, cols=seq(1, 9), col_labels=(23, NUMS(9, 17)))],
         moments=mom("mean", "Table 1", SEM, SEM_A, 1, 0, "M", labels=SEM_LAB, label_rx=DOTNUM)
         + mom("sd", "Table 1", SEM, SEM_A, 2, 0, "SD", labels=SEM_LAB, label_rx=DOTNUM)
         + diag_mom("Table 1", SEM[2:8], SEM_A[2:8], seq(5, 10), 0, NUMS(3, 8), PAREN, label_rx=DOTNUM)
         + diag_mom("Table 1", SEM[8:], SEM_B, seq(1, 9), 23, NUMS(9, 17), PAREN, label_rx=DOTNUM)),
] + [
    # DeHaan et al. (2024), Tables 2 and 5: two studies with different variable sets (two
    # tables); lower triangle with a "-" diagonal; N = 5,755 (exploratory) and 5,280
    # (preregistered) employed respondents (Table 1, text); Mean and SD rows (Table 2 has no
    # column, so no mean or SD, for its last variable).
    square("PMC11576300", "Table 2", "dehaan_2024_energyexplor7", 5755, DEH1, seq(1, 7), seq(1, 6) + [None], 0,
           NUMS(1, 6), label_rx=DOTNUM,
           moments=row_mom("mean", "Table 2", DEH1[:6], 8, seq(1, 6), "Mean", 0, NUMS(1, 6))
           + row_mom("sd", "Table 2", DEH1[:6], 9, seq(1, 6), "SD", 0, NUMS(1, 6))),
    square("PMC11576300", "Table 5", "dehaan_2024_energyprereg10", 5280, DEH2, seq(1, 10), seq(1, 10), 0, DEH2_H,
           label_rx=DOTNUM,
           moments=row_mom("mean", "Table 5", DEH2, 11, seq(1, 10), "Mean", 0, DEH2_H)
           + row_mom("sd", "Table 5", DEH2, 12, seq(1, 10), "SD", 0, DEH2_H)),
] + [
    # Iwanski et al. (2021), Table 1: lower triangle with a "-" diagonal (gender has no column);
    # time point 1 (N = 1110) and the follow-up (307 of them) in one square: a cell with
    # depressive symptoms (T2) or age (T2) carries n = 307, the others 1110 (text); the cells
    # printed "-" (age (T1) with the T2 variables, age (T2) with the time point 1 variables) are
    # not reported and are written blank: the three parts below leave exactly those pairs out;
    # M and SD rows.
    dict(pmcid="PMC8469211", label="Table 1", table="iwanski_2021_attachdep10", n=307, names=IWA, label_col=1,
         label_rx=DOTNUM, n_fn=IWA_N, blank_across_parts=True,
         parts=[iwa_part([0, 1, 2, 3, 4, 5, 6, 9]), iwa_part([0, 1, 2, 3, 4, 5, 7, 9]), iwa_part([6, 8, 9])],
         moments=row_mom("mean", "Table 1", IWA[:9], 18, seq(2, 10), "M", 0, NUMS(1, 9))
         + row_mom("sd", "Table 1", IWA[:9], 19, seq(2, 10), "SD", 0, NUMS(1, 9))),
] + [
    # Altın et al. (2022), Tables 3 and 4: PPVT-IV with each participant's mean concreteness
    # (Table 3) or imageability (Table 4) rating over all words and over eight subsets of the
    # words (two tables, one sample); lower triangle with a 1 diagonal; N = 72 (text);
    # Mean (SD) from Table 2.
    square("PMC8968421", lab, tab, 72, names, seq(1, 10), seq(1, 10), 0, NUMS(1, 10), label_rx=DOTNUM,
           moments=msd("Table 2", names, [1] + seq(r0, r0 + 8), 1, 0, "Mean (SD)", NOSP_M, NOSP_SD,
                       labels=["PPVT"] + names[1:]))
    for lab, tab, names, r0 in (("Table 3", "altin_2022_concreteness10", ALT_C, 11),
                                ("Table 4", "altin_2022_imageability10", ALT_I, 2))
] + [
    # Oancea-Matei et al. (2023), Table 3: five experimental groups, one block each (title row
    # with the group's N); lower triangle with a "-" diagonal (the last variable has no column);
    # a stray "." in the first row of two blocks is read as empty; one cell of Group 1 is
    # printed "35*" (written blank).
    square("PMC10366533", "Table 3", "oanceamatei_2023_bionic11", n, OAN, seq(r0 + 1, r0 + 11), seq(1, 10) + [None], 0,
           NUMS(1, 10), label_rx=DOTNUM, group=g, title=(r0, 0, tt), empty_extra=(".",),
           blank=({pair("Intellectual efficiency", "Agreeability"): "35*"} if g == "wheelchair" else {}))
    for g, (n, r0, tt) in OAN_G.items()
] + [
    # Dallaway et al. (2023), Table 3: zero-order correlations, upper triangle; every cell is
    # printed "r = 0.43 *" (the "r =" is stripped) and the diagonal "r = 1.0"; N = 24 men (text).
    square("PMC10146804", "Table 3", "dallaway_2023_trunkrom9", 24, DAL, seq(2, 10), seq(2, 10), 1, DAL_P,
           labels=DAL_P, label_col=1, strip=r"^r=", diag_extra=("r = 1.0",)),
] + [
    # Svebak & Halvari (2018), Table 1: lower triangle with Cronbach's alpha on the diagonal of
    # variables 1-5 (table note; rel rows) and a dash for the others; N = 30,158 (text; fewer
    # in some analyses); M and SD columns (the skewness column is not read).
    square("PMC6016039", "Table 1", "svebak_2018_painabsence10", 30158, SVE, seq(1, 10), seq(4, 13), 0, NUMS(1, 10),
           labels=SVE_LAB, label_rx=DOTNUM, diag_rx=ALPHA2,
           moments=mom("mean", "Table 1", SVE, seq(1, 10), 1, 0, "M", labels=SVE_LAB, label_rx=DOTNUM)
           + mom("sd", "Table 1", SVE, seq(1, 10), 2, 0, "SD", labels=SVE_LAB, label_rx=DOTNUM)
           + diag_mom("Table 1", SVE[:5], seq(1, 5), seq(4, 8), 0, NUMS(1, 5), ALPHA2, label_rx=DOTNUM)),
] + [
    # Poetz & Volmer (2022), Table 9: the person-level (Level 2) variables, lower triangle with
    # a 1 diagonal; N = 112 (table note); M and SD columns. Table 10 (group-mean centered
    # day-level variables) is within-person and is not built.
    square("PMC9650040", "Table 9", "poetz_2022_lmxtrait8", 112, POE, seq(1, 8), seq(3, 10), 0, NUMS(1, 8),
           labels=POE_LAB, label_rx=DOTNUM,
           moments=mom("mean", "Table 9", POE, seq(1, 8), 1, 0, "M", labels=POE_LAB, label_rx=DOTNUM)
           + mom("sd", "Table 9", POE, seq(1, 8), 2, 0, "SD", labels=POE_LAB, label_rx=DOTNUM)),
] + [
    # Mitonga-Monga & Mayer (2020), Table 3: Pearson (text), upper triangle with a 1 diagonal;
    # n = 197 (table note); Mean and SD from Table 2.
    square("PMC7312054", "Table 3", "mitongamonga_2020_socburnout10", 197, MIT, seq(1, 10), seq(1, 10), 0, MIT_H,
           moments=mom("mean", "Table 2", MIT, seq(1, 10), 1, 0, "Mean") + mom("sd", "Table 2", MIT, seq(1, 10), 2, 0, "SD")),
] + [
    # Possidónio et al. (2019), Table 2: Pearson (caption), lower triangle with a "-" diagonal
    # (the last variable has no column); N = 509 (table note); M and (SD) of the full sample
    # from Table 3 ("4.43 *", "(0.96)").
    square("PMC6727086", "Table 2", "possidonio_2019_animalimages11", 509, POS, seq(1, 11), seq(1, 10) + [None], 0,
           NUMS(1, 10), label_rx=DOTNUM,
           moments=[dict(m, rx=LEADNUM_M) for m in mom("mean", "Table 3", POS, seq(2, 12), 1, 1, "M")]
           + [dict(m, rx=PAREN) for m in mom("sd", "Table 3", POS, seq(2, 12), 2, 1, "(SD)")]),
] + [
    # Tillman et al. (2018), Table 3: zero-order correlations (table note), lower triangle with
    # the square root of the AVE on the diagonal (not read); N = 182, and 136 for the two
    # post-moral-disengagement scales (table notes a and b), so a cell with either of those
    # carries n = 136; Mean and SD columns.
    square("PMC5791531", "Table 3", "tillman_2018_moraldiseng10", 182, TIL, seq(1, 10), seq(3, 12), 0, NUMS(1, 10),
           labels=TIL_LAB, label_rx=DOTNUM, diag_rx=AVE, n_fn=TIL_N,
           moments=mom("mean", "Table 3", TIL, seq(1, 10), 1, 0, "Mean", labels=TIL_LAB, label_rx=DOTNUM)
           + mom("sd", "Table 3", TIL, seq(1, 10), 2, 0, "SD", labels=TIL_LAB, label_rx=DOTNUM)),
] + [
    # Cervin et al. (2022), Table 1: Pearson (text), lower triangle with a blank diagonal (the
    # last variable has no column, and its label is printed "10. OCI-CV"); N = 137, of whom 38
    # had no data on four OCI-CV scales (text), so a cell with one of those carries n = 99;
    # M and SD columns.
    square("PMC9397538", "Table 1", "cervin_2022_ocdbeliefs10", 137, CER, seq(1, 10), seq(3, 11) + [None], 0,
           NUMS(1, 9), label_rx=DOTNUM, n_fn=CER_N,
           moments=mom("mean", "Table 1", CER, seq(1, 10), 1, 0, "M", label_rx=DOTNUM)
           + mom("sd", "Table 1", CER, seq(1, 10), 2, 0, "SD", label_rx=DOTNUM)),
]


DIAG = {"1", "-", "–", "—", "‐", "", "1.00", "1.0", "1.000", "1.0000"}
EMPTY = {"", "-", "–", "—", "‐", "--"}


# Europe PMC answers HTTP 500 for the full-text XML of this article (an NIH author manuscript);
# it is read from NCBI PMC (efetch), which wraps the same <article> in a <pmc-articleset>.
NCBI_ONLY = {"PMC9397538"}


def txt(e):
    return re.sub(r"\s+", " ", "".join(e.itertext())).strip()


def get(pmcid):
    local = os.environ.get("IRW_PMC_XML_DIR")
    if local:
        return (Path(local) / f"{pmcid}.xml").read_bytes()
    url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"
    if pmcid in NCBI_ONLY:              # no full-text XML at Europe PMC: the same JATS from NCBI
        url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id={pmcid[3:]}&rettype=xml"
    req = urllib.request.Request(url, headers={"User-Agent": "irw-cov-build"})
    for attempt in range(6):  # Europe PMC sometimes answers with an HTTP 5xx or an HTML error page
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                b = r.read()
            if b.lstrip()[:1] == b"<" and b"<article" in b[:3000]:
                return b
        except (urllib.error.URLError, TimeoutError) as e:
            print(f"{pmcid}: {e}; retrying", file=sys.stderr)
        time.sleep(10 * (attempt + 1))
    raise SystemExit(f"{pmcid}: no article XML from {'NCBI' if pmcid in NCBI_ONLY else 'Europe PMC'}")


def num(cell, where, comma=False, strip=None):
    s = cell.replace("−", "-").replace("–", "-").replace(" ", "")
    if strip:
        s = re.sub(strip, "", s)
    s = re.sub(r"[*∗†⁎]+$", "", s)
    if comma:
        s = s.replace(",", ".")
    if not re.fullmatch(r"-?(\d+)?\.\d+|-?\d+", s):
        raise SystemExit(f"{where}: cannot read {cell!r}")
    return repr(float(s))


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def label_of(lab, rx, where):
    lab = lab.strip()
    if rx:
        m = re.match(rx, lab)
        if not m:
            raise SystemExit(f"{where}: label {lab!r} does not match {rx!r}")
        lab = next(g for g in m.groups() if g)
    return lab


def check_article(pmcid, root):
    lic = root.find(".//license")
    href = (lic.get("{http://www.w3.org/1999/xlink}href") or "") if lic is not None else ""
    links = " ".join(e.get("{http://www.w3.org/1999/xlink}href") or "" for e in lic.iter()) if lic is not None else ""
    ltxt = txt(lic) if lic is not None else ""
    if re.search(r"NonCommercial|NoDeriv|by-nc|by-nd|by-sa|ShareAlike", href + links + ltxt):
        raise SystemExit(f"{pmcid}: restricted licence {href} {ltxt[:120]}")
    elif not (re.search(r"creativecommons\.org/(licenses/by/|publicdomain/zero)", href + links + ltxt)
              or re.search(r"Creative Commons Attribution( \(CC BY\))?( \d\.\d)? (L|l)icen[cs]e", ltxt)):
        raise SystemExit(f"{pmcid}: licence not CC BY / CC0: {href} {ltxt[:120]}")
    meta = root.find(".//article-meta")
    for ra in (meta.iter("related-article") if meta is not None else []):
        if ra.get("related-article-type") in ("retraction-forward", "retracted-article"):
            raise SystemExit(f"{pmcid}: retracted")


def table_rows(root, label, span_fill=True):
    tws = [t for t in root.iter("table-wrap")
           if t.find("label") is not None and txt(t.find("label")) == label]
    if len(tws) != 1:
        raise SystemExit(f"{label}: found {len(tws)} tables")
    grid = {}
    for i, tr in enumerate(tws[0].iter("tr")):
        j = 0
        for c in (c for c in tr if c.tag in ("td", "th")):
            while (i, j) in grid:
                j += 1
            rs, cs = int(c.get("rowspan") or 1), int(c.get("colspan") or 1)
            for a in range(rs):
                for b in range(cs):  # without span_fill only the first spanned cell holds the text
                    grid[(i + a, j + b)] = txt(c) if span_fill or (a, b) == (0, 0) else ""
            j += cs
    nr = max(k[0] for k in grid) + 1
    return [[grid.get((i, j), "") for j in range(max([k[1] for k in grid if k[0] == i] + [-1]) + 1)]
            for i in range(nr)]


def read_part(cfg, part, rows, where):
    """{frozenset(pair): (value, raw)} for the pairs printed in one panel."""
    names, ridx, cidx = part["names"], part["rows"], part["cols"]
    labels = part.get("labels", names)
    comma, strip = cfg.get("comma", False), cfg.get("strip")
    k = len(names)
    if len(ridx) != k or len(cidx) != k or len(labels) != k:
        raise SystemExit(f"{where}: bad part config")
    for nm, r in zip(labels, ridx):  # printed row labels must be the expected ones
        if r is not None and cfg["label_col"] is not None:   # label_dr: the label is printed dr rows away
            lab = label_of(rows[r + cfg.get("label_dr", 0)][cfg["label_col"]], cfg.get("label_rx"), where)
            if norm(lab) != norm(nm):
                raise SystemExit(f"{where}: row label {lab!r} is not {nm!r}")
    if part.get("same_labels"):         # row label i must equal column header i (item wording)
        lc, hr = part["same_labels"]
        for a, (r, c) in enumerate(zip(ridx, cidx)):
            if not norm(rows[r][lc]) or norm(rows[r][lc]) != norm(rows[hr][c]):
                raise SystemExit(f"{where}: row {r} label is not column {c} header")
        if len({norm(rows[r][lc]) for r in ridx}) != k:
            raise SystemExit(f"{where}: repeated row labels")
    if part.get("col_labels") and part["col_labels"][1] is not None:  # printed column headers
        hr, hl = part["col_labels"]
        got_cols = [c for c in cidx if c is not None]
        if len(got_cols) != len(hl):
            raise SystemExit(f"{where}: bad col_labels config")
        for c, h in zip(got_cols, hl):
            if norm(rows[hr][c]) != norm(h):
                raise SystemExit(f"{where}: column {c} header {rows[hr][c]!r} is not {h!r}")

    def cell(a, b):
        r, c = ridx[a], cidx[b]
        if r is None or c is None or c >= len(rows[r]):
            return None
        v = rows[r][c]
        if cfg.get("pick") and a != b and v.strip() not in EMPTY:   # several groups in one cell
            rx, gi = cfg["pick"]
            m = re.fullmatch(rx, v.strip())
            if not m:
                raise SystemExit(f"{where}: cell {v!r} does not match the group pattern")
            return m.group(gi)
        return v

    def absent(a, b):                   # no printed position for this cell in this part
        return ridx[a] is None or cidx[b] is None

    asym = {frozenset(p) for p in part.get("asym", [])}
    seen_asym = set()
    got = {}
    for i in range(k):
        d = cell(i, i)
        if (d is not None and d.strip() not in DIAG | set(cfg.get("diag_extra", ()))
                and not (cfg.get("diag_rx") and re.fullmatch(cfg["diag_rx"], d.strip()))):
            raise SystemExit(f"{where}: diagonal {names[i]} is {d!r}")
        for j in range(i):
            a, b = cell(i, j), cell(j, i)       # a: below the diagonal, b: above it
            empty = EMPTY | set(cfg.get("empty_extra", ()))
            a = None if a is None or a.strip() in empty else a
            b = None if b is None or b.strip() in empty else b
            key = frozenset((names[i], names[j]))
            if part.get("upper_only"):          # the lower triangle holds another sample
                if b is None:
                    raise SystemExit(f"{where}: missing upper cell ({names[j]}, {names[i]})")
                a = None
            if part.get("lower_only"):
                if a is None:
                    raise SystemExit(f"{where}: missing lower cell ({names[i]}, {names[j]})")
                if part.get("asym") is not None:   # a full square: the copies must agree
                    if b is None:
                        raise SystemExit(f"{where}: missing upper cell ({names[j]}, {names[i]})")
                    va = num(a, where, comma, strip)
                    if key in asym:             # a listed disagreement: the upper copy differs
                        try:                    # by at most 0.01, or cannot be read as a number
                            vb = num(b, where, comma, strip)
                        except SystemExit:
                            vb = None
                        if vb == va or (vb is not None and abs(float(va) - float(vb)) > 0.01 + 1e-9):
                            raise SystemExit(f"{where}: listed pair ({names[i]}, {names[j]}): {a!r} / {b!r}")
                        seen_asym.add(key)
                    elif va != num(b, where, comma, strip):
                        raise SystemExit(f"{where}: asymmetric ({names[i]}, {names[j]}): {a!r} / {b!r}")
                b = None
            if a is None and b is None:
                if absent(i, j) or absent(j, i):   # the pair is printed in another panel
                    continue
                raise SystemExit(f"{where}: missing cell ({names[i]}, {names[j]})")
            if a is not None and b is not None and num(a, where, comma, strip) != num(b, where, comma, strip):
                raise SystemExit(f"{where}: asymmetric ({names[i]}, {names[j]}): {a!r} / {b!r}")
            raw = a if a is not None else b
            pos = (ridx[i], cidx[j]) if a is not None else (ridx[j], cidx[i])
            if key in cfg.get("blank", {}):     # printed but not a number: written blank
                if raw.strip() != cfg["blank"][key]:
                    raise SystemExit(f"{where}: blank cell ({names[i]},{names[j]}) is {raw!r}")
                got[key] = ("", raw, pos)
                continue
            v = num(raw, f"{where} ({names[i]},{names[j]})", comma, strip)
            if abs(float(v)) >= 1:
                raise SystemExit(f"{where}: |r| >= 1 at ({names[i]},{names[j]})")
            got[key] = (v, raw, pos)
    if seen_asym != asym:
        raise SystemExit(f"{where}: asymmetric pairs {seen_asym} are not the listed {asym}")
    return got


def cell_ns(cfg, root, rows, names, cells, where):
    """Per-cell n ({pair: n}) and each variable's own n ({name: n}), or {} (matrix N on every
    row). `cell_n` = dict(dr, dc, rx, lab, vlab): the n of the cell printed at grid (r, c) is
    the cell (r + dr, c + dc), which must fully match rx (group 1 is the n); `lab` = (col,
    text) is the label that row must carry, `vlab` = (col, text) the label of the value's
    row. `n_fn(a, b)` gives the n by a rule from the table note (`n_fn(a, a)` a variable's own
    n). A variable's own n (its diagonal row and its moment rows) is `diag_n` when given
    (cells read like moments; the n must be at least every cell n of that variable), else
    the largest n among its cells."""
    if cfg.get("n_fn"):
        f = cfg["n_fn"]
        out = {k: f(*sorted(k)) for k in cells}
        out.update({v: f(v, v) for v in names})
        return out
    if not cfg.get("cell_n"):
        return {}
    cn = cfg["cell_n"]
    out = {}
    for key, (v, raw, pos) in cells.items():
        if pos is None:
            raise SystemExit(f"{where}: no printed position for {sorted(key)}")
        r, c = pos[0] + cn["dr"], pos[1] + cn["dc"]
        if cn.get("lab") and rows[r][cn["lab"][0]].strip() != cn["lab"][1]:
            raise SystemExit(f"{where}: n row {r} label is {rows[r][cn['lab'][0]]!r}")
        if cn.get("vlab") and rows[pos[0]][cn["vlab"][0]].strip() != cn["vlab"][1]:
            raise SystemExit(f"{where}: value row {pos[0]} label is {rows[pos[0]][cn['vlab'][0]]!r}")
        m = re.fullmatch(cn["rx"], rows[r][c].strip())
        if not m:
            raise SystemExit(f"{where}: n cell {rows[r][c]!r} for {sorted(key)}")
        out[key] = int(m.group(1))
    own = {}
    for d in cfg.get("diag_n", []):
        t = table_rows(root, d["label"])
        lab = label_of(t[d["row"]][d["label_col"]], d["label_rx"], where)
        if norm(lab) != norm(d["lab"]):
            raise SystemExit(f"{where}: {d['label']} row {d['row']} is {lab!r}, not {d['lab']!r}")
        if norm(t[d["hdr"][0]][d["col"]]) != norm(d["hdr"][1]):
            raise SystemExit(f"{where}: {d['label']} column {d['col']} header {t[d['hdr'][0]][d['col']]!r}")
        m = re.fullmatch(r"(\d+)[a-z]?", t[d["row"]][d["col"]].strip())   # "260b": footnote letter
        if not m:
            raise SystemExit(f"{where}: own n {t[d['row']][d['col']]!r} for {d['var']}")
        own[d["var"]] = int(m.group(1))
    for v in names:
        ns = [n for k, n in out.items() if v in k]
        if v in own:
            if ns and own[v] < max(ns):
                raise SystemExit(f"{where}: own n {own[v]} of {v} is below a cell n {max(ns)}")
            out[v] = own[v]
        else:
            out[v] = max(ns)
    return out


def build(cfg, root):
    where = f"{cfg['pmcid']} {cfg['label']} {cfg.get('group', '')}".strip()
    rows = table_rows(root, cfg["label"], cfg.get("span_fill", True))
    if cfg.get("title"):                # a block title printed in the table (group, n)
        tr, tc, tt = cfg["title"]
        if rows[tr][tc].strip() != tt:
            raise SystemExit(f"{where}: block title {rows[tr][tc]!r} is not {tt!r}")
    names = cfg["names"]
    k = len(names)
    if len(set(names)) != k:
        raise SystemExit(f"{where}: duplicate names")
    cells = {}
    for part in cfg["parts"]:
        if not set(part["names"]) <= set(names):
            raise SystemExit(f"{where}: part names")
        for key, (v, raw, pos) in read_part(cfg, part, rows, where).items():
            if key in cells and cells[key][0] != v:
                raise SystemExit(f"{where}: panels disagree on {sorted(key)}")
            cells[key] = (v, raw, pos)
    blanks = {k for k, (v, raw, pos) in cells.items() if v == ""}
    if blanks != set(cfg.get("blank", {})):
        raise SystemExit(f"{where}: blank cells {blanks} are not the listed {set(cfg.get('blank', {}))}")
    nn = cell_ns(cfg, root, rows, names, cells, where)

    g = {"group": cfg["group"]} if cfg.get("group") else {}
    out, check = [], []
    for i in range(k):
        for j in range(i):
            key = frozenset((names[i], names[j]))
            if key not in cells:
                if cfg.get("blank_across_parts") and not any(key <= set(p["names"]) for p in cfg["parts"]):
                    cells[key] = ("", "", None)  # measured, not reported (different blocks)
                else:
                    raise SystemExit(f"{where}: pair {sorted(key)} not printed")
            v, raw, pos = cells[key]
            out.append({"stat": "cor", "var1": names[i], "var2": names[j], "value": v,
                        "n": nn.get(key, cfg["n"]), **g})
            check.append((cfg.get("group", ""), names[i], names[j], raw, str(nn.get(key, cfg["n"]))))
        out.append({"stat": "cor", "var1": names[i], "var2": names[i], "value": "1",
                    "n": nn.get(names[i], cfg["n"]), **g})
        check.append((cfg.get("group", ""), names[i], names[i], "diag", str(nn.get(names[i], cfg["n"]))))

    seen = set()
    for m in cfg.get("moments", []):
        if m["var"] not in names or (m["stat"], m["var"]) in seen:
            raise SystemExit(f"{where}: bad moment {m}")
        seen.add((m["stat"], m["var"]))
        t = table_rows(root, m["label"])
        if isinstance(m["lab"], tuple):     # the label must equal the text of a named cell
            _, rl, rr, rc, pre = m["lab"]   # pre: compare only the first `pre` letters/digits
            want = norm(table_rows(root, rl)[rr][rc])[:pre]
            if not want or norm(t[m["row"]][m["label_col"]])[:pre] != want:
                raise SystemExit(f"{where}: {m['label']} row {m['row']} is not {rl} row {rr}")
        elif m["lab"] is not None:          # None: the row label is item wording (not checked)
            lab = label_of(t[m["row"]][m["label_col"]], m["label_rx"], where)
            if norm(lab) != norm(m["lab"]) or (not norm(m["lab"]) and lab != m["lab"]):
                raise SystemExit(f"{where}: {m['label']} row {m['row']} is {lab!r}, not {m['lab']!r}")
        if m.get("hdr"):
            hr, h = m["hdr"]
            if norm(t[hr][m["col"]]) != norm(h):
                raise SystemExit(f"{where}: {m['label']} column {m['col']} is {t[hr][m['col']]!r}, not {h!r}")
        c = t[m["row"]][m["col"]].strip()
        if m.get("rx"):
            hit = re.search(m["rx"], c)
            if not hit:
                raise SystemExit(f"{where}: {m['stat']} cell {c!r} for {m['var']!r}")
            raw = hit.group(1)
        else:
            raw = c
        v = num(raw, f"{where} {m['stat']} {m['var']}", m.get("comma", False))
        if m["stat"] == "sd" and float(v) <= 0:
            raise SystemExit(f"{where}: sd {v} for {m['var']}")
        out.append({"stat": m["stat"], "var1": m["var"], "var2": "", "value": v,
                    "n": nn.get(m["var"], cfg["n"]), **g})
        check.append((cfg.get("group", ""), m["stat"] + ":" + m["var"], "", raw, str(nn.get(m["var"], cfg["n"]))))
    return out, check


def main(outdir):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    cache, tables = {}, {}
    for cfg in CONFIGS:
        if cfg["pmcid"] not in cache:
            cache[cfg["pmcid"]] = ET.fromstring(get(cfg["pmcid"]))
            check_article(cfg["pmcid"], cache[cfg["pmcid"]])
        rows, check = build(cfg, cache[cfg["pmcid"]])
        t = tables.setdefault(cfg["table"], {"rows": [], "check": [], "grouped": bool(cfg.get("group"))})
        if t["grouped"] != bool(cfg.get("group")):
            raise SystemExit(f"{cfg['table']}: grouped and ungrouped configs")
        t["rows"] += rows
        t["check"] += check
    for name, t in tables.items():
        cols = ["stat", "var1", "var2", "value", "n"] + (["group"] if t["grouped"] else [])
        with open(outdir / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(t["rows"])
        with open(outdir / f"{name}.check.tsv", "w", encoding="utf-8") as f:
            for row in t["check"]:
                f.write("\t".join(row) + "\n")
        print(f"{name}: {len(t['rows'])} rows")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 pmc_article_tables_bi.py <out dir>")
    main(sys.argv[1])
