"""Covariance family (irw_cov, source = "cov"): correlation tables printed in
CC BY / CC0 open-access articles, read from the article's JATS XML in PubMed Central
(source "article tables", #3582; agent BH batch, 2026-12-17).

Source: Europe PMC full-text XML,
https://www.ebi.ac.uk/europepmc/webservices/rest/<PMCID>/fullTextXML.
Each article's <license> is read and must be CC BY (creativecommons.org/licenses/by/
or the words "Creative Commons Attribution (CC BY)" / "Creative Commons Attribution
License", optionally with a version) or CC0; the script stops otherwise (no exceptions in
this batch). An article whose own metadata (<article-meta>) carries a retraction link
(<related-article related-article-type="retraction-forward"> or "retracted-article") is
refused. Links of that kind inside the reference list mark a retracted *cited* paper, not
this article, so they are not read.

Tables built (CONFIGS below), from the vetting pass over the AM screened-only row of
data/covariance/held.csv (13 articles): the DASS depression, anxiety and stress scales of
Dutch adults in six sex-by-age groups (Spearman, alphas on the diagonal; the pooled total,
sex and age blocks are not built); continuing bonds, attachment, complicated grief and
posttraumatic growth of bereaved German adults (a 95% CI row under each value row, not
read); phonology, vocabulary and grammar of French-English bilingual toddlers; workplace
and family support, diet quality and food-related life satisfaction of Chilean mothers,
fathers and adolescents (one family per case); anxiety, depression, social support and
spiritual well-being of Lebanese inpatients (four stressor factor scores left out); the
RQLQ Raynaud's quality-of-life scales with depression, well-being, anxiety, stress and pain
of Hungarian patients; COVID-19 anxiety and psychological distress of Irish adolescents;
and customer engagement, service evaluation, brand trust and intentions of Chinese
economy-hotel customers. The N of each is from the caption, a table note or the article
text, as noted in matrices.csv.

Parsing: as pmc_article_tables_am.py to pmc_article_tables_bg.py (whose build code this
file copies unchanged). Each table is expanded
into a grid (a cell with rowspan/colspan fills every position it spans), so the `rows` and
`cols` indices of a config are grid positions. Cells are read as text. Significance stars
are stripped; nothing else is changed. Unicode minus (U+2212) and an en dash used as a
minus are read as "-", and spaces inside a cell are dropped ("− .371**" -> "-.371",
".77 * **" -> ".77"). For each pair of variables the script reads both cells (row
i/column j and row j/column i): exactly one must hold a number and the other must be empty
or a dash, or both must hold the same number (a part marked `lower_only` / `upper_only`
reads one side only, when the other side prints another sample or another version of a
scale; not used here). A matrix with no row or column for a variable has it given as
None (here: Hopf et al., whose last variable has no column).

Build options kept from AX to BG: `strip`, `diag_extra`, `diag_rx`, `blank`, `cell_n`,
`n_fn`, `diag_n` and `label_dr`, as documented in pmc_article_tables_az.py, `pick`
(pmc_article_tables_aw.py: a cell matching a regex, of which one group is read),
`title` (a block title that must be printed at a named cell), `empty_extra` (more
strings read as an empty cell) and `span_fill` (False: a spanned cell's text is kept in
its first position only); here `strip` (the footnote letters after the stars of Kehoe et
al., "**b"), `diag_extra` and `empty_extra` (Kehoe et al. print "_" on the diagonal and
below it), `diag_rx` (alphas on the diagonal of Wardenaar et al. and Fabian et al.),
`title` (the "Male sample" / "Female Sample" blocks of Wardenaar et al.) and `span_fill`
(Hopf et al. let a cell span the empty rest of each row) are used.

Printed row labels are checked against the expected labels of each part (`labels`,
or the variable names), after an optional `label_rx` that keeps the name of a label.
Printed column headers are checked too (`col_labels`). The comparison ignores everything
but letters and digits, so a footnote marker ("Physical Health a") does not count unless
it is listed. Variable names are the printed labels without their "j." / "j" numbers.

Mean, SD and reliability cells are read from the cell a config names; the row label of
each moment is checked the same way as the matrix rows, and the column header is checked
too (`hdr`). They become mean/sd/rel rows, values as printed (the alphas printed on the
diagonal of Wardenaar et al. and Fabian et al. are read by `diag_mom`).

Diagonal cells (1, 1.00, 1.000, a dash or blank, or a reliability where `diag_rx` allows
it) are written as 1. Values are written in shortest round-trip form of the published
decimal (for example "0.40" -> "0.4", ".80" -> "0.8", "–0.00" -> "-0.0"), i.e. unchanged.

`n` is the matrix N on every row.

Usage: python3 data/covariance/pmc_article_tables_bh.py <out dir>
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

WAR = ["D", "A", "S"]
WAR_AGE = {"18_39": ((5, 6, 7), "18\u201339 years (n = 2619)"), "40_54": ((8, 9, 10), "40\u201354 years (n = 2669)"),
           "55_87": ((11, 12, 13), "55\u201387 years (n = 2684)")}
WAR_SEX = {"male": (9, "Male sample (n = 2590)b"), "female": (15, "Female Sample (n = 5382)c")}
WAR_N = {("male", "18_39"): 631, ("male", "40_54"): 789, ("male", "55_87"): 1160,
         ("female", "18_39"): 1978, ("female", "40_54"): 1880, ("female", "55_87"): 1524}
ALPHA = r"^(0\.9\d)$"
HOP_LAB = ["ECR", "ECR", "ICG", "CB", "CB externalized", "CB total", "PTPG appreciation of life",
           "PTPG new possibilities", "PTPG relationship with others", "PTPG personal strength",
           "PTPG spiritual change", "PTPG total"]
HOP = ["ECR Anxiety", "ECR Avoidance", "ICG", "CB Internalized", "CB externalized", "CB total",
       "PTPG appreciation of life", "PTPG new possibilities", "PTPG relationship with others",
       "PTPG personal strength", "PTPG spiritual change", "PTPG total"]
HOP_ROWS = [1, 3, 6, 8, 11, 13, 15, 17, 19, 21, 23, 25]
KEH = ["En PCC", "En MCDI", "En NDW", "En MLU", "En ML3", "En GramCom", "Fr PCC", "Fr MCDI", "Fr NDW", "Fr MLU",
       "Fr ML3", "Fr GramCom"]
KEH_T2 = [("En PCC", 2, "En PCC a"), ("Fr PCC", 3, "Fr PCC"), ("En MCDI", 5, "En MCDI"), ("En NDW", 6, "En NDW"),
          ("Fr MCDI", 7, "Fr MCDI"), ("Fr NDW", 8, "Fr NDW"), ("En MLU", 10, "En MLU"), ("En ML3", 11, "En ML3 b"),
          ("En GramCom", 12, "En GramCom b"), ("Fr MLU", 13, "Fr MLU"), ("Fr ML3", 14, "Fr ML3 c"),
          ("Fr GramCom", 15, "Fr GramCom b")]
SCH_LAB = ["Mothers\u2019 PWSFs", "Fathers\u2019 PWSFs", "Mothers\u2019 PFS", "Fathers\u2019 PFS", "Fathers\u2019 AHEI",
           "Mothers\u2019 AHEI", "Adolescents\u2019 AHEI", "Mothers\u2019 SWFoL", "Fathers\u2019 SWFoL",
           "Adolescents\u2019 SWFoL"]
SCH = [v.replace("\u2019", "'") for v in SCH_LAB]
GER_IDX = [1, 2, 3, 4, 9, 10, 11]
GER_LAB = ["Anxiety (A)", "Depression (D)", "Perceived Social support (PSS)", "Spiritual well-being (SP)", "Age",
           "Financial burden (FB)", "Household crowding index (HCI)"]
GER = ["Anxiety", "Depression", "Perceived social support", "Spiritual well-being", "Age", "Financial burden",
       "Household crowding index"]
GER_T2 = ["Age (in years)", "Financial Burden", "Household Crowding Index"]
GER_H = ["A", "D", "PSS", "SP", "Age", "FB", "HCI"]
FAB = ["RQLQ", "RQLQ-Impaired Hand Function", "RQLQ-Social Interaction", "RQLQ-Emotional Burden", "RQLQ-Control",
       "RQLQ-Sleep", "BDI", "WBI", "GAD-7", "PSS", "Pain"]
MCM = ["K6", "Child age", "Gender", "Ethnicity", "Income", "Child SEN", "Peer support", "School support",
       "Parent child closeness", "PAS total score", "PAS disease anxiety", "PAS consequence anxiety"]
MCM_T1 = [("Child age", 1, "Age (years)"), ("Peer support", 2, "Peer support"), ("School support", 3, "School support"),
          ("Parent child closeness", 4, "Parent child closeness"), ("PAS total score", 5, "Pandemic anxiety scale"),
          ("PAS disease anxiety", 6, "PAS disease anxiety"), ("PAS consequence anxiety", 7, "PAS consequence anxiety"),
          ("K6", 8, "K6")]
SLASH_M, SLASH_SD = r"^([\d.]+)/", r"/([\d.]+)$"     # "14.05/2.7"
CHE = ["IDE", "ENT", "ATT", "ABS", "INT", "QUA", "VAL", "SAT", "TRU", "WOM", "REU"]


CONFIGS = [
    # --- the AM screened-only row (13 articles), larger N first ---
    # Wardenaar et al. (2018), Table 5: Spearman (table note) correlations of the DASS
    # depression, anxiety and stress scales, with Cronbach's alpha on the diagonal (rel rows);
    # the total, sex and age-group blocks pool the six sex-by-age cells, so only those are
    # built (one group each: the Male/Female rows read under each age-group column); n of each
    # cell from the table note (b, c); QIDS, NA and PA are printed only against the three
    # DASS scales and are not read.
    square("PMC5978836", "Table 5", "wardenaar_2018_dass3", WAR_N[(sx, ag)], WAR, seq(r0, r0 + 2), list(cs), 2, WAR,
           label_col=1, group=f"{sx}_{ag}", title=(r0, 0, tt), diag_rx=ALPHA,
           moments=diag_mom("Table 5", WAR, seq(r0, r0 + 2), list(cs), 1, 3 * [ah], ALPHA, label_col=1))
    for sx, (r0, tt) in WAR_SEX.items() for ag, (cs, ah) in WAR_AGE.items()
] + [
    # Hopf et al. (2024), Table 4: correlations, lower triangle with a blank diagonal (the last
    # variable has no column); a 95% CI row follows each value row (not read); a cell spanning
    # the rest of a row holds the text in its first position only (span_fill False); the ECR
    # and CB-internalized labels run over two rows; N = 364 (Table 1 caption and text); M and
    # SD columns.
    square("PMC11100273", "Table 4.", "hopf_2024_contbonds12", 364, HOP, HOP_ROWS, seq(3, 13) + [None], 0,
           NUMS(1, 11), labels=HOP_LAB, label_rx=DOTNUM, span_fill=False,
           moments=mom("mean", "Table 4.", HOP, HOP_ROWS, 1, 0, "M", labels=HOP_LAB, label_rx=DOTNUM)
           + mom("sd", "Table 4.", HOP, HOP_ROWS, 2, 0, "SD", labels=HOP_LAB, label_rx=DOTNUM)),
] + [
    # Kehoe et al. (2021), Table 4: correlations, upper triangle; the diagonal and the lower
    # triangle print "_"; footnote letters after the stars ("**b", "*** c") are stripped with
    # the stars; N = 31 children (Table 2 caption and text); M (SD) from Table 2.
    square("PMC8637377", "Table 4.", "kehoe_2021_bilingual12", 31, KEH, seq(1, 12), seq(1, 12), 0, KEH,
           diag_extra=("_",), empty_extra=("_",), strip=r"[abc]$",
           moments=msd("Table 2.", [v for v, r, l in KEH_T2], [r for v, r, l in KEH_T2], 1, 0, "Mean (SD)",
                       MSD_M, MSD_SD, labels=[l for v, r, l in KEH_T2])),
] + [
    # Schnettler et al. (2024), Table 2: correlations (r), upper triangle with a 1 diagonal;
    # each case is a family (mother, father and adolescent); N = 860 families (caption);
    # M (SD) column.
    square("PMC11356902", "Table 2", "schnettler_2024_foodtriad10", 860, SCH, seq(2, 11), seq(2, 11), 1,
           NUMS(1, 10), labels=SCH_LAB, label_rx=DOTNUM,
           moments=msd("Table 2", SCH, seq(2, 11), 1, 1, "M (SD)", MSD_M, MSD_SD, labels=SCH_LAB, label_rx=DOTNUM)),
] + [
    # Gerges et al. (2023), Table 4: Pearson (text), lower triangle with a 1 diagonal; the four
    # stressor factors (SF1-SF4, from a principal component analysis with promax rotation; how
    # they were scored is not stated) are left out; N = 452 inpatients (Tables 1-2 captions,
    # text); mean ± SD of age, financial burden and household crowding from Table 2.
    square("PMC10169454", "Table 4", "gerges_2023_inpatient7", 452, GER, GER_IDX, GER_IDX, 0, GER_H, labels=GER_LAB,
           moments=[dict(m, rx=rx) for st, rx in (("mean", MSD_PM_M), ("sd", MSD_PM_SD))
                    for m in nolab(st, "Table 2", GER[4:], [37, 38, 39], 1, 36, "Mean \u00b1 SD", GER_T2)]),
] + [
    # Fabian et al. (2024), Table 5 (Phase 3): lower triangle with Cronbach's alpha in
    # parentheses on the diagonal (table note; rel rows); the RQLQ total sits beside its five
    # subscales and five other measures; N = 102 (Phase 3, Table 1 and text); mean and SD of
    # the RQLQ scores from Table 4. Table 2 (Phase 2) holds only the subscales with their total
    # and is held.
    square("PMC11582172", "Table 5", "fabian_2024_rqlq11", 102, FAB, seq(1, 11), seq(1, 11), 0, NUMS(1, 11),
           label_rx=DOTNUM, diag_rx=PAREN,
           moments=diag_mom("Table 5", FAB, seq(1, 11), seq(1, 11), 0, NUMS(1, 11), PAREN, label_rx=DOTNUM)
           + mom("mean", "Table 4", FAB[:6], seq(1, 6), 2, 0, "Mean")
           + mom("sd", "Table 4", FAB[:6], seq(1, 6), 3, 0, "SD")),
] + [
    # McMahon et al. (2024), Table 2: Pearson and point-biserial (text), lower triangle with a
    # dash diagonal; N = 314 (Table 1 caption and text); mean/SD ("14.05/2.7") from Table 1.
    square("PMC11447965", "Table 2", "mcmahon_2024_covidanxiety12", 314, MCM, seq(1, 12), seq(1, 12), 0, MCM,
           moments=[dict(m, rx=SLASH_M) for m in nolab("mean", "Table 1", [v for v, r, l in MCM_T1],
                                                       [r for v, r, l in MCM_T1], 1, 0, "Mean ± SD",
                                                       [l for v, r, l in MCM_T1])]
           + [dict(m, rx=SLASH_SD) for m in nolab("sd", "Table 1", [v for v, r, l in MCM_T1],
                                                  [r for v, r, l in MCM_T1], 1, 0, "Mean ± SD",
                                                  [l for v, r, l in MCM_T1])]),
] + [
    # Chen et al. (2022), Table 3: correlations, lower triangle with a 1 diagonal; N = 437
    # valid questionnaires (Table 1 caption and text); the mean column is read, the variance
    # column is not (no variance stat in the layout).
    square("PMC9088737", "TABLE 3", "chen_2022_hotel11", 437, CHE, seq(2, 12), seq(3, 13), 1, NUMS(1, 11),
           moments=mom("mean", "TABLE 3", CHE, seq(2, 12), 1, 0, "Mean")),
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
        raise SystemExit("usage: python3 pmc_article_tables_bh.py <out dir>")
    main(sys.argv[1])
