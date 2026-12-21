#!/usr/bin/env python3
# English Lexicon Project (ELP), trial level: visual lexical decision and
# speeded naming of 40,481 English words (and, in lexical decision, 40,481
# matched nonwords), run at six US universities in 2001-2003.
#   balota_2007_elp_ld       lexical decision, trial level
#   balota_2007_elp_naming   speeded naming (reading aloud), trial level
# Balota, D. A., Yap, M. J., Hutchison, K. A., Cortese, M. J., Kessler, B.,
# Loftis, B., Neely, J. H., Nelson, D. L., Simpson, G. B., & Treiman, R.
# (2007). The English Lexicon Project. Behavior Research Methods, 39(3),
# 445-459. doi:10.3758/BF03193014
# Data: https://osf.io/n63s2/ (ldt_raw.zip, nmg_raw.zip, the November 2021
# versions; ELP_Trial_Level_Data_Key.txt documents the layout). The OSF
# project sets no licence; David Balota (ELP PI) granted IRW permission by
# email on 2026-12-15, shared as CC BY 4.0
# (licenseinfo/emails/balota_elp_2026-12-16.txt).
#
# Source layout. One text file per person. Each starts with a header
# "Univ,Time,Date,Subject,DOB,Education" (naming: "Age" in place of DOB, but
# it holds a date of birth too), then session-1 trials, a second header,
# session-2 trials, and a closing block: Subject,Gender,Task,MEQ,Time,Date;
# Shipley vocabulary scores numCorrect,rawScore,vocabAge,shipTime,readTime;
# presHealth,pastHealth,vision,hearing,firstLang. Naming files then list
# places lived, which are not read. Trial rows:
#   lexical decision: trial order, item serial, lexicality (1 word, 0
#     nonword), accuracy, RT (ms), item
#   naming: trial order, item serial, coding RT, code (1 correct, 2 unsure
#     of pronunciation, 3 mispronunciation, 4 voice key problem, 5 time-out),
#     naming RT (ms), item
# Session 1 is trial orders 1-2000 (lexical decision) or 1-1500 (naming).
# The 2021 zips already carry the fixes listed in ldt.patch and nmg.patch
# (subject renumbering, spurious and missing session headers, corrupt
# lines), so the patches are not applied again.
#
# Files skipped. The OSF wiki (November 2021, D. Bates) lists files that
# repeat another file's subject number and "should not be used in analyses
# at present"; both lists are applied as given (6 lexical decision files, 25
# naming files; Data4140.NMG appears three times in the wiki's list). The
# remaining 814 lexical decision and 444 naming people have unique,
# consistent subject numbers, and the naming count is the paper's 444. The
# paper's 816 for lexical decision includes two of the skipped files.
# These counts and trial totals match the parse in
# https://github.com/dmbates/EnglishLexicon.jl (scripts/*_extract.jl).
#
# Encoding (both tables):
#   id   = source Subject. The two tasks had different people and separate
#          numberings, so ids do not link across the two tables.
#   item = the string as shown, case kept (proper nouns are capitalised).
#          Each string has one item serial and one lexicality in the source.
#          "null" and "nan" are real items (a word and a nonword): read the
#          output with only empty cells as missing (pandas
#          keep_default_na=False). Strings that differ only in case or an
#          apostrophe (Al's, als) were shown as different items and are kept.
#   trial_session (1, 2), trial_number (the source trial order, 1-3374 in
#          lexical decision, 1-2531 in naming, running across sessions)
#   cov_school   university (morehead, suny_albany, kansas, south_florida,
#                washu, wayne_state; source Univ 1-6)
#   cov_age      whole years at session 1, from the date of birth in the
#                session-2 header (the D. Bates choice: some people's two
#                headers differ) and the session-1 date. Dates of birth come
#                in many formats (12/31/80, 123180, 12-31-1980, ...); the
#                two-digit years are 19xx. Ages outside 16-80 are set empty.
#                The date of birth itself is not carried (datastandard.md).
#   cov_gender   f / m; source "x" set empty
#   cov_meq      Morningness-Eveningness Questionnaire; values outside the
#                scale's 16-86 range set empty (0, 1, 2: three people)
#   cov_shipley_correct, cov_shipley_raw, cov_shipley_vocab_age: Shipley
#                vocabulary numCorrect, rawScore and vocabAge as given;
#                999 and values below 3 set empty (no-test codes; also the
#                D. Bates rule), scores above the test's 40 items set empty
#                (one naming person), vocabAge above 25 set empty.
#   cov_first_language  english / other; "Unknown" and blank set empty
# Not carried: education (mixes years of schooling, 12-20, with year of
# college, 1-4, and other values), Shipley time and reading time, health,
# vision and hearing ratings, session dates and times, places lived.
#
# balota_2007_elp_ld:
#   resp = accuracy, 1 or 0. In 1,370 trials (451 people) the source
#          accuracy is another number (46, 120, 13, 97, ...: apparently the
#          code of a key that was not a response key); resp is empty there.
#   rt   = RT / 1000, seconds; empty when resp is empty, and when the source
#          RT is outside 1-4,000 ms (the response deadline was 4,000 ms; the
#          source has negative and up to 32,061 ms RTs on error trials).
#   itemcov_lexicality = word / nonword
# balota_2007_elp_naming:
#   resp = 1 for code 1, 0 for codes 2 and 3, empty for 4 (voice key
#          problem), 5 (time-out) and the two trials coded 27, as in
#          hutchison_2013_spp_naming.
#   rt   = naming RT / 1000, seconds, when resp is not empty.
#   trial_coding = the source code (1-5); empty for the two 27s.
#
# Usage: python3 balota_2007_elp.py <dir of unzipped ldt_raw.zip>
#            <dir of unzipped nmg_raw.zip> <out_dir>
import os
import re
import sys
from datetime import date

