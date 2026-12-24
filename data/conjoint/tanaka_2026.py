#!/usr/bin/env python3
"""Child poverty policy packages, conjoint experiment in Japan, from
Tanaka, Y. (2026). Distributional substance and justificatory framing: Testing social investment and rights frames on child poverty policy
preferences in Japan. The British Journal of Sociology. https://doi.org/10.1111/1468-4446.70199
Data: OSF https://osf.io/qx79e/ (doi:10.17605/OSF.IO/QX79E), data CC BY 4.0. Files read: respondents.csv, tasks.csv; meanings from README.md and codebook.csv.
Usage: python3 tanaka_2026.py <dir holding the two files> <output dir>      (needs pandas)

Online survey, 10-13 March 2025, residents of Japan aged 18-69, 5 tasks x 2 policies. A framing text (cov_framing_condition) came before the tasks.
"Don't know" was offered: trial_optout = 1, choice = 0 on both profiles. Not answered: choice and trial_optout missing.
Left out: tasks that were not displayed (the respondent had left), and so respondents who saw no task.
Kept, but dropped by the authors: tasks answered "don't know" or not at all, and tasks whose two random profiles were the same (trial_identical_profiles).
LEVEL TEXT: the English values of the deposit; respondents saw Japanese (and monthly yen amounts with the income threshold).
"""
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402

p = Path(sys.argv[1]); r = pd.read_csv(p / "respondents.csv"); x = pd.read_csv(p / "tasks.csv")
assert len(r) == 2259 and len(x) == 22590 and r.id.is_unique
x = x[~x.not_displayed.astype(bool)]; dk = x.dont_know.map({True: 1, False: 0, "TRUE": 1, "FALSE": 0}).astype("Int64")
a = ["eligibility", "income_threshold", "support_type", "condition", "funding_source", "expected_return"]
d = x[["id", "task", "profile"]].assign(choice=x.chosen.astype("Int64").mask((dk == 1).fillna(False), 0), **{"attr_" + k: x[k] for k in a}, trial_optout=dk,
                                        trial_identical_profiles=x.identical_profiles.astype(int))
yes = lambda s: s.map({"correct": 1, "incorrect": 0}).astype("Int64")
c = pd.DataFrame({
    "id": r.id, "cov_framing_condition": r.frame, "cov_comprehension_before_correct": yes(r.comprehension_pre), "cov_recall_after_correct": yes(r.comprehension_post),
    "cov_gender": r.female.map({1: "female", 0: "male"}), "cov_age_group": r.age_group, "cov_education_years": r.educ_years.astype("Int64"), "cov_employment": r.employment,
    "cov_household_income_10000jpy": r.hh_income, "cov_marital_status": r.marital, "cov_has_child": r.has_child.astype("Int64"), "cov_party_support": r.party})
d = d.merge(c, "left", "id", validate="m:1").sort_values(["id", "task", "profile"])
u = d[(d.trial_optout == 0) & (d.trial_identical_profiles == 0)]
assert u.id.nunique() == 1572 and len(u) == 13518 and not d.filter(like="attr_").isna().any().any()   # the README's analysis sample
rep = validate_conjoint_frame(d, label="tanaka_2026_child_poverty_policy"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "tanaka_2026_child_poverty_policy.csv", index=False)
