"""Covariance family (irw_cov, source = "cov"): correlation tables printed in
CC BY / CC0 open-access articles, read from the article's JATS XML in PubMed Central
(source "article tables", #3582; agent BD batch, 2026-12-17).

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
2026-11-18, queue lines 493-532: choreographic participation, social identity, positive
affect, catharsis and well-being of Chinese football fans; conflicting health information,
disease uncertainty, tolerance of uncertainty and fear of progression of HPV-positive
Chinese women (Pearson; one cell printed "316**" is written blank); toxic masculinity,
masculine norms and feminist attitudes of White US undergraduate men at two
administrations (two groups), and the cross-administration matrix (a second table); a
dissociation scale's three factors and total with psychosis severity of Kenyan youth
(Pearson, full square); the AI attitude scale with technology attitudes of UK and US adults
(Pearson, two studies as two groups); four career-planning dimensions of Chinese junior
high-school students (Pearson, SPSS layout); anxiety, depression and professional
psychological qualities of Chinese medical students; income satisfaction and three
unconventional religious orientations of Chinese Generation Z (Pearson); EFL writing
metacognitive experiences and writing performance of Chinese undergraduates (Pearson);
school engagement, belonging, cultural-broker relationship and teacher-home communication
of Arabic-speaking refugee parents in Sydney; talent development environment subscales of
Caribbean youth track and field athletes (zero-order correlations below the diagonal; the
latent correlations above it are not read); gambling harm screens, the PGSI and a harm
factor score of Australian and New Zealand gamblers (r printed with a 95% CI; the r is
taken); and coach-athlete relationship, competitive self-confidence and well-being of
Hungarian athletes (Pearson). The N of each is from the caption, a table note or the
article text, as noted in matrices.csv.

Parsing: as pmc_article_tables_am.py to pmc_article_tables_bc.py (whose build code this
file copies unchanged). Each table is expanded
into a grid (a cell with rowspan/colspan fills every position it spans), so the `rows` and
`cols` indices of a config are grid positions. Cells are read as text. Significance stars
are stripped; nothing else is changed. Unicode minus (U+2212) and an en dash used as a
minus are read as "-", and spaces inside a cell are dropped ("− .371**" -> "-.371",
".77 * **" -> ".77"). For each pair of variables the script reads both cells (row
i/column j and row j/column i): exactly one must hold a number and the other must be empty
or a dash, or both must hold the same number (a part marked `lower_only` / `upper_only`
reads one side only, when the other side prints another sample or other coefficients; here
Thomas et al., whose upper triangle holds latent factor correlations). A full square
(`lower_only` with `asym`) has both copies of every cell checked to agree (here Ndetei et
al. and Wang et al.). A matrix with no row or column for a variable has it given as None
(here: tables printed without a diagonal, whose first variable has no row or column and
last variable no column or row).

Build options kept from AX to BC: `strip`, `diag_extra`, `diag_rx`, `blank`, `cell_n`,
`n_fn`, `diag_n` and `label_dr`, as documented in pmc_article_tables_az.py, and `pick`
(pmc_article_tables_aw.py: a cell matching a regex, of which one group is read); here
`diag_rx` (alphas printed in brackets on the diagonal of Sanders et al., also read as rel
rows), `blank` (Huai et al.: the Disease uncertainty x Tolerance of uncertainty cell,
printed "316**", is not a correlation and is written with an empty value) and `pick`
(Murray Boyle et al. print "r * (95% CI)"; the r is taken) are used.

Printed row labels are checked against the expected labels of each part (`labels`,
or the variable names), after an optional `label_rx` that keeps the name of a label.
Printed column headers are checked too (`col_labels`). The comparison ignores everything
but letters and digits, so a footnote marker ("Physical Health a") does not count unless
it is listed. Variable names are the printed labels without their "j." / "j" numbers.

Mean, SD and reliability cells are read from the cell a config names; the row label of
each moment is checked the same way as the matrix rows, and the column header is checked
too (`hdr`). They become mean/sd/rel rows, values as printed.

Diagonal cells (1, 1.00, 1.000, a dash or blank, or a reliability where `diag_rx` allows
it) are written as 1. Values are written in shortest round-trip form of the published
decimal (for example "0.40" -> "0.4", ".80" -> "0.8", "–0.00" -> "-0.0"), i.e. unchanged.

`n` is the matrix N on every row.

Usage: python3 data/covariance/pmc_article_tables_bd.py <out dir>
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


CPS = ["CPS", "SocialID", "PosAffect", "Catharsis", "WellBeing"]
HPV = ["Objective conflict experience", "Subjective conflict perception", "Disease uncertainty",
       "Tolerance of uncertainty", "Fear of disease progression"]
TMS = ["TMS", "CMNI", "MNRI", "LFAIS"]
TMR = ["TMS1", "CMNI2", "MNRI2", "LFAIS2", "TMS2"]
DSS = ["Psychosis severity", "Perceptual distortion", "Daydream intensity", "Memory lapses", "Dissociation scores"]
AIA = ["MTUAS-p", "MTUAS-n", "MTUAS-a", "4-items AIAS"]
CPL = ["Interests", "Abilities", "Values", "Personality"]
PPQ = ["Anxiety score", "Depression score", "PPQ", "PPC", "PI", "PPT"]
URO = ["Satisfaction with income level", "Religious spirituality", "Instrumental tendencies of religion",
       "Religious identity"]
EFL = ["MEEFLW", "MFEFLW", "OMKEFLW", "OMSEFLW", "Writing Performance"]
RPS = ["SIES-RP", "SCES-RP", "SBS-RP", "CBRS", "THC"]
TDE = ["LTF", "AOE", "COM", "HQP", "SN"]
GHS = ["SGHS (10 items)", "SGHS (7 Items)", "UGHS", "PGSI", "gh"]
CAR = ["Perceived coach\u2013athlete relationship quality", "Competitive state self-confidence", "Emotional well-being",
       "Social well-being", "Psychological well-being"]
FIRSTWORD = r"^(\S+) "          # "SIES-RP [11 items] (n = 231)" -> "SIES-RP"
REL = r"^([\d.]+)$"             # a reliability printed on the diagonal
PAREN_D = r"\([\d.]+\)"         # "(0.94)" on the diagonal
CI = (r"(\S+) ?\* ?\([^)]*\)", 1)   # "0.95 * (0.94–0.95)": r followed by its 95% CI


CONFIGS = [
    # --- scale-level pass, queue lines 493-532 ---
    # He (2026), Table 3: correlations (coefficient not named); lower triangle with a "–"
    # diagonal; M and SD in columns 1-2; N = 342 (caption).
    square("PMC13169181", "Table 3", "he_2026_fandomritual5", 342, CPS, seq(1, 5), seq(3, 7), 0, NUMS(1, 5),
           labels=CPS, label_rx=DOTNUM,
           moments=mom("mean", "Table 3", CPS, seq(1, 5), 1, 0, "M", label_rx=DOTNUM)
           + mom("sd", "Table 3", CPS, seq(1, 5), 2, 0, "SD", label_rx=DOTNUM)),
    # Huai et al. (2025), Table 10: Pearson (text); lower triangle with a 1 diagonal; the
    # Disease uncertainty x Tolerance of uncertainty cell is printed "316**" (not a
    # correlation; written blank); M and SD from Table 9; N = 501 (text, Phase 2).
    square("PMC11864135", "Table 10", "huai_2025_hpvfear5", 501, HPV, seq(1, 5), seq(1, 5), 0, NUMS(1, 5),
           label_rx=DOTNUM, blank={pair("Disease uncertainty", "Tolerance of uncertainty"): "316**"},
           moments=mom("mean", "Table 9", HPV, [2, 3, 4, 9, 5], 3, 0, "M")
           + mom("sd", "Table 9", HPV, [2, 3, 4, 9, 5], 4, 0, "SD")),
] + [
    # Sanders et al. (2024), Tables 3 and 4: the same four scales at the first (N = 408) and
    # second (N = 283, a subset of the first) Phase 3 administrations (text); lower
    # triangles with alphas in brackets on the diagonal (taken as rel rows); M and SD in
    # columns 5-6.
    square("PMC11591014", lab, "sanders_2024_toxicmasc4", n, TMS, seq(1, 4), seq(1, 4), 0, NUMS(1, 4), group=g,
           diag_rx=PAREN_D,
           moments=diag_mom(lab, TMS, seq(1, 4), seq(1, 4), 0, NUMS(1, 4), PAREN)
           + mom("mean", lab, TMS, seq(1, 4), 5, 0, "M") + mom("sd", lab, TMS, seq(1, 4), 6, 0, "SD"))
    for g, lab, n in (("administration1", "Table 3", 408), ("administration2", "Table 4", 283))
] + [
    # Sanders et al. (2024), Table 5: TMS at the first administration with the four scales
    # at the second; lower triangle with a "-" diagonal; N = 283 (text: the second
    # administration's sample).
    square("PMC11591014", "Table 5", "sanders_2024_toxicmascretest5", 283, TMR, seq(1, 5), seq(1, 5), 0,
           NUMS(1, 5)),
    # Ndetei et al. (2026), Table 5: Pearson (caption); full square with a 1 diagonal (both
    # copies checked); N = 949 (text: participants who completed the assessment).
    square("PMC13433326", "Table 5.", "ndetei_2026_dissociation5", 949, DSS, seq(1, 5), seq(1, 5), 0, DSS,
           part_kw=dict(lower_only=True, asym=[])),
] + [
    # Grassini (2023), Tables 6 and 11: Pearson (rows "Pearson's r"; p-values in columns
    # 6-10, not taken); lower triangles with a "–" diagonal; study 1, 230 UK adults, and
    # study 2, 300 US adults (text).
    square("PMC10406504", lab, "grassini_2023_aiattitude4", n, AIA, seq(1, 4), seq(2, 5), 0, AIA, group=g)
    for g, lab, n in (("study1", "Table 6", 230), ("study2", "Table 11", 300))
] + [
    # Wang et al. (2023), Table 4: Pearson; full square printed in SPSS layout (rows
    # "Pearson correlation", "Sig." and "Cases" for each dimension; the correlation rows
    # are read, both copies checked); N = 115 ("Cases").
    square("PMC10214959", "Table 4", "wang_2023_careerplanning4", 115, CPL, [1, 4, 7, 10], seq(2, 5), 0, CPL,
           part_kw=dict(lower_only=True, asym=[])),
    # Luo et al. (2024), Table 4: lower triangle (Anxiety score has a column but no row, PPT a
    # row but no column), 1 diagonal; N = 972 (text: sample 2).
    square("PMC11258856", "Table 4", "luo_2024_ppq6", 972, PPQ, [None] + seq(1, 5), seq(1, 5) + [None], 0,
           PPQ[:5]),
    # Wang et al. (2024; the JATS and Crossref metadata swap surname and given names), Table 9: Pearson (text); lower triangle with a "-" diagonal,
    # values in columns 2-5 (column 1 reads "r"); N = 2025 (text: valid questionnaires).
    square("PMC11149260", "Table 9", "wang_2024_religion4", 2025, URO, seq(1, 4), seq(2, 5), 0, URO),
    # Sun et al. (2021), Table 4: Pearson (text); lower triangle with a 1 diagonal; N = 513
    # (text: the second sample, who took the writing test, after cleaning).
    square("PMC8437130", "Table 4", "sun_2021_eflwriting5", 513, EFL, seq(1, 5), seq(1, 5), 0, EFL),
    # Baker et al. (2021), Table 4: lower triangle with a 1.00 diagonal; alphas from Table 3
    # (rel rows); N = 233 parents (text; per-scale n 216-233 in Table 3).
    square("PMC8312975", "Table 4", "baker_2021_schoolengage5", 233, RPS, seq(1, 5), seq(1, 5), 0, RPS,
           labels=RPS[:4] + ["THC scale"],
           moments=mom("rel", "Table 3", RPS, seq(1, 5), 3, 0, "Cronbach \u03b1", label_rx=FIRSTWORD)),
    # Thomas et al. (2020), Table 3: zero-order correlations below the diagonal (read),
    # latent factor correlations above it (not read); "-" diagonal; alpha, M and SD in
    # columns 2-4 (composite reliability in column 1, not taken); n = 360 (caption).
    square("PMC6980498", "Table 3", "thomas_2020_tdeq5", 360, TDE, seq(1, 5), seq(5, 9), 0, TDE, label_rx=DOTNUM,
           part_kw=dict(lower_only=True),
           moments=mom("rel", "Table 3", TDE, seq(1, 5), 2, 0, "\u03b1", label_rx=DOTNUM)
           + mom("mean", "Table 3", TDE, seq(1, 5), 3, 0, "M", label_rx=DOTNUM)
           + mom("sd", "Table 3", TDE, seq(1, 5), 4, 0, "SD", label_rx=DOTNUM)),
    # Murray Boyle et al. (2021), Table 3: upper triangle without a diagonal (SGHS (10
    # items) has no column, gh no row), every cell "r * (95% CI)" (the r is taken); N =
    # 5551 (text: the three data sets combined).
    square("PMC7867326", "Table 3", "murrayboyle_2021_gamblingharm5", 5551, GHS, seq(1, 4) + [None],
           [None] + seq(1, 4), 0, GHS[1:], pick=CI),
    # Papp et al. (2026), Table 2: Pearson (text); lower triangle with a "—" diagonal in
    # columns 6-10; M, SD and alpha in columns 3-5; N = 211 (note).
    square("PMC13611263", "Table 2", "papp_2026_coachathlete5", 211, CAR, seq(1, 5), seq(6, 10), 0, NUMS(1, 5),
           label_col=1,
           moments=mom("mean", "Table 2", CAR, seq(1, 5), 3, 0, "M", label_col=1)
           + mom("sd", "Table 2", CAR, seq(1, 5), 4, 0, "SD", label_col=1)
           + mom("rel", "Table 2", CAR, seq(1, 5), 5, 0, "\u03b1", label_col=1)),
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
        raise SystemExit("usage: python3 pmc_article_tables_bd.py <out dir>")
    main(sys.argv[1])
