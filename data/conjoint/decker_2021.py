#!/usr/bin/env python3
"""A vaccine against malignant catarrhal fever in cattle, choice experiment with Maasai households in Tanzania, from
Decker, C., Hanley, N., Czajkowski, M., Morrison, T. A., Keyyu, J., Munishi, L., Lankester, F., & Cleaveland, S. (2021). Predicting uptake of a
malignant catarrhal fever vaccine by pastoralists in northern Tanzania: Opportunities for improving livelihoods and ecosystem health. Ecological
Economics, 190, 107189. https://doi.org/10.1016/j.ecolecon.2021.107189
Data: Zenodo doi:10.5281/zenodo.25311051, CC BY 4.0. Files read: vaccines_data_01.mat, vaccines_design_01.mat (MATLAB v7.3); codes from
vaccines_final_models_revised.m.
Usage: python3 decker_2021.py <dir holding the two files> <output dir>      (needs h5py, numpy, pandas)

Household survey, 224 respondents, 12 tasks: one vaccine, take it (choice = 1) or no vaccination (choice = 0). Single profile per task.
LEVEL TEXT: built from the codes and the labels in the authors' script and README; the wording shown is not in the deposit.
One answer coded 2 (task 7, one respondent) is read as 1, as in the authors' script.
Not kept: herd, losses to the disease, household members, income.
"""
import sys
from pathlib import Path
import h5py, numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402

def mat(p):
    with h5py.File(p, "r") as f:
        v = {k: f[k][()].ravel() for k in f if k[0] != "#" and isinstance(f[k], h5py.Dataset) and f[k].dtype.kind in "fiu" and 1 in f[k].shape}
    n = max(map(len, v.values()))
    return pd.DataFrame({k: a for k, a in v.items() if len(a) == n})


p = Path(sys.argv[1]); x = mat(p / "vaccines_data_01.mat"); g = mat(p / "vaccines_design_01.mat")
assert len(x) == 224 and x.PID.is_unique and len(g) == 72 and not g.duplicated(["Block", "Choicesituation"]).any()
c = [f"CARD{k}" for k in range(1, 13)]; assert (x[c] == 2).sum().sum() == 1
d = x[["PID", "Block"] + c].melt(["PID", "Block"], var_name="task", value_name="choice"); d["task"] = d.task.str[4:].astype(int); d["choice"] = d.choice.clip(upper=1)
d = d.merge(g, left_on=["Block", "task"], right_on=["Block", "Choicesituation"], how="left", validate="m:1")
d = pd.DataFrame({
    "id": d.PID.astype(int), "task": d.task, "profile": 1, "choice": d.choice.astype(int),
    "attr_efficacy": (d.Efficacy * 100).round().astype(int).astype(str) + "%", "attr_doses_per_year": d.Frequency.astype(int).astype(str),
    "attr_ear_tagging_of_vaccinated_cattle": d.Tagging.map({0: "no", 1: "yes"}), "attr_provider": d.Authority.map({1: "Private vet", 2: "NGO", 3: "Government vet"}),
    "attr_price": d.Cost1.astype(int).astype(str) + " TZS", "cov_design_block": d.Block.astype(int)}).sort_values(["id", "task"])
assert len(d) == 2688 and not d.filter(like="attr_").isna().any().any()
rep = validate_conjoint_frame(d, label="decker_2021_cattle_vaccine"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "decker_2021_cattle_vaccine.csv", index=False)
