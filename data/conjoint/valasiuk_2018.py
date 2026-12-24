#!/usr/bin/env python3
"""Passive protection of the Fulufjallet forest on both sides of the border, choice experiments in Norway and Sweden, from
Valasiuk, S., Czajkowski, M., Giergiczny, M., Zylicz, T., Veisten, K., Landa Mata, I., Halse, A. H., Elbakidze, M., & Angelstam, P. (2018). Is forest
landscape restoration socially desirable? A discrete choice experiment applied to the Scandinavian transboundary Fulufjallet National Park Area.
Restoration Ecology, 26(2), 370-380. https://doi.org/10.1111/rec.12563
Data: Zenodo doi:10.5281/zenodo.25309717, CC BY 4.0. Files read: mainNO_5.mat, mainSE_5.mat (MATLAB v7.3).
Usage: python3 valasiuk_2018.py <dir holding the two files> <output dir>      (needs h5py, numpy, pandas)

Online survey, autumn 2015. 16 tasks of 2, 3 or 4 alternatives; the first is the status quo, shown with its own levels, so it is a profile; no opt-out.
Alternatives that were not shown have no levels in the file and are left out. One table per country: the currency differs (NOK, SEK). The pilot
respondents had other costs (cov_pilot).
LEVEL TEXT: English descriptions; the variables have the same names and design as in the authors' Polish-Belarusian survey (Zenodo 25338250), whose
codebook describes them. Respondents saw Norwegian or Swedish. The file also has the share of the forest on each side that the extension leads to
(P_NO, P_SE); it follows from the extension (except in 22 rows in Norway and 407 in Sweden, recording slips) and is not a separate attribute.
task = cCARDSTEP; where a respondent's steps are not 16 different numbers, task = the order of the tasks in the file (cov_order_recorded = 0).
Left out: tasks with no recorded levels at all (5 in Norway, 4 in Sweden).
Kept: everyone. The article leaves out protesters; cov_always_status_quo_reason has the answer it is based on.
The same surveys are in Zenodo 25309739. Ages below 15 (recording slips, e.g. 0) are set to missing. Not kept: visits, attitudes, income, household.
"""
import sys
from pathlib import Path
import h5py, numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402

def mat(p):
    with h5py.File(p, "r") as f:
        v = {k: f[k][()].ravel() for k in f if k[0] != "#" and isinstance(f[k], h5py.Dataset) and f[k].dtype.kind in "fiu" and 1 in f[k].shape}
    n = max(map(len, v.values()))
    return pd.DataFrame({k: a for k, a in v.items() if len(a) == n})


p = Path(sys.argv[1])
for c, n, rows, cur in (("NO", 1174, 56670, "NOK"), ("SE", 1347, 64513, "SEK")):
    x = mat(p / f"main{c}_5.mat"); assert len(x) == n * 64
    x["id"] = np.arange(len(x)) // 64 + 1; x["pos"] = np.arange(len(x)) % 64 // 4 + 1; x["alt"] = np.arange(len(x)) % 4 + 1
    for v in ("lp", "SEX", "AGE", "EDU", "Pilot", "WSQ"):
        assert (x.groupby("id")[v].nunique() <= 1).all(); x[v] = x.groupby("id")[v].transform("first")
    x = x[x.S_NO.notna()]; assert (x.alt == x.cALTIDX).all() and (x.groupby(["id", "pos"]).CHOICE.sum() == 1).all()
    st = x[x.alt == 1].groupby("id").cCARDSTEP; ok = x.id.map((st.nunique() == st.size()) & (st.min() >= 1) & (st.max() <= 16))
    km = lambda s: s.map({0: "no extension", 20: "20 km²", 40: "40 km²", 60: "60 km²"})
    d = pd.DataFrame({
        "id": x.id, "task": x.cCARDSTEP.where(ok, x.pos).astype(int), "profile": x.alt, "choice": x.CHOICE.astype(int),
        "attr_passive_protection_extension_norway": km(x.S_NO), "attr_passive_protection_extension_sweden": km(x.S_SE),
        "attr_yearly_cost": x.BID.astype(int).astype(str) + " " + cur, "trial_card": x.cCARDIDX.astype(int),
        "cov_gender": x.SEX.map({1: "male", 2: "female"}), "cov_age": x.AGE.where(x.AGE >= 15).astype("Int64"), "cov_education_code": x.EDU.astype("Int64"),
        "cov_always_status_quo_reason": x.WSQ.map({1: "difficult", 2: "negative", 3: "indifferent", 4: "expensive", 5: "protest", 6: "other"}),
        "cov_pilot": x.Pilot.astype("Int64"), "cov_order_recorded": ok.astype(int)}).sort_values(["id", "task", "profile"])
    t = f"valasiuk_2018_fulufjallet_{c.lower()}"
    print(t, len(d), d.id.nunique(), (d.drop_duplicates("id").cov_order_recorded == 0).sum())
    assert len(d) == rows and not d.filter(like="attr_").isna().any().any()
    rep = validate_conjoint_frame(d, label=t); assert rep.ok, rep
    d.to_csv(Path(sys.argv[2]) / f"{t}.csv", index=False)
