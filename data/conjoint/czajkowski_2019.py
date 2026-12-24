#!/usr/bin/env python3
"""Social norms and household recycling, choice experiment in three Polish cities, from
Czajkowski, M., Zagorska, K., & Hanley, N. (2019). Social norm nudging and preferences for household recycling. Resource and Energy Economics, 58,
101110. https://doi.org/10.1016/j.reseneeco.2019.07.004
Data: Zenodo doi:10.5281/zenodo.25433367, CC BY 4.0. File read: data/czh_2019_data.csv; meanings from README.md.
Usage: python3 czajkowski_2019.py <dir holding czh_2019_data.csv> <output dir>      (needs pandas)

Online survey, February 2014, Warsaw, Krakow and Bialystok. 12 tasks x 3 waste collection contracts, or keep the household's current contract. The
current contract has no levels in the data, so picking it is the opt-out: trial_optout = 1, choice = 0 on every profile.
LEVEL TEXT: English descriptions of the deposit; respondents saw Polish.
cov_information_treatment: text shown before the tasks about how many people sort their waste. The deposit names the eight versions T1-T8 (T1-T3 the
share in the country, low to high; T4 and T6 in the city, low and high; T5 and T7 both, low and high; T8 = control, no information).
Kept: all 1,853, as in the article. The deposit says that 36 pairs of respondents shared a panel number and may be repeated participations.
cov_city_code: the three cities, not labelled. cov_design_block: 243 respondents with block 1 saw other
choice sets than the other 806 (probably a pilot; the deposit does not say). Household sizes 50 and 123 (one respondent each) are set to missing.
Not kept: income, work, attitudes, current bills.
"""
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402

x = pd.read_csv(Path(sys.argv[1]) / "czh_2019_data.csv")
assert x.RESP.nunique() == 1853 and (x.groupby(["RESP", "CT"]).ANS.sum() == 1).all() and (x[x.ALT == 4][["SORT", "TIME", "FEE"]] == 0).all().all()
x["out"] = x.ANS.where(x.ALT == 4).groupby([x.RESP, x.CT]).transform("max"); x = x[x.ALT < 4]
d = pd.DataFrame({
    "id": x.RESP, "task": x.CT, "profile": x.ALT, "choice": x.ANS,
    "attr_waste_sorting": x.SORT.map({1: "no in-home sorting", 2: "into 2 categories", 3: "into 3 categories", 5: "into 5 categories"}),
    "attr_collection_frequency": x.TIME.map({.5: "once every two weeks", 1: "once a week", 2: "2 times a week", 3: "3 times a week", 7: "7 times a week"}),
    "attr_monthly_cost": x.FEE.astype(str) + " PLN", "trial_optout": x.out.astype(int), "cov_information_treatment": "T" + x.INFO.astype(str),
    "cov_gender": x.male.map({1: "male", 0: "female"}), "cov_age": x.age, "cov_education_code": x.EDU.astype("Int64"), "cov_city_code": x.CITY,
    "cov_household_size": x.hh.where(x.hh < 20).astype("Int64"), "cov_n_children": x.hhc, "cov_design_block": x.BLOK,
    "cov_current_sorting": x.SORT_cat2.map({0: "does not sort", 2: "2 categories", 3: "3 categories", 4: "4 categories", 5: "5 categories", 6: "6 categories", 45: "4-5 categories"}),
    "cov_current_frequency_per_week": x.FREQ_now.map({1: 7, 2: 3, 3: 2, 4: 1, 5: .5, 6: .5})}).sort_values(["id", "task", "profile"])
assert len(d) == 66708 and not d.filter(like="attr_").isna().any().any()
rep = validate_conjoint_frame(d, label="czajkowski_2019_social_norm_recycling"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "czajkowski_2019_social_norm_recycling.csv", index=False)
