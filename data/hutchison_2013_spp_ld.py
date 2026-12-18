#!/usr/bin/env python3
# Semantic Priming Project (SPP), lexical decision task: primed visual lexical
# decision on 1,661 English target words and 1,661 matched nonwords, run at
# four US universities (Montana State, Washington University in St. Louis,
# SUNY Albany, Nebraska Omaha) with 512 adults over two sessions.
#   hutchison_2013_spp_ld   primed lexical decision, trial level
# Hutchison, K. A., Balota, D. A., Neely, J. H., Cortese, M. J.,
# Cohen-Shikora, E. R., Tse, C.-S., Yap, M. J., Bengson, J. J., Niemeyer, D.,
# & Buchanan, E. (2013). The semantic priming project. Behavior Research
# Methods, 45(4), 1099-1114. doi:10.3758/s13428-012-0304-z
# Data: https://www.montana.edu/attmemlab/spp.html ("all ldt subs_all
# trials3.xlsx" and "LDT subject database.xlsx"). The page sets no licence;
# Keith Hutchison granted IRW permission by email on 2026-12-15, shared as
# CC BY 4.0 (licenseinfo/emails/hutchison_spp_2026-12-15.txt).
#
# Design (paper, Procedure): each trial is a prime word in upper case for
# 150 ms, a blank of 50 or 1,050 ms (SOA 200 or 1,200 ms), then a lower-case
# target until a response or 3,000 ms. Each person saw 1,661 targets over two
# sessions (830/831 trials each), one 200-ms and one 1,200-ms SOA block per
# session. Half the targets were switched to their matched nonword for each
# person, so a word and its nonword are different items. Practice and buffer
# trials are not in the source file.
#
# Encoding (person-first, as for the other lexical decision tables):
#   id   = source Subject (1-512); same numbering as the subject database
#   item = the target string as shown (lower case). Excel stored the targets
#          "true" and "false" as TRUE / FALSE; they are lower-cased back.
#   resp = source target.ACC (1 correct word/nonword decision)
#   rt   = target.RT / 1000, seconds. Empty when the source RT is 0 (3,090
#          trials: 3,074 errors, mostly no response before the 3,000 ms
#          deadline, and 16 marked correct) and on the one trial with RT
#          missing (#NULL!).
#   trial_session = source Session (1 or 2, different days)
#   trial_number  = source Trial, position within the session
#   trial_soa     = 200 or 1200 (ms): source isi (blank, 50 / 1,050) + 150
#   trial_prime   = the prime string as shown (upper case)
#   trial_prime_condition = for word targets, from the source primecond
#          (checked against the source type and rel columns):
#          1 first_related, 2 other_related, 3 first_unrelated,
#          4 other_unrelated (prime is the target's first associate or another
#          associate, re-paired with another target when unrelated). For
#          nonword targets it is "nonword": the source primecond there does
#          not mark relatedness (type and rel are "nw").
#   trial_list    = the counterbalancing list (1-32) from ExperimentName
#          ("List<n>Session<s>"); 5 people have a different list in each
#          session.
#   itemcov_lexicality = word / nonword (source lexicality 1 / 2)
#   cov_* = from the LDT subject database, as given: school, age, gender
#          (lower-cased; one "wf" kept), education (years), Woodcock-Johnson
#          III passage comprehension (passage), synonym (vocaba), antonym
#          (vocabb) and analogy (vocabc) scores, Morningness-Eveningness
#          Questionnaire score (meq), Automated Operation Span (ospan),
#          antisaccade proportion correct (saccade), Stroop RT effect in ms
#          (stroop) and Stroop error effect as a proportion (stroop_err).
#          Means for all ten scores equal the lexical decision column of the
#          paper's Table 1 (asserted below). The subjects were undergraduates,
#          but nine ages are impossible (0, 1, 1, 2, 5, 8, 9, 9 and 213); they
#          are set to empty (the #1779 rule: a value the respondent could not
#          have meant, true age recorded nowhere). The paper's age mean
#          includes them.
#
# The target "nan" (254 trials) and "none" are real items: read the output
# with only empty cells as missing (pandas keep_default_na=False).
#
# Not carried: Block (constant 2), the authors' trimming and analysis columns
# (keep, Ztarget.RT, nbreak, trim2.5, trim3.0, Ztrim2.5, Ztrim3.0, pre_rel),
# and from the subject database the z-scored Stroop columns, the attentional
# control composite (ac) and vision (a code not described in the paper). All
# people and trials are kept. 33 people saw some target twice (almost always
# once per session); those repeats are kept and told apart by
# trial_session/trial_number.
#
# Usage: python3 hutchison_2013_spp_ld.py <all ldt subs_all trials3.xlsx>
#            <LDT subject database.xlsx> <out_dir>
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from irw_validate._checks import run_qc  # noqa: E402

