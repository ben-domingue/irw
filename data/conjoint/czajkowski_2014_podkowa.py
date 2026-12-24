#!/usr/bin/env python3
"""Waste collection contracts in Podkowa Lesna, choice experiment, from
Czajkowski, M., Kadziela, T., & Hanley, N. (2014). We want to sort! Assessing households' preferences for sorting waste. Resource and Energy Economics,
36(1), 290-306. https://doi.org/10.1016/j.reseneeco.2013.05.006
Data: Zenodo doi:10.5281/zenodo.25324610, CC BY 4.0. File read: data/DATA.3.csv; meanings from README.md.
Usage: python3 czajkowski_2014_podkowa.py <dir holding DATA.3.csv> <output dir>      (needs pandas)

Mail survey, Podkowa Lesna (Poland), summer 2011: 262 questionnaires of 6 tasks and 33 of the pilot of 9 tasks (cov_pilot), 3 contracts per task, no
status quo and no opt-out.
LEVEL TEXT: English translation of the choice card in the working paper (Figure 1); respondents saw Polish.
Not answered: 498 tasks, no alternative marked: choice is missing in all three profiles.
id: main survey = questionnaire number, pilot = 1000 + number (the numbering restarts). Missing (-999) and one year of birth 1041 are set to missing.
Not kept: income, questions on the town and on current waste handling except sorting.
"""
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402

x = pd.read_csv(Path(sys.argv[1]) / "DATA.3.csv"); x["id"] = x.lp + 1000 * x.PILOT
for c in ("MALE", "YEAR", "EDU", "HH", "HHc", "Q6"): x[c] = pd.to_numeric(x[c], errors="coerce").mask(lambda s: s == -999)
s = x.groupby(["id", "CS"]).ANS.transform("sum")
assert x.id.nunique() == 295 and x[x.PILOT == 1].id.nunique() == 33 and (x.groupby(["id", "CS"]).size() == 3).all() and s.isin([0, 1]).all() and (s == 0).sum() == 498 * 3
d = pd.DataFrame({
    "id": x.id, "task": x.CS, "profile": x.ALT, "choice": x.ANS.where(s == 1).astype("Int64"),
    "attr_waste_sorting_in_household": x.SORT.map({0: "None", 2: "Into 2 categories", 5: "Into 5 categories"}),
    "attr_frequency_of_collection": x.TIME.map({1: "Once every 4 weeks", 2: "Once every 2 weeks", 4: "Once every week"}),
    "attr_monthly_cost_for_your_household": x.FEE.astype(str) + " PLN",
    "cov_gender": x.MALE.map({1: "male", 0: "female"}), "cov_birth_year": x.YEAR.where(x.YEAR > 1900).astype("Int64"),
    "cov_education": x.EDU.map({0: "primary", 1: "secondary", 2: "post-secondary", 3: "tertiary"}), "cov_household_size": x.HH.astype("Int64"),
    "cov_n_children": x.HHc.astype("Int64"), "cov_currently_sorts_waste": x.Q6.map({0: "all", 1: "part", 2: "no", 3: "otherwise"}),
    "cov_questionnaire_version": x.VER.astype(str), "cov_pilot": x.PILOT}).sort_values(["id", "task", "profile"])
assert len(d) == 5607 and not d.filter(like="attr_").isna().any().any()
rep = validate_conjoint_frame(d, label="czajkowski_2014_podkowa_waste"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "czajkowski_2014_podkowa_waste.csv", index=False)
