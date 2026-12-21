#!/usr/bin/env python3
# Semantic Priming Project (SPP), speeded naming task: primed word naming
# (reading aloud) of 1,661 English target words, run at four US universities
# (Montana State, Washington University in St. Louis, SUNY Albany, Nebraska
# Omaha) over two sessions.
#   hutchison_2013_spp_naming   primed naming, trial level
# Hutchison, K. A., Balota, D. A., Neely, J. H., Cortese, M. J.,
# Cohen-Shikora, E. R., Tse, C.-S., Yap, M. J., Bengson, J. J., Niemeyer, D.,
# & Buchanan, E. (2013). The semantic priming project. Behavior Research
# Methods, 45(4), 1099-1114. doi:10.3758/s13428-012-0304-z
# Data: https://www.montana.edu/attmemlab/spp.html ("all naming
# subjects.xlsx" and "naming subject-based spreadsheet.xlsx"). The page sets
# no licence; Keith Hutchison granted IRW permission by email on 2026-12-15,
# shared as CC BY 4.0 (licenseinfo/emails/hutchison_spp_2026-12-15.txt).
# Sibling of hutchison_2013_spp_ld (data/hutchison_2013_spp_ld.py); the two
# tasks had different people and separate subject numberings, so ids do not
# link across the two tables.
#
# Design (paper, Procedure): as in the lexical decision task, a prime word in
# upper case for 150 ms, a blank of 50 or 1,050 ms (SOA 200 or 1,200 ms), then
# a lower-case target until the voice key fired or 3,000 ms passed. After each
# response the person scored it by key press: 1 correct pronunciation,
# 2 unsure, 3 mispronunciation, 4 voice key error (missed the voice or fired
# on another sound).
#
# People. The source Subject runs 1-256 plus 319, and the subject spreadsheet
# has the same 257 numbers. Two numbers need care (worked out from the trial
# file, 2026-12-15):
#   - Subject 53 is two people, both at Montana State: one on list 27 with
#     sessions on 2007-10-18 and 2007-10-25, one on list 21 with both sessions
#     on 2010-06-09; each has their own demographic record. The 2007 person
#     keeps id 53 and the 2010 person is id 1053. The subject spreadsheet has
#     one row for 53 and nothing says whose it is, so neither gets its scores.
#   - Subject 191's second session (2010-03-22, 830 trials, no target shared
#     with the first) is labelled Session 1 in the source; it is set to 2.
# Subject 231 used list 7 in session 1 and list 8 in session 2; that is kept.
# This gives 258 people; the paper reports 256 (lists 21 and 23 have a ninth
# person).
#
# Encoding:
#   id   = source Subject, except 1053 as above
#   item = the target string as shown (lower case). Excel stored some "true"
#          and "false" targets as TRUE / FALSE; they are lower-cased.
#   resp = source target.ACC: 1 for code 1, 0 for codes 2 and 3. It is empty
#          on the 13,909 trials the source flags micerror (code 4, and trials
#          where the voice key never fired, RT 0) and on 3 more with no
#          accuracy in the source.
#   rt   = target.RT / 1000, seconds; empty when the source RT is 0 or less
#          (two are negative), missing (one), and on code-4 trials, whose RT is the extraneous trigger.
#   trial_coding  = the person's own score of the trial, source coding.RESP
#          (1-4, above; empty on 3 trials)
#   trial_session, trial_number, trial_soa (200/1200 ms: source isi + 150),
#   trial_prime, trial_prime_condition (first_related, other_related,
#   first_unrelated, other_unrelated from the source primecond, the same
#   coding as the lexical decision file: on prime-target pairs found in both,
#   the codes agree on 99.7% of trials), trial_list (1-32, from
#   ExperimentName, whose session suffix is cut off in the source)
#   cov_age, cov_gender (lower-cased; one "{" set empty), cov_education
#          (years, as given, including 1, 5 and 9) from the person's
#          session-1 trial rows.
#   cov_school and the scores from the subject spreadsheet, named as in
#          hutchison_2013_spp_ld: cov_wj_passage, cov_wj_synonym (vocaba),
#          cov_wj_antonym (vocabb), cov_wj_analogy (vocabc), cov_meq,
#          cov_ospan, cov_ospan_math_err, cov_antisaccade (saccade),
#          cov_stroop_rt (str), cov_stroop_err (str_err). Means match the
#          naming column of the paper's Table 1 to within rounding and its
#          slightly different n (asserted below). cov_school is as given;
#          "omaha" is the site the lexical decision file calls "nebraska".
#
# Not carried: the 516 rows with no trial (one per person-session, holding
# demographics only), the remaining demographic and health questions
# (ethnicity letter codes, GPA, major, reading hours, health, vision, lenses,
# second language, proficiency, probability), session date and time, and the
# attentional control composite (ac).
#
# Usage: python3 hutchison_2013_spp_naming.py <all naming subjects.xlsx>
#            <naming subject-based spreadsheet.xlsx> <out_dir>
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from irw_validate._checks import run_qc  # noqa: E402

