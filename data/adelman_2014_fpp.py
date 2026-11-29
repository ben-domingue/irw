#!/usr/bin/env python3
# Form Priming Project (FPP): masked-primed visual lexical decision on 420
# six-letter English words and 420 nonwords, run at 14 sites (UK, US,
# Australia, Singapore), followed by a spelling task and the Shipley
# vocabulary test. Three tables:
#   adelman_2014_fpp          primed lexical decision, trial level
#   adelman_2014_fpp_spelling spelling task (unprimed lexical decision on
#                             42 hard-to-spell words and 40 misspellings)
#   adelman_2014_fpp_vocab    Shipley (1940) vocabulary, 40 four-choice items
# Adelman, J. S., Johnson, R. L., McCormick, S. F., McKague, M., Kinoshita, S.,
# Bowers, J. S., ... Davis, C. J. (2014). A behavioral database for masked form
# priming. Behavior Research Methods, 46(4), 1052-1067.
# doi:10.3758/s13428-013-0442-y
# Data: http://www.adelmanlab.org/fpp/ (FPP_text_files.zip and FPP.xlsx). The
# page sets no licence; James Adelman granted IRW CC BY 4.0 on 2026-11-28
# (licenseinfo/emails/adelman_fpp_2026-11-28.txt).
#
# Inputs: MP_data.txt, spelling_data.txt, vocab_data.txt (from the zip) and
# FPP.xlsx. The text files hold every column used except the target and prime
# strings (MP_data.txt has numeric codes only); those come from the xlsx
# "trial by trial" sheet, which is row-aligned with MP_data.txt (asserted). That
# sheet is ~930 MB of XML and readxl needs ~11 GB to read it, so it is streamed
# here with the standard library.
#
# Source coding: RT is in ms and carries the sign of the response, negative on
# errors (asserted: RT < 0 exactly when correct = 0). In the primed task,
# RT = -2000 is a timeout (no response within 2000 ms; 3,999 trials), which the
# authors score as an error.
#
# Shared layout (person-first, as for the other lexical decision tables):
#   id   = integer 1..1015, the rank of the source `uniqSubId`
#          (site_date_time_subID) in sorted order; the same person has the
#          same id in all three tables. uniqSubId is not carried (it holds the
#          session timestamp).
#   cov_site = `lab`, the testing site (14 sites)
#   rt   = |RT| / 1000, seconds
#   trial_number = `trialNum`, position in the session (one running count
#          across the three tasks)
#
# adelman_2014_fpp (852,600 trials: 1,015 people x 840 targets, each target
# once per person):
#   item = the target string as shown (upper case), e.g. INFECT
#   resp = `correct`; timeouts are 0 as in the source, and have rt empty
#   trial_list = `list` (1-28), the counterbalancing list, which fixes which
#          prime type each target got
#   trial_prime_condition = `cond.label`, one of 28 prime types (paper
#          Table 2; e.g. ID identity, TL12 transposition of letters 1-2,
#          ALD-ARB arbitrary unrelated baseline)
#   trial_prime = the prime string as shown (lower case)
#   itemcov_lexicality = word / nonword (`lexStatus` 1 / 0)
#
# adelman_2014_fpp_spelling (82,902 trials; 1,011 people, 4 have no spelling
# or vocabulary data):
#   item = the source item code (no strings in the source): 1xxxxxx = 42 correctly
#          spelled words, 2xxxxxx = 41 misspellings; item 1000042 was given to
#          the first 181 people and 2000018 to the other 830, so each person
#          has 82 items
#   resp = `correct`; rt empty on the 3 trials with |RT| = 10,000,000 (a
#          sentinel); no response deadline in this task
#   itemcov_lexicality = word / nonword (code prefix 1 / 2)
#
# adelman_2014_fpp_vocab (40,440 trials; 1,011 people x 40 items):
#   item = source item code 3000001..3000040, in test order (Shipley item
#          text is not reproduced)
#   resp = 1 if correct (RT > 0), else 0. vocab_data.txt has no correct
#          column; the xlsx "vocabulary trials" sheet does, and it equals
#          RT > 0 on every row (checked 2026-11-28).
#
# Not carried: date/time (local session start), computer, refresh rate,
# subID, the item code `Item` (= cond x 10000 + targetNum), cond.digits,
# inum, and the authors' analysis flags in the xlsx (RTok, SubjAcc, SubjCB,
# Use), which mark the trials and participants excluded from the paper's
# analyses. All trials and participants are kept.
#
# Usage: python3 adelman_2014_fpp.py <dir with the three txt files> <FPP.xlsx> <out_dir>
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from irw_validate._checks import run_qc  # noqa: E402

txt_dir = sys.argv[1] if len(sys.argv) > 1 else "."
xlsx = sys.argv[2] if len(sys.argv) > 2 else "FPP.xlsx"
out_dir = sys.argv[3] if len(sys.argv) > 3 else "."

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def stream_columns(path, sheet_xml, cols):
    """Yield {col_letter: value} per data row of one worksheet, low memory."""
    with zipfile.ZipFile(path) as z:
        sst = []
        for _, el in ET.iterparse(z.open("xl/sharedStrings.xml")):
            if el.tag == NS + "si":
                sst.append("".join(t.text or "" for t in el.iter(NS + "t")))
                el.clear()
        rows = []
        for _, el in ET.iterparse(z.open(sheet_xml)):
            if el.tag != NS + "row":
                continue
            rec = {}
            for c in el.iter(NS + "c"):
                col = re.match(r"[A-Z]+", c.get("r")).group(0)
                if col in cols:
                    v = c.find(NS + "v")
                    if v is None:
                        is_ = c.find(NS + "is")
                        val = "".join(t.text or "" for t in is_.iter(NS + "t")) if is_ is not None else None
                    elif c.get("t") == "s":
                        val = sst[int(v.text)]
                    else:
                        val = v.text
                    rec[col] = val
            rows.append(rec)
            el.clear()
    return rows