trials_xlsx = sys.argv[1] if len(sys.argv) > 1 else "all ldt subs_all trials3.xlsx"
subj_xlsx = sys.argv[2] if len(sys.argv) > 2 else "LDT subject database.xlsx"
out_dir = sys.argv[3] if len(sys.argv) > 3 else "."

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def read_sheet1(path):
    """Read the first worksheet as strings, streamed (the trial sheet is
    ~640 MB of XML). Empty cells become ''."""
    with zipfile.ZipFile(path) as z:
        sst = []
        if "xl/sharedStrings.xml" in z.namelist():
            for _, el in ET.iterparse(z.open("xl/sharedStrings.xml")):
                if el.tag == NS + "si":
                    sst.append("".join(t.text or "" for t in el.iter(NS + "t")))
                    el.clear()
        rows = []
        for _, el in ET.iterparse(z.open("xl/worksheets/sheet1.xml")):
            if el.tag != NS + "row":
                continue
            rec = {}
            for c in el.iter(NS + "c"):
                col = re.match(r"[A-Z]+", c.get("r")).group(0)
                v = c.find(NS + "v")
                if c.get("t") == "inlineStr":
                    val = "".join(t.text or "" for t in c.iter(NS + "t"))
                elif v is None:
                    val = ""
                elif c.get("t") == "s":
                    val = sst[int(v.text)]
                else:
                    val = v.text
                rec[col] = val
            rows.append(rec)
            el.clear()
    df = pd.DataFrame(rows).fillna("")
    header = df.iloc[0].tolist()
    df = df.iloc[1:].reset_index(drop=True)
    df.columns = header
    return df


d = read_sheet1(trials_xlsx)
assert len(d) == 847723, len(d)
assert d.columns[:12].tolist() == ["ExperimentName", "Subject", "Session", "Block", "Trial",
                                   "isi", "lexicality", "prime", "primecond", "target",
                                   "target.ACC", "target.RT"]
assert (d.Block == "2").all()
assert d["target.ACC"].isin(["0", "1"]).all()
assert d.isi.isin(["50", "1050"]).all() and d.lexicality.isin(["1", "2"]).all()
assert d.primecond.isin(["1", "2", "3", "4"]).all()
assert (d.target != "").all() and (d.prime != "").all()

# primecond against the source type/rel columns (one row has type #NULL!).
w = d[d.lexicality == "1"]
lab = {"1": ("first", "rel"), "2": ("other", "rel"), "3": ("first", "un"), "4": ("other", "un")}
assert all((w.type == lab[p][0]).all() and (w.rel == lab[p][1]).all()
           for p, w in w.groupby("primecond"))
assert (d[d.lexicality == "2"].rel == "nw").all()

lst = d.ExperimentName.str.extract(r"^List(\d+)Session(\d)$")
assert lst.notna().all().all() and (lst[1] == d.Session).all()

item = d.target.replace({"TRUE": "true", "FALSE": "false"})
assert item.str.fullmatch(r"[a-z']+").all()
assert (item.groupby(d.lexicality).nunique().tolist() == [1661, 1665])
assert (pd.DataFrame({"i": item, "l": d.lexicality}).groupby("i").l.nunique() == 1).all()

