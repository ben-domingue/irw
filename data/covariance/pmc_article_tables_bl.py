"""Covariance family (irw_cov, source = "cov"): correlation tables printed in
CC BY / CC0 open-access articles, read from the article's JATS XML in PubMed Central
(source "article tables", #3582; agent BL batch, 2026-12-22).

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

Tables built (CONFIGS below), from the vetting pass over the older screened-only rows of
data/covariance/held.csv: the row "Other inter-item matrix candidates found but not vetted
(time)" (13 articles left in it), the STOP-D row, the weaned-pigs row, the I-Score /
lumbar-lordosis row, the "pending: check" row of caption-screened articles (9 left) and
the row of 73 articles from the caption scan of 2026-11-17. 19 articles were built as 26
tables / 30 matrices; the five tables of one article (Wang et al. 2024, four scales of
Chinese college students and their scale-level matrix) were dropped on 2026-12-22 before
release (see held.csv), leaving 18 articles, 21 tables and 25 matrices. Most are
inter-item matrices of one instrument: the Arabic Decisional
Conflict Scale; the AMICO scale (Spearman); the Arabic Simplified Diabetes Knowledge
Scale; the Turkish ObsQoR-11 (whole cohort, elective and emergency caesarean delivery);
the Arabic Dyspnea Index; 14 items of the Organizational Health Behavior Index (Pearson);
the Hebrew Xerostomia Inventory with a global question; the Athens-Luebeck Questionnaire;
the Fear of COVID-19 Scale in Quebec nursing staff (Spearman, per-cell n); the German
Creative Imagination Scale with the HGSHS-5:G (mixed polychoric / tetrachoric); the German
SE-12 (confidence and importance ratings, two tables); the Spanish OPQOL-Brief
(polychoric); a relational climate scale, with two scale-level matrices of the same
article; the Career Self-Management Scale for Chinese coaches; the French ORIC; the EROS-R
(polychoric); the Brazilian GOHAI (Pearson); and, from the caption-scan row, the two
INQ-15 subscales with two suicidal-ideation scales under three item orders. The N of each
is from the caption, a panel label, a table note or the article text, as noted in
matrices.csv.

Item labels: as in the item-level batches (pmc_article_tables_ad.py to _ai.py, _bk.py),
item wording is never copied. Items take the source's item codes (TEL 1, Q1, AMICO_1,
SDKS1, AW1, ALQ1, t0_cis1, V_3, A13, E1, Item 1, ...) or, where the table prints only
numbers or the wording, names made from the printed item numbers (item1 ... item11; HXI1
... HXI11, kept by `label_rx` from row labels of the form "3. <item wording>").

Parsing: as pmc_article_tables_am.py to pmc_article_tables_bk.py (whose build code this
file copies; the one addition is `mark_n`, below). Each table is expanded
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

Build options kept from AX to BK: `strip`, `diag_extra`, `diag_rx`, `blank`, `cell_n`,
`n_fn`, `diag_n` and `label_dr`, as documented in pmc_article_tables_az.py, `pick`
(pmc_article_tables_aw.py), `title` (a block title that must be printed at a named cell),
`empty_extra`, `span_fill` and `blank_across_parts`; here `title` (the panel labels of
Ozkan et al., Frerichs et al. and Sparks et al.), `diag_rx` (Cronbach's alpha printed in
parentheses on the diagonal of Boyatzis & Rochford's scale-level tables), `comma` (decimal
commas: Frerichs et al.; one cell of Ozkan et al.) and `blank` are used. `blank` is used
once: Haoues et al. print one cell as "330", with no decimal point; it is not a
correlation as printed, so the cell is written with an empty value (V4) and is not
repaired.

New in this file, `mark_n` = dict(rx, n): a footnote mark printed after a coefficient
("0.50 1": the mark is a superscript in the XML) gives the n of that cell. `rx` must match
the whole cell (group 1 the coefficient, group 2 the mark) and `n` maps the mark to the n
stated in the table note; a cell without a mark rests on the matrix N. Each variable's
own rows take the largest n among its cells. Used for Gelinas et al., whose table note
reads "1 n = 384; 2 n = 386; 3 n = 383" under a caption that gives n = 385.

Printed row labels are checked against the expected labels of each part (`labels`,
or the variable names), after an optional `label_rx` that keeps the name or code of a
label. Printed column headers are checked too (`col_labels`), except for Aizenbud et al.,
whose column headers are item wording: there the column order is checked by the agreement
of the two copies of every cell of the full square. The comparison ignores
everything but letters and digits.

Mean, SD and reliability cells are read from the cell a config names; the row label of
each moment is checked the same way as the matrix rows, and the column header is checked
too (`hdr`). They become mean/sd/rel rows, values as printed.

Diagonal cells (1, 1.00, 1.000, a dash or blank, or a value `diag_rx` allows) are written
as 1. Values are written in shortest round-trip form of the published
decimal (for example "0.40" -> "0.4", ".80" -> "0.8"), i.e. unchanged.

`n` is the matrix N on every row, except where `mark_n` gives a cell its own n.

Usage: python3 data/covariance/pmc_article_tables_bl.py <out dir>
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
TEL, AE, ES, LE = ([f"{s} {i}" for i in seq(1, k)] for s, k in (("TEL", 7), ("AE", 32), ("ES", 13), ("LE", 14)))
WANG4 = ["Learning engagement", "Teachers' emotional leadership", "Achievement emotions", "Emotional susceptibility"]
QS = [f"Q{i}" for i in seq(1, 16)]
AMICO = [f"AMICO_{i}" for i in seq(1, 16)]
SDKS = [f"SDKS{i}" for i in seq(1, 20)]
ITEM = lambda a, b: [f"Item {i}" for i in seq(a, b)]
OBS_G = {"all": (186, 1, "AllCohort(n = 186)"), "elective": (92, 12, "ElectiveCD(n = 92)"),
         "emergency": (94, 23, "EmergencyCD(n = 94)")}
OHBI = ["AW1", "AW2", "AW3", "AW4", "AP1", "AP2", "AP3", "EE1", "EE2", "EE3", "EE4", "CS1", "CS2", "CS3"]
HXI = [f"HXI{i}" for i in seq(1, 11)] + ["Standard question"]
HXI_RX = r"^(\d+)\.|^(Standard question)"   # "3. <item wording>" -> 3; the global question keeps its name
ALQ = [f"ALQ{i}" for i in seq(1, 8)]
FCV_MARK = dict(rx=r"^(-?[\d.]+) ([123])$", n={"1": 384, "2": 386, "3": 383})   # table note: 1 n = 384; 2 n = 386; 3 n = 383
CIS = [f"t0_cis{i}" for i in seq(1, 10)] + [f"t0_hgshs_{i}" for i in seq(1, 5)]
SE_G = {"frerichs_2025_se12gconfidence12": (2, "Confidence-scale"), "frerichs_2025_se12gimportance12": (16, "Importance-scale")}
OPQ = [f"item{i}" for i in seq(1, 11) + [13]]
RC = ["V_3", "V_4", "V_7", "V_8", "V_12", "C_2", "C_4", "C_5", "C_12", "E_2", "E_4", "E_10"]
RC9 = ["Relational climate", "LMSX", "Perceived organizational support", "Perceived organizational justice",
       "Internal trust", "Extraversion", "Openness", "Agreeableness", "Conscientiousness", "Emotional stability",
       "Age", "Tenure", "Organization size"]
RC9_LAB = ["Relational climate (scale)"] + RC9[1:]
RC11 = ["Relational climate", "Instrumental ethical climate", "Affective commitment", "Value congruence", "Trust",
        "Extraversion", "Conscientiousness", "Emotional stability", "Openness", "Agreeableness", "Age", "Tenure",
        "Org. Size"]
ALPHA = r"\(0\.\d\d\)"           # Cronbach's alpha printed on the diagonal
CSM = ["A13", "A14", "A10", "A1", "A2", "A3", "A4", "A16", "A17", "A18"]
EROS = [f"E{i}" for i in seq(1, 10)]
INQ = ["INQ PB", "INQ TB", "FDI-SO", "PANSI-NSI"]
INQ_G = {"standard_order": (192, 0, "Standard\u2010order model 1"), "reverse_order": (210, 20, "Reverse\u2010order model 1"),
         "random_order": (198, 40, "Random\u2010order model 1")}


def scale_sq(label, table, n, names, labels):
    """Boyatzis & Rochford, Tables 9 and 11: lower triangle over 13 scale scores and demographics, Mean and SD
    columns, Cronbach's alpha in parentheses on the diagonal of the ten multi-item scales."""
    return square("PMC7031446", label, table, n, names, seq(1, 13), seq(4, 16), 0, NUMS(1, 13), labels=labels,
                  label_col=1, diag_rx=ALPHA,
                  moments=mom("mean", label, names, seq(1, 13), 2, 0, "Mean", labels=labels, label_col=1)
                  + mom("sd", label, names, seq(1, 13), 3, 0, "SD", labels=labels, label_col=1)
                  + diag_mom(label, names[:10], seq(1, 10), seq(4, 13), 0, NUMS(1, 10), PAREN, labels=labels[:10],
                             label_col=1))


