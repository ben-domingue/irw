"""Covariance family (irw_cov, source = "cov"): correlation tables printed in
CC BY / CC0 open-access articles, read from the article's JATS XML in PubMed Central
(source "article tables", #3582; agent BE batch, 2026-12-17).

Source: Europe PMC full-text XML,
https://www.ebi.ac.uk/europepmc/webservices/rest/<PMCID>/fullTextXML.
Each article's <license> is read and must be CC BY (creativecommons.org/licenses/by/
or the words "Creative Commons Attribution (CC BY)" / "Creative Commons Attribution
License", optionally with a version) or CC0; the script stops otherwise (no exceptions in
this batch). An article whose own metadata (<article-meta>) carries a retraction link
(<related-article related-article-type="retraction-forward"> or "retracted-article") is
refused. Links of that kind inside the reference list mark a retracted *cited* paper, not
this article, so they are not read.

Tables built (CONFIGS below), from the scale-level pass over the AC candidate list of
2026-11-18, queue lines 533-572: knowledge, lostness and game experience of English
secondary-school students in a VR game (study 1, and study 1 pooled with a second study's
control condition, as two groups); post-session state scales of the wakame-exercise group of
Japanese undergraduates; sleep, sleep beliefs and executive functioning of US undergraduates;
stressors, smartphone addiction and cyberloafing of Andalusian vocational students (one SD
printed with a decimal comma); self-reported body markers of Danish men (a "+" marker is
stripped like the stars); death anxiety, altruism, gratitude, purpose and life satisfaction
of registered body donors and controls in Taiwan (two groups, one per triangle); academic
stress, resilience and school adjustment of Korean students; perfectionism, burnout,
depression and suicidal ideation of Israeli physicians before and during COVID-19 (two
groups, one per triangle; Pearson and point-biserial); irrational beliefs and PTSD symptom
clusters of veterans; parental resilience and distress and children's problems of Italian
families in two lockdowns (two tables); family SES, parenting styles, approaches to learning
and pre-academic skills of Chinese preschoolers; familial sexual stigma, family support,
self-identity disturbance and internalized homonegativity of Taiwanese LGB men and women
(two groups; every cell "r (p)", the r is taken; the pooled block is not built); sexual
prejudice and support for same-sex adoption of Italian heterosexuals; sense of coherence,
hope, anxiety and anger of Bedouin Arab and Jewish adolescents in Israel (two groups, one
per triangle; every cell "r (p = ...)", the r is taken); pain and fatigue at three times of
Canadian rehabilitation patients; BMI, body shame, bulimic symptoms, negative urgency and
depressive symptoms of college women; the four Workplace Age-Friendliness Measure
dimensions of Israeli employees (the rows correlated only with the dimensions are not
read); self-stigma, help-seeking stigma, depression, anxiety and stress of Chinese and US
students (two groups, one per triangle); teachers' sense of meaning, relationships and
performance, and graduates' resilience and relationships, in Arab vocational schools in
Israel (two tables); cyber victimization, eating attitudes, appearance evaluation and
overweight preoccupation of Spanish adolescents; parenting stress and mind-mindedness of
parents of children with and without developmental disorders (per-cell n by a rule from
the text); depression, reflection, brooding, mindfulness and memory specificity of adults
with recurrent depression; social abilities of autistic and non-autistic adults (two
groups, one per triangle); and reflective functioning of mothers with their infants'
attachment insecurity. The N of each is from the caption, a table note or the article
text, as noted in matrices.csv.

Parsing: as pmc_article_tables_am.py to pmc_article_tables_bd.py (whose build code this
file copies unchanged). Each table is expanded
into a grid (a cell with rowspan/colspan fills every position it spans), so the `rows` and
`cols` indices of a config are grid positions. Cells are read as text. Significance stars
are stripped; nothing else is changed. Unicode minus (U+2212) and an en dash used as a
minus are read as "-", and spaces inside a cell are dropped ("− .371**" -> "-.371",
".77 * **" -> ".77"). For each pair of variables the script reads both cells (row
i/column j and row j/column i): exactly one must hold a number and the other must be empty
or a dash, or both must hold the same number (a part marked `lower_only` / `upper_only`
reads one side only, when the other side prints another sample; here Chen, Kleinhendler-
Lustig et al., Abu-Kaf et al., Li et al. and Morrison et al.). A matrix with no row or
column for a variable has it given as None (here: tables printed without a diagonal, or
with one fewer column than rows, whose first variable has no row or column and last
variable no column or row).

Build options kept from AX to BD: `strip`, `diag_extra`, `diag_rx`, `blank`, `cell_n`,
`n_fn`, `diag_n` and `label_dr`, as documented in pmc_article_tables_az.py, `pick`
(pmc_article_tables_aw.py: a cell matching a regex, of which one group is read) and
`title` (a block title that must be printed at a named cell); here `strip` (the "+"
marker of p < .10 in Christensen et al.), `diag_extra` (a "--" diagonal in Grove et al. and
Li et al.), `n_fn` (Larkin et al.: n = 230 for cells of the PSI-SF, whose four
incomplete respondents were excluded, 234 otherwise), `pick` (Lin et al. print "r (p)",
Abu-Kaf et al. "r (p = ...)" or "r (ns.)"; the r is taken) and `title` (Lin et al.'s
male and female blocks, Lavy & Ayuob's teachers' and graduates' blocks) are used.

Printed row labels are checked against the expected labels of each part (`labels`,
or the variable names), after an optional `label_rx` that keeps the name of a label.
Printed column headers are checked too (`col_labels`). The comparison ignores everything
but letters and digits, so a footnote marker ("Physical Health a") does not count unless
it is listed. Variable names are the printed labels without their "j." / "j" numbers.

Mean, SD and reliability cells are read from the cell a config names; the row label of
each moment is checked the same way as the matrix rows, and the column header is checked
too (`hdr`). They become mean/sd/rel rows, values as printed (an SD printed with a decimal
comma, "(0,70)" in Lizarte Simon et al., is read with the `comma` flag as 0.7).

Diagonal cells (1, 1.00, 1.000, a dash or blank, or a reliability where `diag_rx` allows
it) are written as 1. Values are written in shortest round-trip form of the published
decimal (for example "0.40" -> "0.4", ".80" -> "0.8", "–0.00" -> "-0.0"), i.e. unchanged.

`n` is the matrix N on every row, except where `n_fn` gives a per-cell n.

Usage: python3 data/covariance/pmc_article_tables_be.py <out dir>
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


FVR = ["Knowledge test", "Global lostness", "Local lostness", "Cognitive interest", "Engagement", "Presence"]
YOK = ["NADA-S", "Body Boundary Perception", "Creative Attitude", "Decentering", "PANAS: PA", "PANAS: NA"]
SLP = ["PSQI Sleep Quantity", "ISI", "DBAS-16", "CNSVS", "BRIEF-A"]
CYB = ["Challenge stressors", "Hindrance stressors", "Smartphone Addiction", "Maladaptive", "Cyberloafing"]
PEN = ["Penis size erect", "Penis size flaccid", "Athleticism", "Weight", "Height"]
BDN = ["Death anxiety", "Altruism", "Gratitude", "Purpose in life", "Life satisfaction"]
KSA = ["Academic stress", "Resilience", "School adjustment", "Academic adjustment", "General school adjustment"]
KLS = ["Maladaptive perfectionism", "Burnout", "Depression", "Suicidal ideation for the last year",
       "Suicidal ideation for the last three months"]
PCL = ["Irrational beliefs", "Re-experiencing symptoms", "Avoidance symptoms", "Mood and Cognitions",
       "Hyperarousal symptoms"]
PQ1 = ["Parental resilience", "Parental distress", "Children anxiety", "Children problematic behaviors"]
PQ2 = ["Parental Resilience", "Parental Distress", "Children Anxiety", "Children Prolematic Behaviors",
       "Children Somatization"]
XIA = ["Family SES", "Authoritative parenting", "Authoritarian parenting", "Permissive parenting",
       "Approaches to learning", "Pre-academic skills"]
LGB = ["Age", "Familial sexual stigma", "Family support", "Self-identity disturbance", "Internalized homonegativity"]
DBA = ["Perception of controllability of homosexuality", "Sexual prejudice", "Support for adoption by gay couples",
       "Support for adoption by lesbian couples", "Religious belief"]
SOC = ["SOC", "Individual hope", "Collective hope", "Anxiety", "Anger"]
PF = ["MPQ-PRI0", "MPQ-PRI1", "MPQ-PRI2", "FM0", "FM1", "FM2"]
BUL = ["BMI", "Body shame", "Bulimic symptoms", "Negative urgency", "Depressive symptoms"]
WAF = ["Core culture", "Development", "Wellness", "Flexibility"]
SSM = ["SSOMI", "SSOSH", "Dep", "Anx", "Stress"]
LVT = ["Sense of meaning at work", "Teacher-student relationships (teachers\u2019 reports)", "Performance"]
LVG = ["Resilience", "Teacher-student relationships (graduates\u2019 reports)"]
CYV = ["Cyber victimization", "Eating attitude test", "Appearance evaluation", "Overweight preoccupation", "Age"]
MMD = ["PSI-SF Total", "Positive non-mental descriptions", "Negative non-mental descriptions", "Mental descriptions",
       "Positive mental descriptions", "Negative mental descriptions"]
RUM = ["BDI-II", "RRS Reflection", "RRS Brooding", "FFMQ", "AMT Specific"]
SAB = ["Benton", "TASIT", "ER-40", "FMS", "Overall SS"]
RFQ = ["Attachment Insecurity", "RFQ_C", "RFQ_U", "PRFQ Pre-Mentalizing Modes", "PRFQ Certainty of Mental States",
       "PRFQ Interest and Curiosity in Mental States"]
OPTNUM = r"^(?:\d\.)?(.+)$"     # "2.Altruism" -> "Altruism"; "Death anxiety" kept
SPNUM = r"^\d+ (.+)$"           # "1 MPQ-PRI0" -> "MPQ-PRI0"
MSD_M_NS = r"^(-?[\d.]+) ?\("     # "5.85(.71)" or "5.80 (.86)"
MSD_SD_C = r"\(([\d.,]+)\)$"      # "(0,70)": an SD printed with a decimal comma
PVAL = (r"(\S+) \([^)]*\)", 1)                   # "0.06 (0.046)", "-0.24 (< 0.001)": r then its p
PVAL_NS = (r"(\S+) \((?:p = [\d.]+|ns\.)\)", 1)  # "0.17 (p = 0.000)", "0.12 (ns.)"


CONFIGS = [
    # --- scale-level pass, queue lines 533-572 ---
    # Ferguson & van Oostendorp (2020), Tables 3 and 6: zero-order correlations of a knowledge
    # test, two lostness measures and three in-game experience scales, study 1 (N = 13) and
    # study 1 with the control condition of a second study (N = 24; text); upper triangle
    # with a "–" diagonal (Knowledge test has a row but no column, Presence a column but no
    # row); M and SD from Tables 2 and 5.
    square("PMC7723827", lab, "ferguson_2020_vrlostness6", n, FVR, seq(1, 5) + [None], [None] + seq(1, 5), 0,
           FVR[1:], group=g,
           moments=mom("mean", mlab, FVR, [3, 1, 2, 4, 5, 6], 1, 0, "Mean",
                       labels=["Knowledge test (proportion correct)"] + FVR[1:])
           + mom("sd", mlab, FVR, [3, 1, 2, 4, 5, 6], 2, 0, sdh,
                 labels=["Knowledge test (proportion correct)"] + FVR[1:]))
    for g, lab, n, mlab, sdh in (("study1", "Table 3", 13, "Table 2", "Standard deviation"),
                                 ("combined", "Table 6", 24, "Table 5", "SD"))
] + [
    # Yokosu et al. (2025), Table 4: correlations ("rs") at the post-session measurement of
    # the wakame exercise group; lower triangle with a "–" diagonal (PANAS: NA has a row but
    # no column); N = 25 (text: group size).
    square("PMC12730028", "Table 4", "yokosu_2025_wakame6", 25, YOK, seq(1, 6), seq(1, 5) + [None], 0, NUMS(1, 5),
           label_rx=DOTNUM),
    # Schneider et al. (2025), Table 2: zero-order correlations; lower triangle with a 1.0
    # diagonal; N = 212 (caption).
    square("PMC12470137", "Table 2", "schneider_2025_sleepef5", 212, SLP, seq(1, 5), seq(1, 5), 0, SLP),
    # Lizarte Simon et al. (2024), Table 2: zero-order correlations; lower triangle with a 1
    # diagonal; "Mean (SD)" and alpha in columns 1-2 (one SD printed with a decimal comma,
    # "(0,70)", read as 0.70); N = 403 (text).
    square("PMC11064844", "Table 2", "lizartesimon_2024_cyberloafing5", 403, CYB, seq(1, 5), seq(3, 7), 0,
           NUMS(1, 5), label_rx=DOTNUM,
           moments=[dict(m, comma=True) for m in msd("Table 2", CYB, seq(1, 5), 1, 0, "Mean (SD)", MSD_M, MSD_SD_C,
                                                     label_rx=DOTNUM)]
           + mom("rel", "Table 2", CYB, seq(1, 5), 2, 0, "Cronbach\u2019s \u03b1", label_rx=DOTNUM)),
    # Christensen et al. (2023), Table 1: zero-order correlations; upper triangle with a 1
    # diagonal and "–" below it; a "+" (p < .10) marker is stripped like the stars; N = 191
    # (text: final sample).
    square("PMC9928849", "Table 1", "christensen_2023_bodymarkers5", 191, PEN, seq(1, 5), seq(1, 5), 0, PEN,
           strip=r"\+"),
] + [
    # Chen (2023), Table 2: zero-order correlations of registered body donors below the
    # diagonal (n = 336) and non-registered controls above it (n = 345) (note); blank
    # diagonal; M (SD) by group from Table 3.
    square("PMC10093931", "Table 2", "chen_2023_bodydonation5", n, BDN, seq(1, 5), seq(1, 5), 0, NUMS(1, 5),
           group=g, label_rx=OPTNUM, part_kw=pk,
           moments=msd("Table 3", BDN, seq(2, 6), c, 1, "M (SD)", MSD_M, MSD_SD))
    for g, n, pk, c in (("donors", 336, dict(lower_only=True), 1), ("controls", 345, dict(upper_only=True), 2))
] + [
    # Choi et al. (2022), Table 2: zero-order correlations; lower triangle with a "—"
    # diagonal; mean and SD from Table 1; N = 674 (text).
    square("PMC9868727", "Table 2", "choi_2022_schooladjust5", 674, KSA, seq(1, 5), seq(1, 5), 0, NUMS(1, 5),
           label_rx=DOTNUM,
           moments=mom("mean", "Table 1", KSA, seq(1, 5), 3, 0, "Mean",
                       labels=["Academic stress (AS)", "Resilience (RE)", "School adjustment (SA)",
                               "Academic adjustment (aa)", "General school adjustment (gsa)"])
           + mom("sd", "Table 1", KSA, seq(1, 5), 4, 0, "Std. dev.",
                 labels=["Academic stress (AS)", "Resilience (RE)", "School adjustment (SA)",
                         "Academic adjustment (aa)", "General school adjustment (gsa)"])),
] + [
    # Kleinhendler-Lustig et al. (2023), Table 2: Pearson and point-biserial (note);
    # physicians before COVID-19 above the diagonal (n = 160) and during COVID-19 below it
    # (n = 86) (note); "–" diagonal; the M and SD columns are the before-COVID-19 group's
    # (note; the last variable is dichotomous and has none).
    square("PMC10374214", "Table 2", "kleinhendlerlustig_2023_physicians5", n, KLS, seq(1, 5), seq(2, 6), 0,
           NUMS(1, 5), group=g, label_col=1, part_kw=pk, moments=mo)
    for g, n, pk, mo in (("before_covid", 160, dict(upper_only=True),
                          mom("mean", "Table 2", KLS[:4], seq(1, 4), 7, 0, "M", label_col=1)
                          + mom("sd", "Table 2", KLS[:4], seq(1, 4), 8, 0, "SD", label_col=1)),
                         ("during_covid", 86, dict(lower_only=True), []))
] + [
    # Grove et al. (2024), Table 1: correlations at baseline; lower triangle with a "--"
    # diagonal; N = 86 (caption).
    square("PMC10886947", "Table 1", "grove_2024_rebtptsd5", 86, PCL, seq(1, 5), seq(1, 5), 0, NUMS(1, 5),
           label_rx=DOTNUM, diag_extra=("--",)),
    # Pugliese et al. (2023), Table 1: zero-order correlations, study 1; lower triangle with
    # a 1 diagonal; "Mean (SD)" in column 1; n = 292 (caption).
    square("PMC9309599", "Table 1", "pugliese_2023_quarantine4", 292, PQ1, seq(1, 4), seq(2, 5), 0, NUMS(1, 4),
           label_rx=DOTNUM,
           moments=msd("Table 1", PQ1, seq(1, 4), 1, 0, "Mean (SD)", MSD_M, MSD_SD, label_rx=DOTNUM)),
    # Pugliese et al. (2023), Table 2: zero-order correlations, study 2; lower triangle with
    # a 1 diagonal; "Mean(SD)" in column 1; n = 165 (caption).
    square("PMC9309599", "Table 2", "pugliese_2023_quarantine5", 165, PQ2, seq(1, 5), seq(2, 6), 0, NUMS(1, 5),
           moments=msd("Table 2", PQ2, seq(1, 5), 1, 0, "Mean(SD)", MSD_M_NS, MSD_SD)),
    # Xia (2023), Table 1: zero-order correlations; upper triangle with a "–" diagonal
    # (Family SES has a row but no column); M and SD rows (none for Family SES); n = 307
    # (note).
    square("PMC9940707", "Table 1", "xia_2023_parenting6", 307, XIA, seq(1, 6), [None] + seq(1, 5), 0, NUMS(2, 6),
           label_rx=DOTNUM,
           moments=row_mom("mean", "Table 1", XIA[1:], 7, seq(1, 5), "M", 0, NUMS(2, 6))
           + row_mom("sd", "Table 1", XIA[1:], 8, seq(1, 5), "SD", 0, NUMS(2, 6))),
] + [
    # Lin et al. (2022), Table 2: Pearson (text), each cell "r (p)" (the r is taken); the
    # male and female blocks (500 each, Table 1) are built; the entire-sample block above
    # them pools the two and is not; lower triangles with a "–" diagonal.
    square("PMC9344633", "Table 2", "lin_2022_lgbstigma5", 500, LGB, seq(r0 + 1, r0 + 5), seq(1, 5), 1, NUMS(1, 5),
           group=g, label_rx=DOTNUM, pick=PVAL, title=(r0, 0, t))
    for g, r0, t in (("male", 7, "Male sample"), ("female", 13, "Female sample"))
] + [
    # Di Battista et al. (2022), Table 1: zero-order correlations; lower triangle with a 1
    # diagonal (Religious belief has a row but no column); "Means (SD)" in column 1; N = 256
    # (text).
    square("PMC9780728", "Table 1", "dibattista_2022_samesexadopt5", 256, DBA, seq(1, 5), seq(2, 5) + [None], 0,
           NUMS(1, 4), label_rx=DOTNUM,
           moments=msd("Table 1", DBA, seq(1, 5), 1, 0, "Means (SD)", MSD_M, MSD_SD, label_rx=DOTNUM)),
] + [
    # Abu-Kaf et al. (2017), Table 3: zero-order correlations, each cell "r (p = ...)" or
    # "r (ns.)" (the r is taken); Bedouin Arab adolescents above the diagonal (n = 91) and
    # Jewish adolescents below it (n = 78) (note); 1 diagonal.
    square("PMC5574240", "Table 3", "abukaf_2017_hope5", n, SOC, seq(1, 5), seq(1, 5), 0, NUMS(1, 5), group=g,
           label_rx=DOTNUM, pick=PVAL_NS, part_kw=pk)
    for g, n, pk in (("bedouin_arab", 91, dict(upper_only=True)), ("jewish", 78, dict(lower_only=True)))
] + [
    # Yamada et al. (2022), Table 2: zero-order (Pearson, text) correlations of pain and
    # fatigue at three times; lower triangle with "-" on and above the diagonal (FM2 has a
    # row but no column); N = 104 (note).
    square("PMC8905765", "Table 2", "yamada_2022_painfatigue6", 104, PF, seq(1, 6), seq(1, 5) + [None], 0,
           NUMS(1, 5), label_rx=SPNUM),
    # Dalley et al. (2020), Table 1: Pearson (caption); lower triangle with a "–" diagonal;
    # Mean and SD rows; N = 209 (text).
    square("PMC7508931", "Table 1", "dalley_2020_bulimic5", 209, BUL, seq(1, 5), seq(1, 5), 0, NUMS(1, 5),
           label_rx=DOTNUM,
           moments=row_mom("mean", "Table 1", BUL, 6, seq(1, 5), "Mean", 0, NUMS(1, 5))
           + row_mom("sd", "Table 1", BUL, 7, seq(1, 5), "SD", 0, NUMS(1, 5))),
    # Eppler-Hattab et al. (2020), Table 4: zero-order correlations of the four WAFM
    # dimensions (upper triangle, blank diagonal) with alphas; the rows of age, gender,
    # position and the convergent scales, correlated only with the four dimensions, are
    # not read; N = 448 (note).
    square("PMC7413617", "Table 4.", "epplerhattab_2020_agefriendly4", 448, WAF, seq(4, 7), seq(1, 4), 0, WAF,
           moments=mom("rel", "Table 4.", WAF, seq(4, 7), 5, 0, "\u03b1")),
] + [
    # Li et al. (2022), Table 4: zero-order correlations; Chinese students above the
    # diagonal and US students below it (note); "--" diagonal; n = 487 and 550, and mean,
    # SD and alpha by sample, from Table 1.
    square("PMC8874424", "Table 4", "li_2022_selfstigma5", n, SSM, seq(1, 5), seq(1, 5), 0, SSM, group=g,
           diag_extra=("--",), part_kw=pk,
           moments=mom("mean", "Table 1", SSM, seq(3, 7), c, 2, "Mean", labels=SSL)
           + mom("sd", "Table 1", SSM, seq(3, 7), c + 1, 2, "SD", labels=SSL)
           + mom("rel", "Table 1", SSM, seq(3, 7), c + 2, 2, "\u03b1", labels=SSL))
    for g, n, pk, c, SSL in (("china", 487, dict(upper_only=True), 1, ["SSOMI", "SSOSH", "Depression", "Anxiety", "Stress"]),
                             ("us", 550, dict(lower_only=True), 4, ["SSOMI", "SSOSH", "Depression", "Anxiety", "Stress"]))
] + [
    # Lavy & Ayuob (2019), Table 1: teachers' data (n = 436, text), lower triangle with a
    # blank diagonal, Mean and SD columns.
    square("PMC6482213", "Table 1", "lavy_2019_teachermeaning3", 436, LVT, seq(2, 4), seq(3, 5), 0, NUMS(1, 3),
           label_rx=DOTNUM, title=(1, 0, "Teachers\u2019 data"),
           moments=mom("mean", "Table 1", LVT, seq(2, 4), 1, 0, "Mean", label_rx=DOTNUM)
           + mom("sd", "Table 1", LVT, seq(2, 4), 2, 0, "SD", label_rx=DOTNUM)),
    # Lavy & Ayuob (2019), Table 1: graduates' data (n = 421, text), one correlation.
    square("PMC6482213", "Table 1", "lavy_2019_graduates2", 421, LVG, seq(6, 7), seq(3, 4), 0, NUMS(1, 2),
           label_rx=DOTNUM, title=(5, 0, "Graduates\u2019 data"),
           moments=mom("mean", "Table 1", LVG, seq(6, 7), 1, 0, "Mean", label_rx=DOTNUM)
           + mom("sd", "Table 1", LVG, seq(6, 7), 2, 0, "SD", label_rx=DOTNUM)),
    # Marco & Tormo-Irun (2018), Table 1: correlations; upper triangle with a "–"
    # diagonal; "M (SD)" in column 1; N = 676 (text).
    square("PMC6010659", "Table 1", "marco_2018_cybervictim5", 676, CYV, seq(1, 5), seq(2, 6), 0, NUMS(1, 5),
           label_rx=DOTNUM,
           moments=msd("Table 1", CYV, seq(1, 5), 1, 0, "M (SD)", MSD_M, MSD_SD, label_rx=DOTNUM)),
    # Larkin et al. (2021), Table 2: zero-order correlations; upper triangle without a
    # diagonal (PSI-SF Total has a row but no column); n = 234 (235 parents, one outlier
    # excluded from all analyses) and 230 for the PSI-SF (four more excluded; text).
    square("PMC7835290", "Table 2", "larkin_2021_mindmindedness6", 234, MMD, seq(1, 6), [None] + seq(1, 5), 0,
           NUMS(2, 6), label_rx=DOTNUM, n_fn=lambda a, b: 230 if "PSI-SF Total" in (a, b) else 234),
    # Brennan et al. (2015), Table 1: intercorrelations; lower triangle with a blank
    # diagonal; M and SD rows; N = 276 (text).
    square("PMC4445381", "Table 1", "brennan_2015_rumination5", 276, RUM, seq(3, 7), seq(1, 5), 0, NUMS(1, 5),
           label_rx=DOTNUM,
           moments=row_mom("mean", "Table 1", RUM, 8, seq(1, 5), "M", 0, NUMS(1, 5))
           + row_mom("sd", "Table 1", RUM, 9, seq(1, 5), "SD", 0, NUMS(1, 5))),
] + [
    # Morrison et al. (2020), Table 4: correlations among actor social abilities; autistic
    # adults below the diagonal (n = 66) and non-autistic adults above it (n = 58) (note;
    # n from Tables 1 and 3); 1 diagonal.
    square("PMC7723837", "Table 4", "morrison_2020_socialability5", n, SAB, seq(1, 5), seq(1, 5), 0, SAB, group=g,
           part_kw=pk)
    for g, n, pk in (("autistic", 66, dict(lower_only=True)), ("nonautistic", 58, dict(upper_only=True)))
] + [
    # Fonagy et al. (2016), Table 10: Pearson (text), study 3 (mothers and infants);
    # upper triangle with a "–" diagonal (Attachment Insecurity has a row but no column);
    # N = 136 (text).
    square("PMC4938585", "Table 10", "fonagy_2016_rfqattach6", 136, RFQ, seq(1, 6), [None] + seq(1, 5), 0,
           NUMS(2, 6), label_rx=DOTNUM),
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
        raise SystemExit("usage: python3 pmc_article_tables_be.py <out dir>")
    main(sys.argv[1])