rt_raw = d["target.RT"].replace({"#NULL!": ""})
assert (rt_raw == "").sum() == 1
rt = pd.to_numeric(rt_raw)
assert rt.max() < 3000 and rt.min() == 0 and (rt == 0).sum() == 3090

cond = d.primecond.map({"1": "first_related", "2": "other_related",
                        "3": "first_unrelated", "4": "other_unrelated"})
cond = cond.where(d.lexicality == "1", "nonword")

out = pd.DataFrame({
    "id": d.Subject.astype(int),
    "item": item,
    "resp": d["target.ACC"].astype(int),
    "rt": (rt / 1000).where(rt > 0),
    "trial_session": d.Session.astype(int),
    "trial_number": d.Trial.astype(int),
    "trial_soa": d.isi.astype(int) + 150,
    "trial_prime": d.prime,
    "trial_prime_condition": cond,
    "trial_list": lst[0].astype(int),
    "itemcov_lexicality": d.lexicality.map({"1": "word", "2": "nonword"}),
})
assert out.id.nunique() == 512
assert not out.duplicated(["id", "trial_session", "trial_number"]).any()

s = read_sheet1(subj_xlsx)
assert len(s) == 512
s = s.replace({"#NULL!": ""})
s["id"] = pd.to_numeric(s.SUBJECT).astype(int)
assert set(s.id) == set(out.id) and s.id.is_unique
covs = {"school": "cov_school", "age": "cov_age", "gender": "cov_gender",
        "education": "cov_education", "passage": "cov_wj_passage",
        "vocaba": "cov_wj_synonym", "vocabb": "cov_wj_antonym", "vocabc": "cov_wj_analogy",
        "meq": "cov_meq", "ospan": "cov_ospan", "saccade": "cov_antisaccade",
        "stroop": "cov_stroop_rt", "stroop_err": "cov_stroop_err"}
cv = pd.DataFrame({"id": s.id})
for src, dst in covs.items():
    if src in ("school", "gender"):
        cv[dst] = s[src].str.lower().replace({"": None})
    else:
        cv[dst] = pd.to_numeric(s[src].replace({"": None}))
# Paper Table 1, lexical decision column.
table1 = {"cov_age": 21.14, "cov_education": 13.68, "cov_wj_passage": 37.95,
          "cov_wj_synonym": 17.81, "cov_wj_antonym": 18.69, "cov_wj_analogy": 13.41,
          "cov_meq": 44.97, "cov_ospan": 45.18, "cov_antisaccade": 0.7244,
          "cov_stroop_rt": 120.31}
for k, v in table1.items():
    assert abs(cv[k].mean() - v) < 0.006, (k, cv[k].mean(), v)
bad_age = (cv.cov_age < 16) | (cv.cov_age > 120)
assert bad_age.sum() == 9, bad_age.sum()
cv.loc[bad_age, "cov_age"] = None
for c in cv.columns[1:]:  # whole-number scores as integers, not 18.0
    if cv[c].dtype.kind == "f" and (cv[c].dropna() % 1 == 0).all():
        cv[c] = cv[c].astype("Int64")
assert sorted(cv.cov_school.unique()) == ["msu", "nebraska", "suny", "washu"]
out = out.merge(cv, on="id", how="left", validate="many_to_one")

out = out.sort_values(["id", "trial_session", "trial_number"]).reset_index(drop=True)
_checks = run_qc(out)
_fails = [(c.name, c.detail) for c in _checks if c.status == "fail"]
assert not _fails, _fails
for _c in _checks:
    if _c.status == "warn":
        print(f"  [qc warn] {_c.name}: {_c.detail[:120]}")
os.makedirs(out_dir, exist_ok=True)
out.to_csv(os.path.join(out_dir, "hutchison_2013_spp_ld.csv"), index=False)
print(f"hutchison_2013_spp_ld: rows={len(out)} ids={out.id.nunique()} items={out.item.nunique()} "
      f"resp_mean={out.resp.mean():.3f} rt_empty={out.rt.isna().sum()} "
      f"rt={out.rt.min():.3f}-{out.rt.max():.3f}")
