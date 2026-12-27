#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35479741
# DOI: 10.6084/m9.figshare.35479741
# Ding, K. (2026). PHL-14 postural health literacy scale: de-identified data, analysis code and documentation [Data set]. figshare. https://doi.org/10.6084/m9.figshare.35479741
# Data: PHL_Wave2_analysis.csv, PHL_Wave3_analysis.csv, PHL_Wave1_analysis.csv, PHL_retest_pairs_74.csv
# License: CC BY 4.0 (stated in the deposit's DataCite record)
# Codebook: none
# Two samples of undergraduates (cov_study = 1 and 2; ids of the second follow those of the first). About two weeks later 425 students, mostly from the second sample, answered again (wave = 2). The authors matched 74 of them by a personal code and those keep their id; the others have a new id, so some people of the second sample have two ids. All got the same 17 posture health literacy items, 1 (not true of me at all) to 7 (completely true of me); the first sample had the two items on noticing posture with closed eyes (N01) and on two days of discomfort (N02) in the other order. The item codes are those of the second and third questionnaires; the last item has no code there and is called candidate. CON11 and candidate are worded the other way round and are as given. An answer of 8 (does not apply) to AWA07 is missing. Health literacy answers run 1 (very easy) to 4 (very difficult); 5 (do not know) is missing. Musculoskeletal complaints are 1 = yes, 0 = no, for the last 12 months (Row1) and the last 7 days (Row2). Pain runs 0 to 10. Two attention checks are left out.
# Item text: shipped for the posture items (Chinese questionnaires of the deposit); held for the published health literacy and complaint questionnaires.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "kai_2026_posture_health")
FILES = {
    'PHL_Wave2_analysis.csv': ('https://ndownloader.figshare.com/files/73032592',
        '0cae201c340c80d69ea4eb371d48bd47748568908a7fad653e86ad0ead4a658b'),
    'PHL_Wave3_analysis.csv': ('https://ndownloader.figshare.com/files/73032595',
        '884cff907ab6af6ec2caff545297c4bb30a9735f9c2ab624f87b6fdfd894aba7'),
    'PHL_Wave1_analysis.csv': ('https://ndownloader.figshare.com/files/73032598',
        '6db47e27dd4306a4543654fef1234c2892454fadc5ede2a602c929bfa33c8f9e'),
    'PHL_retest_pairs_74.csv': ('https://ndownloader.figshare.com/files/73032604',
        'baddf4c17273d37d63b5a3a065f6c411d913b76e5177d6c557f70548e8c83107'),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research data)"})
        with urllib.request.urlopen(req, timeout=300) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


def repeated(d, cols):
    """1 for a later row that repeats an earlier row's answers to all of `cols` (3 or more distinct values)."""
    x = d[cols].apply(pd.to_numeric, errors="coerce")
    return (x.duplicated() & (x.nunique(axis=1) >= 3) & (x.notna().sum(axis=1) >= 20)).astype(int)


def write(table, wide, items, allowed, covs, undo=(), top=None):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
    x = wide[list(items) + covs].rename(columns=items).copy()
    x.insert(0, "id", wide["id"])
    long = x.melt(id_vars=["id"] + covs, value_vars=list(items.values()), var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    bad = ~long["resp"].isin(allowed)
    if bad.any():
        print(table, "dropped", int(bad.sum()), "cells outside", allowed)
    long = long[~bad]
    long["resp"] = long["resp"].astype(int)
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    long = long[["id", "item", "resp"] + covs].sort_values(["id", "item"] + (["wave"] if "wave" in covs else []))
    assert not long.duplicated(["id", "item"] + (["wave"] if "wave" in covs else [])).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    PHL = ['COG05', 'COG10', 'COG12', 'COG14', 'N04', 'AWA06', 'AWA07', 'N01', 'N02', 'CON02', 'CON11', 'CON13', 'CON17', 'N03', 'N05', 'N07', 'candidate']
    pairs = pd.read_csv(raw([n for n in FILES if "retest_pairs" in n][0]))
    parts, first = [], 0
    for wave, phl, hls, nmq, sex in ((1, 12, 30, 47, "Q2"), (2, 14, 32, 49, "Q2"), (3, 15, 33, 50, "sex")):
        w = pd.read_csv(raw([n for n in FILES if f"Wave{wave}" in n][0]))
        codes = PHL if wave > 1 else ["N02" if c == "N01" else "N01" if c == "N02" else c for c in PHL]
        ids = pd.Series(range(first + 1, first + len(w) + 1), index=w["index"])
        first += len(w)
        if wave == 2:
            second = ids
        if wave == 3:
            ids.loc[pairs["index_w3"]] = second.loc[pairs["index_w2"]].values
        out = pd.DataFrame({"id": ids.values, "wave": 1 if wave < 3 else 2, "cov_study": min(wave, 2)})
        for i, c in enumerate(codes):
            out[c] = pd.to_numeric(w[f"Q{phl + i}"], errors="coerce").where(lambda v: v <= 7)
        for i in range(16):
            out[f"HLS{i + 1}"] = pd.to_numeric(w[f"Q{hls + i}"], errors="coerce").where(lambda v: v <= 4)
        for i, part in enumerate(("neck", "shoulder", "upper_back", "lower_back", "wrist_hand")):
            for r in (1, 2):
                out[f"{part}_Row{r}"] = w[f"Q{nmq + i}_Row{r}"].map({1: 1, 2: 0})
        for i, part in enumerate(("neck_shoulder", "upper_back", "lower_back")):
            out["pain_" + part] = w[f"Q{nmq + 5 + i}"]
        n = {1: ("Q1", "Q4", "Q5", "Q8", "Q9"), 2: ("Q1", "Q4", "Q5", "Q10", "Q11"), 3: ("age", "grade", "major_cat", "screen", "exercise")}[wave]
        out["cov_gender"] = w[sex].map({1: "male", 2: "female"})
        out["cov_age"] = pd.to_numeric(w[n[0]], errors="coerce")
        out["cov_study_year"] = w[n[1]]
        out["cov_major"] = w[n[2]].map({1: "sports", 2: "teacher training, not sports", 3: "other"})
        out["cov_screen_time"] = w[n[3]].map({1: "under 1 h", 2: "1-2 h", 3: "2-4 h", 4: "4-6 h", 5: "6-8 h", 6: "over 8 h"})
        out["cov_exercise"] = w[n[4]].map({1: "almost never", 2: "1-2 times a week", 3: "3-4 times a week", 4: "5 or more times a week"})
        parts.append(out)
    d = pd.concat(parts, ignore_index=True)
    assert d["id"].nunique() == len(d) - 74 and not d.duplicated(["id", "wave"]).any()
    covs = ["wave"] + [c for c in d.columns if c.startswith("cov_")]
    write("kai_2026_posture_health_literacy", d, PHL, list(range(1, 8)), covs)
    write("kai_2026_posture_health_hlseu16", d, [f"HLS{i}" for i in range(1, 17)], [1, 2, 3, 4], covs)
    write("kai_2026_posture_health_nmq", d, [c for c in d.columns if c.endswith(("_Row1", "_Row2"))], [0, 1], covs)
    write("kai_2026_posture_health_pain", d, [c for c in d.columns if c.startswith("pain_")], list(range(11)), covs)


if __name__ == "__main__":
    main()
