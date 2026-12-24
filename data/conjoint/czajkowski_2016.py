#!/usr/bin/env python3
"""Mobile phone operators and switching, choice experiment in Poland, from
Czajkowski, M., & Sobolewski, M. (2016). How much do switching costs and local network effects contribute to consumer lock-in in mobile telephony?
Telecommunications Policy, 40(9), 855-869. https://doi.org/10.1016/j.telpol.2015.10.001
Data: Zenodo doi:10.5281/zenodo.25134384, CC BY 4.0. File read: data_NET_01.mat; questionnaire "sieci - ankieta 0.8.doc".
Usage: python3 czajkowski_2016.py <dir holding data_NET_01.mat> <output dir>      (needs numpy, pandas, scipy)

Online survey, 1,005 mobile phone users, 12 tasks x 4 offers. Two questions per task:
choice_forced = the best of the four offers. choice = the follow-up, that offer or stay with the current plan; the current plan was shown without
levels, so staying is the opt-out: trial_optout = 1, choice = 0 on every profile.
The rows of the current plan in the file (alternative 5, levels imputed from earlier answers) are left out.
LEVEL TEXT: Polish, from the questionnaire. Minutes prices in the file in PLN, shown in grosz (gr).
Respondents were told to ignore any contract with their current operator. trial_position = place of the table in the random order shown; task is its number.
Not kept: operator and use of the phone, household, income, work.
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


x = mat(Path(sys.argv[1]) / "data_NET_01.mat")
assert x.RESID.nunique() == 1005 and (x.groupby(["RESID", "CS"]).size() == 5).all() and ((x.ALT == 5) == (x.sq == 1)).all()
g = x.groupby(["RESID", "CS"]); assert (g.ANS4.sum() == 1).all() and (g.ANS5.sum() == 1).all() and (x[x.ALT == 5].ANS4 == 0).all()
x["out"] = x.ANS5.where(x.ALT == 5).groupby([x.RESID, x.CS]).transform("max"); x["pos"] = 0
for k in range(1, 13): x.loc[x.CS == k, "pos"] = x.loc[x.CS == k, f"D{k:02d}TabPosition"]
x = x[x.ALT < 5]; assert (x[["ora", "era", "plu", "pla"]].sum(axis=1) == 1).all() and ((x.ANS5 == 1) <= (x.ANS4 == 1)).all()
gr = lambda s: (s * 100).round().astype(int).astype(str) + " gr"
pc = lambda s: (s * 100).round().astype(int).astype(str) + "%"
d = pd.DataFrame({
    "id": x.RESID.astype(int), "task": x.CS.astype(int), "profile": x.ALT.astype(int), "choice": x.ANS5.astype(int), "choice_forced": x.ANS4.astype(int),
    "attr_marka_operatora": np.select([x.ora == 1, x.era == 1, x.plu == 1], ["ORANGE", "T-MOBILE", "PLUS"], "PLAY"),
    "attr_numer": x.nr.map({0: "nowy", 1: "dotychczasowy"}), "attr_cena_za_minute_w_sieci": gr(x.pon), "attr_cena_za_minute_poza_siecia": gr(x.poff),
    "attr_najblizsi_i_znajomi_w_tej_samej_sieci": pc(x.nz), "attr_pozostali_w_tej_samej_sieci": pc(x["in"]),
    "trial_optout": x.out.astype(int), "trial_position": x.pos.astype(int),
    "cov_gender_code": x.R3.astype(int), "cov_birth_year": x.Q37.astype("Int64"), "cov_pilot": x.pilot.astype(int)}).sort_values(["id", "task", "profile"])
print(d[[c for c in d if c.startswith("attr")]].apply(lambda s: s.value_counts().to_dict()).to_dict())
assert len(d) == 48240 and not d.filter(like="attr_").isna().any().any()
rep = validate_conjoint_frame(d, label="czajkowski_2016_mobile_operators"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "czajkowski_2016_mobile_operators.csv", index=False)
