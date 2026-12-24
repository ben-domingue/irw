#!/usr/bin/env python3
"""Outdoor advertising in Warsaw, two sets of choice tasks, from
Czajkowski, M., Bylicki, M., Budzinski, W., & Buczynski, M. (2022). Valuing externalities of outdoor advertising in an urban setting -
the case of Warsaw. Journal of Urban Economics, 130, 103452. https://doi.org/10.1016/j.jue.2022.103452
Data: Zenodo doi:10.5281/zenodo.25309768, CC BY 4.0. File read: Econometric models/Codes and data/outdoor_ads_data_out.mat (MATLAB v7.3).
Wording from the screenshots (Survey - screenshots, Clip_32 and Clip_58 to 69) and the Polish survey script.
Usage: python3 czajkowski_2022.py <dir holding the .mat file> <output dir>      (needs h5py, numpy, pandas)

Online survey, December 2017 - January 2018, 1,250 completed interviews (the other 1,316 rows of the file hold no tasks and no levels).
TWO TABLES, same id: _outdoor_ads = the 12 tasks of the article ("best for you and your household"); _outdoor_ads_popular = six further
tasks ("the most popular among all residents of Warsaw"), which the article does not use.
Each respondent saw 2, 3 or 4 variants in every task, the same number throughout a set (402 / 406 / 442 respondents;
one respondent saw 3 in the first set and 4 in the second).
Continuing the current rules is always one of the variants and is shown with its own levels, so it is a profile and there is no opt-out.
PROFILE = position on the screen. The file lists the current rules last; the screenshots show them first (Variant A). The other variants
follow in the order of the file, which is inferred: no respondent's screen is in the deposit.
The choice codes count in the order of the file, as the authors' code uses them.
LEVEL TEXT in Polish as on the screen: "100% (bez zmian)", "0% (zakaz)", "50 zl" with the Polish letter.
Income is in the deposit and not kept.
"""
import sys
from pathlib import Path
import h5py, numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402

f = h5py.File(Path(sys.argv[1]) / "outdoor_ads_data_out.mat", "r"); g = lambda k: f[k][()].ravel()
ok = ~np.isnan(g("W12_A1_choice")); n = int(ok.sum()); assert n == 1250
lab = lambda q, names: [names.get(k) for k in g(q)[ok]]
yn = {1: "Yes", 2: "No", 3: "Don't know"}
lev = {1.0: "100% (bez zmian)", .75: "75%", .5: "50%", .25: "25%", 0.0: "0% (zakaz)"}
cov = {"cov_regulation_needed": lab("Pyt11", {1: "1 (definitely yes)", 2: "2", 3: "3", 4: "4", 5: "5 (definitely no)"}),
       "cov_advertising_needed": lab("Pyt12", {1: "Definitely needed", 2: "Rather needed", 3: "Neither needed nor not needed", 4: "Rather not needed", 5: "Definitely not needed"}),
       "cov_dwelling": lab("Pyt48", {1: "Rented flat or house", 2: "Own flat", 3: "Social or municipal flat", 4: "House on its own plot", 5: "Other"}),
       "cov_freestanding_ads_on_property_code": g("Pyt49")[ok].astype(int), "cov_ads_on_building_code": g("Pyt50")[ok].astype(int)}
for p, nt, name in (("W12", 12, "czajkowski_2022_outdoor_ads"), ("W6", 6, "czajkowski_2022_outdoor_ads_popular")):
    nalt = sum((~np.isnan(g(f"{p}_A1_{j}_koszt")[ok])).astype(int) for j in range(1, 5))
    assert np.bincount(nalt)[2:].tolist() == ([402, 406, 442] if p == "W12" else [402, 405, 443])
    out = []
    for t in range(1, nt + 1):
        ch = g(f"{p}_A{t}_choice")[ok]
        for j in range(1, 5):
            b, a, c = (g(f"{p}_A{t}_{j}_{v}")[ok] for v in ("budynki", "billboardy", "koszt"))
            assert (np.isnan(c) == (j > nalt)).all()
            sq = (b == 1) & (a == 1) & (c == 0); assert (sq == (j == nalt)).all()
            d = pd.DataFrame({"id": np.arange(1, n + 1), "task": t, "profile": np.where(sq, 1, j + 1), "choice": (ch == j).astype(int),
                              "attr_ads_on_buildings": [lev.get(round(k, 2)) for k in b], "attr_freestanding_ads": [lev.get(round(k, 2)) for k in a],
                              "attr_annual_cost": [f"{k:.0f} z\u0142" for k in c], **cov})
            out.append(d[j <= nalt])
    d = pd.concat(out).sort_values(["id", "task", "profile"])
    assert (d.groupby(["id", "task"]).choice.sum() == 1).all() and not d.filter(like="attr_").isna().any().any()
    assert (d.groupby(["id", "task"]).profile.max() == d.groupby(["id", "task"]).size()).all()
    rep = validate_conjoint_frame(d, label=name); assert rep.ok, rep
    d.to_csv(Path(sys.argv[2]) / f"{name}.csv", index=False)
