#!/usr/bin/env python3
"""Outpatient care experiences, choice experiment in Hungary, from
Brito Fernandes, O., Pentek, M., Kringos, D., Klazinga, N., Gulacsi, L., & Baji, P. (2020). Eliciting preferences for outpatient care experiences in
Hungary: A discrete choice experiment with a national representative sample. PLOS ONE, 15(7), e0235165.
https://doi.org/10.1371/journal.pone.0235165
Data: supporting information of the article (S1 Dataset, S1 File, S2 File), CC BY 4.0. File read: S1 Dataset, saved as pone.0235165.s001.xlsx.
Usage: python3 britofernandes_2020.py <dir holding the file> <output dir>      (needs openpyxl, pandas)

Online survey, 1,000 adults in Hungary, 5 tasks x 2 kinds of medical care, forced choice.
LEVEL TEXT: the authors' English translation of the cards (S2 File); respondents saw Hungarian.
task = the file's choice number, the place of the choice set in its block (S2 File); whether the order was random is not said.
Not kept: difficulty of the tasks and the reasons for it.
"""
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402

x = pd.read_excel(Path(sys.argv[1]) / "pone.0235165.s001.xlsx", sheet_name="Dataset", dtype=str)
g = x.groupby(["ID", "cno"]); assert x.ID.nunique() == 1000 and (g.size() == 2).all() and (g.choice.apply(lambda s: (s == "Yes").sum()) == 1).all()
wait = {"No waiting": "do not have to wait", "Wait 1 hour": "have to wait 1 hour", "Wait 2 hours": "have to wait 2 hours", "Wait 4 hours": "have to wait 4 hours"}
d = pd.DataFrame({
    "id": x.ID, "task": x.cno.astype(int), "profile": x.alternative.astype(int) + 1, "choice": (x.choice == "Yes").astype(int),
    "attr_waiting_time_for_appointment": x.A1.map({"Next day": "You have a medical appointment the next day.", "In 2 weeks": "You have a medical appointment in 2 weeks.",
        "In 6 weeks": "You have a medical appointment in 6 weeks (1.5 months).", "In 12 weeks": "You have a medical appointment in 12 weeks (3 months)."}),
    "attr_waiting_time_at_office": "On the actual day of the consultation, you " + x.A2.map(wait) + " before you are actually seen.",
    "attr_time_with_doctor": x.A3.map({"No": "The doctor does not spend enough time with you during the consultation.", "Yes": "The doctor spends enough time with you during the consultation."}),
    "attr_explanations": x.A4.map({"No": "The doctor explains things in a way that is not easy to understand.", "Yes": "The doctor explains things in a way that is easy for you to understand."}),
    "attr_questions": x.A5.map({"No": "The doctor does not give you an opportunity to ask questions or raise concerns about recommended treatment.",
                                "Yes": "The doctor gives you an opportunity to ask questions or raise concerns about recommended treatment."}),
    "attr_involvement_in_decisions": x.A6.map({"No": "The doctor does not involve you as much as you wanted to be in decisions about your care and treatment.",
                                               "Yes": "The doctor involves you as much as you wanted to be in decisions about your care and treatment."}),
    "attr_out_of_pocket_payment": "The consultation costs you HUF " + x.A7.str.replace(" Ft", "") + ".",
    "cov_gender": x.sex.map({"Women": "female", "Men": "male"}), "cov_age_group": x.agegroup, "cov_education": x.education, "cov_region": x.region,
    "cov_residence": x.residence, "cov_design_block": x.block.astype(int)}).sort_values(["id", "task", "profile"])
assert len(d) == 10000 and not d.filter(like="attr_").isna().any().any()
rep = validate_conjoint_frame(d, label="britofernandes_2020_outpatient_care"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "britofernandes_2020_outpatient_care.csv", index=False)
