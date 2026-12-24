#!/usr/bin/env python3
"""English-medium instruction courses, choice experiment with university students in South Korea, from
Lin, Y.-H. (2026). Discrete Choice Experiment about English-Mediated Instruction in Korea (Version 2) [Data set]. Mendeley Data.
https://doi.org/10.17632/dp7wr5pmrk.2, CC BY 4.0. File read: data.xlsx (sheets data, Codebook, Choice_set_pairs).
Usage: python3 lin_2026.py <dir holding data.xlsx> <output dir>      (needs openpyxl, pandas)

Online survey, November 2023 - May 2024, 320 students, 8 tasks x 2 courses plus "neither course" (no attributes: the opt-out).
48 choice sets in 6 blocks of 8, block by month of birth. Sets 13-18 exist in two or three versions; the levels are those stored in each row.
LEVEL TEXT: the English labels of the codebook; 287 students answered a Korean version, 33 an English one (cov_survey_language).
task = rank of the choice-set number within the respondent; the order of presentation is not documented.
DROPPED: 23 tasks of choice set 5, shown with an error in an early version of the survey; the deposit blanks the answer and the levels
shown are not known. Those 23 respondents have 7 tasks. 2,537 tasks remain, as in the codebook (1,036 / 1,265 / 236).
Not kept: the multiple-answer questions on benefits and challenges of the courses.
"""
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402

x = pd.read_excel(Path(sys.argv[1]) / "data.xlsx", sheet_name="data")
assert len(x) == 2560 and x.No.nunique() == 320 and (x.groupby("No").ChoiceSet.nunique() == 8).all()
x["Decision"] = pd.to_numeric(x.Decision.astype(str).str.strip(), errors="coerce")
x["task"] = x.groupby("No").ChoiceSet.rank().astype(int)
assert (x[x.Decision.isna()].ChoiceSet == 5).all() and x.Decision.isna().sum() == 23
x = x[x.Decision.notna()]; assert x.Decision.value_counts().to_dict() == {2: 1265, 1: 1036, 3: 236}
lang = {0: "Korean", 1: "English"}
sub = {0: "Compulsory", 1: "Subject optional", 2: "General education"}
grade = {0: "Absolute", 1: "Relative 1: up to top 30% receive A/A+", 2: "Relative 2: up to top 50% receive A/A+"}
who = {0: "Korean", 1: "Foreign (non-Korean)"}
out = []
for k in (1, 2):
    out.append(pd.DataFrame({
        "id": x.No, "task": x.task, "profile": k, "choice": (x.Decision == k).astype(int),
        "attr_delivery_language": x[f"L{k}1"].map(lang), "attr_subject_type": x[f"L{k}2"].map(sub), "attr_grading_type": x[f"L{k}3"].map(grade),
        "attr_instructor_nationality": x[f"L{k}4"].map(who), "attr_fee_per_credit": "KRW " + x[f"L{k}5"].map("{:,}".format),
        "trial_optout": (x.Decision == 3).astype(int), "trial_choice_set": x.ChoiceSet,
        "cov_gender": x.Q1.map({1: "female", 0: "male"}), "cov_first_language": x.Q2.map({1: "Korean", 2: "English", 3: "Other"}),
        "cov_enrolment": x.Q3.map({0: "Undergraduate", 1: "Postgraduate"}),
        "cov_major": x.Q4.map({1: "Engineering sciences", 2: "Natural sciences", 3: "Social sciences", 4: "Humanities", 5: "Other"}),
        "cov_taken_emi_course": x.Q0, "cov_n_emi_courses": x.Q51, "cov_n_english_courses": x.Q61, "cov_usual_course_fee_10000krw": x.Q7,
        "cov_survey_language": x.Source.map({"KR": "Korean", "EN": "English"}), "cov_response_year": x.Year}))
d = pd.concat(out).sort_values(["id", "task", "profile"])
assert not d.filter(like="attr_").isna().any().any() and len(d) == 5074
rep = validate_conjoint_frame(d, label="lin_2026_emi_courses"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "lin_2026_emi_courses.csv", index=False)
