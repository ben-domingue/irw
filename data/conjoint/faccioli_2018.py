#!/usr/bin/env python3
"""Conservation of a Mallorca wetland under climate change, choice experiment with visitors, from
Faccioli, M., Kuhfuss, L., & Czajkowski, M. (2018). Stated preferences for conservation policies under uncertainty: insights on the effect of
individuals' risk attitudes in the environmental domain. Environmental and Resource Economics, 73, 627-659. https://doi.org/10.1007/s10640-018-0276-2
Data: Zenodo doi:10.5281/zenodo.25507774, CC BY 4.0. File read: data_mallorca_01.mat; meanings from README.md.
Usage: python3 faccioli_2018.py <dir holding data_mallorca_01.mat> <output dir>      (needs numpy, pandas, scipy)

On-site interviews at S'Albufera, 593 visitors, 6 tasks x 3 alternatives; the third is the situation in 10 years without a policy, shown with its own
levels, so it is a profile; no opt-out.
LEVEL TEXT: Table 1 of the article. Half of the respondents (cov_treatment = uncertain) saw the change in specialist bird species as two outcomes with a
50% chance each; the levels differ between the two groups accordingly. The change is relative to today and was described as a number of species.
id, task and profile: from the order of the rows (respondent, task, alternative, says the deposit); the file has no numbers.
Not kept: income, work, previous visits.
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


x = mat(Path(sys.argv[1]) / "data_mallorca_01.mat"); i = np.arange(len(x)); x["id"] = i // 18 + 1; x["task"] = i % 18 // 3 + 1; x["alt"] = i % 3 + 1
assert x.id.max() == 593 and (x.groupby(["id", "task"]).CHOICE.sum() == 1).all() and ((x.alt == 3) == (x.ASC == 1)).all() and ((x.alt == 3) == (x.PRICE == 0)).all()
assert (x.groupby("id")[["AGE", "GENDER", "TREAT", "HOUSEH"]].nunique() == 1).all().all() and (x[x.alt == 3][["TYPs", "NTYPs"]] == -1).all().all()
cert = {.5: "+5", 0: "0", -1: "-10"}
unc = {.5: "+4 or +6, each with a 50% chance", 0: "-4 or +4, each with a 50% chance", -1: "-16 or -4, each with a 50% chance"}
d = pd.DataFrame({
    "id": x.id, "task": x.task, "profile": x.alt, "choice": x.CHOICE.astype(int),
    "attr_specialist_bird_species": x.TYPs.map(cert).where(x.TREAT == 0, x.TYPs.map(unc)), "attr_generalist_migratory_bird_species": x.NTYPs.map(cert),
    "attr_waiting_time": np.select([x.WT3 == 1, x.WT7 == 1], ["About 3 minutes", "About 7 minutes"], "About 15 minutes"),
    "attr_rest_stop_benches": np.select([x.RP3 == 1, x.RP2 == 1], ["Triple", "Double"], "Equal"), "attr_entrance_fee": x.PRICE.astype(int).astype(str) + " euros",
    "cov_treatment": x.TREAT.map({1: "uncertain", 0: "certain"}), "cov_gender": x.GENDER.map({1: "male", 0: "female"}), "cov_age": x.AGE.astype(int),
    "cov_tertiary_education": x.EDUC.astype(int), "cov_household_size": x.HOUSEH.astype(int), "cov_n_children": x.CHILDREN.astype(int)}).sort_values(["id", "task", "profile"])
assert len(d) == 10674 and not d.filter(like="attr_").isna().any().any()
rep = validate_conjoint_frame(d, label="faccioli_2018_mallorca_wetland"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "faccioli_2018_mallorca_wetland.csv", index=False)