trials_xlsx = sys.argv[1] if len(sys.argv) > 1 else "all naming subjects.xlsx"
subj_xlsx = sys.argv[2] if len(sys.argv) > 2 else "naming subject-based spreadsheet.xlsx"
out_dir = sys.argv[3] if len(sys.argv) > 3 else "."

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def read_sheet1(path):
    """Read the first worksheet as strings, streamed (the trial sheet is
    ~320 MB of XML). Empty cells become ''."""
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
assert len(d) == 428018, len(d)
blank = d.target == ""
assert blank.sum() == 516 and (d.Trial[blank] == "").all() and (d.Trial[~blank] != "").all()
d = d[~blank].reset_index(drop=True)
assert len(d) == 427502

# People: split subject 53, relabel subject 191's second session.
is53b = (d.Subject == "53") & d.SessionDate.isin(["06-09-2010"])
assert is53b.sum() == 1661 and (d.ExperimentName[is53b] == "NAMList21Session").all()
assert ((d.Subject == "53") & ~is53b & d.ExperimentName.eq("NAMList27Session")).sum() == 1661
fix191 = (d.Subject == "191") & (d.SessionDate == "03-22-2010")
assert fix191.sum() == 830 and (d.Session[fix191] == "1").all()
assert not ((d.Subject == "191") & (d.Session == "2")).any()
d.loc[fix191, "Session"] = "2"
d["id"] = d.Subject.astype(int).where(~is53b, 1053)
assert d.id.nunique() == 258
assert not d.duplicated(["id", "Session", "Trial"]).any()

# Codes and responses.
assert d.isi.isin(["50", "1050"]).all() and d.primecond.isin(["1", "2", "3", "4"]).all()
assert d["coding.RESP"].isin(["1", "2", "3", "4", ""]).all()
acc = d["target.ACC"]
assert (acc[d.micerror == "1"] == "").all() and (d.micerror == "1").sum() == 13909
assert ((acc == "") & (d.micerror != "1")).sum() == 3
assert (acc[d["coding.RESP"] == "1"].isin(["1", ""])).all()
assert (acc[d["coding.RESP"].isin(["2", "3"])].isin(["0", ""])).all()
assert (acc[d["coding.RESP"] == "4"] == "").all()
rt = pd.to_numeric(d["target.RT"].replace({"": None}))
assert rt.isna().sum() == 1 and rt.max() < 3000 and (rt < 0).sum() == 2

item = d.target.str.lower()
assert item.str.fullmatch(r"[a-z']+").all()
lst = d.ExperimentName.str.extract(r"^NAMList(\d+)Session\d?$")[0]
assert lst.notna().all()

