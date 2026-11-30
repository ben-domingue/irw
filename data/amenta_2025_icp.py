#!/usr/bin/env python3
# Italian Crowdsourcing Project (ICP): online Italian vocabulary test run as a
# lexical decision task, trial level.
# Amenta, S., de Varda, A. G., Mandera, P., Keuleers, E., Brysbaert, M., &
# Marelli, M. (2025). The Italian Crowdsourcing Project: Visual word
# recognition times for 130,495 Italian words. Behavior Research Methods, 57,
# 26. doi:10.3758/s13428-024-02548-4
# Data: OSF https://osf.io/e4x7w (no licence on the deposit). Shared by
# written permission of Simona Amenta and Marco Marelli (2026-11-30), CC BY
# 4.0. Files (folder Analyses/Raw data): ICP_L1_trial_level.csv (comma
# separated), sessions.csv and profiles.csv (tab separated).
#
# ICP_L1_trial_level.csv is the authors' own subset of ICP_raw_data.csv, made
# by preprocess_data.R on OSF: native Italian speakers only, first session per
# person only (`profile_id_session` == 1), with `participant_id` =
# `profile_id`. That matches the encoding of mandera_2020_ecp and
# brysbaert_2019_dcp (same platform), so this script starts from it and joins
# sessions.csv (for the session id, start time and touch flag, which the L1
# file drops) and profiles.csv (person covariates as given, in Italian, as
# the DCP table keeps Dutch labels). `trial_order` runs 10-99 in this file:
# the first ten trials of each session are not in it.
#
# Layout:
#   id   = `participant_id` (= profile_id)
#   item = `stimulus`; nonwords are items
#   resp = `accuracy` (1/0; equals response == lexicality on every row)
#   rt   = `rt` / 1000 in seconds; values <= 0 are left empty
#   date = the session's `time_start` as Unix seconds (no per-trial time)
#   trial_number = `trial_order` + 1
#   itemcov_lexicality = word / nonword (`lexicality` W / N)
#   cov_exp_id = the session kept (`exp_id`, from sessions.csv)
#   cov_touch = the session was on a touch screen (`touch`)
#   cov_gender, cov_age, cov_country (Italian region), cov_education,
#   cov_level_italian, cov_handedness, cov_no_foreign_lang, cov_best_foreign:
#   from profiles.csv, as given (age: see Cleaning below). native_language is
#   Italiano for everyone in this file and is not carried; nor are browser
#   ids, trial_id, and the duplicate English-labelled gender/education/age
#   columns of the L1 file.
#
# Cleaning: cov_age is left empty where the source gives 0 or more than 100,
# as in mandera_2020_ecp. Strings that the source uses both as a word and as
# a nonword stimulus are dropped entirely (a first pass finds them; the count
# is printed).
#
# The trial file is 1 GB, so it is read in chunks and written as it goes.
#
# Usage: python3 amenta_2025_icp.py <folder with the three files> <out_dir>
import os
import sys

import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from irw_validate._checks import run_qc  # noqa: E402

src = sys.argv[1] if len(sys.argv) > 1 else "."
out_dir = sys.argv[2] if len(sys.argv) > 2 else "."
name = "amenta_2025_icp"
tab = dict(sep="\t", keep_default_na=False, na_values=[""])
trials = os.path.join(src, "ICP_L1_trial_level.csv")
tcols = ["participant_id", "trial_order", "stimulus", "lexicality", "rt", "accuracy", "response"]
tlit = dict(keep_default_na=False, na_values=[""], usecols=tcols,
            dtype={"stimulus": str, "lexicality": str, "response": str})

s = pd.read_csv(os.path.join(src, "sessions.csv"), **tab)
p = pd.read_csv(os.path.join(src, "profiles.csv"), **tab).set_index("profile_id")
assert s.exp_id.is_unique and p.index.is_unique
first = s[s.profile_id_session == 1]
assert first.profile_id.is_unique
first = first.set_index("profile_id")
start = (pd.to_datetime(first.time_start, format="ISO8601") - pd.Timestamp("1970-01-01")).dt.total_seconds()

# first pass: strings carrying both lexicalities
pairs = set()
for c in pd.read_csv(trials, chunksize=5_000_000, **tlit):
    pairs.update(map(tuple, c[["stimulus", "lexicality"]].drop_duplicates().itertuples(index=False)))
lexn = pd.Series([x for x, _ in pairs]).value_counts()
both = set(lexn[lexn > 1].index)
print(f"strings with both lexicalities, dropped: {len(both)} {sorted(both)[:20]}")
age = p.age.where((p.age > 0) & (p.age <= 100)).round().astype("Int64")

pcov = {"gender": "cov_gender", "age": "cov_age", "country": "cov_country",
        "education": "cov_education", "level_italian": "cov_level_italian",
        "handedness": "cov_handedness", "no_foreign_lang": "cov_no_foreign_lang",
        "best_foreign": "cov_best_foreign"}
cols = ["id", "item", "resp", "rt", "date", "trial_number", "cov_exp_id", "cov_touch"] + \
       list(pcov.values()) + ["itemcov_lexicality"]
nfl = p.no_foreign_lang.round().astype("Int64")

os.makedirs(out_dir, exist_ok=True)
path = os.path.join(out_dir, name + ".csv")
n = n_both = rt_empty = 0
ids, items = set(), set()
with open(path, "w", encoding="utf-8", newline="") as fh:
    pd.DataFrame(columns=cols).to_csv(fh, index=False)
    for c in pd.read_csv(trials, chunksize=2_000_000, **tlit):
        assert c.participant_id.isin(first.index).all() and c.participant_id.isin(p.index).all()
        assert c.stimulus.notna().all() and set(c.lexicality) <= {"W", "N"}
        assert ((c.response == c.lexicality).astype(int) == c.accuracy).all()
        k = c.stimulus.isin(both)
        n_both += int(k.sum())
        c = c[~k]
        pid = c.participant_id
        o = pd.DataFrame({
            "id": pid.astype(int),
            "item": c.stimulus.astype(str),
            "resp": c.accuracy.astype(int),
            "rt": np.where(c.rt <= 0, np.nan, c.rt / 1000),
            "date": pid.map(start),
            "trial_number": c.trial_order.astype(int) + 1,
            "cov_exp_id": pid.map(first.exp_id).astype(int),
            "cov_touch": pid.map(first.touch),
        })
        for kk, v in pcov.items():
            o[v] = pid.map(age if kk == "age" else nfl if kk == "no_foreign_lang" else p[kk]).values
        o["itemcov_lexicality"] = c.lexicality.map({"W": "word", "N": "nonword"}).values
        # The shared checks (irw_validate.contract `no_validator`): fails block,
        # warnings are printed (concentrated 0/1 responses are expected here).
        _checks = run_qc(o[cols])
        _fails = [(q.name, q.detail) for q in _checks if q.status == "fail"]
        assert not _fails, _fails
        for _q in _checks:
            if _q.status == "warn":
                print(f"  [qc warn] {_q.name}: {_q.detail[:120]}")
        o[cols].to_csv(fh, index=False, header=False)
        n += len(o)
        rt_empty += int(o.rt.isna().sum())
        ids.update(o.id.unique())
        items.update(o["item"].unique())
        print(f"  {n:,} rows", flush=True)

print(f"trials dropped for both-lexicality strings: {n_both}")
print(f"{name}: rows={n} ids={len(ids)} items={len(items)} rt_empty={rt_empty}")
