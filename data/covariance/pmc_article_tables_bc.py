"""Covariance family (irw_cov, source = "cov"): correlation tables printed in
CC BY / CC0 open-access articles, read from the article's JATS XML in PubMed Central
(source "article tables", #3582; agent BC batch, 2026-12-17).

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
2026-11-18, queue lines 453-492: self-actualization attributes, B-values, innovation
potential and suprapersonal values of Brazilian workers (Spearman; the B-values variable
is printed as a column only); curiosity and exploration (CEI-II) with general health, life
satisfaction and sense of coherence of Spanish university students (Pearson, printed with
95% confidence intervals; the r is taken); Skin Cancer Index and Skindex-17 subscales of
Italian skin-cancer patients (Spearman); the three Multidimensional Adolescent Functioning
Scale subscales of Dutch boys and girls (Spearman, two groups, per-cell n from the table
note); teacher autonomy support, motivation and concentration of Mexican secondary
students; moral disengagement with antisocial and prosocial behaviour and empathy of
Chilean adolescents (Spearman); fathers' aspirations and their sons' need satisfaction and
sport intentions in Mexican youth baseball (father-son dyads); a virtual-patient engagement
score with self-reported engagement of medical students (one row per survey); user-initiated
support with its convergent and its criterion measures in Italian kindergarten teachers (two
tables of one sample, built as two tables); instrumental learning approaches and daily
practice of Turkish music students (Pearson); short-form elder-abuse subscales of older
adults (Pearson); quality-of-life measures in the UK TONiC multiple sclerosis study
(Spearman); hope for romantic relationships, commitment, control and aggression of
Romanian adults (Pearson); and product familiarity, sense of community, online shopping
self-efficacy, emotional closeness and willingness to disclose of Chinese Generation Z
consumers (Pearson). The N of each is from the caption, a table note or the article text, as
noted in matrices.csv.

Parsing: as pmc_article_tables_am.py to pmc_article_tables_bb.py (whose build code this
file copies unchanged). Each table is expanded
into a grid (a cell with rowspan/colspan fills every position it spans), so the `rows` and
`cols` indices of a config are grid positions. Cells are read as text. Significance stars
are stripped; nothing else is changed. Unicode minus (U+2212) and an en dash used as a
minus are read as "-", and spaces inside a cell are dropped ("− .371**" -> "-.371",
".77 * **" -> ".77"). For each pair of variables the script reads both cells (row
i/column j and row j/column i): exactly one must hold a number and the other must be empty
or a dash, or both must hold the same number (a part marked `lower_only` / `upper_only`
reads one side only, when the other side prints another sample). A matrix with no row or
column for a variable has it given as None (here: tables printed without a diagonal, whose
first variable has no column or last variable no row; de Souza et al., whose B-values
variable has a column but no row, so its cells are read from that column and the rest of
the square is printed on both sides and checked to agree). `title` = (row, col, text)
checks a block title printed in the table (here the Male and Female blocks of Mayle et al.).

Build options kept from AX to BB: `strip`, `diag_extra`, `diag_rx`, `blank`, `cell_n`,
`n_fn`, `diag_n` and `label_dr`, as documented in pmc_article_tables_az.py, and `pick`
(pmc_article_tables_aw.py: a cell matching a regex, of which one group is read); here
`diag_rx` (reliabilities printed on the diagonal of Mayle et al. and Berman and Artino,
also read as rel rows), `strip` (the footnote letters "a"/"b" of Mayle et al., and the
"*8" printed for "**" in two cells of Zobdeh et al.), `n_fn` (Mayle et al.: the n of each
cell by its footnote letter) and `pick` (Tarilonte-Castano et al. print "r *** [CI]"; the r
is taken) are used.

Printed row labels are checked against the expected labels of each part (`labels`,
or the variable names), after an optional `label_rx` that keeps the name of a label.
Printed column headers are checked too (`col_labels`). The comparison ignores everything
but letters and digits, so a footnote marker ("Physical Health a") does not count unless
it is listed. Variable names are the printed labels without their "j." / "j" numbers.

Mean, SD and reliability cells are read from the cell a config names; the row label of
each moment is checked the same way as the matrix rows, and the column header is checked
too (`hdr`). They become mean/sd/rel rows, values as printed. "M (SD)" cells (de Souza et
al.) are split by two regexes (`msd`).

Diagonal cells (1, 1.00, 1.000, a dash or blank, or a reliability where `diag_rx` allows
it) are written as 1. Values are written in shortest round-trip form of the published
decimal (for example "0.40" -> "0.4", ".80" -> "0.8", "–0.00" -> "-0.0"), i.e. unchanged.

`n` is the matrix N on every row, except for Mayle et al. (per-cell n from the table note).

Usage: python3 data/covariance/pmc_article_tables_bc.py <out dir>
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


SAA = ["B-values", "Achievement of the Own Potential", "Work Meta-motivation", "Innovation in the Work Context",
       "Suprapersonal Subfunction"]
CEI = ["CEI-II", "Stretching", "Embracing", "GHQ-12", "SWLS", "SOC-13"]
SCI = ["SCI Emotional subscale", "SCI Social subscale", "SCI Appearance subscale", "Total Skin Cancer Index",
       "Skindex-17 Psychosocial subscale", "Skindex-17 Symptoms subscale"]
MAF = ["MAFS General", "MAFS Family", "MAFS Peer"]
TAS = ["Autonomy support", "Autonomous motivation", "Controlled motivation", "Amotivation", "Concentration"]
MMD = ["Moral Disengagement", "Abusive Behavior against Peers", "Violent Antisocial Behavior",
       "Self-Reported Delinquency", "Prosocial Behavior", "Empathy"]
MMD_HDR = ["MoralDisengagement", "ABP", "VAB", "SRD", "PROB"]
FYB = ["Fathers\u2019 intrinsic aspirations", "Fathers\u2019 extrinsic aspirations", "BPN satisfaction",
       "BPN frustration", "Intention to continue", "Intention to drop out"]
VPE = ["Engagement Score", "Task value", "Boredom", "Elaboration", "Engagement"]
US4 = ["User-initiated support", "Disproportionate customer expectations", "Gratitude users\u2019 expression",
       "Gratitude as source of support"]
US5 = ["User-initiated support", "Emotional exhaustion", "Depersonalization", "Personal accomplishment",
       "Job satisfaction"]
ILA = ["Deep Motive (DM)", "Deep Strategy (DS)", "Surface Motive (SM)", "Surface Strategy (SS)",
       "Daily Practice Time (DPT)"]
ILA_HDR = ["DM", "DS", "SM", "SS", "DPT"]
SFD = ["Care neglect", "Financial neglect", "Physical and psychological abuse", "Ostracism", "Total"]
QOL = ["QoL VAS", "EQ5D", "Leeds QoL", "WHOQOl-Bref total", "WHOQOl-Bref impact", "WHOQOl-Bref life satisfaction"]
QOL_HDR = ["QoL VAS", "EQ5D", "Leeds QoL", "WHOQOl-BREF Total", "WHOQOl-BREFImpact"]
HRR = ["Pre-supplementing", "Commitment", "Control of personal life", "Psychological Aggression", "HRR total score"]
GZS = ["PF", "SCSC", "SE", "EC", "WD"]
SPNUM = r"^\d+ (.+)$"           # "1 PF" -> "PF"
REL = r"^([\d.]+)$"             # a reliability printed on the diagonal
PAREN_D = r"\([\d.]+\)"         # "(.93)" on the diagonal
CI = (r"(\S+) ?\**\[[^\]]*\]", 1)   # "0.92 ***[0.91, 0.93]": r followed by its 95% CI
MAFS_N = {"male": {"a": 116, "b": 120}, "female": {"a": 219, "b": 234}}
MAFS_FN = {frozenset(("MAFS General", "MAFS Family")): "a", frozenset(("MAFS General", "MAFS Peer")): "b",
           frozenset(("MAFS Family", "MAFS Peer")): "a"}


def mafs_n(g):
    """n of a cell by its footnote letter (Table 4 note); a variable's own n is its largest cell n."""
    def f(a, b):
        if a == b:
            return max(MAFS_N[g][MAFS_FN[k]] for k in MAFS_FN if a in k)
        return MAFS_N[g][MAFS_FN[frozenset((a, b))]]
    return f


