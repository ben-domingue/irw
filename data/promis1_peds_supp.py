#!/usr/bin/env python3
# Source: Harvard Dataverse, PROMIS 1 Pediatric Supplement.
#   https://doi.org/10.7910/DVN/IBWSUD  (PROMIS1_Peds_Supplement.sav,
#   "PROMIS1_Peds_Supplement codebook.doc", "peds supplement item name
#   guide.xlsx", Pediatrics_Supplement_Proposal_Submitted_081508.doc)
# Data DOI: 10.7910/DVN/IBWSUD
# License: CC0 1.0, no terms of use, no restricted files (Dataverse dataset
#   API, checked 2026-12-16). The download is behind a guestbook that asks
#   for contact details only, so this script does not fetch: download the
#   files by hand (answering the guestbook truthfully) and pass the folder:
#       python3 data/promis1_peds_supp.py /path/to/IBWSUD
#   Downloading from Harvard Dataverse is under its API and General Terms of
#   Use (see data/README.md). Approved for IRW by Ben, 2026-12-16.
# Study: the PROMIS 1 pediatric item-bank data. Per the Dataverse
#   description it is "the data used to calibrate PROMIS pediatric measures":
#   children aged 5-17 from the general population and with chronic disease,
#   plus parent-proxy dyads. The `group` variable names the samples: Orig NC
#   and Orig TX (the original wave 1 testing, one form per child), six chronic
#   disease samples (obesity, cancer, kidney, rehabilitation, rheumatic,
#   sickle cell; whole-bank forms 1-4 plus new items, per the proposal),
#   Parent-Proxy (child/parent dyads) and Aim 6 (asthma / no asthma, with a
#   retest wave for 54 children). Children self-report from age 8; proxies
#   report on children aged 5-17.
#
# Rows: one row of the .sav is one child (in the Parent-Proxy group, one
#   child/parent dyad, holding the child's self-report and the parent's proxy
#   report side by side). The source ID is NOT a person key: it is numbered
#   within form and sample, and the same ID carries different ages and
#   genders on different rows (5,164 of 7,423 rows share an ID). id is
#   therefore the row number (1..7423, in file order), shared between the
#   self-report and proxy tables, so a dyad's child and parent have the same
#   id. Retest rows (w2_*) are the same Aim 6 children: wave = 2.
#
# Tables: one per item bank, separately for self-report and proxy. The bank
#   is the domain prefix of each item's SPSS variable label (Anger, Anxiety,
#   Depression, Tired / Lack of Energy, Pain, Mobility, Upper Extremity, Peer
#   Rel, Asthma); proxy items take their bank from the matching self-report
#   column (proxy labels carry no domain). "Tired" and "Lack of Energy" items
#   form one fatigue table with itemcov_facet. Pain is pain interference.
#   Items are the source column names (proxy items keep their P prefix:
#   the anger labels of f1_emot_anger3/5/8/10 differ between child and proxy,
#   so a shared name is not proof of a shared item).
#   Label typo accepted: f2_emot_depr1 is labelled "Anxiety:" but is "I felt
#   too sad to eat." and named depr; it goes with depression.
#   HELD (not shipped): f3_phys_mobil4 / Pf3_phys_mobil4 / w2_f3_phys_mobil4,
#   named as a mobility item but labelled "Upper Extremity: I needed help with
#   a bath." on the trouble scale; its bank is ambiguous.
#
# Responses are RAW codes 0-4 as stored; no reverse scoring. Most items are
#   0 = Never .. 4 = Almost Always or 0 = Not able to do .. 4 = With no
#   trouble; the asthma items and two mobility items (f3_phys_mobil5,
#   f4_phys_mobil7: walker/cane, wheelchair) run 0 = Almost Always .. 4 =
#   Never, as labelled. No missing-value codes occur in the item columns.
#
# Covariates: child's age (99 = missing), gender (1 male / 2 female, 99
#   missing), sample (the `group` variable), asthma (Aim 6 only); a covariate
#   with one value or none in a table is dropped from it (the proxy tables
#   are all Parent-Proxy, so carry age and gender only). NOT carried:
#   the source ID, the dyad/form flags (kid, F1thruF4Kid) and wave2 (encoded
#   as wave). The deposit has no dates, free text or other identifiers.
#
# Item text: NOT extracted (PROMIS wording is HealthMeasures', ruling
#   2026-09-05).

