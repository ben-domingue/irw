#!/usr/bin/env python3
"""Form, size and colour of oral medications, choice experiment with outpatients in Poland, from
Kurczewska-Michalak, M., Kardas, P., & Czajkowski, M. (2020). Patients' preferences and willingness to pay for solid forms of oral medications:
Results of the discrete choice experiment in Polish outpatients. Pharmaceutics, 12, 236. https://doi.org/10.3390/pharmaceutics12030236
Data: Zenodo doi:10.5281/zenodo.25139089, CC BY 4.0. File read: PHARM_fin.mat (MATLAB v5); meanings from README.md and PHARM_04.m.
Usage: python3 kurczewska_2020.py <dir holding PHARM_fin.mat> <output dir>      (needs scipy, pandas)

Face-to-face interviews in primary care, 2014, 220 respondents (20 pilot, 200 main survey; the article reports the 200), 16 tasks x 2 medications,
forced choice. 8 tasks concern a short-term treatment and 8 a chronic one (trial_treatment; hundreds digit of idx: 1 chronic, 2 short-term).
LEVEL TEXT: the labels of the README (English; the interviews were in Polish). The article shows the medications as pictures.
task = CT; the order of the sets in it differs between respondents.
cov_education_code (3 levels), cov_employment_code and cov_residence_code: the deposit gives no labels. Income is not kept.
"""
import sys
from pathlib import Path
import pandas as pd
from scipy.io import loadmat
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402

x = pd.DataFrame({k: v.ravel().astype(float) for k, v in loadmat(Path(sys.argv[1]) / "PHARM_fin.mat").items() if k[0] != "_"})
i = x.idx.astype(int)
d = pd.DataFrame({
    "id": x.RESPID.astype(int), "task": x.CT.astype(int), "profile": x.ALT.astype(int), "choice": x.ANS.astype(int),
    "attr_form": x.form.map({1: "round tablet", 2: "long tablet", 3: "capsule"}), "attr_size": x["size"].map({1: "small", 2: "medium", 3: "large"}),
    "attr_color": x.color.map({1: "white", 2: "yellow", 3: "blue", 4: "red"}), "attr_weekly_copayment": x.price.astype(int).astype(str) + " PLN",
    "trial_treatment": (i // 100 % 10).map({1: "chronic treatment", 2: "short-term treatment"}), "trial_choice_set": i // 10 % 10,
    "cov_gender": x.FEM.map({1: "female", 0: "male"}), "cov_age": x.AGE, "cov_education_code": x.EDU.astype(int), "cov_employment_code": x.WORK.astype(int),
    "cov_residence_code": x.CITY.astype(int), "cov_chronic_medication": x.PERMPHARM.astype(int), "cov_phase": x.PHASE.map({0: "pilot", 1: "main survey 1", 2: "main survey 2"})})
d = d.sort_values(["id", "task", "profile"]); assert (d.groupby(["id", "task"]).choice.sum() == 1).all() and (d.groupby("id").trial_treatment.value_counts() == 16).all()
assert len(d) == 7040 and not d.filter(like="attr_").isna().any().any()
rep = validate_conjoint_frame(d, label="kurczewska_2020_medication_forms"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "kurczewska_2020_medication_forms.csv", index=False)