import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from irw_validate._checks import run_qc  # noqa: E402

ldt_dir = sys.argv[1] if len(sys.argv) > 1 else "ldt"
nmg_dir = sys.argv[2] if len(sys.argv) > 2 else "nmg"
out_dir = sys.argv[3] if len(sys.argv) > 3 else "."

LDT_SKIP = {"9999.LDT", "793DATA.LDT", "Data999.LDT", "Data1000.LDT", "Data1010.LDT",
            "Data1016.LDT"}
NMG_SKIP = {"Data2815.NMG", "Data2816.NMG", "Data2817.NMG", "Data2818.NMG", "Data2819.NMG",
            "Data2820.NMG", "Data2821.NMG", "Data2778.NMG", "Data2779.NMG", "Data4140.NMG",
            "Data4100.NMG", "Data4110.NMG", "283DATA.NMG", "Data3872.NMG", "Data3882.NMG",
            "Data3884.NMG", "Data3886.NMG", "Data3894.NMG", "371DATA.NMG", "Data3911.NMG",
            "Data3912.NMG", "Data3930.NMG", "Data4210.NMG", "Data4118.NMG", "Data4119.NMG",
            "Data5255.NMG"}
UNIV = {"1": "morehead", "2": "suny_albany", "3": "kansas", "4": "south_florida",
        "5": "washu", "6": "wayne_state"}
TRIAL = re.compile(r"^(\d+),(\d+),(-?\d+),(-?\d+),(-?\d+),(.+)$")


def parse(path):
    """Return (session headers, trial tuples, subject block, Shipley block,
    health block). A repeated closing block: the last one wins."""
    lines = open(path, encoding="latin-1").read().splitlines()
    sess, trials, subj, ncor, hlth = [], [], None, None, None
    i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("Univ,"):
            sess.append(lines[i + 1].split(","))
            i += 2
            continue
        if ln.startswith("Subject,Gender,"):
            subj = lines[i + 1].split(",")
            i += 2
            continue
        if ln.startswith("numCorrect,"):
            ncor = lines[i + 1].split(",")
            i += 2
            continue
        if ln.startswith("presHealth,"):
            hlth = lines[i + 1].split(",")
            i += 2
            continue
        m = TRIAL.match(ln)
        if m and subj is None:
            trials.append(m.groups() + (len(sess),))
        i += 1
    return sess, trials, subj, ncor, hlth


def parse_dob(s):
    s = s.strip().replace("/", "-").replace("\\", "-")
    m = re.fullmatch(r"(\d{1,2})-(\d{1,2})-(\d{2}|\d{4})", s)
    if not m:
        m = re.fullmatch(r"(\d{1,2})(\d{2})(\d{2}|\d{4})", s)
    if not m:
        return None
    mo, dy, yr = (int(g) for g in m.groups())
    if yr < 100:
        yr += 1900
    try:
        return date(yr, mo, dy)
    except ValueError:
        return None


def read_task(root, skip, cut, n_people, n_trials):
    files = sorted(f for f in os.listdir(root) if f not in skip)
    rows, people = [], []
    for f in files:
        sess, tr, subj, ncor, hlth = parse(os.path.join(root, f))
        assert len(sess) == 2 and subj and ncor and hlth, f
        assert all(len(x) == 6 for x in sess + [subj]) and len(ncor) == 5 and len(hlth) == 5, f
        sid = sess[0][3]
        assert sess[1][3] == sid and subj[0] == sid and sess[0][0] == sess[1][0], f
        people.append({"id": int(sid), "univ": sess[0][0], "date1": sess[0][2],
                       "dob": sess[1][4], "gender": subj[1], "meq": subj[3],
                       "ncor": ncor[0], "raw": ncor[1], "vage": ncor[2], "lang": hlth[4]})
        rows += [(int(sid),) + t for t in tr]
    d = pd.DataFrame(rows, columns=["id", "seq", "serial", "c3", "c4", "rt", "item", "sess"])
    for c in ["seq", "serial", "c3", "c4", "rt"]:
        d[c] = d[c].astype(int)
    p = pd.DataFrame(people)
    assert len(p) == n_people and p.id.is_unique, (len(p), p.id.duplicated().sum())
    assert len(d) == n_trials, len(d)
    assert ((d.seq <= cut) == (d.sess == 1)).all()
    assert not d.duplicated(["id", "seq"]).any() and not d.duplicated(["id", "item"]).any()
    return d, p


