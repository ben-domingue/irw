"""Covariance family (irw_cov, source = "cov"): correlation tables printed in
CC BY / CC0 open-access articles, read from the article's JATS XML in PubMed Central
(source "article tables", #3582; agent BJ batch, 2026-12-22).

Source: Europe PMC full-text XML,
https://www.ebi.ac.uk/europepmc/webservices/rest/<PMCID>/fullTextXML. Europe PMC served
every article of this batch; the NCBI PMC fallback of pmc_article_tables_bi.py (`NCBI_ONLY`,
efetch, db=pmc) is kept and is empty here, and nothing else in the fetch or build code
differs from pmc_article_tables_bi.py.
Each article's <license> is read and must be CC BY (creativecommons.org/licenses/by/
or the words "Creative Commons Attribution (CC BY)" / "Creative Commons Attribution
License", optionally with a version) or CC0; the script stops otherwise (no exceptions in
this batch). An article whose own metadata (<article-meta>) carries a retraction link
(<related-article related-article-type="retraction-forward"> or "retracted-article") is
refused. Links of that kind inside the reference list mark a retracted *cited* paper, not
this article, so they are not read.

Tables built (CONFIGS below), from the vetting pass over the AO, AP and AQ screened-only
rows of data/covariance/held.csv (7, 19 and 15 articles; 26 built as 30 tables): critical
consciousness in sport, social justice and anti-racism efficacy of Brazilian students; four
tables of mother-father-adolescent triads in Chilean dual-earner families (work-to-family
enrichment and food monitoring; work-to-family conflict and family meals; parental
modeling and diet quality; partner support and work-life balance), each with satisfaction
with food-related life (AI disclosure silence of marketing employees, Mizrak & Karakaya
2026, was built here too and dropped on 2026-12-22, see held.csv); the 4-item and 8-item Parenting Scale with the SDQ of German parents (cells with
a raw and an overlap-adjusted value); stress reactivity, anxiety and depressive symptoms of
German managers at three time points (three Ns); identity exploration, resilience and
adaptation of Chinese first-year students in three waves; stress, emotional and peer
problems of secondary school students at three time points; group dummies, strain and
concentration in an app-based recovery training trial; fear of COVID-19, distress and
well-being of Israeli psychiatric outpatients; heart rate and heart rate variability
indices of women and men (stacked panels); allostatic load, stress and the Big Five in a
Danish midlife cohort; person-level variables of a diary study of leader helping; problematic
Facebook use, attachment and stress of adult users (the first of two tables that print one
matrix); observed anger regulation strategies of children (zero-order above, partial
correlations below the diagonal; three Ns); the nine IPPA-45 subscales of Iranian
adolescents (a square inside a larger rectangular table); cognitive ability, personality
and work engagement of MTurk workers and Mensa members (paired columns); social support,
self-compassion and distress of Jewish and Arab adults in Israel (above and below one
diagonal); perceived infection and online aggression of men and women in the United States
and in China (two studies, two tables); parental acceptance-rejection, conscientiousness,
perfectionism and vocational outcome expectations of university students (a paternal and a
maternal table of one sample); parental responses to youth distress of Chinese American
and Lao American young adults; the eight academic self-efficacy factors of undergraduates;
digital management competencies and psychosocial work factors of Italian remote workers and
of manager-team dyads; and two studies of parental leave (HILDA survey variables with
pairwise Ns; ratings of a job applicant in an experiment). The N of each is from the
caption, a table note or the article text, as noted in matrices.csv.

Parsing: as pmc_article_tables_am.py to pmc_article_tables_bi.py (whose build code this
file copies unchanged). Each table is expanded
into a grid (a cell with rowspan/colspan fills every position it spans), so the `rows` and
`cols` indices of a config are grid positions. Cells are read as text. Significance stars
are stripped; nothing else is changed. Unicode minus (U+2212) and an en dash used as a
minus are read as "-", and spaces inside a cell are dropped ("- 0.52**" -> "-0.52").
For each pair of variables the script reads both cells (row
i/column j and row j/column i): exactly one must hold a number and the other must be empty
or a dash, or both must hold the same number (a part marked `lower_only` / `upper_only`
reads one side only, when the other side prints another sample or another statistic; here
the two samples of Tannous-Haddad et al. and of Teng et al., and the zero-order half of
Rohlf & Krahe, whose lower half holds partial correlations). A matrix with
no row or column for a variable has it given as None (here: the tables whose first or last
variable has no row or column).

Build options kept from AX to BI: `strip`, `diag_extra`, `diag_rx`, `blank`, `cell_n`,
`n_fn`, `diag_n` and `label_dr`, as documented in pmc_article_tables_az.py, `pick`
(pmc_article_tables_aw.py: a cell matching a regex, of which one group is read),
`title` (a block title that must be printed at a named cell), `empty_extra`, `span_fill`
and `blank_across_parts`; here `diag_extra` (a minus sign on the diagonal), `diag_rx` (an
alpha, or the correlation of two versions of a scale, printed on the diagonal), `pick`
(the raw value of the cells Schmalbach et al. print as "0.847/0.790+"), `n_fn` (a cell's n
by a rule from a table note: Hofmann, Rohlf and Hideg et al.) and `title` (the panel titles
of Williams et al.) are used.

Printed row labels are checked against the expected labels of each part (`labels`,
or the variable names), after an optional `label_rx` that keeps the name of a label.
Printed column headers are checked too (`col_labels`). The comparison ignores everything
but letters and digits, so a footnote marker ("Physical Health a") does not count unless
it is listed. Variable names are the printed labels without their "j." / "j" numbers and
footnote letters;
the apostrophes of the family tables are written as plain apostrophes.

Mean, SD and reliability cells are read from the cell a config names; the row label of
each moment is checked the same way as the matrix rows, and the column header is checked
too (`hdr`). They become mean/sd/rel rows, values as printed (a reliability printed on
the diagonal is read by `diag_mom`; a mean or SD printed with a thousands separator, in
Hideg et al., is not read).

Diagonal cells (1, 1.00, 1.000, a dash or blank, or a value `diag_rx` allows) are written
as 1. Values are written in shortest round-trip form of the published
decimal (for example "0.40" -> "0.4", ".80" -> "0.8", "–0.00" -> "-0.0"), i.e. unchanged.

`n` is the matrix N on every row, or the n `n_fn` gives.

Usage: python3 data/covariance/pmc_article_tables_bj.py <out dir>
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
CCS = ["CR", "PE", "CA", "SJA", "SJBC", "SJSN", "SJBI", "ARE"]
FAM = lambda who, a, b, c: [f"{w}'s {v}" for v, ws in ((a, who[:2]), (b, who), (c, who)) for w in ws]
MFA = ["Mother", "Father", "Adolescent"]
WFE = FAM(MFA, "WtoFE", "monitoring", "SWFoL")
WFC = FAM(MFA, "WtoFC", "AFM", "SWFoL")
MOD = FAM(MFA, "modeling", "AHEI", "SWFoL")
PPS = ["Mothers' PPS", "Fathers' PPS", "Mothers' WLB", "Fathers' WLB", "Mothers' SWFoL", "Fathers' SWFoL",
       "Adolescents' SWFoL"]
AID = ["AI anxiety", "Fear of negative evaluation", "Perceived creativity threat", "Perceived job insecurity",
       "Psychological safety", "AI policy clarity", "AI/digital self-efficacy", "Trust in management",
       "AI disclosure silence"]
PSS = ["Overreactivity 4", "Laxness 4", "Overreactivity 8", "Laxness 8", "Emotional Symptoms (SDQ)",
       "Conduct Problems (SDQ)", "Hyperactivity (SDQ)", "Peer Problems (SDQ)", "Prosocial Behavior (SDQ)"]
PS_PICK = (r"([\u2212-]?[\d.]+)(?:/[\d.]+\+)?", 1)       # "0.847/0.790+" -> the first (unadjusted) value
KMU = [f"{v} ({t})" for v in ("Perceived stress reactivity", "Anxiety symptoms", "Depressive symptoms")
       for t in ("T0", "T1", "T2")]
KMU_T = {"T0": 155, "T1": 145, "T2": 132}                  # table note


def kmu_n(a, b):
    return min(KMU_T[a[-3:-1]], KMU_T[b[-3:-1]])


IDE = [f"{w} {v}" for v in ("exploration", "resilience", "adaptation") for w in ("W1", "W2", "W3")]
STR = [f"{v} {t}" for v in ("Stress", "Emotional problems", "Peer problems") for t in ("t1", "t2", "t3")]
REC = ["Participation in IG1", "Participation in IG2", "Participation in CG", "Strain T0", "Strain T1", "Strain T2",
       "Concentration T0", "Concentration T1", "Concentration T2"]
PSY = ["Fear of COVID-19", "Symptomatic Distress", "Interpersonal Distress", "Social Role", "Overall Distress",
       "Personal Growth", "Purpose In Life", "Self-Acceptance", "General Well-Being"]
HRV = ["HFhz", "HR", "IBI", "lnSDNN", "cvSDNN", "lnRMSSD", "cvRMSSD", "lnHF", "cvHF"]
HRV_T1 = ["Respiration", "HR", "IBI", "(ln)SDNN", "cvSDNN", "(ln)RMSSD", "cvRMSSD", "(ln)HF", "cvHF"]
HRV_R1 = [3, 4, 5, 7, 8, 10, 11, 13, 14]
HRV_G = {"women": (338, 10, "B: Women", 3, "(B) Women"), "men": (290, 20, "C: Men", 5, "(C) Men")}
ALO = ["Allostatic load", "Primary mediators", "Secondary outcomes", "Objective stress", "Subjective stress",
       "Neuroticism", "Extraversion", "Openness", "Agreeableness", "Conscientiousness"]
LEA = ["Perceived leader's helping behavior", "Thriving at work", "Voice behavior",
       "Perceived leader's role overload", "Felt obligation", "Gender", "Age in years", "Education",
       "Organizational tenure in years"]
LEA_LAB = LEA[:5] + ["aGender", "Age in years", "bEducation", "Organizational tenure in years"]
LEA_M = [0, 1, 2, 3, 4, 6, 8]                              # the variables with a printed mean and SD
FBK = ["Social comparison", "Impression management", "Self-disclosure", "Intrusive-social", "Intrusive-emotional",
       "Intrusive-risky/impulsive", "Attachment anxiety", "Attachment avoidance", "Stress"]
ANG = ["Visual focus", "Verbal focus", "Venting the anger", "Resignation", "Solution orientation",
       "Substituting the anger expression", "Verbalized cognitive strategies", "Ineffective help-seeking", "Age"]
ANG_LAB = ANG[:4] + ["Solution orientationa"] + ANG[5:]
ANG_OWN = {"Visual focus": 507, "Solution orientation": 576}   # table note; 599 otherwise
ANG_N = lambda a, b: min(ANG_OWN.get(a, 599), ANG_OWN.get(b, 599))
IPP = [f"{w} {s}" for w in ("Maternal", "Paternal", "Peer") for s in ("trust", "communication", "alienation")]
IPP_T3 = 3 * ["Trust", "Communication", "Alienation"]
GIF = ["ICAR", "Open.", "Neuro.", "Extra.", "Agree.", "Consc.", "Hon-Hum.", "UWES"]
GIF_G = {"mturk": (286, 1, "0"), "mensa": (353, 2, "1")}
DOTALPHA = r"^\.\d+$"            # an alpha printed on the diagonal as ".78" or ".8"
SCO = ["Perceived social support", "Self-compassion", "Self-coldness", "Wellbeing", "Depression", "Anxiety",
       "Stress"]
SCO_G = {"jews": (309, "upper_only", 8, "Jews"), "arabs": (187, "lower_only", 10, "Arabs")}
TE1 = ["Perceived infection", "Neuroticism", "On-line aggression", "Age", "SES", "Education"]
TE1_G = {"men": (367, "upper_only", 7, "Male"), "women": (337, "lower_only", 9, "Female")}
TE2 = ["Perceived infection", "Anxiety", "Depression", "Depressive symptoms", "On-line aggression", "Age", "SES"]
TE2_G = {"men": (574, "upper_only", 8, "Male(n = 574)"), "women": (1377, "lower_only", 10, "Female(n = 1377)")}
GUL_F = ["Father warmth", "Father hostility", "Father neglect", "Father undifferentiated", "Conscientiousness",
         "Parental expectations", "Parental criticism", "VOE"]
GUL_M = ["Mother Warmth", "Mother Hostility", "Mother Neglect", "Mother Undifferentiated", "Conscientiousness",
         "Parental Expectations", "Parental Criticism", "VOE"]
YAS = ["Parental stigma towards youth", "Parental supportiveness", "Enduring and overcoming distress",
       "Hiding mental distress from others", "Parental Silence", "Stigmatizing Attitudes Towards Mental Illness",
       "Depressive Symptoms", "Somatic Symptoms"]
ASE = ["PAA", "LS", "IR", "WG", "MRT", "SL", "SM", "MTW"]
DM4 = ["Supportive ICT-mediated interaction", "Avoiding abusive ICT adoption", "Demands", "Control",
       "Supervisors Support", "Role"]
DM5 = ["Supportive ICT-mediated interaction (manager)", "Avoiding abusive ICT adoption (manager)",
       "Supportive ICT-mediated interaction (team)", "Avoiding abusive ICT adoption (team)",
       "Superior Support (team)", "Role (team)", "Demands (team)", "Control (team)"]
DM5_LAB = ["Supportive ICT-mediated interaction (manger)"] + DM5[1:]    # "(manger)" as printed
HIL = ["Baseline annual income", "Post-leave weekly work hours", "Returning year",
       "Parental leave length (in years)", "Occupation: Men-dominated vs. others",
       "Occupation: Women-dominated vs. others", "Occupation: Gender-neutral vs. others",
       "Post-leave annual income"]
HIL_OWN = {HIL[0]: 497, HIL[1]: 589}                       # table note; 657 otherwise
HIL_N = lambda a, b: min(HIL_OWN.get(a, 657), HIL_OWN.get(b, 657))
AGY = ["Agency", "Communality", "Leadership Effectiveness", "Hireability", "Salary Recommendation"]


CONFIGS = [
    # --- the AO screened-only row (7 articles left), in the order of that row ---
    # Peixoto et al. (2025), Table 2: Pearson (text), lower triangle; the three CCSS factors of
    # the initial version with the social justice and anti-racism scales; the diagonal of the
    # three CCSS factors prints the correlation between the initial and the brief version of
    # the factor (not read), and the upper triangle, which the note says holds the brief
    # version, is empty; N = 263 (text); M (SD) column.
    square("PMC12031679", "Table 2", "peixoto_2025_critconsc8", 263, CCS, seq(2, 9), seq(2, 9), 1, CCS,
           diag_rx=r"^0\.9\d\d\*\*$",
           moments=msd("Table 2", CCS, seq(2, 9), 1, 1, "x\u0304 (\u00b1)", MSD_M, MSD_SD)),
    # Schnettler et al. (2022, Nutrients), Table 2: Pearson (table note), upper triangle;
    # mother-father-adolescent triads, N = 430 families (caption); M (SD) column.
    square("PMC9572603", "Table 2", "schnettler_2022_wtofemonitor8", 430, WFE, seq(2, 9), seq(2, 9), 1, NUMS(1, 8),
           label_rx=DOTNUM, moments=msd("Table 2", WFE, seq(2, 9), 1, 0, "M (SD)", MSD_M, MSD_SD, label_rx=DOTNUM)),
    # Schnettler et al. (2021), Table 2: upper triangle; triads, N = 473 families (caption).
    square("PMC8716810", "Table 2", "schnettler_2021_wtofcmeals8", 473, WFC, seq(2, 9), seq(2, 9), 1, NUMS(1, 8),
           label_rx=DOTNUM, moments=msd("Table 2", WFC, seq(2, 9), 1, 0, "M (SD)", MSD_M, MSD_SD, label_rx=DOTNUM)),
    # Schnettler et al. (2022, Frontiers in Nutrition), Table 2: upper triangle; triads, N = 430
    # families (caption), the same families as the Nutrients article above.
    square("PMC9158745", "TABLE 2", "schnettler_2022_modelingdiet8", 430, MOD, seq(2, 9), seq(2, 9), 1, NUMS(1, 8),
           label_rx=DOTNUM, diag_extra=MINUS,
           moments=msd("TABLE 2", MOD, seq(2, 9), 1, 0, "M (SD)", MSD_M, MSD_SD, label_rx=DOTNUM)),
    # --- the AP screened-only row (19 articles), in the order of that row ---
    # Mizrak & Karakaya (2026), Table 9, PMC13295997: built here as mizrak_2026_aidisclosure9 and
    # dropped on 2026-12-22 before release (deleted from the irw_cov draft; the reported
    # statistics do not look like survey data, see held.csv). Kept commented out so the batch
    # does not rebuild it.
    # square("PMC13295997", "Table 9", "mizrak_2026_aidisclosure9", 635, AID, seq(1, 9), seq(1, 9), 0, NUMS(1, 9),
    #        label_rx=DOTNUM,
    #        moments=mom("mean", "Table 4", AID, seq(1, 9), 2, 0, "Mean") + mom("sd", "Table 4", AID, seq(1, 9), 3, 0, "SD")
    #        + mom("rel", "Table 7", AID, seq(2, 9) + [1], 3, 0, "Cronbach\u2019s \u03b1")),
    # Schmalbach et al. (2026), Table 2 (Sample 2): lower triangle with Cronbach's alpha on the
    # diagonal; the two cells between a 4-item scale and its 8-item parent print the raw value
    # and one adjusted for item overlap ("0.847/0.790+"): the raw value is read; N = 3133 (text).
    square("PMC12982417", "Table 2", "schmalbach_2026_parentingsdq9", 3133, PSS, seq(1, 9), seq(1, 9), 0, NUMS(1, 9),
           label_rx=DOTNUM, diag_rx=r"^0\.\d{3}$", pick=PS_PICK,
           moments=diag_mom("Table 2", PSS, seq(1, 9), seq(1, 9), 0, NUMS(1, 9), r"^(0\.\d{3})$", label_rx=DOTNUM)),
    # Hofmann et al. (2026), Table 1: lower triangle with Cronbach's alpha in parentheses on the
    # diagonal; N = 155 at T0, 145 at T1 and 132 at T2 (table note): a cell carries the smaller
    # of its two time points' N; M and SD columns.
    square("PMC12849744", "Table 1", "hofmann_2026_stresstraining9", 155, KMU, seq(1, 9), seq(3, 11), 0, NUMS(1, 9),
           label_rx=DOTNUM, diag_rx=PAR2, n_fn=kmu_n,
           moments=mom("mean", "Table 1", KMU, seq(1, 9), 1, 0, "M", label_rx=DOTNUM)
           + mom("sd", "Table 1", KMU, seq(1, 9), 2, 0, "SD", label_rx=DOTNUM)
           + diag_mom("Table 1", KMU, seq(1, 9), seq(3, 11), 0, NUMS(1, 9), PAREN, label_rx=DOTNUM)),
    # Chen & Huang (2026), Table 1: lower triangle with a 1 diagonal; N = 665 students with
    # valid responses at all three waves (text); M and SD columns.
    square("PMC13393315", "Table 1", "chen_2026_identityexplor9", 665, IDE, seq(1, 9), seq(3, 11), 0, NUMS(1, 9),
           moments=mom("mean", "Table 1", IDE, seq(1, 9), 1, 0, "M") + mom("sd", "Table 1", IDE, seq(1, 9), 2, 0, "SD")),
    # Cavar Miskovic et al. (2025), Table 3: lower triangle with a dash diagonal (the last
    # variable has no column); N = 1618 students with data in at least two of three waves
    # (text), an upper bound; M, SD and alpha from Table 2.
    square("PMC12733919", "Table 3", "cavarmiskovic_2025_stressintern9", 1618, STR, seq(1, 9), seq(2, 9) + [None], 0,
           NUMS(1, 8), label_col=1,
           moments=mom("mean", "Table 2", STR, seq(1, 3) + seq(7, 12), 1, 0, "M")
           + mom("sd", "Table 2", STR, seq(1, 3) + seq(7, 12), 2, 0, "SD")
           + mom("rel", "Table 2", STR, seq(1, 3) + seq(7, 12), 7, 0, "Reliability (Alpha)")),
    # Hartner-Tiefenthaler & Schoellbauer (2023), Table 4: lower triangle; three group dummies
    # (blank diagonal) and strain and concentration at three time points with Cronbach's alpha
    # in parentheses on the diagonal; N = 102 (text), an upper bound.
    square("PMC10645929", "Table 4", "hartnertiefenthaler_2023_recoveryapp9", 102, REC, seq(1, 9), seq(1, 9), 0,
           NUMS(1, 9), label_rx=SPNUM, diag_rx=PAR2,
           moments=diag_mom("Table 4", REC[3:], seq(4, 9), seq(4, 9), 0, NUMS(4, 9), PAREN, label_rx=SPNUM)),
    # Grossman-Giron et al. (2022), Table 2: Pearson (text), lower triangle with a blank
    # diagonal (the last variable has no column); n = 55 (caption).
    square("PMC9198221", "TABLE 2", "grossmangiron_2022_covidpatients9", 55, PSY, seq(1, 9), seq(2, 9) + [None], 0,
           NUMS(1, 8), label_col=1),
] + [
    # Williams et al. (2021), Table 2, panels B (338 women) and C (290 men) (table note; text);
    # panel A (the full sample, n = 628) pools the two and is not built; M and SD from Table 1.
    square("PMC8831346", "Table 2", "williams_2021_hrvchronotropy9", n, HRV, seq(r0 + 1, r0 + 9), seq(1, 9), r0,
           NUMS(1, 9), label_rx=DOTNUM, group=g, title=(r0, 0, tt),
           moments=mom("mean", "Table 1", HRV, HRV_R1, mc, 0, mh, labels=HRV_T1)
           + mom("sd", "Table 1", HRV, HRV_R1, mc + 1, 0, mh, labels=HRV_T1))
    for g, (n, r0, tt, mc, mh) in HRV_G.items()
] + [
    # Christensen et al. (2019), Table 3: lower triangle with a dash diagonal (the last
    # variable has no column); N = 5512 participants with allostatic load scores (text), an
    # upper bound (up to 1.5% missing per variable).
    square("PMC6749483", "Table 3", "christensen_2019_allostatic10", 5512, ALO, seq(1, 10), seq(1, 9) + [None], 0,
           NUMS(1, 9), label_rx=DOTNUM),
    # Chen et al. (2020), Table 4: between-individual correlations (daily variables aggregated
    # to the person), lower triangle with Cronbach's alpha in parentheses on the diagonal;
    # N = 51 (table note); Mean and S.D. rows (not printed for gender and education).
    square("PMC7554307", "TABLE 4", "chen_2020_leaderhelping9", 51, LEA, seq(1, 9), seq(1, 9), 0, NUMS(1, 9),
           labels=LEA_LAB, label_rx=DOTNUM, diag_rx=PAR3, diag_extra=MINUS,
           moments=diag_mom("TABLE 4", LEA[:5], seq(1, 5), seq(1, 5), 0, NUMS(1, 5), PAREN, label_rx=DOTNUM)
           + row_mom("mean", "TABLE 4", sub(LEA, LEA_M), 10, [i + 1 for i in LEA_M], "Mean", 0,
                     [str(i + 1) for i in LEA_M])
           + row_mom("sd", "TABLE 4", sub(LEA, LEA_M), 11, [i + 1 for i in LEA_M], "S.D.", 0,
                     [str(i + 1) for i in LEA_M])),
    # Flynn et al. (2018), Table 3: Pearson (text), the square of variables 1 to 9 (lower
    # triangle); Table 4 continues the matrix with variables 10 to 17 and is not read (see
    # held.csv); N = 717 complete data sets (text); Mean and SD from Table 2.
    square("PMC6085659", "Table 3", "flynn_2018_facebookattach9", 717, FBK, seq(1, 9), seq(1, 9), 0, NUMS(1, 9),
           label_rx=DOTNUM,
           moments=mom("mean", "Table 2", FBK, seq(1, 9), 1, 0, "Mean") + mom("sd", "Table 2", FBK, seq(1, 9), 2, 0, "SD")),
    # Rohlf & Krahe (2015), Table 2: zero-order correlations above the diagonal (read), partial
    # correlations controlled for age and gender below it (not read); N = 599, with 507 for
    # visual focus and 576 for solution orientation (table note); M (SD) column.
    square("PMC4408751", "Table 2", "rohlf_2015_angerregulation9", 599, ANG, seq(1, 9), seq(3, 11), 0,
           [f"{i}." for i in seq(1, 9)], labels=ANG_LAB, label_rx=DOTNUM, n_fn=ANG_N, part_kw={"upper_only": True},
           moments=msd("Table 2", ANG, seq(1, 9), 2, 0, "M (SD)", MSD_M, MSD_SD, labels=ANG_LAB, label_rx=DOTNUM)),
    # Habibi Asgarabad et al. (2025), Table 4: the square of the nine IPPA-45 subscales (lower
    # triangle, 1 diagonal); the behaviour-problem, age and academic rows are printed only
    # against those nine (rectangular) and are not read; N = 1531 (caption); alpha and total
    # M (SD) from Table 3.
    square("PMC12676784", "Table 4", "habibiasgarabad_2025_ippa9", 1531, IPP, seq(1, 9), seq(1, 9), 0, NUMS(1, 9),
           label_rx=DOTNUM,
           moments=msd("Table 3", IPP, seq(2, 10), 10, 1, "TotalM (SD)", MSD_M, MSD_SD, labels=IPP_T3, label_col=1)
           + mom("rel", "Table 3", IPP, seq(2, 10), 4, 1, "Alpha", labels=IPP_T3, label_col=1)),
] + [
    # Macke et al. (2022), Table 2: two samples in paired columns ("0" = MTurk, n = 286; "1" =
    # Mensa, n = 353; table note, Table 1), lower triangle with Cronbach's alpha on the
    # diagonal (the last variable has no column); M and SD from Table 1.
    square("PMC9680218", "Table 2", "macke_2022_giftedengage8", n, GIF, seq(2, 9), seq(c0, c0 + 12)[::2] + [None], 1,
           7 * [code], label_rx=DOTNUM, diag_rx=DOTALPHA, group=g,
           moments=diag_mom("Table 2", GIF[:7], seq(2, 8), seq(c0, c0 + 12)[::2], 1, 7 * [code], r"^(\.\d+)$",
                            label_rx=DOTNUM)
           + (mom("mean", "Table 1", GIF, seq(1, 15)[::2], 2, 0, "M") + mom("sd", "Table 1", GIF, seq(1, 15)[::2], 3, 0, "SD")
              if g == "mturk" else
              mom("mean", "Table 1", GIF, seq(2, 16)[::2], 2, 0, "M", labels=8 * ["1"], label_col=1)
              + mom("sd", "Table 1", GIF, seq(2, 16)[::2], 3, 0, "SD", labels=8 * ["1"], label_col=1)))
    for g, (n, c0, code) in GIF_G.items()
] + [
    # --- the AQ screened-only row (15 articles), in the order of that row ---
    # Tannous-Haddad et al. (2024), Table 1: the Jewish sample above the diagonal (n = 309) and
    # the Arab sample below it (n = 187) (table note; text); M and SD columns per sample.
    square("PMC11705619", "Table 1", "tannoushaddad_2024_selfcompassion7", n, SCO, seq(2, 8), seq(1, 7), 1, NUMS(1, 7),
           label_rx=SPNUM, group=g, part_kw={side: True},
           moments=mom("mean", "Table 1", SCO, seq(2, 8), mc, 0, mh, label_rx=SPNUM)
           + mom("sd", "Table 1", SCO, seq(2, 8), mc + 1, 0, mh, label_rx=SPNUM))
    for g, (n, side, mc, mh) in SCO_G.items()
] + [
    # Teng et al. (2021), Table 1 (Study 1, US residents): men above the diagonal (n = 367),
    # women below it (n = 337) (table note and header); M and SD columns per gender.
    square("PMC8391821", "Table 1", "teng_2021_covidaggressus6", n, TE1, seq(3, 8), seq(1, 6), 1, NUMS(1, 6),
           label_rx=DOTNUM, group=g, part_kw={side: True},
           moments=mom("mean", "Table 1", TE1, seq(3, 8), mc, 0, mh, label_rx=DOTNUM)
           + mom("sd", "Table 1", TE1, seq(3, 8), mc + 1, 0, mh, label_rx=DOTNUM))
    for g, (n, side, mc, mh) in TE1_G.items()
] + [
    # Teng et al. (2021), Table 2 (Study 2, Chinese residents outside Hubei): men above the
    # diagonal (n = 574), women below it (n = 1377).
    square("PMC8391821", "Table 2", "teng_2021_covidaggresscn7", n, TE2, seq(2, 8), seq(1, 7), 0, NUMS(1, 7),
           label_rx=DOTNUM, group=g, part_kw={side: True},
           moments=mom("mean", "Table 2", TE2, seq(2, 8), mc, 0, mh, label_rx=DOTNUM)
           + mom("sd", "Table 2", TE2, seq(2, 8), mc + 1, 0, mh, label_rx=DOTNUM))
    for g, (n, side, mc, mh) in TE2_G.items()
] + [
    # Gultekin & Duru (2026), Tables 1 and 2: Pearson (text), the paternal and the maternal
    # model variables of one sample (two tables; the four non-parent variables are printed in
    # both with the same values); lower triangle; N = 729 (text); M and SD rows.
    square("PMC13493379", lab, tab, 729, names, seq(1, 8), seq(1, 8), 0, NUMS(1, 8),
           moments=row_mom("mean", lab, names, 9, seq(1, 8), "M", 0, NUMS(1, 8))
           + row_mom("sd", lab, names, 10, seq(1, 8), "SD", 0, NUMS(1, 8)))
    for lab, tab, names in (("Table 1", "gultekin_2026_fathervoe8", GUL_F), ("Table 2", "gultekin_2026_mothervoe8", GUL_M))
] + [
    # Yasui & Jeong (2026), Table 4 (Sample 2): lower triangle with a 1.00 diagonal; n = 243
    # (text); Mean (SD) and internal consistency rows.
    square("PMC12953297", "Table 4", "yasui_2026_mhsocialization8", 243, YAS, seq(1, 8), seq(1, 8), 0, PAR(1, 8),
           label_rx=PARNUM,
           moments=row_msd("Table 4", YAS, 9, seq(1, 8), "Mean (SD)", 0, PAR(1, 8), MSD_M, MSD_SD)
           + row_mom("rel", "Table 4", YAS, 10, seq(1, 8), "Internal Consistency (Sample 2)", 0, PAR(1, 8))),
    # Greco et al. (2022), Table 3: the square of the eight academic self-efficacy factors
    # (lower triangle; the first variable has no row); the experience and exam rows are
    # printed only against those eight (rectangular) and are not read; N = 831 (text), an
    # upper bound.
    square("PMC8793353", "TABLE 3", "greco_2022_academicselfeff8", 831, ASE, [None] + seq(1, 7), seq(1, 8), 0, ASE),
    # Cioffi et al. (2025), Table 4: lower triangle with a dash diagonal (the last variable has
    # no column); N = 247 remote workers (text); Mean (SD) and alpha columns.
    square("PMC11855444", "Table 4", "cioffi_2025_dmcworkers6", 247, DM4, seq(1, 6), seq(2, 6) + [None], 0, NUMS(1, 5),
           label_rx=DOTNUM,
           moments=msd("Table 4", DM4, seq(1, 6), 1, 0, "Mean (SD)", MSD_M, MSD_SD, label_rx=DOTNUM)
           + mom("rel", "Table 4", DM4, seq(1, 6), 7, 0, "\u03b1", label_rx=DOTNUM)),
    # Cioffi et al. (2025), Table 5: 50 manager-team dyads (text): managers' self-ratings and
    # their teams' aggregated ratings; lower triangle (the last variable has no column).
    square("PMC11855444", "Table 5", "cioffi_2025_dmcteams8", 50, DM5, seq(1, 8), seq(2, 8) + [None], 0, NUMS(1, 7),
           labels=DM5_LAB, label_rx=DOTNUM,
           moments=msd("Table 5", DM5, seq(1, 8), 1, 0, "Mean (SD)", MSD_M, MSD_SD, labels=DM5_LAB, label_rx=DOTNUM)
           + mom("rel", "Table 5", DM5, seq(1, 8), 11, 0, "\u03b1", labels=DM5_LAB, label_rx=DOTNUM)),
    # Hideg et al. (2024), Table 2 (Study 1, HILDA): lower triangle with a blank diagonal (the
    # last variable has no column); pairwise deletion with N = 497 for baseline income, 589 for
    # post-leave weekly work hours and 657 for the other variables (table note); Mean and S.D.
    # columns (the two income rows are printed with thousands separators and are not read).
    square("PMC11485035", "Table 2", "hideg_2024_parentalleave8", 657, HIL, seq(1, 8), seq(3, 9) + [None], 0, NUMS(1, 7),
           label_rx=DOTNUM, n_fn=HIL_N,
           moments=mom("mean", "Table 2", HIL[1:7], seq(2, 7), 1, 0, "Mean", label_rx=DOTNUM)
           + mom("sd", "Table 2", HIL[1:7], seq(2, 7), 2, 0, "S.D.", label_rx=DOTNUM)),
    # Hideg et al. (2024), Table 4 (Study 3): lower triangle with a blank diagonal (the last
    # variable has no column); n = 163 (column header; text); overall M (SD) column (salary
    # recommendation is printed with a thousands separator and is not read).
    square("PMC11485035", "Table 4", "hideg_2024_leaveagency5", 163, AGY, seq(1, 5), seq(4, 7) + [None], 0, NUMS(1, 4),
           label_rx=DOTNUM,
           moments=msd("Table 4", AGY[:4], seq(1, 4), 3, 0, "Overall (n = 163)", MSD_M, MSD_SD, label_rx=DOTNUM)),
    # Schnettler et al. (2025, Nutrients), Table 2: upper triangle with a 1 diagonal; triads,
    # N = 516 families (caption of Table 1; text), the same families as
    # schnettler_2025_wtofctriad9; M (SD) column.
    square("PMC11945145", "Table 2", "schnettler_2025_ppswlbtriad7", 516, PPS, seq(2, 8), seq(6, 12), 1, NUMS(1, 7),
           label_rx=DOTNUM, moments=msd("Table 2", PPS, seq(2, 8), 2, 0, "M (SD)", MSD_M, MSD_SD, label_rx=DOTNUM)),
]


DIAG = {"1", "-", "–", "—", "‐", "", "1.00", "1.0", "1.000", "1.0000"}
EMPTY = {"", "-", "–", "—", "‐", "--"}


# Articles for which Europe PMC serves no full-text XML are read from NCBI PMC (efetch), which
# wraps the same <article> in a <pmc-articleset> (pmc_article_tables_bi.py); none in this batch.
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
        raise SystemExit("usage: python3 pmc_article_tables_bj.py <out dir>")
    main(sys.argv[1])