# "trial by trial" is sheet1.xml (workbook.xml r:id rId1). Columns:
# H Item, K uniqSubId, Y Target, Z Prime.
with zipfile.ZipFile(xlsx) as z:
    wb = z.read("xl/workbook.xml").decode()
    assert re.search(r'<sheet name="trial by trial" sheetId="1" r:id="rId1"/>', wb)
x = pd.DataFrame(stream_columns(xlsx, "xl/worksheets/sheet1.xml", {"H", "K", "Y", "Z"}))
assert list(x.iloc[0][["H", "K", "Y", "Z"]]) == ["Item", "uniqSubId", "Target", "Prime"]
x = x.iloc[1:].reset_index(drop=True)

mp = pd.read_csv(os.path.join(txt_dir, "MP_data.txt"), sep=" ", keep_default_na=False,
                 low_memory=False)
assert len(mp) == 852600 == len(x)
assert (mp.uniqSubId.values == x.K.values).all()
assert (mp.Item.values == x.H.astype(float).astype(int).values).all()
assert (mp.correct.isin([0, 1])).all() and ((mp.RT < 0) == (mp.correct == 0)).all()
assert (mp.RT >= -2000).all() and (mp.RT == -2000).sum() == 3999
assert not mp.duplicated(["uniqSubId", "trialNum"]).any()

key = pd.DataFrame({"t": x.Y, "num": mp.targetNum, "lex": mp.lexStatus}).drop_duplicates()
assert len(key) == 840 and key.t.nunique() == 840 and key.num.nunique() == 840
assert not pd.DataFrame({"u": mp.uniqSubId, "t": x.Y}).duplicated().any()
assert x.Z.notna().all() and (x.Z != "").all()

ids = {u: i + 1 for i, u in enumerate(sorted(mp.uniqSubId.unique()))}
assert len(ids) == 1015 and (mp.groupby("uniqSubId").lab.nunique() == 1).all()

fpp = pd.DataFrame({
    "id": mp.uniqSubId.map(ids),
    "item": x.Y.astype(str),
    "resp": mp.correct.astype(int),
    "rt": mp.RT.abs().where(mp.RT != -2000) / 1000,
    "trial_number": mp.trialNum.astype(int),
    "trial_list": mp["list"].astype(int),
    "trial_prime_condition": mp["cond.label"].astype(str),
    "trial_prime": x.Z.astype(str),
    "cov_site": mp.lab.astype(str),
    "itemcov_lexicality": mp.lexStatus.map({1: "word", 0: "nonword"}),
})
assert fpp.itemcov_lexicality.notna().all() and fpp.trial_prime_condition.nunique() == 28

sp = pd.read_csv(os.path.join(txt_dir, "spelling_data.txt"), sep=" ", keep_default_na=False)
assert len(sp) == 82902 and sp.uniqSubId.isin(ids).all() and sp.uniqSubId.nunique() == 1011
assert ((sp.RT < 0) == (sp.correct == 0)).all() and (sp.RT.abs() == 1e7).sum() == 3
assert not sp.duplicated(["uniqSubId", "Item"]).any() and (sp.groupby("uniqSubId").size() == 82).all()
assert sp.Item.astype(str).str[0].isin(["1", "2"]).all()
spell = pd.DataFrame({
    "id": sp.uniqSubId.map(ids),
    "item": sp.Item.astype(str),
    "resp": sp.correct.astype(int),
    "rt": sp.RT.abs().where(sp.RT.abs() != 1e7) / 1000,
    "trial_number": sp.trialNum.astype(int),
    "cov_site": sp.lab.astype(str),
    "itemcov_lexicality": sp.Item.astype(str).str[0].map({"1": "word", "2": "nonword"}),
})

vo = pd.read_csv(os.path.join(txt_dir, "vocab_data.txt"), sep=" ", keep_default_na=False)
assert len(vo) == 40440 and vo.uniqSubId.isin(ids).all() and vo.uniqSubId.nunique() == 1011
assert (vo.RT != 0).all() and not vo.duplicated(["uniqSubId", "Item"]).any()
assert sorted(vo.Item.unique()) == list(range(3000001, 3000041))
vocab = pd.DataFrame({
    "id": vo.uniqSubId.map(ids),
    "item": vo.Item.astype(str),
    "resp": (vo.RT > 0).astype(int),
    "rt": vo.RT.abs() / 1000,
    "trial_number": vo.trialNum.astype(int),
    "cov_site": vo.lab.astype(str),
})

os.makedirs(out_dir, exist_ok=True)
for name, out in [("adelman_2014_fpp", fpp), ("adelman_2014_fpp_spelling", spell),
                  ("adelman_2014_fpp_vocab", vocab)]:
    out = out.sort_values(["id", "trial_number"]).reset_index(drop=True)
    assert not out.duplicated(["id", "trial_number"]).any()
    # The shared checks (irw_validate.contract `no_validator`): fails block,
    # warnings are printed.
    _checks = run_qc(out)
    _fails = [(c.name, c.detail) for c in _checks if c.status == "fail"]
    assert not _fails, _fails
    for _c in _checks:
        if _c.status == "warn":
            print(f"  [qc warn] {_c.name}: {_c.detail[:120]}")
    out.to_csv(os.path.join(out_dir, name + ".csv"), index=False)
    print(f"{name}: rows={len(out)} ids={out.id.nunique()} items={out.item.nunique()} "
          f"resp_mean={out.resp.mean():.3f} rt_empty={out.rt.isna().sum()} "
          f"rt={out.rt.min():.3f}-{out.rt.max():.1f}")