import re
import sys
from pathlib import Path

import pandas as pd
import pyreadstat

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
SAV = "PROMIS1_Peds_Supplement.sav"
PREFIX = "promis1peds"

BANK = {  # label domain prefix -> (table stem, facet)
    "Anger": ("anger", None),
    "Anxiety": ("anxiety", None),
    "Depression": ("depression", None),
    "Tired": ("fatigue", "tired"),
    "Lack of Energy": ("fatigue", "lack_of_energy"),
    "Pain": ("pain_interference", None),
    "Mobility": ("mobility", None),
    "Upper Extremity": ("upper_extremity", None),
    "Peer Rel": ("peer_relationships", None),
    "Asthma": ("asthma", None),
    "Athma": ("asthma", None),  # typo in fa_asth_phys1's label
}
LABEL_FIX = {"f2_emot_depr1": "Depression"}  # labelled "Anxiety:", text is sadness
HELD = {"f3_phys_mobil4"}
SAMPLE = {1: "chronic_obesity", 2: "chronic_cancer", 3: "chronic_kidney",
          4: "chronic_rehab", 5: "chronic_rheumatic", 6: "chronic_sickle_cell",
          7: "orig_nc", 8: "orig_tx", 9: "parent_proxy_dyad", 10: "aim6_asthma"}
EXPECTED_ITEMS = {  # stem -> (self-report, proxy)
    "anger": (11, 5), "anxiety": (20, 15), "depression": (15, 14),
    "fatigue": (36, 34), "pain_interference": (20, 13), "mobility": (26, 23),
    "upper_extremity": (33, 28), "peer_relationships": (15, 15), "asthma": (17, 17),
}
COVS = ["cov_age", "cov_gender", "cov_sample", "cov_asthma"]
CHILD_RE = re.compile(r"^((f\d|fa)_.+|.+_new\d+)$")


def classify(meta):
    """Self-report column -> (stem, facet) from the label's domain prefix."""
    out = {}
    for c in meta.column_names:
        if not CHILD_RE.match(c) or c in HELD:
            continue
        lab = meta.column_names_to_labels[c] or ""
        dom = LABEL_FIX.get(c, lab.split(":", 1)[0].strip())
        assert dom in BANK, (c, lab)
        out[c] = BANK[dom]
    return out


