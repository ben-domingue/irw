#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/35131585
# DOI: 10.6084/m9.figshare.35131585.v1 (data)
#   Sterner A, Svensson O, Andersson H, Skold R, Kauppi W (2026). Data from: Psychometric testing of the Swedish
#   versions of the Student Satisfaction and Self-Confidence in Learning Scale, Simulation Design Scale and the
#   Educational Practices Questionnaire [Data set]. figshare. (Associated article not located, 2026-12-14.)
# License: CC BY 4.0 (DataCite record; the figshare API's license field is empty)
# Data: three CSVs, one per instrument, each from a different nursing course after simulation-based teaching in Sweden;
#   1-5 agreement ratings. SCLS (135 records, 13 items: satisfaction 1-5, self-confidence in learning 6-13, two
#   tables), SDS (111, 20 items), EPQ (164, 16 items). `item` is the source column name (ItemN = questionnaire order,
#   README), so Item1 means a different question in each file.
# id: Record_ID, per file. README: whether anyone answered in more than one course was not verified, so the files are
#   not linked; the prefix (scls_, sds_, epq_) keeps ids from looking shared. The two SCLS tables do share ids.
# Missing: blank cells, 8 / 16 / 43 per file as the README states (asserted).
# Covariates: none (removed by the depositors). The importance ratings of SDS/EPQ are not in the deposit.
# Screens: straightliners 15 / 13 / 28, kept and pinned; agreement ratings pile up at 4-5, so repeated answer rows are
#   expected.
# PII: none.
# Item text: not shipped -- README: wording is in the article's Supporting File 1 "subject to the publisher's and
#   instrument copyright permissions" (National League for Nursing instruments).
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
UA = {"User-Agent": "irw-pipeline/1.0"}
BASE = "https://ndownloader.figshare.com/files/"
# file id, id prefix, records, items, missing responses (README), straightliners, {table: item range}
FILES = [("71919142", "scls", 135, 13, 8, 15, {"sterner_2026_sim_satisfaction": range(1, 6),
                                              "sterner_2026_sim_self_confidence": range(6, 14)}),
         ("71919151", "sds", 111, 20, 16, 13, {"sterner_2026_sds": range(1, 21)}),
         ("71919130", "epq", 164, 16, 43, 28, {"sterner_2026_epq": range(1, 17)})]


def main():
    total = 0
    for fid, prefix, n, k, n_missing, n_straight, tables in FILES:
        r = requests.get(BASE + fid, timeout=300, headers=UA)
        r.raise_for_status()
        d = pd.read_csv(io.BytesIO(r.content), encoding="utf-8-sig", skipinitialspace=True, na_values=["", " "])
        items = [f"Item{i}" for i in range(1, k + 1)]
        assert list(d.columns) == ["Record_ID"] + items, list(d.columns)
        assert len(d) == n and d["Record_ID"].is_unique and d["Record_ID"].notna().all()
        d[items] = d[items].apply(pd.to_numeric, errors="raise")
        assert int(d[items].isna().sum().sum()) == n_missing, (prefix, int(d[items].isna().sum().sum()))
        assert int((d[items].nunique(axis=1) == 1).sum()) == n_straight, prefix
        assert sorted(i for v in tables.values() for i in v) == list(range(1, k + 1)), "item not in exactly one table"
        d["id"] = prefix + "_" + d["Record_ID"].astype(int).astype(str)
        for name, rng in tables.items():
            t = d[["id"] + [f"Item{i}" for i in rng]].melt(id_vars="id", var_name="item", value_name="resp")
            t = t.dropna(subset=["resp"])
            assert t["resp"].isin(range(1, 6)).all(), name
            t["resp"] = t["resp"].astype(int)
            t = t[["id", "item", "resp"]].sort_values(["id", "item"])
            fails = [c for c in run_qc(t, permitted_values=range(1, 6)) if c.status == "fail"]
            assert not fails, (name, fails)
            t.to_csv(OUT / f"{name}.csv", index=False)
            total += len(t)
            print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
