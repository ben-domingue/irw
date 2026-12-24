#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.32598849
# DOI: 10.6084/m9.figshare.32598849 (data)
#   Pardo-Cebrian R (2026). Data of Socio-contextual vulnerability and postpartum depressive symptomatology: A latent
#   class analysis [Data set]. figshare.
# License: CC BY 4.0
# Data: Data_dpp.xlsx, 1,461 submissions from adult women after childbirth, mostly in Spain, online form, May-June 2022.
#   Edinburgh Postnatal Depression Scale (EPDS), 10 items, Spanish. The file stores the answer wording. Each answer is
#   scored 0-3 by the instrument's own key, so a higher response means more symptoms on every item.
#   Item codes are epds_ plus the number that opens each column header.
#   One submission repeats the one 4 seconds before it on every background answer and every item; the repeat is dropped.
# Covariates: age in years, marital status, education, first birth, depression diagnosis since the birth (yes/no).
# PII: exact delivery dates and free-text answers (occupation, place, treatment, diagnosis history, reasons) are dropped
#   in every form, ruled by ben-domingue 2026-12-23. Submission times and country are dropped too: most countries other
#   than Spain have one or two respondents.
# Item text: not shipped -- the column headers are shortened Spanish stems; the EPDS is a registered hold.
import io
import re
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = "https://ndownloader.figshare.com/files/65347158"
NAME = "pardocebrian_2026_epds"
N_ROWS = 1461
EXPECTED_REPEATS = 1

# answers in the order the EPDS key scores them, 0 to 3
KEY = {
    1: ["Tanto como siempre", "No tanto ahora", "Mucho menos", "No, no he podido"],
    2: ["Tanto como siempre", "Algo menos de lo que solía hacer", "Definitiva- mente menos", "No, nada"],
    3: ["No, nunca", "No muy a menudo", "Sí, algunas de las veces", "Sí, la mayoría de las veces"],
    4: ["No, nada", "Casi nada", "Sí, a veces", "Sí, a menudo"],
    5: ["No, nada", "No mucho", "Sí, a veces", "Sí, bastante"],
    6: ["No, nada", "No, casi nunca", "Sí, a veces", "Sí, la mayor parte de las veces"],
    7: ["No, nada", "No muy a menudo", "Sí, a veces", "Sí, casi siempre"],
    8: ["No, nada", "No muy a menudo", "Sí, bastante a menudo", "Sí, casi siempre"],
    9: ["No, nunca", "Sólo ocasio- nalmente", "Sí, bastante a menudo", "Sí, casi siempre"],
    10: ["No, nunca", "Casi nunca", "A veces", "Sí, bastante a menudo"],
}
YESNO = {"Sí": "yes", "No": "no"}
# start of the source column header -> (covariate, value map or None to keep the source value)
COVS = {
    "¿Cuántos años tienes?": ("cov_age", None),
    "¿Puedes decirnos tu estado civil?": ("cov_marital_status", {
        "Casada o conviviente de hecho": "married or cohabiting", "Soltera": "single",
        "Separada o divorciada": "separated or divorced", "Prefiero no contestar": "prefer not to say"}),
    "¿Cuáles son los estudios": ("cov_education", {
        "Superiores (Universidad o Postgrado)": "higher", "Formación profesional": "vocational",
        "Secundaria": "secondary", "Primaria": "primary", "Sin estudios": "none",
        "Prefiero no contestar": "prefer not to say"}),
    "¿Ha sido este tu primer parto?": ("cov_first_birth", YESNO),
    "¿Has recibido un diagnóstico de depresión en el tiempo": ("cov_depression_diagnosis_since_birth", YESNO),
}


def main():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    d = pd.read_excel(io.BytesIO(r.content))
    assert len(d) == N_ROWS, len(d)
    d.columns = [str(c).strip() for c in d.columns]

    stems = {int(re.match(r"(\d+)\. ", c)[1]): c for c in d.columns if re.match(r"\d+\. ", c)}
    assert sorted(stems) == list(range(1, 11)), stems

    # one double submission: same background answers, delivery date and item answers
    background = list(d.columns[3:11])
    repeat = d.duplicated(background + list(stems.values()))
    assert int(repeat.sum()) == EXPECTED_REPEATS, int(repeat.sum())
    d = d[~repeat].reset_index(drop=True)

    t = pd.DataFrame({"id": range(1, len(d) + 1)})
    covs = []
    for start, (cov, mapping) in COVS.items():
        src = [c for c in d.columns if c.startswith(start)]
        assert len(src) == 1, (start, src)
        t[cov] = d[src[0]].astype(int) if mapping is None else d[src[0]].map(mapping)
        assert t[cov].notna().sum() == d[src[0]].notna().sum(), ("unmapped covariate value", cov)
        covs.append(cov)
    items = []
    for k, col in sorted(stems.items()):
        score = {a: s for s, a in enumerate(KEY[k])}
        assert set(d[col]) == set(score), (k, set(d[col]) ^ set(score))
        t[f"epds_{k}"] = d[col].map(score)
        items.append(f"epds_{k}")

    kept = set(stems.values()) | {c for c in d.columns if any(c.startswith(s) for s in COVS)}
    print("not carried:", len(d.columns) - len(kept), "of", len(d.columns), "source columns")
    corr = t[items].corr()
    print("lowest item-rest correlation:",
          round(min(t[i].corr(t[items].sum(axis=1) - t[i]) for i in items), 2), "lowest pair:", round(corr.min().min(), 2))
    print("mean total by diagnosis:", t[items].sum(axis=1).groupby(t["cov_depression_diagnosis_since_birth"]).mean().round(1).to_dict())

    t = t.melt(id_vars=["id"] + covs, value_vars=items, var_name="item", value_name="resp")
    t["resp"] = t["resp"].astype(int)
    t["_k"] = t["item"].str.split("_").str[1].astype(int)
    t = t.sort_values(["id", "_k"])[["id", "item", "resp"] + covs]
    fails = [c for c in run_qc(t, permitted_values=[0, 1, 2, 3]) if c.status == "fail"]
    assert not fails, fails
    t.to_csv(OUT / f"{NAME}.csv", index=False)
    print(NAME, len(t), t.id.nunique(), t.item.nunique())


if __name__ == "__main__":
    main()
