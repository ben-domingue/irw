#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35139928, Data_complot_corruption.xlsx (survey) and
#   Data_Expe_complot_corruption.xlsx (experiment), for Cordonier, Cafiero, Marie &
#   Wagner-Egger (2026), perceived corruption and conspiracy mentality, PsyArXiv v96hn.
# Licence: CC BY 4.0 (figshare).
#
# Survey: 4,000 adults in France, opt-in panel, July 2023, quotas and a weight
# (cov_survey_weight). Five tables, linked by id:
#   cmq          Conspiracy Mentality Questionnaire, 5 items, 1-7
#   trust        trust in nine institutions, 1-5
#   crt          three reasoning problems (one CRT, two after CRT-2). resp 1 = correct; resp_raw
#                is the number typed.
#   new_age      seven items after the New Age Orientation Scale, 1-4; "no opinion" is empty
#   paranormal   four items, 1-4; "no opinion" is empty
# Experiment: 765 other adults in France. cmq_experiment: the CMQ after reading two news items on
#   corruption by officials (treat 1) or on book fairs (treat 0).
# Direction: the authors recoded every item so that a higher number is more belief or more
#   trust (respondents saw 1 = "certainly true"). The deposit has only the recoded values.
# Item codes are the deposit's column names without accents; enigme1-3 for the CRT, in the
#   deposit's order (the dictionary calls enigme2 item 1, enigme3 item 2, enigme1 item 3).
# The paper's imputed values are not in the file. The two single questions on perceived
#   corruption are not a scale and are left out.
# Item text: shipped for cmq, cmq_experiment and trust (short labels). The wording of the
#   others is not in the deposit.
#
# Usage: python3 data/cordonier_2026_conspiracy.py <folder with the .xlsx files>

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import unicodedata

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"


def long(d, items, extra=()):
    """Wide to long: one row per person and item, unanswered rows dropped."""
    t = d.melt(id_vars=["id", *extra], value_vars=list(items), var_name="item", value_name="resp")
    return t[t["resp"].notna()]


def ship(t, name, ids, k, lo, hi):
    lead = [c for c in ("id", "item", "resp", "resp_raw", "wave", "treat", "rt", "date") if c in t]
    order = {i: n for n, i in enumerate(dict.fromkeys(t["item"]))}
    t = t[lead + [c for c in t if c not in lead]].copy()
    t = t.sort_values(["id"] + [c for c in ("wave",) if c in t], kind="stable")
    assert (t["resp"] % 1 == 0).all()
    t["resp"] = t["resp"].astype(int)
    got = (t["id"].nunique(), len(order), t["resp"].min(), t["resp"].max())
    assert got == (ids, k, lo, hi), (name, got)
    assert not t.duplicated(["id", "item"] + [c for c in ("wave",) if c in t]).any()
    report = irw_validate.validate_frame(t, label=name, profile="upload")
    for f in report.warnings:
        print(f"    [validate warn] {name} {f.check}: {f.message[:220]}")
    assert report.conforms and not report.errors, [(f.check, f.message) for f in report.errors]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t.to_csv(OUT_DIR / f"{name}.csv", index=False)
    print(f"{name}: rows={len(t)} ids={ids} items={k} resp={lo}-{hi}")


EDU = {1: "below baccalaureat", 2: "baccalaureat", 3: "above baccalaureat"}
POL = {1: "far left", 2: "left", 3: "centre", 4: "centre", 5: "centre", 6: "right", 7: "far right",
       8: "none", 9: "no answer"}
POLCOL = {"far left": "Extrême_gauche", "left": "Gauche", "centre": "Centre", "right": "Droite",
          "far right": "Extrême_droite", "none": "Sans_proximité_politique", "no answer": "Proximité_politique_NA"}
REL = {"Croyant": "believer", "Agnostique": "agnostic", "Athée": "atheist", "Religion_NA": "no answer"}


def main(src):
    d = pd.read_excel(src / "Data_complot_corruption.xlsx", sheet_name="DATA")
    d["id"] = np.arange(1, len(d) + 1)
    d["cov_age"] = d["Âge"]
    d["cov_gender"] = np.where(d["Femmes"] == 1, "woman", "man")
    d["cov_education"] = d["Diplôme"].map(EDU)
    assert (d[list(REL)].sum(axis=1) == 1).all()
    d["cov_religion"] = d[list(REL)].idxmax(axis=1).map(REL)
    d["cov_politics"] = d["PROX1"].map(POL)
    assert all((d.loc[d["cov_politics"] == k, c] == 1).all() for k, c in POLCOL.items())
    d["cov_household_income"] = d["Revenus_foyer"]
    d["cov_survey_weight"] = d["POIDS"].round(6)
    covs = [c for c in d if c.startswith("cov_")]
    trust = [c for c in d if c.startswith("Confiance_")]
    sets = {"cmq": [f"TC{i}_R" for i in range(1, 6)], "trust": trust,
            "new_age": [f"NewAge_{i}" for i in range(1, 8)],
            "paranormal": [f"Croyance_paranormale_{i}" for i in range(1, 5)]}
    top = {"cmq": 7, "trust": 5, "new_age": 4, "paranormal": 4}
    for name, items in sets.items():
        t = long(d, items, covs)
        t["item"] = t["item"].map(lambda s: unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode())
        n = 4000 if name in ("cmq", "trust") else t["id"].nunique()
        ship(t, f"cordonier_2026_{name}", n, len(items), 1, top[name])
    raw = long(d, [f"enigme{i}" for i in (1, 2, 3)], covs).rename(columns={"resp": "resp_raw"})
    raw["resp"] = (raw["resp_raw"] == raw["item"].map({"enigme1": 2, "enigme2": 8, "enigme3": 47})).astype(int)
    for i in (1, 2, 3):
        assert (raw.loc[raw["item"] == f"enigme{i}", "resp"].to_numpy() == d[f"CRT{i}"].to_numpy()).all()
    ship(raw, "cordonier_2026_crt", 4000, 3, 0, 1)

    e = pd.read_excel(src / "Data_Expe_complot_corruption.xlsx", sheet_name="DATA")
    e["id"] = np.arange(1, len(e) + 1)
    e["treat"] = (e["Condition"] == 1).astype(int)
    e["cov_age"] = e["Âge"]
    e["cov_gender"] = e["Genre"].map({1: "man", 2: "woman"})
    assert ((e["cov_gender"] == "man") == (e["Hommes"] == 1)).all()
    e["cov_education"] = e["Diplôme"].map(EDU)
    t = long(e, [f"Consp{i}" for i in range(1, 6)], ["treat", "cov_age", "cov_gender", "cov_education"])
    ship(t, "cordonier_2026_cmq_experiment", 765, 5, 1, 7)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