def build(raw_dir: Path):
    d, meta = pyreadstat.read_sav(str(raw_dir / SAV))
    assert d.shape == (7423, 486), d.shape
    d = d.reset_index(drop=True)
    vl = meta.variable_value_labels
    assert vl["group"] == {float(k): v for k, v in {
        1: "Chronic: Obesity", 2: "Chronic: Cancer", 3: "Chronic: Kidney",
        4: "Chronic: Rehab", 5: "Chronic: Rheum", 6: "Chronic: Sickle cell",
        7: "Orig: NC", 8: "Orig: TX", 9: "Parent-Proxy", 10: "Aim 6"}.items()}
    base = pd.DataFrame({
        "id": d.index + 1,
        "cov_age": d["Child_Age"].where(d["Child_Age"] != 99).astype("Int64"),
        "cov_gender": d["Child_Gender"].map({1: "male", 2: "female"}),
        "cov_sample": d["group"].map(SAMPLE),
        "cov_asthma": d["asthma"].map({0: "no", 1: "yes"}),
    })
    assert base["cov_sample"].notna().all()
    assert set(base["cov_age"].dropna()) <= set(range(5, 18))

    child = classify(meta)
    proxy = {"P" + c: v for c, v in child.items() if "P" + c in d.columns}
    assert not [c for c in d.columns if c.startswith("P") and c not in proxy
                and c[1:] not in HELD], "unclassified proxy column"
    retest = {c: child[c[3:]] for c in d.columns
              if c.startswith("w2_") and c[3:] not in HELD}
    assert all(c[3:] in child or c[3:] in HELD for c in d.columns if c.startswith("w2_"))
    assert set(d.loc[d[list(retest)].notna().any(axis=1), "group"]) == {10}

    def melt(cols, item_of, wave):
        parts = []
        for col in cols:
            x = base.copy()
            x["item"] = item_of(col)
            x["resp"] = d[col]
            x["wave"] = wave
            x = x.dropna(subset=["resp"])
            assert x["resp"].isin([0, 1, 2, 3, 4]).all(), col
            parts.append(x)
        return parts

    tables = {}
    for stem, (n_self, n_proxy) in EXPECTED_ITEMS.items():
        # self-report, with the Aim 6 retest as wave 2
        cs = [c for c, (s, _) in child.items() if s == stem]
        rs = [c for c, (s, _) in retest.items() if s == stem]
        parts = melt(cs, lambda c: c, 1) + melt(rs, lambda c: c[3:], 2)
        facet = {c: f for c, (s, f) in child.items() if s == stem}
        tables[f"{PREFIX}_{stem}"] = (pd.concat(parts, ignore_index=True), n_self, facet, False)
        ps = [c for c, (s, _) in proxy.items() if s == stem]
        pfacet = {c: f for c, (s, f) in proxy.items() if s == stem}
        tables[f"{PREFIX}_{stem}_proxy"] = (
            pd.concat(melt(ps, lambda c: c, 1), ignore_index=True), n_proxy, pfacet, True)
    return tables


def finish(name, t, n_items, facet, is_proxy):
    assert t["item"].nunique() == n_items, (name, t["item"].nunique())
    has_retest = (t["wave"] == 2).any()
    # proxy rows are all the Parent-Proxy sample, so cov_sample is constant and
    # cov_asthma (Aim 6 only) empty there: drop covariates that say nothing
    covs = [c for c in COVS if t[c].nunique() > 1]
    cols = ["id", "item", "resp"] + (["wave"] if has_retest else []) + covs
    if any(facet.values()):
        t["itemcov_facet"] = t["item"].map(facet)
        assert t["itemcov_facet"].notna().all(), name
        cols.append("itemcov_facet")
    t = t[cols].copy()
    t["resp"] = t["resp"].astype(int)
    key = ["id", "item"] + (["wave"] if has_retest else [])
    t = t.sort_values(key).reset_index(drop=True)
    assert not t.duplicated(key).any(), name
    if t["id"].nunique() < 100:
        return f"{name}: SKIPPED, {t['id'].nunique()} ids (< 100)"
    pv = {i: [0, 1, 2, 3, 4] for i in t["item"].unique()}
    cl = {i: name for i in t["item"].unique()}
    checks = run_qc(t, permitted_values=pv, item_constructs=cl)
    fails = [(c.name, c.detail) for c in checks if c.status == "fail"]
    assert not fails, (name, fails)
    report = irw_validate.validate_frame(
        t, label=name, profile="upload",
        context={"permitted_values": pv, "item_constructs": cl})
    assert report.conforms and not report.errors, \
        (name, [(f.check, f.message) for f in report.errors])
    for f in report.findings:
        print(f"    [{f.severity}] {name} {f.check}: {f.message}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t.to_csv(OUT_DIR / f"{name}.csv", index=False)
    w2 = f" retest_ids={t.loc[t['wave'] == 2, 'id'].nunique()}" if has_retest else ""
    return (f"{name}.csv: rows={len(t)} ids={t['id'].nunique()} "
            f"items={t['item'].nunique()}{w2}")


def convert(argv) -> None:
    if len(argv) != 1:
        sys.exit("usage: promis1_peds_supp.py <folder holding " + SAV + ">")
    tables = build(Path(argv[0]))
    for name in sorted(tables):
        print(finish(name, *tables[name]))


if __name__ == "__main__":
    convert(sys.argv[1:])
