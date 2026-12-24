#!/usr/bin/env python3
"""Renewable energy sites near home, choice experiment in Poland, from
Zawojska, E., Bartczak, A., & Czajkowski, M. (2019). Disentangling the effects of policy and payment consequentiality and risk attitudes on stated
preferences. Journal of Environmental Economics and Management, 93, 63-84. https://doi.org/10.1016/j.jeem.2018.11.007
Data: Zenodo doi:10.5281/zenodo.25309834, CC BY 4.0. File read: conseq_risk_data_01.mat (MATLAB v7.3).
THE SAME SURVEY is also in Zenodo doi:10.5281/zenodo.25309730, CC BY 4.0 (Bartczak et al. 2017, 10.1016/j.eneco.2017.04.020): the 801 respondents,
their numbers and all answers are identical (checked here). File read from it: OZE5.mat, for trial_choice_set and for the levels of three tasks of
respondent 463 that the first file blanks. Everything else agrees between the two files. Do not build that package as a second table.
Usage: python3 zawojska_2019.py <dir holding both files> <output dir>      (needs h5py, numpy, pandas)

Computer-assisted personal interviews, January 2016, 801 respondents, 6 tasks x 4 alternatives: wind, biomass, solar, and a future status quo shown with
its own levels, so it is a profile and there is no opt-out. attr_energy_source is the label of the alternative.
24 choice sets in 4 blocks. The order of the sets and of the first three alternatives was randomized; the file does not record it, so
task and profile are the numbers in the file.
LEVEL TEXT: English card in Figure 1 and Table 2 of the working paper (respondents saw Polish). The size ranges depend on the energy source.
Three tasks of respondent 463 have no answer: choice is missing.
"""
import sys
from pathlib import Path
import h5py, numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402

def mat(p, group=None):
    f = h5py.File(p, "r"); f = f[group] if group else f
    return pd.DataFrame({k: f[k][()].ravel() for k in f.keys() if k[0] != "#" and f[k].dtype.kind == "f" and 1 in f[k].shape})


p = Path(sys.argv[1]); x = mat(p / "conseq_risk_data_01.mat"); o = mat(p / "OZE5.mat", "DATA")
assert (x.idI == o.idI).all() and (x.ALT == o.alt).all() and (x.ANS == o.CH_BEST).all()
bad = x.groupby(["idI", "CT"]).ANS.transform("sum") == 0; g = ~bad
assert bad.sum() == 12 and set(x[bad].idI) == {463}
assert np.allclose(x.Cost[g], -4 * o.cost[g]) and np.allclose(x.Distance[g], 1000 * o.dist[g]) and np.allclose(x.Landscape[g], o.land[g])
assert (x.Number[g] == o.numb[g]).all() and (x.Size[g] == o.size1[g]).all() and (x.Lines[g] == o.grid1[g]).all()
src = {1: "Wind energy", 2: "Biomass energy", 3: "Solar energy", 4: "Future status quo"}
size = {(1, -1): "Small (5-10 turbines)", (1, 0): "Medium (18-25 turbines)", (1, 1): "Large (35-50 turbines)",
        (2, -1): "Small (1-3 fermentation tanks)", (2, 0): "Medium (5-8 fermentation tanks)", (2, 1): "Large (15-25 fermentation tanks)",
        (3, -1): "Small (0.5-5 hectares)", (3, 0): "Medium (20-40 hectares)", (3, 1): "Large (60-100 hectares)", (4, 0): "Medium"}
agree = {1: "I definitely agree", 2: "I agree", 3: "I disagree", 4: "I definitely disagree", 8: "I do not know"}
cost = (-4 * o.cost).round().astype(int)
d = pd.DataFrame({
    "id": x.idI.astype(int), "task": x.CT.astype(int), "profile": x.ALT.astype(int), "choice": x.ANS.where(g).astype("Int64"), "attr_energy_source": x.ALT.map(src),
    "attr_minimum_distance_homes": (1000 * o.dist).round().astype(int).astype(str) + " m", "attr_site_size": [size[int(a), int(s)] for a, s in zip(x.ALT, o.size1)],
    "attr_number_of_sites": o.numb.astype(int).astype(str), "attr_protected_area_share": (100 * o.land).round().astype(int).astype(str) + "%",
    "attr_transmission_lines": o.grid1.map({1: "Underground", 0: "Overhead"}), "attr_monthly_bill_change": [f"+{c} PLN" if c > 0 else f"{c} PLN" for c in cost],
    "trial_choice_set": o.task.astype(int), "cov_infrastructure_will_be_built": x.P_pol.map(agree), "cov_bill_will_change": x.P_pay.map(agree),
    "cov_risk_preference": x.ro_F, "cov_loss_aversion": x.lambda_F}).sort_values(["id", "task", "profile"])
assert d[d.profile == 4].filter(like="attr_").drop_duplicates().shape[0] == 1 and d.id.nunique() == 801
assert len(d) == 19224 and not d.filter(like="attr_").isna().any().any()
rep = validate_conjoint_frame(d, label="zawojska_2019_renewable_energy"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "zawojska_2019_renewable_energy.csv", index=False)
