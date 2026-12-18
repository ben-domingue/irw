"""Covariance family (irw_cov, source = "cov"): correlation tables printed in
CC BY / CC0 open-access articles, read from the article's JATS XML in PubMed Central
(source "article tables", #3582; agent BG batch, 2026-12-17).

Source: Europe PMC full-text XML,
https://www.ebi.ac.uk/europepmc/webservices/rest/<PMCID>/fullTextXML.
Each article's <license> is read and must be CC BY (creativecommons.org/licenses/by/
or the words "Creative Commons Attribution (CC BY)" / "Creative Commons Attribution
License", optionally with a version) or CC0; the script stops otherwise (no exceptions in
this batch). An article whose own metadata (<article-meta>) carries a retraction link
(<related-article related-article-type="retraction-forward"> or "retracted-article") is
refused. Links of that kind inside the reference list mark a retracted *cited* paper, not
this article, so they are not read.

Tables built (CONFIGS below), from the vetting pass over the AL screened-only row of
data/covariance/held.csv (37 articles): fear of cancer progression and quality of sexual
life of Romanian female cancer patients (cells printed "NS" left blank); social-emotional
competence of Hong Kong children, 40-item (bold, below the diagonal) and 17-item (plain,
above it) WCSD-SECA as two tables; partner preferences of single heterosexual women and of
matched asexual and heterosexual women (Ideal Partner Survey); polygenic risk scores and
aggression (Early Steps); infant attachment and later outcomes in the MLSRA and the SECCYD
(two tables); value and behaviour subscales of Chinese minority ethnic identity; sexual
coercion of Finnish men; problematic smartphone use, social anxiety, depression and
loneliness of Chinese college students; Brief COPE of community and at-risk Portuguese
parents (two groups, one each side of the diagonal); vagally mediated heart rate
variability at two waves; stress, emotion regulation and cardiovascular risk of Japanese
and American adults (two groups, one each side); internalizing and externalizing problems
from 18 to 60 months; mindfulness facets and outcomes of Belgian adolescents; social media
and peer variables of adolescents (fMRI variables left out); interaction ratings by
autistic and non-autistic men (two groups, one each side); affect variability and task
performance; morphological knowledge and word reading of Chinese children; pain-related
traumatic stress of youth with chronic pain; coparenting, parenting and child adjustment
of engaged and of separated or divorced Spanish parents (two blocks of one table, two
groups); and the eight PLDQ factors of Italian university students (the four Rasch-scored
R-PCS dimensions left out). The N of each is from the caption, a table note or the
article text, as noted in matrices.csv.

Parsing: as pmc_article_tables_am.py to pmc_article_tables_bf.py (whose build code this
file copies unchanged). Each table is expanded
into a grid (a cell with rowspan/colspan fills every position it spans), so the `rows` and
`cols` indices of a config are grid positions. Cells are read as text. Significance stars
are stripped; nothing else is changed. Unicode minus (U+2212) and an en dash used as a
minus are read as "-", and spaces inside a cell are dropped ("− .371**" -> "-.371",
".77 * **" -> ".77"). For each pair of variables the script reads both cells (row
i/column j and row j/column i): exactly one must hold a number and the other must be empty
or a dash, or both must hold the same number (a part marked `lower_only` / `upper_only`
reads one side only, when the other side prints another sample or another version of a
scale; here Cheung & Ng, Nunes et al., Watanabe et al. and Jones et al.). A matrix with no row or column for a variable has it given as
None (here: tables printed without a diagonal, whose first variable has no row and last
variable no column).

Build options kept from AX to BF: `strip`, `diag_extra`, `diag_rx`, `blank`, `cell_n`,
`n_fn`, `diag_n` and `label_dr`, as documented in pmc_article_tables_az.py, `pick`
(pmc_article_tables_aw.py: a cell matching a regex, of which one group is read) and
`title` (a block title that must be printed at a named cell); here `blank` (Kallay et al.
print "NS" in place of non-significant values: those cells are written blank and the
printed text is kept in the notes), `diag_extra` (the figure-dash diagonal of Kock et
al.), `diag_rx` (North et al. print alphas in parentheses on part of the diagonal) and
`title` (the "Eg" and "S&D" block titles of Seijo et al.) are used.

Printed row labels are checked against the expected labels of each part (`labels`,
or the variable names), after an optional `label_rx` that keeps the name of a label.
Printed column headers are checked too (`col_labels`). The comparison ignores everything
but letters and digits, so a footnote marker ("Physical Health a") does not count unless
it is listed. Variable names are the printed labels without their "j." / "j" numbers.

Mean, SD and reliability cells are read from the cell a config names; the row label of
each moment is checked the same way as the matrix rows, and the column header is checked
too (`hdr`). They become mean/sd/rel rows, values as printed (the alphas printed on the
diagonal of North et al. are read by `diag_mom`).

Diagonal cells (1, 1.00, 1.000, a dash or blank, or a reliability where `diag_rx` allows
it) are written as 1. Values are written in shortest round-trip form of the published
decimal (for example "0.40" -> "0.4", ".80" -> "0.8", "–0.00" -> "-0.0"), i.e. unchanged.

`n` is the matrix N on every row.

Usage: python3 data/covariance/pmc_article_tables_bg.py <out dir>
(set IRW_PMC_XML_DIR=<dir of PMCxxxx.xml> to read saved copies instead of Europe PMC)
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


KAL = ["QLQ-SHQ22 Fun-Sex satisfaction", "QLQ-SHQ22 Fun-Imp. of sexual activity", "QLQ-SHQ22 Fun-Libido",
       "QLQ-SHQ22 Fun-Treatment", "QLQ-SHQ22 Fun-Communi professionals", "QLQ-SHQ22 Fun-Insecurity with partner",
       "QLQ-SHQ22 Fun-Femininity", "QLQ-SHQ22 Sym-Sexual pain", "QLQ-SHQ22 Sym-Worry incontinence",
       "QLQ-SHQ22 Sym-Fatigue", "QLQ-SHQ22 Sym-Vaginal dryness", "PHQ9-Depression", "GAD7-Anxiety",
       "FoP-Affective reactions", "FoP-partnership/family", "FoP-Occupation", "FoP-Coping", "FoP-Loss independence"]
KAL_T1 = ["QLQ-SHQ22 Functional-Satisfaction with sexual life", "QLQ-SHQ22 Functional-Importance of sexual activity",
          "QLQ-SHQ22 Functional-Libido", "QLQ-SHQ22 Functional-Impact of treatment",
          "QLQ-SHQ22 Functional-Communication with professionals", "QLQ-SHQ22 Functional-Insecurity with partner",
          "QLQ-SHQ22 Functional-Femininity", "QLQ-SHQ22 Symptom-Sexual pain",
          "QLQ-SHQ22 Symptom-Worry about incontinence", "QLQ-SHQ22 Symptom-Fatigue",
          "QLQ-SHQ22 Symptom-Vaginal dryness", "PHQ9-Depression", "GAD7-Anxiety", "FoP-Affective reactions",
          "FoP-partnership/family", "FoP-Occupation", "FoP-Coping", "FoP-Loss of independence"]
KAL_T1_ROWS = seq(2, 8) + seq(10, 20)
KAL_NS = [(3, 1), (5, 2), (6, 5), (7, 1), (8, 1), (9, 1), (9, 2), (9, 5), (10, 5), (12, 3), (12, 4), (12, 6), (12, 8),
          (12, 10), (12, 11), (13, 2), (13, 3), (13, 4), (13, 5), (13, 6), (13, 8), (13, 9), (13, 11), (14, 1),
          (14, 2), (14, 5), (14, 9), (15, 1), (15, 2), (15, 5), (15, 9), (16, 1), (16, 5), (16, 9), (17, 2), (17, 3),
          (17, 4), (17, 5), (17, 6), (17, 8), (17, 9), (17, 10), (17, 11), (17, 14), (17, 16), (18, 2), (18, 3),
          (18, 4), (18, 5), (18, 9), (18, 11), (18, 17)]   # (row variable, column variable), printed "NS"
CHE_LAB = ["Children\u2019s age", "Children\u2019s gender (0 = boy, 1 = girl)", "Parents\u2019 education level",
           "Monthly household income", "Self-awareness: self-concept", "Self-awareness: emotion knowledge",
           "Social awareness", "Self-management: emotion regulation", "Self-management: goal management",
           "Self-management: school work", "Relationship skills", "Responsible decision making", "Positive affect",
           "Negative affect", "Prosocial behavior", "Internalizing problems", "Externalizing problems"]
CHE = [CHE_LAB[0], "Children\u2019s gender"] + CHE_LAB[2:]
CHE_NOG = [v for v in CHE if v != "Children\u2019s gender"]
BOT = ["Own Age", "Kindness-Supportiveness (I)", "Kindness-Supportiveness (L)", "Attractiveness (I)",
       "Attractiveness (L)", "Financially Secure-Successful (I)", "Financially Secure-Successful (L)",
       "Confidence-Assertiveness (I)", "Confidence-Assertiveness (L)", "Education-Intelligence (I)",
       "Education-Intelligence (L)", "Importance of shared preference for number of children",
       "Preferred level of partner\u2019s intention to become a parent", "Ideal age range",
       "Youngest age deemed acceptable relative to own age", "Oldest age deemed acceptable relative to own age"]
ELA_LAB = ["Early Ch. All-PRS (10,571 SNPs)", "Early Ch. Map-PRS (184 SNPs)", "Early Ch. Fun-PRS (67 SNPs)",
           "Middle Ch. All-PRS (10,612 SNPs)", "Middle Ch. Map-PRS (194 SNPs)", "Middle Ch. Fun-PRS (66 SNPs)"] + \
          [f"Aggression Age {a}" for a in (2, 3, 4, 5, 7, 8, 9, 10)]
ELA = [re.sub(r" \(.*\)$", "", v) for v in ELA_LAB]
BAN_LAB = ["Sexual, non-romantic relationship(s)", "Non-sexual, romantic relationship(s)",
           "Monogamous relationship(s)", "Non-monogamous relationship(s)", "Alternative committed relationship(s)",
           "Being non-partnered", "Becoming a parent"] + 2 * ["Confident-assertive", "Attractive",
           "Sexually experienced", "Kind-supportive", "Financially secure-successful", "Educated-intelligent"]
BAN = BAN_LAB[:7] + [f"{p}: {v}" for p in ("Partner preference", "Self-rating") for v in BAN_LAB[7:13]]
NIV1 = ["Proportion of times secure", "Infant attachment, 12 months", "Infant attachment, 18 months",
        "Teacher-rated social competence", "Teacher-rated externalizing", "Teacher-rated internalizing",
        "Mother-rated externalizing", "Mother-rated internalizing", "Self-rated externalizing",
        "Self-rated internalizing", "Objective academic skills", "Child sex", "Child race/ethnicity",
        "Maternal education", "Caregiver SEI"]
NIV2 = ["Infant attachment, 15 months", "Teacher-rated social competence", "Teacher-rated externalizing",
        "Teacher-rated internalizing", "Mother-rated social competence", "Mother-rated externalizing",
        "Mother-rated internalizing", "Self-rated social competence", "Self-rated externalizing",
        "Self-rated internalizing", "Objective academic skills", "Teacher-rated academic skills", "Child sex",
        "Child race/ethnicity", "Maternal education", "Income-to-needs ratio"]
YAN = [f"{a} in {b}" for a in ("Value", "Behavior") for b in ("MEC", "MEE", "MEIV", "MEA", "MEIH", "MEM")]
YAN_H = [f"{a}{b}" for a in ("V", "B") for b in ("MEC", "MEE", "MEIV", "MEA", "MEIH", "MEM")]
BIR = ["Frequency of sexual coercion", "Variety of coercive strategies", "Aggressive sexual fantasy",
       "Callousness/unemotionality", "Antisocial behavior", "Aggression", "Sexual desire", "Sex drive",
       "Physical abuse", "Verbal abuse", "Sexual abuse", "Distorted perceptions", "Violent pornography use",
       "Rape-supportive attitudes", "Alcohol consumption"]
WAN = [f"{v} ({t})" for v in ("PSU", "Possible SAD", "Depressive symptoms", "Loneliness") for t in ("T1", "T2", "T3")] + \
      ["Family conflicts", "Academic stress"]
NUN = ["Active Coping", "Planning", "Positive Reframing", "Acceptance", "Humour", "Religion",
       "Using Emotional Support", "Using Instrumental Support", "Self-Distraction", "Denial", "Venting",
       "Substance Use", "Behavioural Disengagement", "Self-Blame"]
WEK = [f"{t} {c} {p}" for p in ("RMSSD", "pNN50", "HF Power", "RR") for t in ("T1", "T2") for c in ("Rest", "Recovery")]
WAT = ["Stress", "CVD Risk", "Reappraise", "Suppress", "Log IL6", "Log CRP", "SBP", "Log T/HDL", "BMI", "Age", "Sex",
       "Smoke", "Drink", "Edu", "Rx"]
WAT_T1 = [("Age", 2), ("Smoke", 3), ("Drink", 4), ("Edu", 5), ("Rx", 6), ("Stress", 8), ("Reappraise", 9),
          ("Suppress", 10), ("CVD Risk", 11), ("Log IL6", 12), ("Log CRP", 13), ("SBP", 14), ("BMI", 16)]
WAT_T1_LAB = ["Age", "Smoke", "Alcohol", "Education", "Rx", "Perceived Stress", "Reappraisal", "Suppression",
              "CV Risk", "IL6 (pg/mL)", "CRP (mg/L)", "SBP (mm/Hg)", "BMI (kg/m2)"]
IVA_AGES = (18, 24, 30, 36, 42, 48, 54, 60)
IVA = [f"{d} {a} months" for d in ("Internalizing", "Externalizing") for a in IVA_AGES]
IVA_LAB = 2 * [f"at {a} months" for a in IVA_AGES]   # "at 18months" is printed without the space
KOC_LAB = ["Internal awarenessa", "External awarenessa", "Acting with awarenessa", "Acceptancea", "Decenteringa",
           "Opennessa", "Relativitya", "Insighta", "Stress", "Worry", "Quality of lifeb", "Mental healthb",
           "Helping intention", "Helping behaviour", "Connectedness"]
KOC = [re.sub(r"[ab]$", "", v) if i < 8 or v.endswith("lifeb") or v.endswith("healthb") else v
       for i, v in enumerate(KOC_LAB)]
TRE_IDX = [1, 2, 3, 4, 11, 12, 13, 14]
TRE = ["PSME3", "DStress3", "Depr3", "Depr4", "SocPref", "Sex", "Age", "FreqSM"]
JON = ["Awkward", "Attractive", "Trustworthy", "Dominant", "Likable", "Intelligent", "Live near", "Hangout",
       "Sit near", "Conversation", "Closeness", "IPIP-IPC warmth", "IPIP-IPC Dominance", "Interaction Quality"]
JON_H = ["Awkward", "Attractive", "Trustworthy", "Dominant", "Likable", "Intelligent", "Live near", "Hang out",
         "Sit near", "Conversation", "Closeness", "IPIP-IPC warmth", "IPIP-IPC dominance", "Interaction quality"]
NOR = ["Spin", "Pulse", "ND flux", "NA flux", "PD flux", "PA flux", "Mean ND", "Mean NA", "Mean PD", "Mean PA",
       "Pre-change OTA", "Post-change OTA", "Pre-change performance", "Post-change performance"]
LIU = ["T1 General morphological knowledge", "T2 General morphological knowledge",
       "T1 Morphological meaning analysis", "T2 Morphological meaning analysis", "T1 Word reading",
       "T2 word reading", "Gender", "T1 age", "T1 Vocabulary", "T1 Orthographic awareness", "T1 Radical awareness",
       "T1 Phonological awareness", "T1 Rapid naming", "T1 Nonverbal intelligence"]
LIU_T1 = [("T1 age", 1, "T1 Age (in years)")] + [(v, r, v) for v, r in (
    ("T1 General morphological knowledge", 2), ("T1 Morphological meaning analysis", 3), ("T1 Word reading", 4),
    ("T1 Vocabulary", 5), ("T1 Orthographic awareness", 6), ("T1 Radical awareness", 7),
    ("T1 Phonological awareness", 8), ("T1 Rapid naming", 9), ("T1 Nonverbal intelligence", 10),
    ("T2 General morphological knowledge", 11), ("T2 Morphological meaning analysis", 12))] + \
    [("T2 word reading", 13, "T2 Word reading")]
PAV = ["Baseline SPTS-C", "Three-month SPTS-C", "Baseline CPSS-5", "Baseline ACS", "Baseline CASI",
       "Baseline CPASS", "Baseline PCS-C", "Baseline pain intensity", "Baseline pain unpleasantness",
       "Baseline pain interference", "Three-month pain intensity", "Three-month pain unpleasantness",
       "Three-month pain interference"]
SEI = ["F1 CRS-S", "F2 CRS-S", "F11 PF", "F12 PF", "F13 PF", "F21 PF", "F22 PF", "F1 CP", "F2 CP", "CRS-S-T", "PF-T",
       "CP-T"]
BUR = ["PLDQ \u2013 Leadership", "PLDQ \u2013 Problem solving", "PLDQ \u2013 Altruism", "PLDQ \u2013 Stubbornness",
       "PLDQ \u2013 Etiquette", "PLDQ \u2013 Emotional regulation", "PLDQ \u2013 Self-transcendence",
       "PLDQ \u2013 Active well-being"]
NUMDOT = r"^\d+\.\s*(.+)$"      # "1.PSME3" / "1. Spin" -> the name
NUMSP = r"^\d+ (.+)$"           # "1 Frequency of sexual coercion" -> the name


CONFIGS = [
    # --- the AL screened-only row (37 articles), larger N and more variables first ---
    # Kallay et al. (2024), Table 4: zero-order correlations, lower triangle with a 1 diagonal;
    # cells printed "NS" (non-significant, value suppressed) are written blank; N = 242 female
    # cancer patients (text; Table 1 n 171-234 per variable); means and SDs from Table 1.
    square("PMC11196963", "Table 4", "kallay_2024_fopsexlife18", 242, KAL, seq(1, 18), seq(1, 18), 0, NUMS(1, 18),
           label_rx=DOTNUM, blank={pair(KAL[i - 1], KAL[j - 1]): "NS" for i, j in KAL_NS},
           moments=mom("mean", "Table 1", KAL, KAL_T1_ROWS, 4, 0, "Mean", labels=KAL_T1)
           + mom("sd", "Table 1", KAL, KAL_T1_ROWS, 6, 0, "SD", labels=KAL_T1)),
] + [
    # Cheung & Ng (2024), Table 1: the 40-item WCSD-SECA in bold below the diagonal and the
    # 17-item version in plain type above it (table note), the other nine variables in both;
    # N = 349 children (text); two tables (same children, different subscale scores); M, SD
    # and alpha rows of each version from the same table.
    square("PMC11117818", "Table 1", t, 349, CHE, seq(1, 17), seq(1, 17), 0, PAR(1, 17), labels=CHE_LAB,
           label_rx=PARNUM, part_kw={side: True},
           moments=row_mom("mean", "Table 1", CHE_NOG, r0, sub(seq(1, 17), [0] + list(range(2, 17))),
                           f"M ({v} measure)", 0, sub(PAR(1, 17), [0] + list(range(2, 17))))
           + row_mom("sd", "Table 1", CHE_NOG, r0 + 1, sub(seq(1, 17), [0] + list(range(2, 17))),
                     f"SD ({v} measure)", 0, sub(PAR(1, 17), [0] + list(range(2, 17))))
           + row_mom("rel", "Table 1", CHE[a0:], r0 + 2, seq(a0 + 1, 17), f"Cronbach\u2019s alpha ({v} measure)", 0,
                     PAR(a0 + 1, 17)))
    for t, side, r0, v, a0 in (("cheung_2024_secafull17", "lower_only", 18, "40-item", 4),
                               ("cheung_2024_secashort17", "upper_only", 22, "17-item", 5))
] + [
    # Botzet et al. (2023), Table 4: zero-order correlations, lower triangle without a
    # diagonal (Own Age has a row but no values, the last variable no column); significance
    # by bold type only; N = 17,254 heterosexual single women (text; 12,154-16,651 per
    # analysis); M and SD columns of the same table.
    square("PMC10739319", "Table 4", "botzet_2023_partnerpref16", 17254, BOT, seq(1, 16), seq(4, 18) + [None], 0,
           PAR(1, 15), label_col=1,
           moments=mom("mean", "Table 4", BOT, seq(1, 16), 2, 0, "M", label_col=1)
           + mom("sd", "Table 4", BOT, seq(1, 16), 3, 0, "SD", label_col=1)),
] + [
    # Elam et al. (2019), Table 1: correlations, lower triangle with a 1 diagonal; the two
    # ancestry principal components (PC1, PC2; model-derived) are left out; N = 515 genotyped
    # adolescents (text); mean and SD rows of the aggression scores (the PRS SDs round to 0.00).
    square("PMC6718657", "Table 1", "elam_2019_prsaggression14", 515, ELA, seq(1, 14), seq(1, 14), 0, ELA,
           labels=ELA_LAB,
           moments=row_mom("mean", "Table 1", ELA[6:], 17, seq(7, 14), "Mean", 0, ELA[6:])
           + row_mom("sd", "Table 1", ELA[6:], 18, seq(7, 14), "SD", 0, ELA[6:])),
] + [
    # Bange et al. (2026), Table 5: zero-order correlations, lower triangle without a
    # diagonal (the first variable has a row but no values, the last no column); section rows
    # (relationship options, partner preferences, self-ratings) skipped; n = 944 (table note:
    # sample sizes may differ per correlation).
    square("PMC12917066", "Table 5", "bange_2026_asexualpref19", 944, BAN,
           seq(3, 9) + seq(11, 16) + seq(18, 23), seq(1, 18) + [None], 1, NUMS(1, 18), labels=BAN_LAB,
           label_rx=DOTNUM),
] + [
    # Nivison et al. (2025), Tables 1 (MLSRA) and 2 (SECCYD): correlations, lower triangle
    # with a dash diagonal; significance by bold type only; N row per variable (largest 220
    # and 1191); M and SD rows (the SD row prints percentages for sex and race, not read).
    square(pmc, lab, t, n, names, seq(1, k), seq(1, k), 0, NUMS(1, k), label_rx=DOTNUM,
           moments=row_mom("mean", lab, names, k + 2, seq(1, k), "M", 0, NUMS(1, k))
           + row_mom("sd", lab, sub(names, sdi), k + 3, sub(seq(1, k), sdi), "SD (%)", 0, sub(NUMS(1, k), sdi)))
    for pmc, lab, t, n, names, k, sdi in (
        ("PMC11169091", "Table 1.", "nivison_2025_sspmlsra15", 220, NIV1, 15, [i for i in range(15) if i not in (11, 12)]),
        ("PMC11169091", "Table 2.", "nivison_2025_sspseccyd16", 1191, NIV2, 16, [i for i in range(16) if i not in (12, 13)]))
] + [
    # Yang et al. (2019), Table 6 (Study 2): Pearson (caption); the square of the six value and
    # six behaviour subscales (value-value and behaviour-behaviour above the diagonal,
    # behaviour-value below it); the other measures are printed only against these twelve and
    # are not read; N = 1309 (text, Study 2); M and SD columns.
    square("PMC6877740", "TABLE 6", "yang_2019_ethnicvalue12", 1309, YAN, seq(3, 14), seq(3, 14), 2, YAN_H,
           moments=mom("mean", "TABLE 6", YAN, seq(3, 14), 1, 0, "M") + mom("sd", "TABLE 6", YAN, seq(3, 14), 2, 0, "SD")),
] + [
    # Birke et al. (2024), Table 2: Pearson (caption), upper triangle without a diagonal (the
    # first variable has no column, the last a row with no values); N = 3269 men (text).
    square("PMC10920420", "Table 2", "birke_2024_coercion15", 3269, BIR, seq(1, 15), [None] + seq(1, 14), 0,
           NUMS(2, 15), label_rx=NUMSP),
] + [
    # Wang et al. (2022), Table 2: zero-order correlations, lower triangle with a 1 diagonal;
    # N = 7,434 who completed all three waves (text); M and SD rows.
    square("PMC9016143", "TABLE 2", "wang_2022_psu14", 7434, WAN, seq(1, 14), seq(1, 14), 0, NUMS(1, 14),
           label_rx=DOTNUM,
           moments=row_mom("mean", "TABLE 2", WAN, 15, seq(1, 14), "M", 0, NUMS(1, 14))
           + row_mom("sd", "TABLE 2", WAN, 16, seq(1, 14), "SD", 0, NUMS(1, 14))),
] + [
    # Nunes et al. (2021), Table 4: the 14 Brief COPE dimensions of the community (n = 136)
    # and at-risk (n = 116) parents (caption), one sample on each side of a dash diagonal; the
    # table does not say which; the significance marks place the community sample above the
    # diagonal (0.17* there is significant only at n = 136, 0.18 without a mark below it is
    # significant at n = 136); M (SD) by sample from Table 7.
    square("PMC7998814", "Table 4", "nunes_2021_briefcope14", n, NUN, seq(1, 14), seq(1, 14), 0, NUMS(1, 14),
           label_rx=DOTNUM, group=g, part_kw={side: True},
           moments=msd("Table 7", NUN, seq(2, 15), c, 0, h, MSD_M, MSD_SD))
    for g, n, side, c, h in (("community", 136, "upper_only", 2, "Community Sample"),
                             ("at_risk", 116, "lower_only", 1, "At-Risk Sample"))
] + [
    # Wekenborg et al. (2026), Table 3: zero-order correlations, lower triangle with a blank
    # diagonal (the last variable has no column); N = 175 (text).
    square("PMC13740339", "TABLE 3", "wekenborg_2026_hrv16", 175, WEK, seq(1, 16), seq(1, 15) + [None], 0,
           NUMS(1, 15), label_rx=DOTNUM),
] + [
    # Watanabe et al. (2025), Table 2: Pearson (table note), Japanese (MIDJA 2, n = 315)
    # below and Americans (MIDUS Refresher, n = 524) above a dash diagonal (table note; n from
    # Table 1); M and SD by sample from Table 1 (T/HDL is printed there as a ratio, not logged,
    # and not read).
    square("PMC11919598", "Table 2", "watanabe_2025_cvdrisk15", n, WAT, seq(1, 15), seq(2, 16), 0, NUMS(1, 15),
           label_col=1, label_rx=DOTNUM, group=g, part_kw={side: True},
           moments=nolab("mean", "Table 1", [v for v, r in WAT_T1], [r for v, r in WAT_T1], c, 0, h, WAT_T1_LAB)
           + nolab("sd", "Table 1", [v for v, r in WAT_T1], [r for v, r in WAT_T1], c + 1, 0, h, WAT_T1_LAB))
    for g, n, side, c, h in (("japanese", 315, "lower_only", 1, "Japanese (n = 315)"),
                             ("american", 524, "upper_only", 3, "Americans (n = 524)"))
] + [
    # Ivanova et al. (2025), Table 3: zero-order correlations, upper triangle without a
    # diagonal (the first variable has no column, the last a row with no values); section rows
    # skipped; N = 216 mother-child dyads (text; children's problems reported by caregivers).
    square("PMC12718271", "Table 3", "ivanova_2025_intext16", 216, IVA, seq(2, 9) + seq(11, 18),
           [None] + seq(1, 15), 0, NUMS(2, 16), labels=IVA_LAB, label_rx=DOTNUM),
] + [
    # Kock et al. (2021), Table 3: Pearson (table note), lower triangle with a figure-dash
    # diagonal (the last variable has no column); blank spacer rows between variables; footnote
    # letters a/b after some labels; N = 246 (text and Table 2); M and SD of the CHIME-A
    # subscales from Table 2.
    square("PMC8622000", "Table 3", "kock_2021_mindfulness15", 246, KOC, list(range(3, 32, 2)),
           seq(2, 15) + [None], 1, NUMS(1, 14), labels=KOC_LAB, label_col=1, diag_extra=("\u2012",),
           moments=mom("mean", "Table 2", KOC[:8], list(range(27, 42, 2)), 1, 1, "", labels=KOC[:8])
           + mom("sd", "Table 2", KOC[:8], list(range(27, 42, 2)), 2, 1, "", labels=KOC[:8])),
] + [
    # Trekels et al. (2024), Table 2: zero-order correlations, upper triangle without a
    # diagonal; the six fMRI variables (neural responsivity, parameter estimates from each
    # participant's first-level model) are left out, and so is column 15, which has no row
    # label; N = 80 (text); M and SD from Table 3 (overall sample).
    square("PMC11568452", "Table 2.", "trekels_2024_socialmedia8", 80, TRE, TRE_IDX, TRE_IDX, 0,
           [str(i) for i in TRE_IDX], label_rx=NUMDOT,
           moments=nolab("mean", "Table 3.", sub(TRE, [0, 1, 2, 3, 4, 6, 7]), [2, 3, 4, 5, 12, 13, 14], 1, 1, "M",
                         sub(TRE, [0, 1, 2, 3, 4, 6, 7]))
           + nolab("sd", "Table 3.", sub(TRE, [0, 1, 2, 3, 4, 6, 7]), [2, 3, 4, 5, 12, 13, 14], 2, 1, "SD",
                   sub(TRE, [0, 1, 2, 3, 4, 6, 7]))),
] + [
    # Jones et al. (2021), Table 2: zero-order correlations of the ratings by autistic
    # participants above the diagonal and by non-autistic participants below it (caption),
    # 1 diagonal; significance by bold type only; 39 dyads, so n = 39 in each group (text,
    # Table 1).
    square("PMC8492933", "Table 2", "jones_2021_autismratings14", 39, JON, seq(1, 14), seq(1, 14), 0, JON_H,
           group=g, part_kw={side: True})
    for g, side in (("autistic", "upper_only"), ("non_autistic", "lower_only"))
] + [
    # North et al. (2024), Table 1: correlations, lower triangle; alphas in parentheses on the
    # diagonal of the mean-level and outcome variables (table note), blank for the six
    # variability indices; N = 253 (table note); M and SD columns.
    square("PMC11372583", "Table 1", "north_2024_affectvar14", 253, NOR, seq(1, 14), seq(3, 16), 0, NUMS(1, 14),
           label_rx=DOTNUM, diag_rx=PAREN,
           moments=mom("mean", "Table 1", NOR, seq(1, 14), 1, 0, "M", label_rx=DOTNUM)
           + mom("sd", "Table 1", NOR, seq(1, 14), 2, 0, "SD", label_rx=DOTNUM)
           + diag_mom("Table 1", NOR[6:], seq(7, 14), seq(9, 16), 0, NUMS(7, 14), PAREN, label_rx=DOTNUM)),
] + [
    # Liu et al. (2022), Table 2: correlations, lower triangle with a dash diagonal; N = 299
    # third and fourth graders who took both tests (text: 309 recruited, ten missed Time 2);
    # M and SD from Table 1 (no row for gender).
    square("PMC9291516", "Table 2", "liu_2022_morphology14", 299, LIU, seq(1, 14), seq(2, 15), 0, NUMS(1, 14),
           label_col=1,
           moments=nolab("mean", "Table 1", [v for v, r, l in LIU_T1], [r for v, r, l in LIU_T1], 1, 0, "M",
                         [l for v, r, l in LIU_T1])
           + nolab("sd", "Table 1", [v for v, r, l in LIU_T1], [r for v, r, l in LIU_T1], 2, 0, "SD",
                   [l for v, r, l in LIU_T1])),
] + [
    # Pavlova et al. (2024), Table 3: Pearson (caption), upper triangle with a dash diagonal
    # (the first variable has no column); N = 175 (text; 26 had no three-month SPTS-C);
    # M (SD) column of the same table.
    square("PMC10939150", "Table 3.", "pavlova_2024_spts13", 175, PAV, seq(1, 13), [None] + seq(1, 12), 0,
           NUMS(2, 13), label_rx=DOTNUM,
           moments=msd("Table 3.", PAV, seq(1, 13), 13, 0, "M (SD)", MSD_M, MSD_SD, label_rx=DOTNUM)),
] + [
    # Seijo et al. (2024), Table 3: correlations of the CRS-SEg-S&D, PAFAS and CAPES factors
    # and totals in engaged parents (rows 1-11, n = 2187) and separated or divorced parents
    # (rows 12-22, n = 240; text); each block an upper triangle with a 1 diagonal (CP-T has a
    # column but no row).
    square("PMC11119224", "Table 3", "seijo_2024_coparenting12", n, SEI, seq(r0, r0 + 10) + [None], seq(2, 13), 0,
           SEI, label_col=1, group=g, title=(r0, 0, tt))
    for g, n, r0, tt in (("engaged", 2187, 1, "Eg"), ("separated_divorced", 240, 12, "S&D"))
] + [
    # Burro et al. (2021), Table 6: intercorrelations, lower triangle with a dash diagonal; the
    # four R-PCS dimensions are Rasch logit scores (caption; model-derived) and are left out,
    # leaving the eight PLDQ factors; N = 2987 (text); M and SD rows.
    square("PMC8458653", "Table 6", "burro_2021_pldq8", 2987, BUR, seq(5, 12), seq(6, 13), 0, NUMS(5, 12),
           label_col=1,
           moments=row_mom("mean", "Table 6", BUR, 13, seq(6, 13), "M", 0, NUMS(5, 12), label_col=1)
           + row_mom("sd", "Table 6", BUR, 14, seq(6, 13), "SD", 0, NUMS(5, 12), label_col=1)),
]


DIAG = {"1", "-", "–", "—", "‐", "", "1.00", "1.0", "1.000", "1.0000"}
EMPTY = {"", "-", "–", "—", "‐", "--"}


def txt(e):
    return re.sub(r"\s+", " ", "".join(e.itertext())).strip()


def get(pmcid):
    local = os.environ.get("IRW_PMC_XML_DIR")
    if local:
        return (Path(local) / f"{pmcid}.xml").read_bytes()
    url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"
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
    raise SystemExit(f"{pmcid}: no article XML from Europe PMC")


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
        raise SystemExit("usage: python3 pmc_article_tables_bg.py <out dir>")
    main(sys.argv[1])
