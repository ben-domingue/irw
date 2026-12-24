#!/usr/bin/env python3
"""Cheap theatre tickets in Warsaw, choice experiment, from
Wisniewska, A., & Czajkowski, M. (2017). Designing a socially efficient cultural policy: the case of municipal theaters in Warsaw. International
Journal of Cultural Policy. https://doi.org/10.1080/10286632.2017.1308504
Data: Zenodo doi:10.5281/zenodo.25323120, CC BY 4.0. File read: TEATR_dane_02.mat (the authors' corrected version of TEATR_dane_01.mat).
Usage: python3 wisniewska_2017.py <dir holding TEATR_dane_02.mat> <output dir>      (needs numpy, pandas, scipy)

Online survey, February-March 2014, 1,700 residents of Warsaw. 12 tasks: "Wariant A, Kontynuacja obecnych rozwiazan" (current arrangements), shown with
its own levels and so a profile, or a programme that gives tickets for 5 PLN in some of four kinds of theatres; no opt-out.
LEVEL TEXT: as on the screenshots of the questionnaire in the deposit, in Polish: "bilety za 5 zl" = tickets for PLN 5, "bez zmian" = no change; the
annual cost is per respondent. profile 1 = status quo, 2 = programme (the screenshots show the programme on the left).
The order of the attributes was rotated between respondents (cov_attribute_order_code) and so was the order of the tables; task is the file's number of the table, not the order shown.
The same choices are in Zenodo 25309688 (Czajkowski et al. 2017, Journal of Economic Behavior & Organization 142, 47-63): identical in every row.
cov_consequentiality_treatment_code: the four versions of the script on the consequences of the survey (vcons), not labelled in the deposit.
Not kept: theatre-going and other leisure habits, household, income, attitudes.
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy.io import loadmat
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402

def mat(p):
    m = loadmat(p); v = {k: a.ravel() for k, a in m.items() if k[0] != "_" and a.dtype.kind in "fiub" and 1 in a.shape}
    n = max(map(len, v.values()))
    return pd.DataFrame({k: a for k, a in v.items() if len(a) == n})


x = mat(Path(sys.argv[1]) / "TEATR_dane_02.mat")
x["id"] = np.arange(len(x)) // 24 + 1
assert x.id.max() == 1700 and (x.groupby("id").ID_resp.nunique() == 1).all() and (x.groupby(["id", "CT"]).ANS.sum() == 1).all() and (x.groupby("id").CT.nunique() == 12).all()
assert (x[x.ALT == 1][["ROZ", "SRO", "DZI", "EKS", "COST"]] == 0).all().all()
t5 = lambda s: s.map({0: "bez zmian", 1: "bilety za 5 zł"})
d = pd.DataFrame({
    "id": x.id, "task": x.CT.astype(int), "profile": x.ALT.astype(int), "choice": x.ANS.astype(int),
    "attr_teatry_rozrywkowe": t5(x.ROZ), "attr_teatry_srodka": t5(x.SRO), "attr_teatry_dzieciece": t5(x.DZI), "attr_teatry_eksperymentalne": t5(x.EKS),
    "attr_roczny_koszt": x.COST.astype(int).astype(str) + " zł", "trial_card": x.INDEX.astype(int) // 10,
    "cov_gender_code": x.sex.astype(int), "cov_birth_year": x.yearborn.astype(int), "cov_education_group_code": x.edugroup.astype(int),
    "cov_consequentiality_treatment_code": x.vcons.astype(int), "cov_attribute_order_code": x.attorder.astype(int),
    "cov_survey_weight": x.waga}).sort_values(["id", "task", "profile"])
assert len(d) == 40800 and not d.filter(like="attr_").isna().any().any()
rep = validate_conjoint_frame(d, label="wisniewska_2017_warsaw_theatres"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "wisniewska_2017_warsaw_theatres.csv", index=False)
