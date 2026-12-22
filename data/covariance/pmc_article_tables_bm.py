"""Covariance family (irw_cov, source = "cov"): correlation tables printed in
CC BY / CC0 open-access articles, read from the article's JATS XML in PubMed Central
(source "article tables", #3582; agent BM batch, 2026-12-22, the closing batch of the
article-table pass).

Source: Europe PMC full-text XML,
https://www.ebi.ac.uk/europepmc/webservices/rest/<PMCID>/fullTextXML. Europe PMC served
every article of this batch, so `NCBI_ONLY` (the NCBI efetch fallback of
pmc_article_tables_bi.py and _bk.py) is empty here; the NCBI copies were used as a check
(both builds are identical).
Each article's <license> is read and must be CC BY (creativecommons.org/licenses/by/
or the words "Creative Commons Attribution (CC BY)" / "Creative Commons Attribution
License", optionally with a version) or CC0; the script stops otherwise (no exceptions in
this batch). An article whose own metadata (<article-meta>) carries a retraction link
(<related-article related-article-type="retraction-forward"> or "retracted-article") is
refused. Links of that kind inside the reference list mark a retracted *cited* paper, not
this article, so they are not read.

Tables built (CONFIGS below), 31 articles as 34 tables / 35 matrices, in two parts.
Part 1, from the reconciliation of automated_finding/leads/
cov_matrix_candidates_2026-11-18.tsv (1,343 tables) against matrices.csv and held.csv:
the tables no earlier batch had settled. Item-level: the DBCI Engagement Scale with four
use measures; the Norwegian OPQoL-brief (decimal commas); the Portuguese VES-13; the ASAW
scale (polychoric); the rating domains of the Dutch CASS; twelve self-reported clinical
features of SARS-CoV-2 infection; the Russian HLS19-NAV; the GSES in the Czech HBSC
survey (polychoric); the French Positivity Scale; the AMPES; the Spanish Nightmare
Disorder Index (polychoric); the BPI interference items and six administrative
indicators of psychiatric severity (Spearman; item blocks of two larger tables).
Scale-level: the ACTSQ factor scores with two ITQ clusters (Spearman); the six Implicit
Theories subscales in two studies (two groups); anxious-withdrawal and peer exclusion
with six sleep items at two time points; the Health Belief Model construct scores of
Tareke et al.; the ten CADRI scale scores; DERS-16 scores with other measures; the eight
VOPi dimensions; ERCBS scores with age and tenure (the Pearson triangle); regulatory focus
in teachers; the SDT-QoLS with four validity measures; workplace incivility with four
other scales (Spearman).
Two more of part 1 are item-level tables an earlier scale-level pass had set aside as
out of its scope: 13 patient-reported experience items (tetrachoric and polychoric) and
ten survey items on COVID-19 knowledge and preparedness (polychoric).
Part 2, from the single-article 'pending' and 'pending: check' rows of held.csv: the two
25-item blocks of the Greek CADRI (perpetration and victimization, two tables), and six
scale-level tables (play and school adaptation; empowering leadership; need satisfaction
and workplace well-being; tetrachoric correlations of seven injury covariates;
short-video use; rescue fantasy beliefs).
The N of each is from the caption, a table note or the article text, as noted in
matrices.csv.

Item labels: as in the item-level batches (pmc_article_tables_ad.py to _ai.py, _bk.py,
_bl.py), item wording is never copied. Items take the source's item codes (h8, q1,
Item 3a, ...) or short printed labels (the one-word footnote labels of Perski et al., the
domain names of the CASS), or, where the table prints only numbers or the wording, names
made from the printed item numbers (item1 ... item13; ASAW1 ... ASAW13; BPI-I 1 ...;
item2 ... item35 for the CADRI items, by the numbers the table prints).

Parsing: as pmc_article_tables_am.py to pmc_article_tables_bl.py (whose build code this
file copies unchanged). Each table is expanded
into a grid (a cell with rowspan/colspan fills every position it spans), so the `rows` and
`cols` indices of a config are grid positions. Cells are read as text. Significance stars
are stripped; nothing else is changed. Unicode minus (U+2212) and an en dash used as a
minus are read as "-", and spaces inside a cell are dropped ("0. 285" -> "0.285",
"- .23*" -> "-.23").
For each pair of variables the script reads both cells (row
i/column j and row j/column i): exactly one must hold a number and the other must be empty
or a dash, or both must hold the same number. A full square is read with
`lower_only` and `asym=[]` (`FULL`): both copies of every cell are read and must agree
(they do in every full square of this batch). A matrix with
no row or column for a variable has it given as None.

Build options kept from AX to BL: `strip`, `diag_extra`, `diag_rx`, `blank`, `cell_n`,
`n_fn`, `diag_n`, `label_dr` and `mark_n`, as documented in pmc_article_tables_az.py and
pmc_article_tables_bl.py, `pick` (pmc_article_tables_aw.py), `title` (a block title that
must be printed at a named cell), `empty_extra`, `span_fill` and `blank_across_parts`;
here `title` (the two blocks of the CADRI item table; the 'Individual level' block of
Zhang et al.), `comma` (decimal commas: Haugan et al.), `diag_extra` and `blank` are
used. `blank` is used once: Barroso-Corroto et al. print one cell of the perpetration
block as "0..250"; it is not a number as printed, so the cell is written with an empty
value (V4) and is not repaired. In the same table some header cells and the diagonal
cells under them span two or three grid columns; the config names the first grid column
of each item, and the header check and the diagonal check hold for every item.
Zhu et al. print one study below the diagonal and another above it: two groups, read
with `lower_only` and `upper_only`. Montanes Muro et al. print Pearson below and
Spearman above: only the Pearson triangle is read (`lower_only`).

Printed row labels are checked against the expected labels of each part (`labels`,
or the variable names), after an optional `label_rx` that keeps the name or code of a
label. Printed column headers are checked too (`col_labels`), except for Haugan et al.,
whose column headers are item wording: there each row label must equal the column header
of the same position (`same_labels`). The comparison ignores everything but letters and
digits.

Mean, SD and reliability cells are read from the cell a config names; the row label of
each moment is checked the same way as the matrix rows, and the column header is checked
too (`hdr`). They become mean/sd/rel rows, values as printed.

Diagonal cells (1, 1.00, 1.000, a dash or blank, or a value `diag_rx` allows) are written
as 1. Values are written in shortest round-trip form of the published
decimal (for example "0.40" -> "0.4", ".80" -> "0.8"), i.e. unchanged.

`n` is the matrix N on every row.

Usage: python3 data/covariance/pmc_article_tables_bm.py <out dir>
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

SPNUM = r"^\d+\.?\s+(.+)$"       # "1 Participation in IG1", "1. Agency" -> the name
PAR2 = r"^\(0\.\d\d\)$"         # an alpha printed on the diagonal as "(0.89)"
PAR3 = r"^\(0\.\d{3}\)$"        # "(0.898)"
MINUS = ("\u2212",)             # a diagonal printed as a minus sign
def split_row(stat, label, names, row, cols, lab, hdr_row, hdrs, rx):
    """One moment per variable along one row whose cells print two time points ("2.51/2.31");
    rx keeps one of them."""
    return [dict(m, rx=rx) for m in row_mom(stat, label, names, row, cols, lab, hdr_row, hdrs)]


FULL = dict(lower_only=True, asym=[])      # a full square: both copies of every cell are read and must agree
DBCI = ["Interest", "Intrigue", "Focus", "Inattention", "Distraction", "Enjoyment", "Pleasure", "Annoyance",
        "Which of the app's components", "How much time spent", "Objective depth of use", "Objective amount of use"]
DBCI_HDR = ["1a", "2b", "3c", "4d,e", "5e,f", "6g", "7h", "8e,i", "9j", "10k", "11l,m", "12m,n"]
VES = ["Item 1", "Item 2"] + [f"Item 3{c}" for c in "abcdef"] + [f"Item 4{c}" for c in "abcde"]
ASAW = [f"ASAW{i}" for i in seq(1, 13)]
CASS = ["Starting conversation", "Asking questions", "Initiating questions", "Follow-up questions", "Topic changes",
        "Vocal expressiveness", "Gestures", "Positive affect", "Kinesic arousal", "Social anxiety",
        "Overall involvement", "Overall quality of rapport", "Initiating end of conversation",
        "Giving reason to end conversation"]
CASS_RX = r"^\d+[ab]? (.+)$"        # "1a Initiating questions" -> the domain name
CASS_HDR = ["0", "1", "1a", "1b", "2", "3", "4", "5", "6", "7", "8", "9", "10"]
HS = ["h8"] + [f"h{i}" for i in seq(10, 20)]
QN = [f"q{i}" for i in seq(1, 12)]
ITEM = lambda a, b: [f"Item {i}" for i in seq(a, b)]
BPI = [f"BPI-I {i}" for i in seq(1, 7)]
MOPSI = ["MH Visits", "ED Visits", "Hospitalization", "Self-Harm", "Substance Use", "Alcohol Use"]
ACTSQ = ["Factor 1 Complex post-traumatic stress disorder symptoms", "Factor 2 Grief, loss, and disconnection",
         "Factor 3 Supports and relationships", "Factor 4 Sense of self and strengths",
         "Factor 5 Cultural connections and resources", "ITQ - PTSD symptom cluster", "ITQ - CPTSD symptom cluster"]
ITS = ["Intelligence", "Personality", "Cognition", "Behavior", "Feeling", "Emotion"]
SLEEP = ["Anxious-withdrawal T1", "Exclusion/Victimization T1", "Nightmares T1", "Overtired T1", "Sleeps less T1",
         "Sleeps more T1", "Talks/walks T1", "Trouble sleeping T1", "Nightmares T2", "Overtired T2", "Sleeps less T2",
         "Sleeps more T2", "Talks/walks T2", "Trouble sleeping T2"]
HBM = ["PSS", "SS", "PS", "PSHE", "PSEC", "Cues to action", "PB", "PSR", "SE", "PPI", "AMU", "Practice"]
CADRI10 = [f"{t} {d}" for t in ("Verbal emotional", "Sexual", "Physical", "Threats", "Relational")
           for d in ("Perpetration", "Victimization")]
CADRI_ITEMS = [2, 3, 4, 5, 7, 8, 9, 12, 13, 15, 17, 19, 20, 21, 23, 24, 25, 28, 29, 30, 31, 32, 33, 34, 35]
CADRI = [f"item{i}" for i in CADRI_ITEMS]
# grid column of each item in the two blocks of Table 2 (some header cells span two or three grid columns)
CADRI_PERP_COLS = [1, 3, 4, 5, 6, 7, 8, 9, 12, 13, 14, 15, 16, 17, 18, 20, 21, 22, 23, 24, 26, 27, 28, 29, 30]
CADRI_VICT_COLS = [1, 2, 4, 5, 6, 7, 8, 10, 11, 13, 14, 15, 16, 17, 18, 19, 21, 22, 23, 24, 25, 27, 28, 29, 30]
DERS = ["DERS-16 total score", "Clarity", "Goals", "Impulse", "Strategies", "Non-acceptance", "BPQ total score", "Age",
        "Household crowding index"]
VOPI = ["PPDM", "WLBP", "HSP", "RP", "PCM", "CP", "OJP", "SDP"]
ERCBS = ["Age", "Years of service", "ERCBS-T", "Depression-Anger", "Fear-Anxiety", "Confident-Relaxed",
         "Cheerful-Excited"]
RF = ["Promotion focus", "Prevention focus", "Intentions to use tablet computers", "Challenge", "Threat"]
SDT = ["SDT-QoLS", "Well-being", "GHQ-12", "PHQ-9", "GAD-7"]
WIS = ["Workplace Incivility", "Social Undermining", "Propensity to Leave a job", "Job Satisfaction",
       "Psychological Well-Being"]
PLAY = ["Sex (% girls)", "Age (months)", "Maternal education (years)", "Family income",
        "Language proficiency (% prof)", "Nonverbal IQ", "Inability to play alone", "Overall school adaptation",
        "Academic engagement", "Behavioral compliance", "Emotional wellbeing", "Peer interaction"]
EL = ["Gender", "Age", "Organizational tenure", "Empowering leadership", "Job crafting", "Role breadth self-efficacy",
      "Work engagement"]
FHRM = ["Gender", "Age", "Educational background", "Tenure in organization", "Satisfaction of need for autonomy",
        "Satisfaction of need for competence", "Satisfaction of need for relatedness",
        "Employees' workplace well-being"]
HEAR = ["Age", "Year of injury", "Infantry", "Battle injury", "Blast injury", "ISS", "Concussion"]
SVA = ["SVA", "BP", "SC", "ED", "Emo"]
RFB = ["Rescue fantasy beliefs (RFB)", "Expected relational disappointment (ERD)", "Current relational satisfaction",
       "Shopping addiction", "Gender (female)", "Relationship status (single)",
       "Hours on social media (weekly average)", "BMI (body mass index)"]

PREM = ["Time", "Understand", "Questions", "Decisions", "Overall quality", "oWT", "oWP", "aWT", "aWP", "Travel",
        "Visit", "Intervention", "Medication"]
PREM_LAB = [n + c for n, c in zip(PREM, "cdefghijklmno")]      # each row label carries its footnote letter
CSE = ["Know about COVID-19", "Know how COVID-19 is spread", "Know anti-epidemic measures", "Know differences",
       "Talk about COVID-19 with classmates", "Talk about COVID-19 with friends", "Talk about COVID-19 with family",
       "Surgical mask", "Hand sanitizer", "Social distance"]

CONFIGS = [
    # --- part 1: tables of the candidate list of 2026-11-18 that no earlier batch had settled ---
    # Perski et al. (2019), Table 3: lower triangle with a 1 diagonal; a "P value" row follows each
    # row of coefficients and is not read. N = 147 (caption).
    square("PMC6893571", "Table 3", "perski_2019_dbciengagement12", 147, DBCI, seq(1, 23)[::2], seq(2, 13), 0, DBCI_HDR,
           labels=NUMS(1, 12), label_rx=NUMLAB),
    # Haugan et al. (2020), Table 5: lower triangle with a "1,000" diagonal and decimal commas; row labels
    # and column headers are the item number and wording (the numbers are checked, and each row label
    # must equal the column header of the same position). Listwise N = 181 (notes of Tables 3 and 4).
    square("PMC6941243", "Table 5", "haugan_2020_opqolbrief13", 181, items(13), seq(1, 13), seq(1, 13), 0, None,
           labels=NUMS(1, 13), label_rx=LEADNUM, comma=True, diag_extra=("1,000",),
           part_kw=dict(same_labels=(0, 0))),
    # Carneiro et al. (2015), Table 7: full square with a 1.000 diagonal; the header prints "Item 3" and
    # "Item 4" over their sub-items. 206 patients, every item answered by all (Table 3).
    square("PMC4609118", "Table 7", "carneiro_2015_ves13", 206, VES, seq(2, 14), seq(1, 13), 0,
           VES, part_kw=FULL),
    # Pedneault et al. (2026), Table 3: polychoric (caption), lower triangle with a 1 diagonal; Sample 3,
    # N = 322 (note); the n row (321 or 322 per item) and the response percentages are not read.
    square("PMC12722572", "Table 3.", "pedneault_2026_asaw13", 322, ASAW, seq(1, 13), seq(1, 13), 0, NUMS(1, 13),
           labels=NUMS(1, 13)),
    # Idris et al. (2024), Table 2: Pearson (text), lower triangle without a diagonal: the first domain
    # has no row of cells (its row repeats its label) and the last has no column. n = 99.
    square("PMC11549137", "Table 2", "idris_2024_cass14", 99, CASS, [None] + seq(2, 14), seq(1, 13) + [None], 0, CASS_HDR,
           label_rx=CASS_RX),
    # Ciucurel & Iconaru (2020), Table 4: lower triangle with a 1.000 diagonal; item codes h8, h10-h20.
    # N = 1830 (text; mandatory completion).
    square("PMC7400248", "Table 4", "ciucurel_2020_covidsymptoms12", 1830, HS, seq(1, 12), seq(1, 12), 0, HS),
    # Drapkina et al. (2025), Table 1: lower triangle with a dash diagonal; Mean and SD rows. 214
    # completed interviews (text).
    square("PMC11855633", "Table 1", "drapkina_2025_hls19nav12", 214, QN, seq(1, 12), seq(1, 12), 0, QN,
           moments=row_mom("mean", "Table 1", QN, 13, seq(1, 12), "Mean", 0, QN)
           + row_mom("sd", "Table 1", QN, 14, seq(1, 12), "SD", 0, QN)),
    # Malinakova et al. (2020), Table 3: polychoric (caption), lower triangle with a 1.000 diagonal; the
    # whole dataset, n = 7899 (text; questionnaires lacking any GSES item were excluded).
    square("PMC7729781", "Table 3", "malinakova_2020_gses8", 7899, items(8), seq(1, 8), seq(1, 8), 0, NUMS(1, 8),
           labels=NUMS(1, 8)),
    # Vancappel et al. (2022), TABLE 2: upper triangle with a 1 diagonal; 666 volunteers (text).
    square("PMC8847605", "TABLE 2", "vancappel_2022_positivity8", 666, ITEM(1, 8), seq(1, 8), seq(1, 8), 0, ITEM(1, 8)),
    # Jongenelis et al. (2023), Table 1: upper triangle with a dash diagonal over the six items, in two
    # blocks separated by factor title rows; "Mean (SD)" column; n = 3001 (caption).
    square("PMC9849458", "Table 1", "jongenelis_2023_ampes6", 3001, items(6), [2, 3, 4, 5, 7, 8], seq(4, 9), 0,
           NUMS(1, 6), labels=NUMS(1, 6), label_rx=NUMLAB,
           moments=msd("Table 1", items(6), [2, 3, 4, 5, 7, 8], 1, 0, "Mean (SD)", MSD_M, MSD_SD,
                       labels=NUMS(1, 6), label_rx=NUMLAB)),
    # Banos-Chaparro et al. (2025), Table 3: polychoric (text), lower triangle with a dash diagonal under
    # the header "Correlation Matrix"; M and SD columns; N = 507 (text).
    square("PMC12651445", "Table 3", "banoschaparro_2025_ndi5", 507, items(5), seq(1, 5), seq(6, 10), 0,
           ["Correlation Matrix"] * 5, labels=NUMS(1, 5),
           moments=mom("mean", "Table 3", items(5), seq(1, 5), 1, 0, "M", labels=NUMS(1, 5))
           + mom("sd", "Table 3", items(5), seq(1, 5), 2, 0, "SD", labels=NUMS(1, 5))),
    # Noorbaloochi et al. (2024), Tables 5 and 6: Spearman (captions); the full square among the items
    # is read (both copies of every cell agree); the rows and columns of the composite scores (the sum
    # score and scores estimated from IRT, CFA and joint-probability-density models) are not.
    # 8,889 veterans (Table 5) and 912 veterans (Table 6), text.
    square("PMC11301985", "Table 5", "noorbaloochi_2024_bpiinterference7", 8889, BPI, seq(2, 8), seq(1, 7), 1,
           NUMS(1, 7), labels=NUMS(1, 7), part_kw=FULL),
    square("PMC11301985", "Table 6", "noorbaloochi_2024_mopsi6", 912, MOPSI, seq(3, 8), seq(1, 6), 1,
           MOPSI,
           labels=MOPSI,
           part_kw=FULL),
    # Gee et al. (2024), Table 3: Spearman (caption), lower triangle with a dash diagonal, no column for
    # the last variable; 110 parents (text).
    square("PMC12218564", "Table 3.", "gee_2024_actsq7", 110, ACTSQ, seq(1, 7), seq(1, 6) + [None], 0, NUMS(1, 6),
           label_rx=r"^\d+ (.+)$"),
] + [
    # Zhu et al. (2020), TABLE 8: Study 3 below the dash diagonal and Study 4 above it (note); Cronbach's
    # alpha columns for each study. N3 = 355 and N4 = 1,731 (text).
    square("PMC7027355", "TABLE 8", "zhu_2020_implicittheories6", n, ITS, seq(1, 6), seq(2, 7), 0, ITS, group=g,
           part_kw={tri: True}, moments=mom("rel", "TABLE 8", ITS, seq(1, 6), col, 0, hdr))
    for g, n, tri, col, hdr in (("study3", 355, "lower_only", 1, "alpha (S3)"),
                                ("study4", 1731, "upper_only", 8, "alpha (S4)"))
] + [
    # Bowker et al. (2023), Table 1: lower triangle with a blank diagonal; M and SD rows; 395
    # adolescents (text).
    square("PMC10525876", "Table 1", "bowker_2023_withdrawalsleep14", 395, SLEEP, seq(1, 14), seq(1, 14), 0,
           NUMS(1, 14), label_rx=DOTNUM,
           moments=row_mom("mean", "Table 1", SLEEP, 15, seq(1, 14), "M", 0, NUMS(1, 14))
           + row_mom("sd", "Table 1", SLEEP, 16, seq(1, 14), "SD", 0, NUMS(1, 14))),
    # Tareke et al. (2022), Table 6: Pearson (caption), lower triangle with a blank diagonal over the
    # eleven construct scores and the practice score; N = 576 (text).
    square("PMC9770370", "Table 6", "tareke_2022_hbmconstructs12", 576, HBM, seq(2, 13), seq(1, 12), 1, HBM),
    # Barroso-Corroto et al. (2025), Table 5: Pearson (text), lower triangle with a 1 diagonal over the
    # ten CADRI scale scores; n = 177 (Table 4 caption).
    square("PMC11793791", "Table 5", "barrosocorroto_2025_cadriscales10", 177, CADRI10, seq(1, 10), seq(1, 10), 0,
           CADRI10),
    # Table 2 of the same article: two stacked lower triangles with a 1 diagonal, the 25 perpetration
    # items and the 25 victimization items (the correlations between the two sets are not printed, so
    # two tables); the item-total column is not read. Some header cells and diagonal cells span two or
    # three grid columns; the first grid column of each item is read (the header of each is checked).
    # One perpetration cell (item 13 with item 2) is printed "0..250": not a number as printed, so it
    # is written blank (`blank`), not repaired.
    square("PMC11793791", "Table 2", "barrosocorroto_2025_cadriperp25", 177, CADRI, seq(2, 26), CADRI_PERP_COLS, 1,
           [str(i) for i in CADRI_ITEMS], labels=[str(i) for i in CADRI_ITEMS], title=(0, 0, "Perpetration subscale"),
           blank={pair("item13", "item2"): "0..250"}),
    square("PMC11793791", "Table 2", "barrosocorroto_2025_cadrivict25", 177, CADRI, seq(29, 53), CADRI_VICT_COLS, 28,
           [str(i) for i in CADRI_ITEMS], labels=[str(i) for i in CADRI_ITEMS],
           title=(27, 0, "Victimization subscale")),
    # Fekih-Romdhane et al. (2023), Table 8: lower triangle with a 1 diagonal; N = 411 (text).
    square("PMC10015724", "Table 8", "fekihromdhane_2023_dersbpq9", 411, DERS, seq(1, 9), seq(1, 9), 0, NUMS(1, 9),
           label_rx=DOTNUM),
    # Aubouin-Bonnaventure et al. (2021), TABLE 5: upper triangle with a 1 diagonal over the eight VOPi
    # dimension scores (Study 3, 483 workers).
    square("PMC8548739", "TABLE 5", "aubouinbonnaventure_2021_vopidims8", 483, VOPI, seq(1, 8), seq(2, 9), 0, NUMS(1, 8),
           label_col=1),
    # Montanes Muro et al. (2022), Table 4: Pearson below the dash diagonal and Spearman above it (note);
    # only the Pearson triangle is read, as for Table 2 of the same article (batch AD). N = 232.
    square("PMC8750684", "Table 4", "montanesmuro_2022_ercbsscales7", 232, ERCBS, seq(1, 7), seq(1, 7), 0, NUMS(1, 7),
           label_rx=DOTNUM, part_kw=dict(lower_only=True)),
    # Hoch et al. (2024), Table 1: the teacher sample; lower triangle with a dash (or minus sign)
    # diagonal, no column for the last variable; n, M and SD columns (n = 109 for three variables and
    # 105 for two: the larger n on every row).
    square("PMC11424645", "Table 1", "hoch_2024_regfocusteachers5", 109, RF, seq(1, 5), seq(4, 7) + [None], 0,
           NUMS(1, 4), label_rx=DOTNUM, diag_extra=MINUS,
           moments=mom("mean", "Table 1", RF, seq(1, 5), 2, 0, "M", label_rx=DOTNUM)
           + mom("sd", "Table 1", RF, seq(1, 5), 3, 0, "SD", label_rx=DOTNUM)),
    # Xue et al. (2026), Table 4: Pearson (note), lower triangle with a 1 diagonal; N = 608.
    square("PMC13106355", "Table 4", "xue_2026_sdtqolsvalidity5", 608, SDT, seq(1, 5), seq(1, 5), 0, SDT),
    # Di Marco et al. (2018), Table 2: Spearman (caption), lower triangle with a blank diagonal, no
    # column for the last variable; alpha column; N = 407 (caption).
    square("PMC6008770", "Table 2", "dimarco_2018_incivility5", 407, WIS, seq(1, 5), seq(3, 6) + [None], 0, NUMS(1, 4),
           label_rx=PARNUM, moments=mom("rel", "Table 2", WIS, seq(1, 5), 1, 0, "alpha", label_rx=PARNUM)),
    # Zrubka et al. (2020), Table 3: lower triangle with a 1.00 diagonal over the 13 patient-experience
    # and access items (tetrachoric, polychoric; table note); the eHEALS and 'Last visit' rows under it
    # have no columns and are not read. N = 666 (Table 2 caption).
    square("PMC7448194", "Table 3", "zrubka_2020_prem13", 666, PREM, seq(3, 15), seq(1, 13), 2, PREM, labels=PREM_LAB),
    # Zhao et al. (2021), Table 3: the ten ordinal survey items (variables 2-11; polychoric, table
    # note) under three section rows, lower triangle with a 1.00 diagonal; variable 1 (perceived campus
    # signals), whose coefficient the note does not cover, is not read. N = 1464 (text).
    square("PMC8430716", "Table 3", "zhao_2021_covidprepare10", 1464, CSE, [4, 5, 6, 7, 9, 10, 11, 13, 14, 15], seq(4, 13),
           0, NUMS(2, 11), label_col=2, label_rx=DOTNUM),
    # --- part 4: the single-article 'pending' and 'pending: check' rows of held.csv ---
    # Gavrilova & Tekin (2026), Table 1: Pearson (text), lower triangle with a dash diagonal, no column
    # for the last variable; N = 157 (caption). The "M/% (SD)" column is not read (two variables print
    # the same mean and SD, see matrices.csv).
    square("PMC13389965", "Table 1", "gavrilova_2026_playadaptation12", 157, PLAY, seq(1, 12), seq(2, 12) + [None], 0,
           NUMS(1, 11), label_rx=DOTNUM),
    # Xiao et al. (2026), Table 1: lower triangle with a dash diagonal; M and SD rows; N = 468 (note).
    square("PMC13630632", "Table 1", "xiao_2026_empowerlead7", 468, EL, seq(1, 7), seq(1, 7), 0, NUMS(1, 7),
           label_rx=DOTNUM,
           moments=row_mom("mean", "Table 1", EL, 8, seq(1, 7), "M", 0, NUMS(1, 7))
           + row_mom("sd", "Table 1", EL, 9, seq(1, 7), "SD", 0, NUMS(1, 7))),
    # Zhang et al. (2026), Table 2: the eight individual-level variables (lower triangle with a blank
    # diagonal; M and SD columns); the two organization-level variables printed under them are not
    # read. N = 444 (note).
    square("PMC13481164", "Table 2", "zhang_2026_needsatisfaction8", 444, FHRM, seq(2, 9), seq(3, 10), 0, NUMS(1, 8),
           label_rx=DOTNUM, title=(1, 0, "Individual level"),
           moments=mom("mean", "Table 2", FHRM, seq(2, 9), 1, 0, "M", label_rx=DOTNUM)
           + mom("sd", "Table 2", FHRM, seq(2, 9), 2, 0, "SD", label_rx=DOTNUM)),
    # MacGregor et al. (2020), Table 2: tetrachoric (caption; every covariate was dichotomised), lower
    # triangle with a 1.000 diagonal; n = 1179 (caption).
    square("PMC7341578", "Table 2", "macgregor_2020_injurycovariates7", 1179, HEAR, seq(1, 7), seq(1, 7), 0, HEAR),
    # Zhang et al. (2026), Table 4: Pearson (caption), full square with a 1.000 diagonal; N = 538 (text).
    square("PMC13672586", "Table 4", "zhang_2026_shortvideo5", 538, SVA, seq(1, 5), seq(1, 5), 0, SVA, part_kw=FULL),
    # Bok et al. (2026), Table 6: lower triangle with a dash diagonal under two section rows; M and SD
    # columns; the printed row numbers skip 7 (1-6, 8, 9) while the column headers run 1-8. N = 898 (note).
    square("PMC13404859", "Table 6", "bok_2026_rescuefantasy8", 898, RFB, [2, 3, 4, 5, 7, 8, 9, 10], seq(6, 13), 0,
           NUMS(1, 8), label_col=1,
           moments=mom("mean", "Table 6", RFB, [2, 3, 4, 5, 7, 8, 9, 10], 2, 0, "M", label_col=1)
           + mom("sd", "Table 6", RFB, [2, 3, 4, 5, 7, 8, 9, 10], 3, 0, "SD", label_col=1)),
]


DIAG = {"1", "-", "–", "—", "‐", "", "1.00", "1.0", "1.000", "1.0000"}
EMPTY = {"", "-", "–", "—", "‐", "--"}


# Articles for which Europe PMC serves no full-text XML are read from NCBI PMC (efetch), which
# wraps the same <article> in a <pmc-articleset> (pmc_article_tables_bi.py).
NCBI_ONLY = set()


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
            val = raw
            if cfg.get("mark_n"):               # a footnote mark printed after the value ("0.50 1")
                m = re.fullmatch(cfg["mark_n"]["rx"], raw.strip())
                val = m.group(1) if m else raw
            v = num(val, f"{where} ({names[i]},{names[j]})", comma, strip)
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
    if cfg.get("mark_n"):                   # the n of a cell follows its footnote mark (table note)
        mk, out = cfg["mark_n"], {}
        for key, (v, raw, pos) in cells.items():
            m = re.fullmatch(mk["rx"], raw.strip())
            out[key] = mk["n"][m.group(2)] if m else cfg["n"]
        out.update({v: max(n for k, n in out.items() if v in k) for v in names})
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
        raise SystemExit("usage: python3 pmc_article_tables_bm.py <out dir>")
    main(sys.argv[1])
