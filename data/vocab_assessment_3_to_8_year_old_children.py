#!/usr/bin/env python3
"""
oREV: German open receptive vocabulary task, children aged 3 to 8.

Source: https://github.com/ccp-eva/orev  (data/clean_data.csv)
Paper:  Bohn et al. (2024), https://doi.org/10.3758/s13428-023-02169-3
        (preprint https://psyarxiv.com/4z86w/)
License: CC-By Attribution 4.0 International

Notes
- `item` is the target word (the source's English label, `targetWord`; one to
  one with the German word played to the child, `itemcov_german`). Until
  2026-12-27 `item` was the source's `trial`, the place in the test. The 52
  words were given in one of two orders, so 51 of the 52 codes mixed two words.
- `position` is the source's `trial` (1-52): administration order.
- `cov_order` is which of the two orders the child got (orderA 292 children,
  orderB 289). It was published as `itemcov_order`, but it varies by child.
- `id` numbers the source's subjID in sorted order, as in earlier releases.
- `targetword` repeats `item`; kept so code written for earlier releases runs.
- `chosencategory`: dist1 semantic, dist2 phonological, dist3 unrelated
  distractor.
- `itemcov_source`: 32 words from the original CLT and 20 new ones, as in the
  paper. Earlier releases had `fryingpan` and `plane` as new items (30 and 22).
- Left as in the source: three response times over 10 minutes (largest 90,192
  s), and one child (id 532) with two ages, 3.025 and 3.028.

Usage: python3 vocab_assessment_3_to_8_year_old_children.py clean_data.csv [outdir]
"""
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from irw_validate._checks import run_qc  # noqa: E402

TABLE = "vocab_assessment_3_to_8_year_old_children"

src = sys.argv[1]
outdir = sys.argv[2] if len(sys.argv) > 2 else "."

d = pd.read_csv(src)
d.columns = d.columns.str.lower()
d["id"] = d.groupby("subjid", sort=True).ngroup() + 1
d["item"] = d["targetword"]
d["responsetime"] = d["responsetime"] / 1000  # ms to seconds
d = d.rename(columns={
    "correct": "resp", "responsetime": "rt", "trial": "position",
    "age": "cov_age", "age_group": "cov_age_group", "sex": "cov_gender",
    "order": "cov_order", "group": "itemcov_group",
    "aoa_german_comb": "itemcov_aoa_german_comb",
    "german": "itemcov_german", "source": "itemcov_source",
})

assert d["id"].nunique() == 581 and d["item"].nunique() == 52
assert (d["item"].value_counts() == 581).all()
assert not d.duplicated(["id", "item"]).any()
assert not d.duplicated(["id", "position"]).any()
for c in [c for c in d if c.startswith("itemcov_")]:
    assert (d.groupby("item")[c].nunique(dropna=False) == 1).all(), c
assert d.loc[d["itemcov_source"] == "original CLT items", "item"].nunique() == 32
assert (d.groupby("id")["cov_order"].nunique() == 1).all()

cols = ["id", "item", "resp", "rt", "position",
        "cov_age", "cov_age_group", "cov_gender", "cov_order",
        "itemcov_group", "itemcov_aoa_german_comb", "itemcov_german",
        "itemcov_source",
        "subjid", "targetword", "chosenword", "chosencategory", "chosenposition"]
d = d[cols].sort_values(["id", "position"])
fails = [(c.name, c.detail) for c in run_qc(d, permitted_values=[0, 1]) if c.status == "fail"]
assert not fails, fails
d.to_csv(os.path.join(outdir, TABLE + ".csv"), index=False)
print(f"{TABLE}: rows={len(d)} ids={d['id'].nunique()} items={d['item'].nunique()}")