def person_covs(p):
    assert set(p.univ) == set(UNIV)
    d1 = pd.to_datetime(p.date1, format="%m-%d-%Y").dt.date
    dob = p.dob.map(parse_dob)
    age = [None if b is None else a.year - b.year - ((a.month, a.day) < (b.month, b.day))
           for a, b in zip(d1, dob)]
    age = pd.Series(age, dtype="Int64")
    age = age.where(age.between(16, 80))
    num = lambda s: pd.to_numeric(s, errors="coerce")  # noqa: E731
    ship = lambda s: num(s).where(lambda x: x.between(3, 40))  # noqa: E731
    assert set(p.gender) <= {"f", "m", "x"} and set(p.lang) <= {"English", "other", "Unknown", ""}
    cv = pd.DataFrame({
        "id": p.id,
        "cov_school": p.univ.map(UNIV),
        "cov_age": age,
        "cov_gender": p.gender.where(p.gender != "x"),
        "cov_meq": num(p.meq).where(lambda x: x.between(16, 86)),
        "cov_shipley_correct": ship(p.ncor).astype("Int64"),
        "cov_shipley_raw": ship(p.raw).astype("Int64"),
        "cov_shipley_vocab_age": ship(p.vage).where(lambda x: x <= 25),
        "cov_first_language": p.lang.map({"English": "english", "other": "other"}),
    })
    if (cv.cov_meq.dropna() % 1 == 0).all():
        cv["cov_meq"] = cv.cov_meq.astype("Int64")
    return cv


def finish(out, cv, name):
    out = out.merge(cv, on="id", how="left", validate="many_to_one")
    out = out.sort_values(["id", "trial_number"]).reset_index(drop=True)
    checks = run_qc(out)
    fails = [(c.name, c.detail) for c in checks if c.status == "fail"]
    assert not fails, fails
    for c in checks:
        if c.status == "warn":
            print(f"  [qc warn] {c.name}: {c.detail[:120]}")
    os.makedirs(out_dir, exist_ok=True)
    out.to_csv(os.path.join(out_dir, name + ".csv"), index=False)
    print(f"{name}: rows={len(out)} ids={out.id.nunique()} items={out.item.nunique()} "
          f"resp_mean={out.resp.mean():.3f} resp_empty={out.resp.isna().sum()} "
          f"rt_empty={out.rt.isna().sum()} rt={out.rt.min():.3f}-{out.rt.max():.3f}")
    for c in [c for c in out if c.startswith("cov_")]:
        x = out.drop_duplicates("id")[c]
        print(f"  {c}: missing={x.isna().sum()} " +
              (f"mean={x.astype(float).mean():.2f}" if x.dtype.kind in "iufc" or str(x.dtype) == "Int64"
               else str(x.value_counts().to_dict())))


# ---- lexical decision ----
d, p = read_task(ldt_dir, LDT_SKIP, 2000, 814, 2745952)
assert set(d.c3) == {0, 1}
assert d.groupby("item").agg(s=("serial", "nunique"), l=("c3", "nunique")).max().tolist() == [1, 1]
assert d.groupby(["serial", "c3"]).item.nunique().max() == 1 and d.item.nunique() == 80962
bad_acc = ~d.c4.isin([0, 1])
assert bad_acc.sum() == 1370 and d.id[bad_acc].nunique() == 451
resp = d.c4.astype("Int64").where(~bad_acc)
ok_rt = (d.rt >= 1) & (d.rt <= 4000)
assert d.rt[d.c4 == 1].between(1, 4000).all()
out = pd.DataFrame({
    "id": d.id,
    "item": d.item,
    "resp": resp,
    "rt": (d.rt / 1000).where(ok_rt & resp.notna()),
    "trial_session": d.sess,
    "trial_number": d.seq,
    "itemcov_lexicality": d.c3.map({1: "word", 0: "nonword"}),
})
finish(out, person_covs(p), "balota_2007_elp_ld")

# ---- naming ----
d, p = read_task(nmg_dir, NMG_SKIP, 1500, 444, 1123347)
assert d.item.nunique() == 40481 and d.groupby("item").serial.nunique().max() == 1
assert d.groupby("serial").item.nunique().max() == 1
assert set(d.c4) == {1, 2, 3, 4, 5, 27} and (d.c4 == 27).sum() == 2
assert (d.rt[d.c4 == 5] >= 4000).all() and d.rt[d.c4.isin([1, 2, 3])].between(1, 3999).all()
resp = d.c4.map({1: 1, 2: 0, 3: 0}).astype("Int64")
out = pd.DataFrame({
    "id": d.id,
    "item": d.item,
    "resp": resp,
    "rt": (d.rt / 1000).where(resp.notna()),
    "trial_coding": d.c4.astype("Int64").where(d.c4 != 27),
    "trial_session": d.sess,
    "trial_number": d.seq,
})
finish(out, person_covs(p), "balota_2007_elp_naming")
