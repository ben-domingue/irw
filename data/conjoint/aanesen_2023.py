#!/usr/bin/env python3
"""Growth of salmon farming in Norway, choice experiment, from
Aanesen, M., Czajkowski, M., Lindhjem, H., & Navrud, S. (2023). Trade-offs in the transition to a blue economy: Mapping social acceptance of aquaculture
expansion in Norway. Science of the Total Environment, 859, 160199. https://doi.org/10.1016/j.scitotenv.2022.160199
Data: Zenodo doi:10.5281/zenodo.25328381, CC BY 4.0. Files read: data/salmon_data_all.csv, code/norwegian_salmon_all.m (parsed as text: the
design DESIGN4 and the rule that assigns a design block), wording from questionnaire/Survey_AQUA_expansion_English.pdf and the codebooks.
Usage: python3 aanesen_2023.py <the package directory> <output dir>      (needs pandas)

Internet panel, December 2020 - April 2021, 5,065 respondents (352 in the pilot), 6 tasks. FULL GROWTH (the current plan, no cost, always the same levels) against one
(2,516 respondents) or two (2,549) LOWER GROWTH scenarios. FULL GROWTH has levels, so it is profile 1.
"Don't know" could be chosen in the pilot and by half of the main survey (cov_dont_know_offered): trial_optout = 1, choice = 0 on every profile.
Tasks not answered (code 9996): choice and trial_optout missing.
LEVEL TEXT: composed from the English translation of the questionnaire (the survey was in Norwegian, the cards are not in the deposit); the numbers are those of the design.
The tax levels and the design changed between waves (cov_wave 0 pilot, 1, 2, 3; phases of the script). task = position (six cards in a fixed order within a block).
Not kept: county, region, income, household, interview date, attitudes, the panel weight (its construction is not documented).
"""
import re, sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402

p = Path(sys.argv[1]); x = pd.read_csv(p / "data/salmon_data_all.csv", low_memory=False)
code = (p / "code/norwegian_salmon_all.m").read_text(encoding="latin1")
D = re.search(r"^DESIGN4 = \[(.*?)\];", code, re.M | re.S).group(1)
D = pd.DataFrame([[float(v) for v in r.split(",")] for r in D.split(";") if r.strip()], columns=["v", "block", "task", "profile", "meals", "jobs", "plastic", "lice", "cost"])
D = D.drop_duplicates(["block", "task", "profile"]) if not D.drop(columns="v").drop_duplicates().duplicated(["block", "task", "profile"]).any() else None
wave = pd.Series(0, index=x.index); wave[x.HovedVersjon == 1] = 1; wave[x.KortVersjon == 1] = 2; wave[x.projectDetails_version == 8] = 3
start = {(0, 1): 0, (0, 2): 2, (1, 1): 4, (1, 2): 7, (2, 1): 10, (2, 2): 19, (3, 1): 28, (3, 2): 37}
x["block"] = x.VCK + [start[w, v] for w, v in zip(wave, x.VCJ)]; x["wave"] = wave
heard = {1: "I am well informed", 2: "Have heard about the plans, but don't know them well", 3: "Have not heard about such plans", 9999: "I don't know"}
eat = {1: "Yes, at least once a week", 2: "Yes, at least once a month but not weekly", 3: "Yes, but less than once a month", 4: "No, I do not eat Norwegian farmed salmon",
       6: "No, I do not eat fish at all", 9999: "I don't know"}
grow = {1: "-2 Very negative", 2: "-1", 3: "0 Neutral", 4: "+1", 5: "+2 Very positive", 9999: "I don't know"}
out = []
for t, q in enumerate(("VBS", "VBT", "VBV", "VBW", "VBX", "VBY"), 1):
    a = x[q]; assert a.isin([1, 2, 3, 9996, 9999]).all() and not ((a == 3) & (x.VCJ == 1)).any()
    for k in (1, 2, 3):
        s = x[(x.VCJ == 2) | (k < 3)]; e = s[["block"]].assign(task=t, profile=k).merge(D, "left", ["block", "task", "profile"]); e.index = s.index
        r = a[s.index]; skip = r == 9996
        out.append(pd.DataFrame({
            "id": s.RespondentSerial, "task": t, "profile": k, "choice": (r == k).astype("Int64").mask(skip), "attr_scenario": "FULL GROWTH" if k == 1 else "LOWER GROWTH",
            "attr_meals": e.meals.map("{:g} million meals per day".format), "attr_jobs": (1000 * e.jobs).map("{:,.0f} jobs".format),
            "attr_wild_salmon": e.lice.map("up to {:g}% of the young wild salmon die".format), "attr_plastic": (1000 * e.plastic).map("{:,.0f} plastic items per year".format),
            "attr_income_tax_increase": (1000 * e.cost).map("{:,.0f} NOK per year".format), "trial_optout": (r == 9999).astype("Int64").mask(skip),
            "cov_gender": s.NorDemokjonnx.map({1: "male", 2: "female"}), "cov_age": s.NorDemoalder, "cov_education_code": s.NorDemoutd6delt,
            "cov_informed_about_growth_plans": s.VCH.map(heard), "cov_view_of_growth": s.VBM.map(grow), "cov_eats_farmed_salmon": s.VBG.map(eat),
            "cov_wave": s.wave, "cov_design_block": s.block, "cov_n_scenarios": s.VCJ + 1, "cov_dont_know_offered": s.VCKtvang.map({1: 0, 2: 1}).where(s.wave > 0).astype("Int64")}))
            # VCKtvang is empty in the pilot
d = pd.concat(out).sort_values(["id", "task", "profile"])
assert not d.filter(like="attr_").apply(lambda c: c.str.contains("nan")).any().any()
assert d[d.profile == 1].filter(like="attr_").drop_duplicates().shape[0] == 1
assert len(d) == 6 * (2 * 2516 + 3 * 2549) and not d.filter(like="attr_").isna().any().any()
rep = validate_conjoint_frame(d, label="aanesen_2023_salmon_farming"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "aanesen_2023_salmon_farming.csv", index=False)
