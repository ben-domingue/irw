#!/usr/bin/env python3
# French Lexicon Project: visual lexical decision on 38,840 French words and
# 38,840 pseudowords, trial level.
# Ferrand, L., New, B., Brysbaert, M., Keuleers, E., Bonin, P., Meot, A.,
# Augustinova, M., & Pallier, C. (2010). The French Lexicon Project: Lexical
# decision data for 38,840 French words and 38,840 pseudowords. Behavior
# Research Methods, 42(2), 488-496. doi:10.3758/BRM.42.2.488
# Data: OSF https://osf.io/f8kc4, folder "Full raw data (1,946,988 RTs)",
# results.tt.rar -> results.tt.txt (tab-separated, no header, Latin-1, CRLF).
# The OSF project sets no licence. Ludovic Ferrand gave written permission by
# email (2026-11-30) to share the data through the IRW under CC BY 4.0 with a
# citation and link to the papers and deposit (licenseinfo/emails/
# ferrand_flp_megalex_2026-11-30.txt). Lexical decision wave, #1428.
#
# Columns (the deposit's readme documents the first six):
#   1 subject (1-975; 181 is absent), 2 the item's position in its list (not an
#   item identifier), 3 the string shown, 4 RT in ms, 5 accuracy (1/0),
#   6 "mot"/"nonmot", 7 trial number within the session (1-1000), 8 a running
#   count within lexicality and session (not carried).
#
# Layout (person-first):
#   id   = subject
#   item = the string shown; pseudowords are items
#   resp = accuracy
#   rt   = RT / 1000 in seconds, as recorded. The deadline was 2 s: 23,847
#          trials read 2000-2003 ms, 99.8% of them errors. The two RTs of 0 are
#          left empty.
#   trial_session = session (a person did two sessions of 1,000 trials; the
#          session is numbered from the reset of column 7, which happens
#          exactly once per two-session person)
#   trial_number  = column 7, trial within the session
#   itemcov_lexicality = word / nonword
#
# Source quirks handled:
#   * 972 of the 974 people have one row whose column 6 is wrong ("nonmot"
#     for 967, a pseudoword string for 5) and whose column 8 is empty. Its string is always
#     a word that is labelled "mot" in every other trial, it fills the one word
#     missing from that person's 1,000, and its accuracy (0.90) matches word
#     trials (0.90), not pseudoword ones (0.92). Kept, as a word.
#   * "boui" was presented both as a word (25 trials) and as a pseudoword (25),
#     so its 50 trials are dropped. "jeterent" (with grave e) is a word in 24
#     trials and "nonmot" in one; that one trial is dropped.
#   * About 290 short strings (e.g. "arriere", "porte", "demi") were seen by
#     100-263 people rather than ~25; the authors' own item file
#     (French Lexicon Project words.xls) counts them the same way, and they
#     look like hyphenated compounds cut at the hyphen in the source. Kept as
#     given: the item is the string as the source records it.
#   * 682 person-string pairs occur twice (in the two sessions); trial_session
#     and trial_number tell them apart.
#
# Usage: python3 ferrand_2010_flp.py <results.tt.txt> <out_dir>
import os
import sys

import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from irw_validate._checks import run_qc  # noqa: E402

src = sys.argv[1] if len(sys.argv) > 1 else "results.tt.txt"
out_dir = sys.argv[2] if len(sys.argv) > 2 else "."

d = pd.read_csv(src, sep="\t", header=None, encoding="latin1",
                keep_default_na=False, na_values=[""], low_memory=False,
                names=["subj", "listpos", "item", "rt", "acc", "lex", "trial", "lexcount"])
assert len(d) == 1946988 and d.subj.nunique() == 974
assert d.acc.isin([0, 1]).all() and d.rt.notna().all()

# session: column 7 runs 1..1000 and resets once between sessions
step = d.groupby("subj").trial.diff()
assert step.dropna().isin([1]).sum() + (step.dropna() < 1).sum() == step.notna().sum()
assert (step < 1).groupby(d.subj).sum().max() == 1
d["session"] = 1 + (step < 1).astype(int).groupby(d.subj).cumsum()

# the one mislabelled row per person: lexicality comes from the string
bad = d.lexcount.isna()
assert bad.sum() == 972 and bad.groupby(d.subj).sum().max() == 1
ok = d[~bad]
words = set(ok.item[ok.lex == "mot"])
assert d.item[bad].isin(words).all()
d.loc[bad, "lex"] = "mot"
assert d.lex.isin(["mot", "nonmot"]).all()

n0 = len(d)
d = d[d.item != "boui"]
d = d[~((d.item == "jetèrent") & (d.lex == "nonmot"))]
assert n0 - len(d) == 51
assert (d.groupby("item").lex.nunique() == 1).all()
assert not d.duplicated(["subj", "session", "trial"]).any()

out = pd.DataFrame({
    "id": d.subj.astype(int),
    "item": d.item.astype(str),
    "resp": d.acc.astype(int),
    "rt": np.where(d.rt <= 0, np.nan, d.rt / 1000),
    "trial_session": d.session.astype(int),
    "trial_number": d.trial.astype(int),
    "itemcov_lexicality": d.lex.map({"mot": "word", "nonmot": "nonword"}),
})
out = out.sort_values(["id", "trial_session", "trial_number"]).reset_index(drop=True)

name = "ferrand_2010_flp"
_checks = run_qc(out)
_fails = [(c.name, c.detail) for c in _checks if c.status == "fail"]
assert not _fails, _fails
for _c in _checks:
    if _c.status == "warn":
        print(f"  [qc warn] {_c.name}: {_c.detail[:120]}")
os.makedirs(out_dir, exist_ok=True)
out.to_csv(os.path.join(out_dir, name + ".csv"), index=False)
print(f"{name}: rows={len(out)} ids={out.id.nunique()} items={out.item.nunique()} "
      f"words={out.item[out.itemcov_lexicality == 'word'].nunique()} "
      f"resp_mean={out.resp.mean():.3f} rt_empty={out.rt.isna().sum()} "
      f"rt={out.rt.min():.3f}-{out.rt.max():.3f}")