CONFIGS = [
    # --- scale-level pass, queue lines 453-492 ---
    # de Souza et al. (2024), Table 5: Spearman (text); "Mean (SD)" in row 1; B-values has a
    # column but no row; the other four are printed as a full square with a blank diagonal
    # (both copies checked); N = 621 (text; no missing data).
    square("PMC11161018", "Table 5", "desouza_2024_selfactualization5", 621, SAA, [None] + seq(2, 5), seq(1, 5), 0,
           SAA, moments=row_msd("Table 5", SAA, 1, seq(1, 5), "Mean (SD)", 0, SAA, MSD_M, MSD_SD)),
    # Tarilonte-Castano et al. (2023), Table 6: Pearson (text); upper triangle without a
    # diagonal, every cell "r *** [95% CI]" (the r is taken); N = 807 (text).
    square("PMC10138037", "Table 6", "tarilontecastano_2023_curiosity6", 807, CEI, seq(1, 5) + [None],
           [None] + seq(1, 5), 0, CEI[1:], pick=CI),
    # Samela et al. (2022), Table 4: Spearman (caption); upper triangle without a diagonal;
    # N = 371 (caption).
    square("PMC9723148", "Table 4", "samela_2022_skincancer6", 371, SCI, seq(1, 5) + [None], [None] + seq(1, 5), 0,
           SCI[1:]),
] + [
    # Mayle et al. (2020), Table 4: Spearman (caption); three blocks (whole sample, Male,
    # Female); the Male and Female blocks are built, the whole-sample block pools them. Lower
    # triangle with alphas on the diagonal (taken as rel rows); the MAFS Total row and column
    # print only its alpha (not built). Per-cell n from the note ("a": 116 / 219, "b": 120 /
    # 234 complete cases).
    square("PMC7496202", "Table 4", "mayle_2020_mafs3", n, MAF, seq(r0, r0 + 2), seq(2, 4), 0, MAF, label_col=1,
           group=g, title=(r0, 0, t), diag_rx=r"0\.\d+", strip=r"[ab]$", n_fn=mafs_n(g),
           moments=diag_mom("Table 4", MAF, seq(r0, r0 + 2), seq(2, 4), 0, MAF, REL, label_col=1))
    for g, t, r0, n in (("male", "Male", 6, 120), ("female", "Female", 10, 234))
] + [
    # Maldonado et al. (2019), Table 1: M, SD and alpha in columns 1, 2 and 7; lower triangle
    # with a 1 diagonal in columns 8-11, no column for Concentration; N = 859 (text).
    square("PMC6932968", "Table 1", "maldonado_2019_autonomysupport5", 859, TAS, seq(1, 5), seq(8, 11) + [None], 0,
           NUMS(1, 4), label_rx=DOTNUM,
           moments=mom("mean", "Table 1", TAS, seq(1, 5), 1, 0, "M", label_rx=DOTNUM)
           + mom("sd", "Table 1", TAS, seq(1, 5), 2, 0, "SD", label_rx=DOTNUM)
           + mom("rel", "Table 1", TAS, seq(1, 5), 7, 0, "\u03b1", label_rx=DOTNUM)),
    # Concha-Salgado et al. (2022), Table 7: Spearman (caption); Moral Disengagement has a
    # column but no row, Empathy a row but no column; 1 diagonal; N = 528 (text).
    square("PMC9564850", "Table 7", "conchasalgado_2022_moraldisengage6", 528, MMD, [None] + seq(1, 5),
           seq(1, 5) + [None], 0, MMD_HDR),
    # De La Cruz et al. (2021), Table 2: lower triangle with a "-" diagonal, no column for
    # Intention to drop out; N = 533 father-son dyads (text).
    square("PMC8123654", "Table 2", "delacruz_2021_baseball6", 533, FYB, seq(1, 6), seq(1, 5) + [None], 0, FYB[:5]),
    # Berman & Artino (2018), Table 3: upper triangle with alphas in brackets on the diagonal
    # (taken as rel rows); column 1 is the number of survey items; Engagement Score has no
    # column; N = 1807 surveys (caption).
    square("PMC6142316", "Table 3", "berman_2018_vpengagement5", 1807, VPE, seq(1, 5), [None] + seq(2, 5), 0,
           VPE[1:], diag_rx=PAREN_D,
           moments=diag_mom("Table 3", VPE[1:], seq(2, 5), seq(2, 5), 0, VPE[1:], PAREN)),
    # Loera et al. (2016), Table 4 and Table 5 (Study 2, N = 304 in the text): lower
    # triangles with a "–" diagonal; Mean, Standard deviation and Alpha rows below (Job
    # satisfaction has no alpha). One sample, different variables: two tables.
    square("PMC4993861", "Table 4", "loera_2016_usersupport4", 304, US4, seq(1, 4), seq(1, 4), 0, NUMS(1, 4),
           label_rx=DOTNUM,
           moments=row_mom("mean", "Table 4", US4, 5, seq(1, 4), "Mean", 0, NUMS(1, 4))
           + row_mom("sd", "Table 4", US4, 6, seq(1, 4), "Standard deviation", 0, NUMS(1, 4))
           + row_mom("rel", "Table 4", US4, 7, seq(1, 4), "Alpha", 0, NUMS(1, 4))),
    square("PMC4993861", "Table 5", "loera_2016_usersupportburnout5", 304, US5, seq(1, 5), seq(1, 5), 0, NUMS(1, 5),
           label_rx=DOTNUM,
           moments=row_mom("mean", "Table 5", US5, 6, seq(1, 5), "Mean", 0, NUMS(1, 5))
           + row_mom("sd", "Table 5", US5, 7, seq(1, 5), "Standard deviation", 0, NUMS(1, 5))
           + row_mom("rel", "Table 5", US5[:4], 8, seq(1, 4), "Alpha", 0, NUMS(1, 4))),
    # Koca et al. (2026), Table 13: Pearson (caption); lower triangle with a 1 diagonal;
    # N = 332 (text).
    square("PMC13412908", "Table 13", "koca_2026_learningapproach5", 332, ILA, seq(1, 5), seq(1, 5), 0, ILA_HDR),
    # Zobdeh et al. (2023), Table 3: Pearson (text); lower triangle with a 1 diagonal in
    # columns 2-6 (column 1 holds each subscale's correlation with its comprehensive-version
    # counterpart, not built); two cells print "*8" for "**" (stripped); n = 150 (caption).
    square("PMC10571479", "Table 3", "zobdeh_2023_elderabuse5", 150, SFD, seq(1, 5), seq(2, 6), 0, SFD,
           strip=r"\*8$"),
    # Pomeroy et al. (2020), Table 5: Spearman (caption); lower triangle without a diagonal
    # (QoL VAS has no row, WHOQOL-BREF life satisfaction no column); N = 3186 (text).
    square("PMC7295715", "Table 5", "pomeroy_2020_qolms6", 3186, QOL, [None] + seq(1, 5), seq(1, 5) + [None], 0,
           QOL_HDR),
    # Marici et al. (2026), Table 4: Pearson; upper triangle with a "-" diagonal; N = 525 (note).
    square("PMC13203585", "Table 4", "marici_2026_romantichope5", 525, HRR, seq(1, 5), seq(1, 5), 0, NUMS(1, 5),
           label_rx=DOTNUM),
    # Shi et al. (2026), Table 11: Pearson (note); lower triangle with a "—" diagonal; Mean
    # and SD rows below; N = 524 (text: complete cases of the two samples combined).
    square("PMC13597866", "Table 11", "shi_2026_shoppingcircle5", 524, GZS, seq(1, 5), seq(1, 5), 0, NUMS(1, 5),
           label_rx=SPNUM,
           moments=row_mom("mean", "Table 11", GZS, 6, seq(1, 5), "Mean", 0, NUMS(1, 5))
           + row_mom("sd", "Table 11", GZS, 7, seq(1, 5), "SD", 0, NUMS(1, 5))),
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
        raise SystemExit("usage: python3 pmc_article_tables_bc.py <out dir>")
    main(sys.argv[1])
