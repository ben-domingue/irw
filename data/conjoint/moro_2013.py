#!/usr/bin/env python3
"""Livelihoods and bushmeat hunting in the western Serengeti, choice experiment, from
Moro, M., Fischer, A., Czajkowski, M., Brennan, D., Lowassa, A., Naiman, L. C., & Hanley, N. (2013). An investigation using the choice experiment
method into options for reducing illegal bushmeat hunting in western Serengeti. Conservation Letters, 6(1), 37-45.
https://doi.org/10.1111/j.1755-263X.2012.00284.x
Data: Zenodo doi:10.5281/zenodo.25349590, CC BY 4.0. File read: data/hunt_choice_data.csv; codebook data/codebook.md, wording docs/pilot_design_note_2010.pdf.
Usage: python3 moro_2013.py <dir holding hunt_choice_data.csv> <output dir>      (needs pandas)

Interviews, six villages in Tanzania, December 2010 - February 2011, 200 households, 4 tasks x 3 unlabelled alternatives, no status quo and no opt-out.
One respondent answered 3 tasks.
LEVEL TEXT: built from the codebook and the design note (English); respondents heard Swahili descriptions.
No personal covariate is kept, because the questions touch an illegal activity in a small rural sample.
"""
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402

x = pd.read_csv(Path(sys.argv[1]) / "hunt_choice_data.csv"); g = x.groupby(["resp", "cs"])
assert x.resp.nunique() == 200 and (g.size() == 3).all() and (g.choice.sum() == 1).all() and (x.sim == 0).all()
yn = {0: "no", 1: "yes"}
d = pd.DataFrame({
    "id": x.resp, "task": x.cs, "profile": x.alt, "choice": x.choice, "attr_cows_owned": x.cows.astype(str), "attr_microcredit_group_in_village": x.mc.map(yn),
    "attr_wage": x.job.map(lambda v: "0 TSh per month" if v == 0 else f"{int(v):,} TSh per month"), "attr_good_road_to_village": x.ma.map(yn),
    "attr_hunting_per_year": x.hw.map({0: "not at all", 1: "1 week", 8: "8 weeks", 24: "24 weeks"}),
    "attr_likelihood_of_arrest_per_trip": x.arr.round(1).map({0: "0 of 10", .1: "1 of 10", .2: "2 of 10", .4: "4 of 10"}),
    "cov_design_block": x.block}).sort_values(["id", "task", "profile"])
assert len(d) == 2397 and not d.filter(like="attr_").isna().any().any()
rep = validate_conjoint_frame(d, label="moro_2013_serengeti_bushmeat"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "moro_2013_serengeti_bushmeat.csv", index=False)
