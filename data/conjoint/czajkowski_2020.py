#!/usr/bin/env python3
"""Choice of higher education programme, choice experiment with young people in Poland, from
Czajkowski, M., Gajderowicz, T., Giergiczny, M., Grotkowska, G., & Sztandar-Sztanderska, U. (2020). Choosing the future: Economic preferences for higher
education using discrete choice experiment method. Research in Higher Education, 61, 510-539. https://doi.org/10.1007/s11162-019-09572-w
Data: Zenodo doi:10.5281/zenodo.25309763, CC BY 4.0. Files read: EDU2_DCE_01.mat (MATLAB v7.3), edu2_data_sd_all.mat (v5); codes from the two .m scripts.
Usage: python3 czajkowski_2020.py <dir holding both files> <output dir>      (needs h5py, scipy, pandas; about 1.5 GB of memory)

Computer-assisted personal interviews, August - December 2014, random sample of 20,000 people aged 18-30, 12 tasks x 3 programmes, forced choice.
PARTIAL PROFILES: 10,000 respondents (design types 1 and 2) saw in each task the tuition fee, the salary and two of the other four attributes; the
other two are 0 on all three programmes of the task and are stored as (not shown). This is read from the data (exactly two of the four in every
one of those tasks; never in types 3 and 4, where every attribute varies); the article does not mention it, and the authors' scripts treat 0 as the reference level.
LEVEL TEXT: Tables 1 and 2 of the article (English translation of the card), amounts in PLN as on the card. Codes: prestige 1 = positions 1-3 (highest).
Salary: "Mean salary five years after graduation" on the card, four years in Table 1 and the README.
task = CSID1, a permutation of 1-12 for every respondent, whose order differs from the number of the choice set.
Not kept: the rest of the questionnaire (education history, exam results, family, work). cov_size_of_place_code: 1 = village, 2-5 = towns up to 100,000, 6-7 = up to 500,000, 8 = larger
(comments of education_choices_LC.m); 9 has no label there.
"""
import sys
from pathlib import Path
import h5py, pandas as pd
from scipy.io import loadmat
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402

p = Path(sys.argv[1]); f = h5py.File(p / "EDU2_DCE_01.mat", "r")
x = pd.DataFrame({k: f[k][()].ravel().astype("int32") for k in "RESPID CSID1 DESID TYP ANS K W Z O J D lp".split()})
s = loadmat(p / "edu2_data_sd_all.mat", variable_names=["RESPID", "KLASYFIKACJA", "PLEC", "S1", "KLASAWLK"])
s = pd.DataFrame({k: s[k].ravel().astype(int) for k in ("RESPID", "KLASYFIKACJA", "PLEC", "S1", "KLASAWLK")})
x = x.merge(s, "left", "RESPID", validate="m:1"); assert len(x) == 720000 and x.S1.notna().all()
key = ["RESPID", "CSID1"]; x["profile"] = x.groupby(key).cumcount() + 1
assert (x.groupby(key).ANS.sum() == 1).all() and (x.groupby(key).size() == 3).all() and (x.groupby(key).lp.nunique() == 1).all()
hid = {k: x.groupby(key)[k].transform("max") == 0 for k in "ZOJD"}; n = sum(h.astype(int) for h in hid.values())
assert set(n[x.TYP <= 2]) == {2} and set(n[x.TYP > 2]) == {0} and all(((x[k] > 0) | hid[k]).all() for k in "ZOJ")
fee = {k: f"{1000 * k:d} PLN" + (" (stipend)" if k < 0 else "") for k in (-3, -1, 0, 3, 5, 7)}
g = {6: "never went to university, does not intend to", 1: "intends to go to university within 12 months", **dict.fromkeys((2, 3, 4), "student"), **dict.fromkeys((5, 7, 8, 9, 10), "university graduate")}
z = lambda k, m: x[k].map(m).mask(hid[k], "(not shown)")
d = pd.DataFrame({
    "id": x.RESPID, "task": x.CSID1, "profile": x.profile, "choice": x.ANS, "attr_tuition_fee_semester": x.K.map(fee), "attr_salary_after_graduation": (1000 * x.W).astype(str) + " PLN",
    "attr_personal_interests": z("Z", {1: "Low", 2: "Medium", 3: "High"}), "attr_distance_from_home": z("O", {1: "0-30 km", 2: "31-100 km", 3: "101-250 km", 4: "251 km or more"}),
    "attr_prestige_ranking_place": z("J", {1: "1-3", 2: "4-10", 3: "11-30"}), "attr_mode_of_study": z("D", {1: "Full-time (weekdays)", 0: "Part-time (weekends)"}),
    "trial_choice_set": x.DESID, "cov_design_type": x.TYP, "cov_gender": x.PLEC.map({1: "male", 2: "female"}), "cov_birth_year": x.S1, "cov_education_status": x.KLASYFIKACJA.map(g),
    "cov_size_of_place_code": x.KLASAWLK}).sort_values(["id", "task", "profile"])
u = d.drop_duplicates("id").cov_education_status.value_counts().to_dict(); assert sorted(u.values()) == [1167, 3501, 4396, 10936], u
assert len(d) == 720000 and not d.filter(like="attr_").isna().any().any()
rep = validate_conjoint_frame(d, label="czajkowski_2020_higher_education"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "czajkowski_2020_higher_education.csv", index=False)
