#!/usr/bin/env python3
"""Protection of heritage places in Victoria, Australia, choice experiment, from
Czajkowski, M., Jusypenko, B., & White, B. (2026). Breaking new ground in heritage valuation: A comprehensive use of discrete choice experiments.
Journal of Cultural Heritage, 82, 351-360. https://doi.org/10.1016/j.culher.2026.10.006
Data: Zenodo doi:10.5281/zenodo.25309743, CC BY 4.0. Files read: data/heritage_data_{building,historic,landscape}_long_123.mat,
heritage_data_covariates_123.mat, respondents_grouped.csv; meanings from DATA_DICTIONARY.md.
Usage: python3 czajkowski_2026_heritage.py <the data dir> <output dir>      (needs numpy, pandas, scipy)

Online survey, October 2017, 1,613 residents. For each of three kinds of places (trial_category: buildings, historic sites, landscapes) 4 tasks: one
proposal to protect a place (choice = 1) or no protection (choice = 0). Single profile per task.
LEVEL TEXT: English descriptions of the data dictionary; the image was a picture of the kind of place.
task: 1-4 buildings, 5-8 historic sites, 9-12 landscapes, in the order of the files; the order in which the three sets were shown is not recorded.
cov_design_cohort: 1 = first design (reference image and one place only), 2 and 3 = image and number of places varied as well.
Only respondents used in the article are in the deposit.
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


p = Path(sys.argv[1])
TYPE = {"building": ["Residential Building", "Commercial/Retail Building", "Industrial Building", "Place of Worship", "Hotel", "Hall", "School/Education facility", "Bank", "Garden",
                     "Transport Station", "Hospital", "Police/Gaol", "Post Office", "Courthouse", "Theatre", "Sports Centre", "Gallery", "Library"],
        "historic": ["Settlement Site", "Military Site", "Goldrush Site", "Mining Site", "Shipwreck"],
        "landscape": ["Industrial/Mining Landscape", "Agricultural Landscape", "Residential Landscape", "Natural Landscape", "Trees", "Bridge", "Wall", "Lighthouse", "Roadway/Avenue", "Pier/Wharf"]}
inc = ["included", "not included"]
L = {"age": ("x1", ["nineteenth century", "early twentieth century", "interwar", "post-war", "1971 onwards"]),
     "image": ("x5", ["reference image", "alternative image", "no image"]), "condition": ("x6", ["excellent", "good", "poor", "very poor"]),
     "designation": ("x7", ["national", "Victorian", "local"]), "distance": ("x8", ["less than 1 km", "1-3 km", "3-5 km", "5-10 km", "10-50 km", "50-100 km", "more than 100 km"]),
     "development": ("x9", ["all changes subject to approval", "exterior changes subject to approval", "most restrictive regime"]),
     "control_of_visitation": ("x10", inc), "control_of_traffic": ("x11", inc), "control_of_noise": ("x12", inc), "security_measures": ("x13", inc),
     "access": ("x14", ["private", "public free", "public with entry fee", "commercial"]), "number_of_places": ("x15", ["1", "2", "5", "10"]),
     "individual_one_off_cost": ("x16", [f"AUD {v}" for v in (1, 2, 5, 10, 20, 50, 100, 200)])}
out = []
for j, (c, types) in enumerate(TYPE.items()):
    x = mat(p / f"heritage_data_{c}_long_123.mat"); assert len(x) == 12904 and (x.ALT == np.arange(len(x)) % 2 + 1).all() and (x.pref1.values[::2] == x.pref1.values[1::2]).all()
    assert x[x.ALT == 2].filter(regex="^x").isna().all().all(); x = x[x.ALT == 1].reset_index(drop=True); assert (x.RID == np.arange(len(x)) // 4 + 1).all()
    out.append(pd.DataFrame({
        "id": x.RID.astype(int), "task": np.arange(len(x)) % 4 + 1 + 4 * j, "profile": 1, "choice": (x.pref1 == 1).astype(int),
        "attr_type_of_place": x.x4.map(dict(enumerate(types, 1))), **{"attr_" + a: x[v].map(dict(enumerate(t, 1))) for a, (v, t) in L.items()},
        "trial_category": {"building": "buildings", "historic": "historic sites", "landscape": "landscapes"}[c]}))
d = pd.concat(out); r = pd.read_csv(p / "respondents_grouped.csv").set_index("RID"); w = mat(p / "heritage_data_covariates_123.mat").set_index("RID").weight
ages = ["18-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50-54", "55-59", "60-64", "65-69", "70+"]
edu = ["Degree or graduate qualification", "Advanced diploma or diploma", "Certificate", "Year 12", "Year 11", "Year 10 or below", "Other"]
d["cov_gender"] = d.id.map(r.male).map({1: "male", 0: "female"}); d["cov_age_group"] = d.id.map(r.ageGroup).map(dict(enumerate(ages, 1)))
d["cov_education"] = d.id.map(r.educationGroup).map(dict(enumerate(edu, 1))); d["cov_design_cohort"] = d.id.map(r.designCohort); d["cov_survey_weight"] = d.id.map(w)
print("missing levels", d.filter(like="attr_").isna().sum().to_dict())
d = d.sort_values(["id", "task"])
assert len(d) == 19356 and not d.filter(like="attr_").isna().any().any()
rep = validate_conjoint_frame(d, label="czajkowski_2026_heritage_victoria"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "czajkowski_2026_heritage_victoria.csv", index=False)
