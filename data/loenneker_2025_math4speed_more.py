#!/usr/bin/env python3
# Source: Math4Speed project (Loenneker et al. 2025, Canadian Journal of Experimental
#   Psychology, 79(2), 212-220), OSF component "Additional data": samples the
#   collaborators collected with the same test and had not published.
# DOI: 10.1037/cep0000347 (the test)
# Data: https://osf.io/3yjsu/ (component of https://osf.io/ze8gh/)
# License: CC BY 4.0 (OSF licence on the component, checked 2026-12-26). Its page says
#   "We are happy if it gets re-used!"
#
# Count table for the `count` collection (irw#4135): problems solved correctly in each
#   of the four Math4Speed subtests. exposure_n = 50 problems per subtest.
#   No exposure_sec: the published test allows 2 minutes per subtest, but nothing in
#   this component states the limit used for these samples.
# The files hold the answers typed to each of the 200 problems; resp is a count of the
#   correct ones (cols like a53plus25). For the Greek file it equals the file's own sums.
# Six samples, cov_study: He (China, students), Giannouli (Greece, aged 66-79),
#   Slupczewski_students and Slupczewski_elderly (Poland), Sautter (York, England),
#   Cipora_mathematicians (Loughborough, England).
# No one here has the same answers as anyone in loenneker_2025_math4speed (checked).
# The scores of the Greek sample vary much less than the others' (SD about 2 to 3), as the
#   authors report for the Greek sample in the published table. Kept; see cov_study.
# id is a row index with the sample name: some of the file's IDs look like initials.
# Dropped: 131 empty rows in the mathematicians' file.
# Not shipped: item-level answers; AMAS and LPS (China only); the free-text job titles.
# Item text: none. The items are subtests.

import os
import re
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
RAW_DIR = Path(os.environ.get("IRW_RAW_DIR",
                              REPO_ROOT / "automated_finding" / "runs" / "raw")) / "loenneker_2025_math4speed_more"
UA = {"User-Agent": "irw-pipeline/1.0"}


def fetch(url: str, name: str) -> Path:
    """Download a file once and return its path."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = RAW_DIR / name
    if not path.exists():
        r = requests.get(url, headers=UA, timeout=300)
        r.raise_for_status()
        path.write_bytes(r.content)
    return path


def emit(name: str, t: pd.DataFrame, keys: list) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    assert len(name) <= 40 and not t.duplicated(keys).any()
    floor, items = (50, 3) if {"exposure_sec", "exposure_n"} & set(t) else (100, 2)
    assert t["id"].nunique() >= floor and t["item"].nunique() >= items
    assert t["resp"].notna().all() and (t["resp"] >= 0).all()
    t = t.sort_values(keys).reset_index(drop=True)
    fails = [(c.name, c.detail) for c in run_qc(t) if c.status == "fail"]
    assert not fails, (name, fails)
    report = irw_validate.validate_frame(t, label=name, profile="upload")
    assert report.conforms and not report.errors, \
        (name, [(f.check, f.message) for f in report.errors])
    for f in report.warnings:
        print(f"    [validate warn] {name} {f.check}: {f.message[:160]}")
    t.to_csv(OUT_DIR / f"{name}.csv", index=False)
    print(f"{name}.csv: rows={len(t)} ids={t['id'].nunique()} "
          f"items={t['item'].nunique()} resp={t['resp'].min():g}-{t['resp'].max():g}")


BASE = "https://files.osf.io/v1/resources/3yjsu/providers/osfstorage/"
FILES = {  # study: (file id, country, rows)
    "He": ("679e6816cfbab85af346915c", "China", 136),
    "Giannouli": ("67992806e244f03201568085", "Greece", 101),
    "Slupczewski_students": ("67992b5bc271acbacb62cefe", "Poland", 51),
    "Slupczewski_elderly": ("67e40ef5077dd1de2de2b92f", "Poland", 53),
    "Sautter": ("67992c155781c2196cba6f00", "England", 62),
    "Cipora_mathematicians": ("67e3d7184e74d303e4ceab4a", "England", 18),
}
OPS = {"addition": ("plus", lambda x, y: x + y), "subtraction": ("minus", lambda x, y: x - y),
       "multiplication": ("times", lambda x, y: x * y), "division": ("by", lambda x, y: x / y)}
GENDER = {"f": "female", "m": "male", "d": "diverse", "female": "female", "male": "male"}


def main() -> None:
    parts = []
    for study, (fid, country, n) in FILES.items():
        d = pd.read_csv(fetch(BASE + fid, f"{study}.txt"), sep=None, engine="python",
                        encoding="latin1")
        d = d[d["ID"].notna()].reset_index(drop=True)
        assert len(d) == n and d["ID"].is_unique, study
        out = pd.DataFrame({"id": [f"{study}_{i + 1}" for i in range(n)]})
        out["cov_age"] = pd.to_numeric(d["Age"], errors="coerce").round().astype("Int64")
        out["cov_gender"] = d["Gender"].str.lower().map(GENDER)
        out["cov_country"], out["cov_study"] = country, study
        assert out["cov_gender"].notna().sum() == d["Gender"].notna().sum()
        for item, (op, f) in OPS.items():
            cols = [m for m in (re.match(rf"[asmd](\d+){op}(\d+)$", str(c)) for c in d) if m]
            assert len(cols) == 50, (study, item)
            out[item] = sum((pd.to_numeric(d[m[0]], errors="coerce")
                             - f(int(m[1]), int(m[2]))).abs() < 1e-6 for m in cols)
        if study == "Giannouli":
            for item, c in zip(OPS, ["add", "sub", "mult", "div"]):
                assert (out[item] == d[f"{c}_sum_score"]).all(), item
        parts.append(out)
    d = pd.concat(parts, ignore_index=True)
    assert not (d[list(OPS)] == 0).all(axis=1).any()
    covs = ["cov_age", "cov_gender", "cov_country", "cov_study"]
    t = d.melt(id_vars=["id", *covs], value_vars=list(OPS), var_name="item", value_name="resp")
    t["resp"] = t["resp"].astype(int)
    t["exposure_n"] = 50
    emit("loenneker_2025_math4speed_more",
         t[["id", "item", "resp", "exposure_n", *covs]], ["id", "item"])


if __name__ == "__main__":
    main()
