#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/33181508
# DOI: 10.6084/m9.figshare.33181508.v1 (data)
#   Saragih RI, Raditya KRR, Sebayang TE (2026). Dataset for: The Impact Of Corporate Social Responsibility,
#   Corporate Image, and Technological Innovation on Corporate Reputation [...] Multinational Brand XYZ in the
#   Greater Jakarta Area [Data set]. figshare.
# License: CC BY 4.0 (figshare record)
# Data: Data Penelitian 185 XYZ (Identitas Disamarkan).xlsx, 185 respondents, sixteen Indonesian statements as
#   headers in four blocks of four (numbering restarts at 1 for each block, asserted), 1-5. The record names the
#   four constructs in this order: CSR, corporate image, technological innovation, corporate reputation; item codes
#   CSR1-4, CI1-4, TI1-4, CR1-4 are IRW's, by position within block.
# Covariates: gender, occupation. Dropped: Timestamp; Domisili (city: geographic code, not carried); three
#   screening questions (all Ya); Score (Google Forms quiz field, all 0).
# Screens: whole-row duplicates over items + covariates pinned below. One timestamp per row.
# PII: none (the record states names and contact details were removed).
# Item text: not shipped this batch -- the Indonesian stems are the column headers.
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
UA = {"User-Agent": "irw-pipeline/1.0"}
URL = "https://ndownloader.figshare.com/files/67325072"
N_ROWS = 185
EXPECTED_DUP_ROWS = 0
ID_COL = None
PREF = {"CSR": "csr", "CI": "corporate_image", "TI": "tech_innovation", "CR": "corporate_reputation"}
CODES = [f"{p}{i}" for p in PREF for i in range(1, 5)]
BLOCKS = {f"saragih_2026_{v}": [f"{k}{i}" for i in range(1, 5)] for k, v in PREF.items()}
RANGES = {k: (1, 5) for k in BLOCKS}
COVS = {"Jenis Kelamin": "cov_gender", "Pekerjaan": "cov_occupation"}
COV_FUNCS = {"cov_gender": {"Perempuan": "female", "Laki-Laki": "male"}.get}
NOT_CARRIED = {"Timestamp": "submission timestamp", "Domisili": "city of residence (geographic code, dropped)",
               "Apakah Anda berusia minimal 18 tahun?": "screening, constant Ya",
               "Apakah Anda mengetahui merek kendaraan listrik XYZ ?": "screening, constant Ya",
               "Apakah Anda memiliki minat atau ketertarikan terhadap kendaraan listrik?": "screening, constant Ya",
               "Score": "Google Forms quiz score, constant 0"}


def load(content):
    d = pd.read_excel(io.BytesIO(content))
    d.columns = [re.sub(r"\s+", " ", str(c)).strip() for c in d.columns]
    stems = list(d.columns[7:23])
    # four blocks of four, each block's numbering restarting at 1
    assert [re.match(r"(\d)\.", s).group(1) for s in stems] == list("1234") * 4, stems
    screen = [c for c in d.columns if c.startswith("Apakah")]
    assert len(screen) == 3 and all(d[c].nunique() == 1 for c in screen) and d["Score"].nunique() == 1
    d = d.rename(columns=dict(zip(screen, [k for k in NOT_CARRIED if k.startswith("Apakah")])))
    return d.rename(columns=dict(zip(stems, CODES)))



def get(url):
    r = requests.get(url, timeout=300, headers=UA)
    r.raise_for_status()
    return r.content


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def main():
    d = load(get(URL))
    assert len(d) == N_ROWS, len(d)
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    # whole-row duplicate submissions, over the substantive columns (items + covariate sources)
    dups = int(d[items_all + list(COVS)].duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicate submissions", dups)
    if ID_COL:
        assert not d[ID_COL].isna().any() and not d[ID_COL].duplicated().any(), "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        d["id"] = range(1, len(d) + 1)
    for src, cov in COVS.items():
        if cov in COV_FUNCS:
            d[cov] = d[src].map(COV_FUNCS[cov])
        elif pd.api.types.is_numeric_dtype(d[src]):
            d[cov] = d[src]
        else:
            d[cov] = d[src].map(slug)
    covs = list(COVS.values())
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id"} | set(covs)
    unbalanced = [c for c in d.columns if c not in used]
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    shipped = set()
    total = 0
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and name not in shipped, name
        assert all(c in d for c in items), [c for c in items if c not in d]
        lo, hi = RANGES[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t["resp"] = pd.to_numeric(t["resp"], errors="raise")
        t = t.dropna(subset=["resp"])
        assert t["resp"].between(lo, hi).all(), (name, sorted(t.resp.unique()))
        assert (t["resp"] % 1 == 0).all(), (name, "non-integer resp")
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
        assert not fails, (name, fails)
        shipped.add(name)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
