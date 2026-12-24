#!/usr/bin/env python3
"""holt_2024_climate_literacy_nom: the option 859 US college students chose on the
Inventory of Biotic Climate Literacy (IBCL), second field test.

Source: Holt, E. A., Duke, J., Dunk, R., & Hinerman, K. (2024). Development of the
inventory of biotic climate literacy (IBCL). Environmental Education Research,
30(12), 2210-2227, doi:10.1080/13504622.2024.2314047. Data: Holt, E. (2023), IBCL
Field Test 2 Data, figshare, doi:10.6084/m9.figshare.24128874, CC BY 4.0.

Mapping
- id = UniqueID; item = q + the question number in the file (q2a)
- text = the option chosen, A to E ("Actual Responses Choices", 1 = A). The
  deposit has no option wording.
- resp = the deposit's own score, 1 right, 0 wrong. It matches one option per
  question, and sums to the deposit's total for everyone.
- cov_form = 1 or 2. Some questions are on one form only (q2a, q7b), so about half
  the people have them.

Dropped: unanswered questions. Not carried: institution, course level and the
demographic columns, which are codes with no key in the deposit; the time taken for
the whole test.
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

TABLE = "holt_2024_climate_literacy_nom"
CACHE = Path.home() / ".cache" / "irw-nominal" / "holt_2024"
SOURCES = {
    "ibcl_ft2.xlsx": (
        "https://ndownloader.figshare.com/files/42330021",
        "1236bf872150c62860f10c59d861af7bdf5f851dfbb1974df6459e3474e2107b"),
}
KEY = ["id", "item"]
EXPECTED = set()
PERMITTED = {0, 1}


def fetch(name):
    """The deposited file, from the cache or the source, pinned by sha256."""
    url, sha = SOURCES[name]
    path = CACHE / name.replace(" ", "_")
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(url, headers={"User-Agent": "dataset-build/1.0"})
        path.write_bytes(urllib.request.urlopen(req, timeout=300).read())
    assert hashlib.sha256(path.read_bytes()).hexdigest() == sha, name
    return path


def build():
    raw = pd.read_excel(fetch("ibcl_ft2.xlsx"), header=None)
    names = [str(x).removesuffix(".0") for x in raw.iloc[1]]
    df = raw.iloc[2:].reset_index(drop=True)
    assert len(df) == 859 and names[:2] == ["UniqueID", "Form"] and df[0].is_unique
    assert raw.iloc[0, 7].startswith("Presence") and raw.iloc[0, 37].startswith("Actual")
    assert names[7:37] == names[37:67]
    parts = []
    for c in range(7, 37):
        choice = pd.to_numeric(df[c + 30])
        part = pd.DataFrame({"id": df[0].astype(int), "item": "q" + names[c]})
        part["resp"] = pd.to_numeric(df[c])
        part["text"] = choice.map(dict(enumerate("ABCDE", 1)))
        part["cov_form"] = df[1].astype(int)
        assert (choice.isna() == part["resp"].isna()).all()
        parts.append(part[choice.notna()])
    out = pd.concat(parts)
    # one right option per question, and the scores add up to the deposit's total
    assert (out[out["resp"] == 1].groupby("item")["text"].nunique() == 1).all()
    total = out.groupby("id")["resp"].sum()
    assert (total == pd.to_numeric(df.set_index(df[0].astype(int))[3]).reindex(total.index)).all()
    out["resp"] = out["resp"].astype(int)
    out["order"] = out["item"].map({"q" + n: i for i, n in enumerate(names[7:37])})
    out = out.sort_values(["id", "order"]).drop(columns="order")
    return out[["id", "item", "resp", "text", "cov_form"]].reset_index(drop=True)

def write(df, out_dir, permitted):
    """Validate the nominal table, then write it."""
    assert df["text"].notna().all() and (df["text"].str.strip() != "").all()
    assert not df.duplicated(KEY).any()
    pv = {i: permitted for i in df["item"].unique()}
    fails = [(c.name, c.detail) for c in run_qc(df.drop(columns="text"), permitted_values=pv)
             if c.status == "fail" and c.name not in EXPECTED]
    assert not fails, fails
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{TABLE}.csv"
    df.to_csv(out, index=False)
    rep = irw_validate.validate_file(str(out), profile="upload",
                                     context={"permitted_values": pv})
    for f in rep.findings:
        print(f"  [{f.severity}] {f.check}: {f.message[:220]}")
    assert rep.conforms and not rep.errors
    print(TABLE, "rows", len(df), "ids", df["id"].nunique(), "items", df["item"].nunique(),
          "categories", df["text"].nunique(), "mean resp", round(df["resp"].mean(), 4))


if __name__ == "__main__":
    write(build(), Path(sys.argv[1]) if len(sys.argv) > 1 else Path("."), PERMITTED)
