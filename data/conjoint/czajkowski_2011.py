#!/usr/bin/env python3
"""Choice of mobile operator, choice experiment with students in Warsaw, from
Czajkowski, M., & Sobolewski, M. (2011). Measuring network effects in mobile telecommunications markets with stated-preference valuation methods.
International Journal of Management and Network Economics, 2(2), 197-215. https://doi.org/10.1504/IJMNE.2011.043354
Data: Zenodo doi:10.5281/zenodo.25324759, CC BY 4.0. File read: data/IO-data22.csv; meanings from README.md.
Usage: python3 czajkowski_2011.py <dir holding IO-data22.csv> <output dir>      (needs pandas)

267 students of economics, University of Warsaw, 12 tasks x 4 operators, the same 12 tasks for everyone. The operator is the label of the alternative (profile 1-4, always the same order).
Also analysed in Sobolewski & Czajkowski (2012), 10.1016/j.telpol.2011.12.005. A different survey from sobolewski_2018_mobile_operators (2015, other attributes).
LEVEL TEXT: the numbers of the file with units from the README; the questionnaire is not in the deposit.
65 tasks have no answer: choice is missing. The authors drop further tasks according to a follow-up answer (q22-q33) whose wording the deposit does not give; they are kept here.
Not kept: calling profile, bill, income, household, residence.
"""
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402

x = pd.read_csv(Path(sys.argv[1]) / "IO-data22.csv").replace(-999, float("nan")); op = {1: "Orange", 2: "Era", 3: "Plus", 4: "Play"}
n = x.groupby(["no", "CSET"]).ANS.transform("sum"); assert set(n) == {0, 1} and (n == 0).sum() == 65 * 4
pln = lambda v: v.map("{:.2f} PLN per minute".format); pc = lambda v: (v * 100).round().astype(int).astype(str) + "%"
d = pd.DataFrame({
    "id": x.no.astype(int), "task": x.CSET.astype(int), "profile": x.ALT.astype(int), "choice": x.ANS.where(n == 1).astype("Int64"), "attr_operator": x.ALT.map(op),
    "attr_price_on_net_calls": pln(x.PON), "attr_price_off_net_calls": pln(x.POFF), "attr_family_same_network": pc(x.RO), "attr_friends_same_network": pc(x.ZN),
    "attr_others_same_network": pc(x.IN), "cov_birth_year": (1900 + x.q34).astype("Int64"), "cov_year_of_study": x.q35.astype("Int64"),
    "cov_current_operator": x.q4.map({**op, 5: "Other"}), "cov_wave": x.PHASE.astype(int)}).sort_values(["id", "task", "profile"])
assert d.id.nunique() == 267
assert len(d) == 12816 and not d.filter(like="attr_").isna().any().any()
rep = validate_conjoint_frame(d, label="czajkowski_2011_student_operators"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "czajkowski_2011_student_operators.csv", index=False)
