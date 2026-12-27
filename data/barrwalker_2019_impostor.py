#!/usr/bin/env python3
# Source: https://doi.org/10.7272/q600008n
# DOI: 10.7272/q600008n
# Barr-Walker, J., Bass, M. B., Werner, D. A., & Kellermeyer, L. (2019). Measuring impostor phenomenon among health sciences librarians. Journal of the Medical Library Association, 107(3). https://doi.org/10.5195/jmla.2019.644
# Data: Appendix_C.xlsx
# License: CC BY 4.0 (stated on the DataCite record)
# Codebook: https://datadryad.org/api/v2/files/146442/download
# Health sciences librarians in the United States, 703 people. Harvey Impostor Phenomenon Scale, 14 items, 0 not at all true to 6 very true (the survey showed the seven points as 1 to 7).
# Seven items (achievement, compliments, honors, confident, accomplishments, disagree, private) are stored reversed, as the codebook says, and are returned to the answer given.
# Work feelings: how often the person had each of 10 feelings about work in the past month, 1 never, 2 once or twice a month, 3 once a week, 4 more than twice a week, 5 every day.
# Free text (type of library, coping strategies) is left out.
# Item text: shipped for work feelings (survey, Appendix A); Harvey scale held -- a published instrument with no grant found.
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
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "barrwalker_2019_impostor")
FILES = {
    'Appendix_C.xlsx': ('https://datadryad.org/api/v2/files/146444/download',
        'b6e789075094486196c336782ac0b91a9a9c501541224cfd209c9efcce4b227a'),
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
    d = pd.read_excel(raw("Appendix_C.xlsx"))
    assert len(d) == 703 and d["participant_id"].is_unique
    d["id"] = range(1, 704)
    d["cov_gender"] = d["gender"].map({1: "female", 2: "male", 3: "non-binary/third gender"})
    d["cov_age_group"] = d["age"].map({1: "25 and under", 2: "26-30", 3: "31-35", 4: "36-40", 5: "41-45", 6: "46-50", 7: "51-55",
                                       8: "56-60", 9: "61-65", 10: "over 65"})
    covs = ["cov_gender", "cov_age_group"]
    harvey = ["competence", "achievement", "discovered", "compliments", "honors", "mistake", "confident", "phony", "personality",
              "accomplishments", "disagree", "fail", "secrets", "private"]
    assert (d[harvey].sum(axis=1) == d["ip_score"]).all()
    write("barrwalker_2019_impostor", d, harvey, list(range(7)), covs,
          undo=["achievement", "compliments", "honors", "confident", "accomplishments", "disagree", "private"], top=6)
    write("barrwalker_2019_work_feelings", d, ["anxiety", "burnout", "demotivation", "overworked", "passion", "pride",
          "procrastination", "satisfaction", "stress", "delegating"], [1, 2, 3, 4, 5], covs)


if __name__ == "__main__":
    main()
