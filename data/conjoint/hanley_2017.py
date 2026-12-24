#!/usr/bin/env python3
"""Beach visits after sad, neutral or happy film clips, choice experiment in New Zealand, from
Hanley, N., Boyce, C., Czajkowski, M., Tucker, S., Noussair, C., & Townsend, M. (2017). Sad or happy? The effects of emotions on stated preferences for
environmental goods. Environmental and Resource Economics, 68, 821-846. https://doi.org/10.1007/s10640-016-0048-9
Data: Zenodo doi:10.5281/zenodo.25136717, CC BY 4.0. File read: emo_data.mat; wording "Survey script for emotions experiment BLOCK b.docx".
Usage: python3 hanley_2017.py <dir holding emo_data.mat> <output dir>      (needs numpy, pandas, scipy)

Laboratory sessions at the University of Waikato, 287 participants, 8 tasks x 2 beaches or "Go to neither ... and would stay at home instead", which has
no levels: trial_optout = 1, choice = 0 on both profiles.
LEVEL TEXT: from the survey script (English, as shown). The codes were matched to the text with the 8 tasks of block b in the script: all 16 beaches agree.
cov_film_treatment: the clips shown before the tasks. cov_film_*: how the respondent felt while watching, 1-7 (sad-happy, bad-good, relaxed-tense).
Not kept: personality items, main activity at the beach.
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


x = mat(Path(sys.argv[1]) / "emo_data.mat"); g = x.groupby(["respid", "CT"])
assert x.respid.nunique() == 287 and (g.ANS.sum() == 1).all() and ((x.ALT == 3) == (x.SQ == 1)).all() and (x[x.ALT == 3].DIST == 0).all()
x["out"] = x.ANS.where(x.ALT == 3).groupby([x.respid, x.CT]).transform("max"); x = x[x.ALT < 3]
d = pd.DataFrame({
    "id": x.respid.astype(int), "task": x.CT.astype(int), "profile": x.ALT.astype(int), "choice": x.ANS.astype(int),
    "attr_water_quality": x.WQ.map({0: "poor", 1: "good", 2: "very good"}), "attr_sediments": x.SED.map({0: "Low levels", 1: "Medium levels", 2: "High levels"}),
    "attr_fish_populations": x.FISH.map({0: "declining", 1: "stable", 2: "increasing"}), "attr_distance": x.DIST.astype(int).astype(str) + " km",
    "trial_optout": x.out.astype(int), "cov_design_block": x.block.astype(int), "cov_film_treatment": x.treatment.map({-1: "sad", 0: "neutral", 1: "happy"}),
    "cov_film_sad_happy": x.sadhappy.astype(int), "cov_film_bad_good": x.badgood.astype(int), "cov_film_relaxed_tense": x.relaxedtense.astype(int),
    "cov_beach_trips_per_year": x.tripsperyear.astype("Int64")}).sort_values(["id", "task", "profile"])
assert len(d) == 4592 and not d.filter(like="attr_").isna().any().any()
rep = validate_conjoint_frame(d, label="hanley_2017_emotions_beach"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "hanley_2017_emotions_beach.csv", index=False)
