#!/usr/bin/env python3
"""Peatland restoration in Scotland, choice experiment, from
Faccioli, M., Czajkowski, M., Glenk, K., & Martin-Ortega, J. (2020). Environmental attitudes and place identity as determinants of
preferences for ecosystem services. Ecological Economics, 174, 106600. https://doi.org/10.1016/j.ecolecon.2020.106600
Data: Zenodo doi:10.5281/zenodo.25309741, CC BY 4.0. File read: results.mat (MATLAB v7.3), whose DATA structure holds the full survey file.
Usage: python3 faccioli_2020.py <dir holding results.mat> <output dir>      (needs h5py, numpy, pandas)

Online survey of Scottish residents, February - March 2016, 1,795 respondents, 8 tasks x 3 options: business as usual (no additional
restoration) and two restoration options. Business as usual is shown with its own levels, so it is a profile and there is no opt-out.
PROFILE = column of the card (Figure 1 of the article): 1 = business as usual, 2 = option A, 3 = option B. The file lists business as usual
last. task = Set.
LEVEL TEXT from the card in Figure 1. Shown: share in good condition and share in bad condition (good_, poor_; the names of the file).
The card has no row for the share in intermediate condition (100% minus the two), so it is not stored. "-" is what the
card shows for the two location rows under business as usual.
Costs come from three randomized lists (cov_cost_list: highest amount 150, 250 or 400 pounds).
Left out: 10 respondents whose levels are blank in the deposit (block missing); 1,785 of 1,795 remain. One respondent
without answers has choice = NA in all 8 tasks.
The authors' sample excludes speeders and other failed checks, protesters, inconsistent answers to the attitude scale and missing
covariates: 1,402 respondents, cov_article_sample = 1.
Attitude items are as answered: 1 completely disagree, 2 somewhat disagree, 3 somewhat agree, 4 completely agree (15 New Ecological Paradigm statements, 4 on place identity).
The reverse-coded copies in the file are not used. Income and household size are not kept.
"""
import sys
from pathlib import Path
import h5py, numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402

D = h5py.File(Path(sys.argv[1]) / "results.mat", "r")["DATA"]; g = lambda k: D[k][()].ravel().astype(float)
x = pd.DataFrame({k: g(k) for k in ("n Set altij ASC choice good_ poor_ int_ wild_ conc_ price_ resp_split resp_block filter age female edu urban member children "
     "e2_outdoor_fre e4_happiness_ wildareas_ certainty limit modif intfe ingen abuse resour right balan laws exag limited ruling delic contr catas "
     "d6_identity d6_bonds d6_identify d6_landscape").split()})
assert len(x) == 43080 and ((x.ASC == 1) == (x.altij == 3)).all()
blank = x.groupby("n").good_.transform(lambda v: v.isna().any()); assert x[blank].good_.isna().all() and x[blank].n.nunique() == 10
x = x[~blank].copy(); s = x.ASC == 1
assert (x.good_ + x.poor_ + x.int_ == 100).all() and (x[s].good_ == 20).all() and (x[s].poor_ == 40).all() and (x[s].price_ == 0).all()
top = x.groupby("resp_split").price_.max(); assert sorted(top) == [150, 250, 400]
pct = lambda v: v.map("{:.0f}%".format)
like = dict(enumerate(("limit_of_people", "right_to_modify", "interference_disastrous", "ingenuity", "severely_abusing", "plenty_of_resources", "plants_animals_rights",
                       "balance_strong", "subject_to_laws", "crisis_exaggerated", "spaceship", "rule_over_nature", "balance_delicate", "will_control", "catastrophe")))
d = pd.DataFrame({"id": x.n.astype(int), "task": x.Set.astype(int), "profile": np.where(s, 1, x.altij + 1).astype(int),
    "choice": np.where(x.choice.isna(), np.nan, x.choice == x.altij), "attr_share_good_condition": pct(x.good_), "attr_share_bad_condition": pct(x.poor_),
    "attr_wild_land_areas": np.where(s, "-", np.where(x.wild_ == 1, "Yes", "No")), "attr_peatland_concentration": np.where(s, "-", np.where(x.conc_ == 1, "High in peatlands", "Low in peatlands")),
    "attr_cost_per_year": x.price_.map("\u00a3{:.0f}".format), "cov_cost_list": "up to \u00a3" + x.resp_split.map(top).astype(int).astype(str), "cov_block": x.resp_block,
    "cov_article_sample": x["filter"], "cov_gender": x.female.map({1: "female", 0: "male"}), "cov_age": x.age,
    "cov_education": x.edu.map({1: "BA, BSc or equivalent", 2: "College degree", 4: "MSc, MA, PhD or equivalent", 5: "Secondary school beyond age 16", 6: "Secondary school up to age 16"}),
    "cov_urban": x.urban, "cov_environmental_member": x.member, "cov_children_or_grandchildren": x.children,
    "cov_outdoor_recreation": x.e2_outdoor_fre.map({1: "Never", 2: "Rarely (at least once a year)", 3: "Occasionally (at least once every 3 months)", 4: "Frequently (at least once a month)", 5: "Very frequently (at least once a week)"}),
    "cov_recreation_importance": x.e4_happiness_.map({1: "Not important at all", 2: "Somewhat important", 3: "Important", 4: "Very important"}),
    "cov_visited_wild_areas": x.wildareas_.map({1: "No, never", 2: "Yes, once or twice", 3: "Yes, several times", 4: "I live or have lived in one of these areas"})})
for (i, nm), k in zip(like.items(), "limit modif intfe ingen abuse resour right balan laws exag limited ruling delic contr catas".split()): d[f"cov_nep_{i + 1}_{nm}"] = x[k]
for k in ("identity", "bonds", "identify", "landscape"): d["cov_place_" + k] = x["d6_" + k]
d = d.sort_values(["id", "task", "profile"]); c = [k for k in d if d[k].dtype == float]; d[c] = d[c].astype("Int64")
w = d.groupby(["id", "task"]).choice.agg(lambda v: v.sum() if v.notna().all() else pd.NA)
print("respondents", d.id.nunique(), "unanswered tasks", int(w.isna().sum()), "authors' sample", d[d.cov_article_sample == 1].id.nunique()); assert (w.dropna() == 1).all()
assert d[d.cov_article_sample == 1].id.nunique() == 1402 and not d.filter(like="attr_").isna().any().any()
rep = validate_conjoint_frame(d, label="faccioli_2020_peatland_scotland"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "faccioli_2020_peatland_scotland.csv", index=False)
