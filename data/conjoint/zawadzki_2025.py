#!/usr/bin/env python3
"""Study design and labour market prospects, choice experiment with students in Warsaw, from
Zawadzki, W., Czajkowski, M., Skrzypek, K., et al. (2025). Hybrid or hands-on? Students' economic preferences over study design and labor-market
payoffs. Edukacja, 4(175), 120-136. https://doi.org/10.24131/3724.250411
Data: Zenodo doi:10.5281/zenodo.25308746, CC BY 4.0. Files read: data/data1.mat, data/data_covariates.mat; labels data/codebook.md.
Usage: python3 zawadzki_2025.py <dir holding the two files> <output dir>      (needs numpy, pandas, scipy)

Online survey, September-October 2025, Faculty of Economic Sciences, University of Warsaw. 8 tasks x 2 hypothetical programmes and the student's
current programme ("no change", with a level for each attribute, so a profile); no opt-out.
LEVEL TEXT: English labels of the codebook; respondents saw Polish.
task = position at which the task was shown (SEQ); trial_design_row = row of the design, 1000 added for the second design (respondents 75-168).
Kept: all 168 students who saw a task; the article uses the 159 who finished the questionnaire (cov_completed_questionnaire = 1).
Three tasks without an answer: choice missing.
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


p = Path(sys.argv[1]); x = mat(p / "data1.mat"); c = mat(p / "data_covariates.mat"); assert x.RID.nunique() == 168 and x.pref1.isna().sum() == 3
part = lambda a, b, t: [t[0]] + [f"About {q}% {a}, {100 - q}% {b}" for q in (90, 75, 50, 25, 10)] + [t[1]]
hrs = lambda w: ["No change"] + w
L = {"teaching_mode": part("in person", "remotely", ["No change - 100% of classes in person", "All classes remotely"]),
     "weekly_class_hours": hrs(["Four fewer classes (-6 h)", "Three fewer classes (-4.5 h)", "Two fewer classes (-3 h)", "One fewer class (-1.5 h)", "One more class (+1.5 h)",
                                "Two more classes (+3 h)", "Three more classes (+4.5 h)", "Four more classes (+6 h)"]),
     "weekly_preparation_time": hrs(["6 hours less", "4.5 hours less", "3 hours less", "1.5 hours less", "1.5 hours more", "3 hours more", "4.5 hours more", "6 hours more"]),
     "language_of_instruction": part("in Polish", "in English", ["No change - 100% of classes in Polish", "All classes in English"]),
     "monthly_cost_of_studying": hrs([f"{v} PLN" for v in ("+1,000", "+500", "+200", "+100", "+50", "-50", "-100", "-200", "-500", "-1,000")]),
     "expected_net_monthly_salary": ["6,000 PLN (no change)"] + [f"{v} PLN" for v in ("4,500 (-25%)", "5,250 (-12.5%)", "6,750 (+12.5%)", "7,500 (+25%)", "8,250 (+37.5%)", "9,000 (+50%)",
                                     "9,750 (+62.5%)", "10,500 (+75%)", "11,250 (+87.5%)", "12,000 (+100%)")]}
L["expected_net_monthly_salary"] = [v.replace(" PLN", "").replace(" (", " PLN (") for v in L["expected_net_monthly_salary"]]
full = x.RID.map(c.set_index("RID").q46.notna()).astype(int)
d = pd.concat([pd.DataFrame({
    "id": x.RID.astype(int), "task": x.SEQ.astype(int), "profile": k, "choice": (x.pref1 == k).astype("Int64").where(x.pref1.notna()),
    **{"attr_" + a: x[f"x{j}_opt{k}_index"].map(dict(enumerate(t, 1))) for j, (a, t) in enumerate(L.items(), 1)},
    "trial_design_row": (x.DESIGN_ROW + 1000 * (x.RID > 74)).astype(int), "cov_completed_questionnaire": full}) for k in (1, 2, 3)]).sort_values(["id", "task", "profile"])
assert (d[d.profile == 3].attr_teaching_mode == L["teaching_mode"][0]).all() and d[d.cov_completed_questionnaire == 1].id.nunique() == 159
assert len(d) == 3987 and not d.filter(like="attr_").isna().any().any()
rep = validate_conjoint_frame(d, label="zawadzki_2025_study_design"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "zawadzki_2025_study_design.csv", index=False)
