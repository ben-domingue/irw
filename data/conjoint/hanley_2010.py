#!/usr/bin/env python3
"""Hen harriers and golden eagles on grouse moors, two choice experiments with the public in Scotland, from
(study 1) Hanley, N., Czajkowski, M., Hanley-Nickolls, R., & Redpath, S. (2010). Economic values of species management options in human-wildlife
conflicts: Hen Harriers in Scotland. Ecological Economics, 70(1), 107-113. https://doi.org/10.1016/j.ecolecon.2010.08.009
(study 2 and both together) Czajkowski, M., Hanley, N., & LaRiviere, J. (2016). Controlling for the effects of information in a public goods discrete
choice model. Environmental and Resource Economics, 63, 523-544. https://doi.org/10.1007/s10640-014-9847-z
Data: Zenodo doi:10.5281/zenodo.25334265, CC BY 4.0. File read: data/hh_survey_both_studies.csv; codebook data/codebook.md, questionnaires in docs/.
Usage: python3 hanley_2010.py <dir holding hh_survey_both_studies.csv> <output dir>      (needs pandas)

Paper questionnaires, 6 tasks x 4 labelled options: do nothing, stricter law, feeding stations, move eggs and chicks. "Do nothing" was shown with its
own levels, so it is a profile; no opt-out. cov_study: 1 = 223 respondents, 2 = 352 respondents who got other information on the conflict.
LEVEL TEXT: from the choice table of the questionnaire (English, as shown).
Study 1 is also in Zenodo 25330218: the same respondents and answers; in task 3 the cost differs for 57 of them (20 there, 10 or 25 pounds here).
Not answered: tasks with no option marked: choice is missing in all four profiles.
cov_age_group: the file has the midpoints of the four groups. Not kept: income, work, residence, leisure, attitudes.
"""
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402

x = pd.read_csv(Path(sys.argv[1]) / "hh_survey_both_studies.csv"); s = x.groupby(["resp", "ch_no"]).ANS.transform("sum")
assert x.resp.nunique() == 575 and x[x.study == 1].resp.nunique() == 223 and (x.groupby(["resp", "ch_no"]).size() == 4).all() and s.isin([0, 1]).all()
assert (x[x.alt == 1][["HH", "GE", "FEE"]] == 0).all().all(); print("unanswered tasks", (s == 0).sum() / 4)
pop = {0: "20% population decline.", 1: "Maintain current population.", 2: "20% population increase."}
d = pd.DataFrame({
    "id": x.resp, "task": x.ch_no, "profile": x.alt, "choice": x.ANS.where(s == 1).astype("Int64"),
    "attr_management_option": x.alt.map({1: "DO NOTHING Maintain current management.", 2: "LAW Stricter law enforcement.", 3: "FEED Feeding stations away from grouse.",
                                         4: "MOVE Move eggs and chicks to new sites."}),
    "attr_hen_harrier": x.HH.map(pop), "attr_golden_eagle": x.GE.map(pop), "attr_cost": "£" + x.FEE.astype(str),
    "cov_study": x.study, "cov_questionnaire_version": x.version.where(x.version > 0).astype("Int64"),
    "cov_gender": x.g_f.map({1: "female", 0: "male"}), "cov_age_group": x.age.map({20: "16-25", 33: "26-40", 53: "41-65", 66: "66 and over"}),
    "cov_goes_hunting": x.hunt.where(x.hunt >= 0).astype("Int64"),
    "cov_environmental_organisation_member": x.org_m.where(x.org_m >= 0).astype("Int64")}).sort_values(["id", "task", "profile"])
assert len(d) == 13800 and not d.filter(like="attr_").isna().any().any()
rep = validate_conjoint_frame(d, label="hanley_2010_hen_harriers"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "hanley_2010_hen_harriers.csv", index=False)
