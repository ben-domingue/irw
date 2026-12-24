#!/usr/bin/env python3
"""Improving the state of Latvian coastal and marine waters, choice experiment in Latvia, from
Pakalniete, K., Aigars, J., Czajkowski, M., Strake, S., Zawojska, E., & Hanley, N. (2017). Understanding the distribution of economic benefits
from improving coastal and marine ecosystems. Science of The Total Environment, 584-585, 29-40. https://doi.org/10.1016/j.scitotenv.2017.01.097
Data: Zenodo doi:10.5281/zenodo.25309676, CC BY 4.0. File read: estimation/LAT_data.mat (MATLAB v7.3); codes from LAT_main.m.
Usage: python3 pakalniete_2017.py <dir holding LAT_data.mat> <output dir>      (needs h5py, numpy, pandas)

12 tasks x 3 alternatives, October 2013. Alternative 3 = no additional actions, shown with its own levels, so it is a profile; no opt-out.
LEVEL TEXT: Table 1 of the article (English translation of the card; respondents saw Latvian or Russian). The card also
gave numbers and descriptions under each level, e.g. "on large areas" = 30% of the area, "Bad" = water unclean every summer, "Often" = one new
species in 5 years. COST in Latvian lats a year (1 LVL = 1.42 EUR).
task = position of the card where the file records it (715 respondents, ChT<k>_order); for the others the number of the card (trial_card), because
the order, randomized according to the article, is not recorded. cov_order_recorded says which.
"Hard to say" (code 88) in 32 tasks: not a choice, choice is missing in all three alternatives.
Kept: all 1,356: the main survey (1,247) and 109 pilot respondents (cov_pilot). The article's models use 1,351. The authors recode the choices of
respondents not willing to pay anything (cov_willing_to_pay = No) to the status quo; the table has the choices as given.
id: main survey = NUM, pilot = 2000 + NUM. Not kept: income, nationality, occupation, use of the coast, attitudes.
"""
import sys
from pathlib import Path
import h5py, numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402

def mat(p, group=None):
    f = h5py.File(p, "r"); f = f[group] if group else f
    return pd.DataFrame({k: f[k][()].ravel() for k in f.keys() if k[0] != "#" and f[k].dtype.kind == "f" and 1 in f[k].shape})


x = mat(Path(sys.argv[1]) / "LAT_data.mat")
for c in ("NUM", "Pilot", "CT", "ALT"): x[c] = x[c].astype(int)
x["id"] = x.NUM + 2000 * x.Pilot
o = np.full(len(x), np.nan)
for k in range(1, 13):
    m = x.CT == k; o[m] = x.loc[m, f"ChT{k}_order"]
    assert (x.loc[m & (x.CHOICE == 1), "ALT"] == x.loc[m & (x.CHOICE == 1), f"ChT{k}_Q{23 + k}"]).all()
x["order"] = o; ok = x.order.between(1, 12)
assert (x[ok].groupby("id").order.nunique() == 12).all() and x[ok].id.nunique() == 715
x["choice"] = x.CHOICE.where(x.groupby(["id", "CT"]).CHOICE.transform("sum") == 1)
assert x.choice.isna().sum() == 32 * 3
d = pd.DataFrame({
    "id": x.id, "task": x.order.where(ok, x.CT).astype(int), "profile": x.ALT, "choice": x.choice.astype("Int64"),
    "attr_reduced_native_species": x.RS.map({0: "on large areas", 1: "on small areas", 2: "no such areas"}),
    "attr_water_quality_recreation": x.WQ.map({0: "Bad", 1: "Moderate", 2: "Good"}),
    "attr_new_harmful_alien_species": x.IS.map({0: "Often", 1: "Rarely", 2: "In exceptional cases"}),
    "attr_yearly_cost": x.COST.astype(int).astype(str) + " LVL per year", "trial_card": x.CT,
    "cov_gender": x.Q42.map({1: "male", 0: "female"}), "cov_age": x.Age.astype(int), "cov_household_size": x.Q44.astype(int), "cov_n_children": x.Q45.astype(int),
    "cov_education_code": x.Q46.astype(int), "cov_region": x.Q49_region.map({1: "Riga", 2: "Pieriga", 3: "Vidzeme", 4: "Kurzeme", 5: "Zemgale", 6: "Latgale"}),
    "cov_willing_to_pay": x.Q23.map({1: "Yes", 2: "No", 3: "Not sure / Hard to say"}), "cov_interview_mode_code": x.MODE.astype(int),
    "cov_design_version": x.Design.astype("Int64"), "cov_order_recorded": ok.astype(int), "cov_pilot": x.Pilot}).sort_values(["id", "task", "profile"])
assert d.id.nunique() == 1356
assert len(d) == 48816 and not d.filter(like="attr_").isna().any().any()
rep = validate_conjoint_frame(d, label="pakalniete_2017_latvia_marine"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "pakalniete_2017_latvia_marine.csv", index=False)
