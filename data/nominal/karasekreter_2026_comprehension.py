#!/usr/bin/env python3
"""karasekreter_2026_comprehension_nom: the option 1,480 people chose on multiple-choice
questions about single Turkish sentences.

Source: Karasekreter, N., Aslan, Ö., Balım, C., Sezer, T., Karadağ, Ö., & Yaman, S.
(2026). Reader-based Turkish sentence difficulty: stimulus features, trial-level
comprehension responses, pairwise preference judgments, and analysis code [Data
set]. Zenodo, doi:10.5281/zenodo.22775520, CC BY 4.0. File
2_soru_yanitlari-11.csv.

Mapping
- id = Katilimci_ID
- item = sentence number + question type (s16261_t1). Ten sentences have two
  questions of one type; those end in _1 and _2.
- text = Secilen_Sik, the wording of the option chosen
- resp = Dogru_Sik_Mi: 1 correct, 0 incorrect
- rt = Cevaplama_Suresi_sn, seconds, not trimmed
- trial_order = position in the file, which the README says is the order given
- cov_education = associate, bachelor or postgraduate
- itemcov_question_type = T1-T6; item_family = the sentence, which joins the
  questions asked about it

Everyone is kept, including those the authors' quality filter takes out. The deposit
does not hold the options nobody chose or the key; the key is what resp shows. Not
carried: the sentences, and the choices of the easier sentence of a pair, which are
paired comparisons.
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

TABLE = "karasekreter_2026_comprehension_nom"
CACHE = Path.home() / ".cache" / "irw-nominal" / "karasekreter_2026"
SOURCES = {
    "responses.csv": (
        "https://zenodo.org/api/records/22775520/files/2_soru_yanitlari-11.csv/content",
        "bd9f57888ed1cb602b142d1dff11ec8ced4a8440dcc9f713b5fc70a79dbd0c76"),
}
KEY = ["id", "item"]
EXPECTED = set()
PERMITTED = {0, 1}
EDUCATION = {"Ön Lisans": "associate", "Lisans": "bachelor", "Lisansüstü": "postgraduate"}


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
    df = pd.read_csv(fetch("responses.csv"))
    assert len(df) == 22490 and df["Katilimci_ID"].nunique() == 1480
    df["base"] = "s" + df["Cumle_ID"].astype(str) + "_" + df["Soru_Tipi"].str.lower()
    # a few sentences have two questions of one type: number them in file order
    df["question"] = df["Soru_Metni"].str.strip()
    pairs = df[["base", "question"]].drop_duplicates()
    pairs["n"] = pairs.groupby("base").cumcount() + 1
    pairs["of"] = pairs.groupby("base")["n"].transform("max")
    pairs["item"] = pairs["base"].where(pairs["of"] == 1, pairs["base"] + "_" + pairs["n"].astype(str))
    df = df.merge(pairs[["base", "question", "item"]], on=["base", "question"], validate="m:1")
    assert len(df) == 22490
    df["resp"] = df["Dogru_Sik_Mi"].map({"Doğru": 1, "Yanlış": 0}).astype(int)
    df["text"] = df["Secilen_Sik"].str.strip()
    assert (df[df["resp"] == 1].groupby("item")["text"].nunique() == 1).all()
    df["rt"] = df["Cevaplama_Suresi_sn"]
    df["trial_order"] = df.groupby("Katilimci_ID").cumcount() + 1
    df["cov_education"] = df["Egitim_Durumu"].map(EDUCATION)
    assert df["cov_education"].notna().all()
    df["itemcov_question_type"] = df["Soru_Tipi"]
    df["item_family"] = "s" + df["Cumle_ID"].astype(str)
    df = df.rename(columns={"Katilimci_ID": "id"}).sort_values(["id", "trial_order"])
    return df[["id", "item", "resp", "text", "rt", "trial_order", "cov_education",
               "itemcov_question_type", "item_family"]].reset_index(drop=True)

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
