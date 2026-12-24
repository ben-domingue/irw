#!/usr/bin/env python3
"""Bathing water quality in Northern Ireland, choice experiment with beach visitors, from
Czajkowski, M., Hanley, N., & LaRiviere, J. (2014). The effects of experience on preferences: theory and empirics for environmental public goods.
American Journal of Agricultural Economics, 97(1), 333-351. https://doi.org/10.1093/ajae/aau087
Data: Zenodo doi:10.5281/zenodo.25334247, CC BY 4.0. File read: data/EFF_EXP_DATASET.mat; codebook data/codebook.md.
Usage: python3 czajkowski_2014_beaches.py <dir holding EFF_EXP_DATASET.mat> <output dir>      (needs numpy, pandas, scipy)

Interviews at beaches, autumn 2011, 552 visitors, 8 tasks x 2 improved beaches and the present situation, which has its own levels and is a profile; no
opt-out. Left out: the 50 tasks that 11 respondents did not answer, for which the file has no levels.
LEVEL TEXT: English descriptions of the codebook.
The deposit has no other answers of the respondents, apart from a standardized number of days at the beach, which is not kept.
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy.io import loadmat
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402

z = loadmat(Path(sys.argv[1]) / "EFF_EXP_DATASET.mat", squeeze_me=True, struct_as_record=False)["INPUT"]
assert z.XXa.shape == (24, 8, 552) and z.YY.shape == (3, 8, 552)
v = ["SQ", "BH1", "BH2", "HR1", "HR2", "DM1", "DM2", "FEE"]
x = pd.concat([pd.DataFrame(z.XXa[:, :, i], columns=v).assign(id=i + 1, task=np.arange(24) // 3 + 1, alt=np.arange(24) % 3 + 1,
               y=z.YY[:, :, i].T.ravel(), miss=z.MissingInd[:, i]) for i in range(552)])
x = x[x.miss == 0]; assert len(x) == 4366 * 3 and (x.groupby(["id", "task"]).y.sum() == 1).all() and ((x.alt == 3) == (x.SQ == 1)).all() and (x[x.alt == 3][v[1:]] == 0).all().all()
three = lambda a, b, t: np.select([x[a] == 1, x[b] == 1], t[1:], t[0])
d = pd.DataFrame({
    "id": x.id, "task": x.task, "profile": x.alt, "choice": x.y.astype(int),
    "attr_benthic_health": three("BH1", "BH2", ["no improvement", "small increase", "large increase"]),
    "attr_health_risk": three("HR1", "HR2", ["10% risk", "5% risk", "very little risk"]),
    "attr_debris_management": three("DM1", "DM2", ["no change", "prevention", "collection and prevention"]),
    "attr_additional_cost_per_visit": "£" + x.FEE.map(lambda f: f"{f:.10g}")}).sort_values(["id", "task", "profile"])
assert len(d) == 13098 and not d.filter(like="attr_").isna().any().any()
rep = validate_conjoint_frame(d, label="czajkowski_2014_ni_beaches"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "czajkowski_2014_ni_beaches.csv", index=False)