CONFIGS = [
    # --- row 'Other inter-item matrix candidates found but not vetted (time)', in the order of that row ---
    # Wang et al. (2024), Tables A2, A4, A6 and A8: four full squares with a 1.000 diagonal, one per
    # scale (the correlations between items of different scales are not printed, so four tables);
    # N = 1034 (text; Tables 3 and 4). Item means from Tables A1, A3, A5 and A7; their second column is
    # headed "SE" and is not read.
    # All five Wang tables were built here and dropped on 2026-12-22 before release (deleted from
    # the irw_cov draft at Ben's word; the data look implausible, see held.csv). Kept commented out
    # so the batch does not rebuild them.
    # ] + [
    #     square("PMC11429133", f"Table A{2 * i}", table, 1034, names, seq(1, len(names)), seq(1, len(names)), 0, names,
    #            part_kw=FULL,
    #            moments=mom("mean", f"Table A{2 * i - 1}", names, seq(1, len(names)), 1, 0, "Mean"))
    #     for i, (table, names) in enumerate([("wang_2024_teachemolead7", TEL), ("wang_2024_achieveemotion32", AE),
    #                                         ("wang_2024_emosuscept13", ES), ("wang_2024_learnengage14", LE)], 1)
    # ] + [
    # Wang et al. (2024), Table 2: the four scale scores, lower triangle with a 1 diagonal, M and SD
    # columns; Pearson (text); N = 1034.
    #     square("PMC11429133", "Table 2", "wang_2024_emoleadengage4", 1034, WANG4, seq(1, 4), seq(3, 6), 0, WANG4,
    #            moments=mom("mean", "Table 2", WANG4, seq(1, 4), 1, 0, "M") + mom("sd", "Table 2", WANG4, seq(1, 4), 2, 0, "SD")),
] + [
    # Iyer et al. (2025), Table 4: full square with a 1.00 diagonal; the header rows print the item
    # codes Q1-Q16 and each item's subscale. 76 patients enrolled (text).
    square("PMC11843180", "Table 4", "iyer_2025_dcs16", 76, QS, seq(3, 18), seq(1, 16), 1, QS, part_kw=FULL),
    # Badillo-Sanchez et al. (2025), Table 4: Spearman (caption), full square with a 1.0 diagonal;
    # n = 1197 (text; incomplete questionnaires were excluded).
    square("PMC12071483", "Table 4", "badillosanchez_2025_amico16", 1197, AMICO, seq(1, 16), seq(1, 16), 0, AMICO,
           part_kw=FULL),
    # Haoues et al. (2022), Table 3: lower triangle with a 1.000 diagonal; n = 333 (text; captions of
    # Tables 1, 2, 4 and 5). Grid row 7 is an empty row. The cell of SDKS10 with SDKS6 is printed "330"
    # (no decimal point): not a correlation as printed, so it is written blank (`blank`), not repaired.
    square("PMC9279455", "Table 3", "haoues_2022_sdks20", 333, SDKS, seq(1, 6) + seq(8, 21), seq(1, 20), 0, SDKS,
           blank={pair("SDKS10", "SDKS6"): "330"}),
] + [
    # Ozkan et al. (2022), Table 7: three stacked lower triangles with a dash diagonal (all patients,
    # elective and emergency caesarean delivery; the panel labels carry the n); the column of
    # correlations with the total score (item-total) is not read. One cell prints a decimal comma.
    square("PMC9702850", "Table 7", "ozkan_2022_obsqor11", n, items(11), seq(r0, r0 + 10), seq(3, 13), 0, NUMS(1, 11),
           labels=NUMS(1, 11), label_col=1, group=g, title=(r0, 0, tt), comma=True)
    for g, (n, r0, tt) in OBS_G.items()
] + [
    # Alrabiah et al. (2022), Table 4: full square with a 1.00 diagonal; 50 completed questionnaires (text).
    square("PMC9612267", "Table 4", "alrabiah_2022_dyspneaindex10", 50, ITEM(1, 10), seq(1, 10), seq(1, 10), 0,
           ITEM(1, 10), part_kw=FULL),
    # Alzuman et al. (2026), Table 6: Pearson (caption), upper triangle with a 1.000 diagonal;
    # final sample 7,548 (text; Table 3 caption).
    square("PMC12920602", "Table 6", "alzuman_2026_ohbi14", 7548, OHBI, seq(1, 14), seq(1, 14), 0, OHBI),
    # Aizenbud et al. (2026), Table 3: full square with a 1.000 diagonal over the 11 HXI items and the
    # standard (global) question; row labels and column headers are item wording (not copied): the row
    # labels are checked by their numbers, the column order by the agreement of both copies of each
    # cell. N = 102, all questionnaires complete (text).
    square("PMC13279684", "Table 3", "aizenbud_2026_hxi12", 102, HXI, seq(1, 12), seq(1, 12), 0, None,
           labels=NUMS(1, 11) + ["Standard question"], label_rx=HXI_RX, part_kw=FULL),
    # Anagnostou et al. (2025), Table 2: full square with a blank diagonal; 96 patients (text).
    square("PMC11983643", "Table 2", "anagnostou_2025_alq8", 96, ALQ, seq(1, 8), seq(1, 8), 0, ALQ, part_kw=FULL),
    # Gelinas et al. (2025), Table A2: Spearman (note), lower triangle with a 1.00 diagonal; n = 385
    # (caption) except the cells marked 1 (n = 384), 2 (n = 386) or 3 (n = 383) (note; `mark_n`). The
    # row of correlations with the total score is not read.
    square("PMC11855782", "Table A2", "gelinas_2025_fcv19s7", 385, items(7), seq(2, 8), seq(2, 8), 1, NUMS(1, 7),
           labels=NUMS(1, 7), label_col=1, mark_n=FCV_MARK),
    # --- the 'pending: check' row of caption-screened articles (9 left), in the order of that row ---
    # Siewert et al. (2026), Table 7: mixed polychoric / tetrachoric (caption; note), lower triangle
    # with an empty diagonal; analytic sample N = 97 (text).
    square("PMC13603292", "Table 7", "siewert_2026_cishgshs15", 97, CIS, seq(1, 15), seq(1, 15), 0, CIS),
] + [
    # Frerichs et al. (2025), Table 4: two stacked full squares with a 1 diagonal and decimal commas,
    # the same 12 items rated for confidence and for importance (the correlations between the two
    # ratings are not printed, so two tables); n = 131-132 (caption): the larger n on every row.
    square("PMC12273301", "Table 4", table, 132, ITEM(1, 12), seq(r0, r0 + 11), seq(1, 12), r0 - 1, ITEM(1, 12),
           part_kw=FULL, title=(r0 - 2, 0, tt), comma=True)
    for table, (r0, tt) in SE_G.items()
] + [
    # Perogil-Barragan et al. (2023), Table 3: polychoric (caption), lower triangle with a 1.000
    # diagonal over items 1-11 and 13 (item 12 was discarded); N = 120 (text; Table 1 caption).
    square("PMC9916096", "Table 3", "perogilbarragan_2023_opqolbrief12", 120, OPQ, seq(1, 12), seq(1, 12), 0,
           NUMS(1, 11) + ["13"], labels=NUMS(1, 11) + ["13"]),
    # Boyatzis & Rochford (2020), TABLE 4: lower triangle with a 1.00 diagonal over the 12 retained
    # items, named by the source's codes (row labels "1. V_3"); the EFA sample, N = 287 (TABLE 3).
    square("PMC7031446", "TABLE 4", "boyatzis_2020_relclimate12", 287, RC, seq(1, 12), seq(1, 12), 0, NUMS(1, 12),
           label_rx=DOTNUM),
    # TABLE 9 (Study 3, N = 359, caption) and TABLE 11 (Study 4, N = 354, caption): different samples
    # and different variables, so two tables.
    scale_sq("TABLE 9", "boyatzis_2020_relclimateantecedents13", 359, RC9, RC9_LAB),
    scale_sq("TABLE 11", "boyatzis_2020_relclimateconsequences13", 354, RC11, RC11),
    # Zhang & Liu (2023), TABLE 4: lower triangle with a 1 diagonal over the ten retained items (item
    # codes), in three blocks separated by subscale title rows; the skewness and kurtosis columns are
    # not read. Sample 2, n = 295 (caption).
    square("PMC10464608", "TABLE 4", "zhang_2023_csmscc10", 295, CSM, [2, 3, 4, 5, 7, 8, 9, 11, 12, 13], seq(3, 12),
           0, CSM),
    # Ruest et al. (2019), Table 3: lower triangle with a 1.00 diagonal; n = 125 (text; Table 2).
    square("PMC6668068", "Table 3", "ruest_2019_oricfrench10", 125, ITEM(1, 10), seq(1, 10), seq(1, 10), 0,
           ITEM(1, 10)),
    # Vilca et al. (2022), Table 1: polychoric (caption), lower triangle with a 1 diagonal; M and SD
    # rows (the skewness and kurtosis rows are not read); 228 patients (text).
    square("PMC9407833", "Table 1", "vilca_2022_erosr10", 228, EROS, seq(1, 10), seq(1, 10), 0, EROS,
           moments=row_mom("mean", "Table 1", EROS, 11, seq(1, 10), "M", 0, EROS)
           + row_mom("sd", "Table 1", EROS, 12, seq(1, 10), "SD", 0, EROS)),
    # Vettore et al. (2022), Table 2: Pearson (caption), lower triangle with a 1 diagonal over the 12
    # items (rows "3. <short label>"); the three rows of item-dimension correlations are not read.
    # N = 613 (text; Table 1 caption).
    square("PMC9690323", "Table 2", "vettore_2022_gohai12", 613, items(12), seq(1, 12), seq(1, 12), 0, NUMS(1, 12),
           labels=NUMS(1, 12), label_rx=NUMLAB),
] + [
    # --- the caption-scan row of 73 articles: the one table built from it ---
    # Sparks et al. (2026), TABLE 3: six stacked lower triangles with a dash diagonal, one per item-order
    # condition and model, each with M, SD, alpha and omega rows; the three "model 1" blocks (the
    # original INQ-15 scoring) are read as three groups, the "model 3" blocks (the same participants
    # with three Thwarted Belonging items removed) are not. The variables are numbered through the
    # blocks (1-4, 9-12, 17-20). n per condition from the text (192, 210, 198).
    square("PMC13478541", "TABLE 3", "sparks_2026_inqorder4", n, INQ, seq(r0 + 1, r0 + 4), seq(1, 4), r0,
           NUMS(2 * r0 // 5 + 1, 2 * r0 // 5 + 4), label_rx=DOTNUM, group=g, title=(r0, 0, tt),
           moments=row_mom("mean", "TABLE 3", INQ, r0 + 5, seq(1, 4), "M", r0, NUMS(2 * r0 // 5 + 1, 2 * r0 // 5 + 4))
           + row_mom("sd", "TABLE 3", INQ, r0 + 6, seq(1, 4), "SD", r0, NUMS(2 * r0 // 5 + 1, 2 * r0 // 5 + 4))
           + row_mom("rel", "TABLE 3", INQ, r0 + 8, seq(1, 4), "\u03b1", r0, NUMS(2 * r0 // 5 + 1, 2 * r0 // 5 + 4)))
    for g, (n, r0, tt) in INQ_G.items()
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
        raise SystemExit("usage: python3 pmc_article_tables_bl.py <out dir>")
    main(sys.argv[1])