out = pd.DataFrame({
    "id": d.id,
    "item": item,
    "resp": pd.to_numeric(acc.replace({"": None})).astype("Int64"),
    "rt": (rt / 1000).where((rt > 0) & (d["coding.RESP"] != "4")),
    "trial_coding": pd.to_numeric(d["coding.RESP"].replace({"": None})).astype("Int64"),
    "trial_session": d.Session.astype(int),
    "trial_number": d.Trial.astype(int),
    "trial_soa": d.isi.astype(int) + 150,
    "trial_prime": d.prime,
    "trial_prime_condition": d.primecond.map({"1": "first_related", "2": "other_related",
                                              "3": "first_unrelated", "4": "other_unrelated"}),
    "trial_list": lst.astype(int),
})

# Demographics from each person's session-1 trial rows (one record each).
demo = d[d.Session == "1"][["id", "age.RESP", "Gender.RESP", "EducationLevel.RESP"]]
demo = demo.drop_duplicates()
assert demo.id.is_unique and len(demo) == 258
demo = pd.DataFrame({
    "id": demo.id,
    "cov_age": pd.to_numeric(demo["age.RESP"].replace({"": None})).astype("Int64"),
    "cov_gender": demo["Gender.RESP"].str.lower().replace({"": None, "{": None}),
    "cov_education": pd.to_numeric(demo["EducationLevel.RESP"].replace({"": None})).astype("Int64"),
})
assert demo.cov_age.between(16, 120).all() and abs(demo.cov_age.mean() - 21.26) < 0.02

s = read_sheet1(subj_xlsx)
assert len(s) == 257
s["id"] = s.subject.astype(int)
assert set(s.id) == set(d.Subject.astype(int))
s = s[s.id != 53]
covs = {"university": "cov_school", "passage": "cov_wj_passage", "vocaba": "cov_wj_synonym",
        "vocabb": "cov_wj_antonym", "vocabc": "cov_wj_analogy", "MEQ": "cov_meq",
        "ospan": "cov_ospan", "math_err": "cov_ospan_math_err", "saccade": "cov_antisaccade",
        "str": "cov_stroop_rt", "str_err": "cov_stroop_err"}
cv = pd.DataFrame({"id": s.id})
for src, dst in covs.items():
    if src == "university":
        cv[dst] = s[src]
    else:
        x = pd.to_numeric(s[src].replace({"": None}))
        cv[dst] = x.astype("Int64") if (x.dropna() % 1 == 0).all() else x
# Paper Table 1, naming column (its n differs slightly from this file's).
table1 = {"cov_wj_passage": 32.90, "cov_wj_synonym": 16.19, "cov_wj_antonym": 16.58,
          "cov_wj_analogy": 12.13, "cov_meq": 45.60, "cov_ospan": 44.99,
          "cov_antisaccade": 0.7168, "cov_stroop_rt": 126.11}
for k, v in table1.items():
    assert abs(cv[k].astype(float).mean() - v) / abs(v) < 0.01, (k, cv[k].mean(), v)
assert sorted(cv.cov_school.unique()) == ["msu", "omaha", "suny", "washu"]

out = out.merge(demo, on="id", how="left", validate="many_to_one")
out = out.merge(cv, on="id", how="left", validate="many_to_one")
assert out.cov_school.isna().sum() == (out.id.isin([53, 1053])).sum()

out = out.sort_values(["id", "trial_session", "trial_number"]).reset_index(drop=True)
_checks = run_qc(out)
_fails = [(c.name, c.detail) for c in _checks if c.status == "fail"]
assert not _fails, _fails
for _c in _checks:
    if _c.status == "warn":
        print(f"  [qc warn] {_c.name}: {_c.detail[:120]}")
os.makedirs(out_dir, exist_ok=True)
out.to_csv(os.path.join(out_dir, "hutchison_2013_spp_naming.csv"), index=False)
print(f"hutchison_2013_spp_naming: rows={len(out)} ids={out.id.nunique()} items={out.item.nunique()} "
      f"resp_mean={out.resp.mean():.3f} resp_empty={out.resp.isna().sum()} "
      f"rt_empty={out.rt.isna().sum()} rt={out.rt.min():.3f}-{out.rt.max():.3f}")
