#!/usr/bin/env python3
"""Waste collection contracts in two Polish towns, choice experiment, from
Czajkowski, M., Hanley, N., & Nyborg, K. (2017). Social norms, morals and self-interest as determinants of pro-environment behaviours: the case of
household recycling. Environmental and Resource Economics, 66, 647-670. https://doi.org/10.1007/s10640-015-9964-3
Data: Zenodo doi:10.5281/zenodo.25324703, CC BY 4.0. File read: data_sort_02.mat; meanings from README.md.
Usage: python3 czajkowski_2017.py <dir holding data_sort_02.mat> <output dir>      (needs numpy, pandas, scipy)

Mail survey, Jozefow and Hrubieszow, March 2013, 418 questionnaires, 6 tasks x 3 contracts, no status quo and no opt-out.
LEVEL TEXT: English translation of the choice card in the working paper (Figure 1); respondents saw Polish.
Not answered: 658 tasks (out = 1, no alternative marked): choice is missing in all three profiles.
cov_town: from the variable jozefow of the file (158 respondents); the deposit's README gives the two numbers the other way round (260 in Jozefow).
One age that is the sample mean (54.2985...), filled in by the authors, is set to missing.
Not kept: income, attitudes, questions on the town and on current waste handling.
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy.io import loadmat
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402

def mat(p):
    m = loadmat(p); v = {k: a.ravel() for k, a in m.items() if k[0] != "_" and a.dtype.kind in "fiub" and 1 in a.shape}
    n = max(map(len, v.values()))
    return pd.DataFrame({k: a for k, a in v.items() if len(a) == n})


x = mat(Path(sys.argv[1]) / "data_sort_02.mat"); s = x.groupby(["num", "cs"]).ans.transform("sum")
assert x.num.nunique() == 418 and s.isin([0, 1]).all() and ((s == 0) == (x.out == 1)).all() and (s == 0).sum() == 658 * 3
d = pd.DataFrame({
    "id": x.num.astype(int), "task": x.cs.astype(int), "profile": x.alt.astype(int), "choice": x.ans.where(s == 1).astype("Int64"),
    "attr_waste_sorting_in_household": x["sort"].map({0: "None", 2: "Into 2 categories", 5: "Into 5 categories"}),
    "attr_frequency_of_collection": x.time.map({1: "Once every 4 weeks", 2: "Once every 2 weeks", 4: "Once every week"}),
    "attr_monthly_cost_for_your_household": x.fee.astype(int).astype(str) + " PLN", "trial_card": x.kod.astype(int) // 10,
    "cov_gender": x.A10.map({1: "male", 0: "female"}), "cov_age": x.A11.where(x.A11 % 1 == 0).astype("Int64"), "cov_education_code": x.A12.astype("Int64"),
    "cov_household_size": x.A13.astype("Int64"), "cov_n_children": x.A14.astype("Int64"),
    "cov_town": x.jozefow.map({1: "Józefów", 0: "Hrubieszów"})}).sort_values(["id", "task", "profile"])
assert len(d) == 7524 and not d.filter(like="attr_").isna().any().any()
rep = validate_conjoint_frame(d, label="czajkowski_2017_waste_contracts"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "czajkowski_2017_waste_contracts.csv", index=False)
