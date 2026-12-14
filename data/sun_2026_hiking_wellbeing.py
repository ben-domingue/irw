#!/usr/bin/env python3
# Source: https://zenodo.org/records/24677008
# DOI: 10.5281/zenodo.24677008 (data)
#   Sun, W., & Li, J. (2026). Dataset for: How Does Outdoor Hiking Enhance Chinese College Students' Well-Being? The
#   Serial Mediating Role of Nature Connectedness and Flow Experience [Data set]. Zenodo.
# License: CC BY 4.0 (Zenodo record)
# Data: HikingWellbeing_data(N444).xlsx, sheet "data", 444 Chinese university students in three waves. codebook.xlsx
#   gives wording, range and scoring. Hiking and well-being at T1, nature connectedness and flow at T2, well-being again
#   at T3. Life satisfaction and affect items are coded ls1_k / ls3_k in the file (wave in the prefix) and ship as ls_k
#   with a wave column.
# Scoring: all items are raw responses (codebook "raw response, no transformation"); flow_6 is reverse-keyed and
#   correlates negatively with the other flow items, so it is shipped as answered.
# Composites (hiking_total, *_total, swb1, swb3) not carried.
# Covariates: gender, grade, major, residence are codes 1-k; the codebook does not say what the codes mean.
# PII: none (ids S001-S444 assigned by the depositors; shipped as 1-444)
# Item text: not shipped. codebook.xlsx has the Chinese stems for all items. Life satisfaction is the SWLS (register:
#   block) and affect is PANAS-type (Chinese revision: block); nature connectedness is the NR-6 and flow is a named
#   short flow scale, with no reuse terms given (silence holds). The four hiking stems are the authors' own, but the
#   codebook omits their five category labels, without which the responses cannot be read.
import io
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)

URL = "https://zenodo.org/api/records/24677008/files/HikingWellbeing_data(N444).xlsx/content"
COVS = {"gender": "cov_gender", "grade": "cov_grade", "major": "cov_major", "residence": "cov_residence"}
COMPOSITES = {"hiking_total", "nc_total", "flow_total", "swb1", "swb3"} | {
    f"{p}{w}_total" for p in ("ls", "pa", "na") for w in (1, 3)}
# table: (item prefix, number of items, waves, top of range)
BLOCKS = {"sun_2026_hiking_participation": ("hiking", 4, None, 5),
          "sun_2026_nature_connectedness": ("nc", 6, None, 5),
          "sun_2026_hiking_flow": ("flow", 11, None, 5),
          "sun_2026_life_satisfaction": ("ls", 5, (1, 3), 7),
          "sun_2026_positive_affect": ("pa", 5, (1, 3), 5),
          "sun_2026_negative_affect": ("na", 5, (1, 3), 5)}


def fetch(url):
    r = requests.get(url, timeout=300, headers={"User-Agent": "irw-batch/1.0 (research)"})
    r.raise_for_status()
    return io.BytesIO(r.content)


def ship(name, t, lo, hi):
    """t: id, item, resp, optional wave/date, cov_*; drops missing, checks range, QCs, writes"""
    t = t.dropna(subset=["resp"]).copy()
    assert (t["resp"] % 1 == 0).all() and t["resp"].between(lo, hi).all(), (name, sorted(t["resp"].unique()))
    t["resp"] = t["resp"].astype(int)
    key = [c for c in ("id", "wave", "item") if c in t]
    assert not t.duplicated(key).any(), name
    front = [c for c in ("id", "item", "resp", "wave", "date") if c in t]
    t = t[front + [c for c in t if c.startswith("cov_")]].sort_values(key)
    fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
    assert not fails, (name, fails)
    t.to_csv(OUT / f"{name}.csv", index=False)
    print(name, len(t), t["id"].nunique(), t["item"].nunique())


def main():
    d = pd.read_excel(fetch(URL), sheet_name="data")
    assert len(d) == 444 and d["id"].is_unique
    d["id"] = d["id"].str[1:].astype(int)
    d = d.rename(columns=COVS)
    covs = list(COVS.values())
    used = {"id"} | set(covs) | COMPOSITES
    for name, (p, n, waves, hi) in BLOCKS.items():
        parts = []
        for w in waves or (None,):
            src = {f"{p}{w or ''}_{i}": f"{p}_{i}" for i in range(1, n + 1)}
            used |= set(src)
            t = d[["id"] + covs + list(src)].rename(columns=src).melt(id_vars=["id"] + covs, var_name="item",
                                                                     value_name="resp")
            if w:
                t["wave"] = w
            parts.append(t)
        ship(name, pd.concat(parts), 1, hi)
    assert used == set(d.columns), used ^ set(d.columns)


if __name__ == "__main__":
    main()
