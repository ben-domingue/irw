#!/usr/bin/env python3
"""Choice of mobile operator, choice experiment with Polish phone users, from
Sobolewski, M., & Czajkowski, M. (2018). Receiver benefits and strategic use of call externalities in mobile telephony markets. Information
Economics and Policy, 44, 16-27. https://doi.org/10.1016/j.infoecopol.2018.03.003
Data: Zenodo doi:10.5281/zenodo.25139015, CC BY 4.0. File read: play_data_all_3.mat (MATLAB v7.3); meanings from README.md.
Usage: python3 sobolewski_2018.py <dir holding play_data_all_3.mat> <output dir>      (needs h5py, pandas)

Online survey, June 2015, 1,001 prepaid and 1,029 postpaid users (228 of them from the pilot wave), 12 tasks x 4 operators, one choice in every task.
The operator is the label of the alternative (always profile 1-4 in the same order), kept as attr_operator.
LEVEL TEXT: the numbers of the file with units from the README; the questionnaire is not in the deposit, so the card wording is not known.
No characteristics of the respondents other than their phone use are in the deposit. task = the number in the file.
"""
import sys
from pathlib import Path
import h5py, numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402

def mat(p, group=None):
    f = h5py.File(p, "r"); f = f[group] if group else f
    return pd.DataFrame({k: f[k][()].ravel() for k in f.keys() if k[0] != "#" and f[k].dtype.kind == "f" and 1 in f[k].shape})


x = mat(Path(sys.argv[1]) / "play_data_all_3.mat"); op = {1: "Orange", 2: "T-Mobile", 3: "Plus", 4: "Play"}
pln = lambda v: v.map("{:.2f} PLN per minute".format); pc = lambda v: (v * 100).round().astype(int).astype(str) + "%"
d = pd.DataFrame({
    "id": x.ID2.astype(int), "task": x.ct.astype(int), "profile": x.alt.astype(int), "choice": x.ans1.astype(int), "attr_operator": x.alt.map(op),
    "attr_price_on_net_calls": pln(x.pon), "attr_price_off_net_calls": pln(x.poff), "attr_price_incoming_off_net_calls": pln(x.pout),
    "attr_family_friends_same_network": pc(x.zn), "attr_other_people_same_network": pc(x["in"]),
    "cov_contract": x.postpaid.map({1: "postpaid", 0: "prepaid"}), "cov_current_operator": x.P6.map({**op, 5: "Other"}),
    "cov_family_friends_same_network_decile": x.P21.astype(int), "cov_others_same_network_decile": x.P23.astype(int),
    "cov_block": x.blok.astype(int), "cov_pilot": x.pilot.astype(int)}).sort_values(["id", "task", "profile"])
u = d.drop_duplicates("id"); assert u.cov_contract.value_counts().to_dict() == {"postpaid": 1029, "prepaid": 1001}
assert (d.groupby(["id", "task"]).choice.sum() == 1).all()
assert len(d) == 97440 and not d.filter(like="attr_").isna().any().any()
rep = validate_conjoint_frame(d, label="sobolewski_2018_mobile_operators"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "sobolewski_2018_mobile_operators.csv", index=False)
