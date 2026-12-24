#!/usr/bin/env python3
"""spigarelli_2026_action_naming_nom: the verb 400 French speakers said to name each
of 134 short videos of everyday actions.

Source: Spigarelli, M., Chyriaieff, L., Hébert, A., Hurtevent, L., Meflah, N., &
Wilson, M. A. (2026). Action naming in French: Normative data and response
latencies for 134 video stimuli. Behavior Research Methods,
doi:10.3758/s13428-026-03131-9. Data: Zenodo, doi:10.5281/zenodo.21221532,
CC BY 4.0 (Zenodo record).

Mapping
- id    = participant number
- item  = the deposit's label for the video (NameAgreement_Data.csv, column
          Item), lower case with underscores
- text  = the verb produced, as transcribed: infinitive, no accents, multi-word
          answers run together ("mettredeleau")
- resp  = 1 if that verb is the video's dominant (most frequent) name, else 0:
          name agreement. Naming has no key, so this is derived here. It gives the
          paper's count of dominant responses for 109 of the 111 videos whose
          label matches the deposit's H_Data.csv; for "raser" and "ronger" the
          paper merged variants of the verb that the transcription keeps apart.
- rt    = response latency / 1000: seconds from the start of the video to the
          onset of the answer, as in ResponseLatencies_CompleteData.csv (before
          the authors' cleaning). Empty where the deposit has none, or has 0.
- cov_* = age and years of education, sex (1 man, 2 woman), handedness (1 right,
          2 left, 3 both), MoCA score. Codes from the deposit's Legend.xlsx.

Dropped: 3,819 trials with no answer and 816 with an incomplete one, which the
paper also leaves out of name agreement.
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

TABLE = "spigarelli_2026_action_naming_nom"
CACHE = Path.home() / ".cache" / "irw-nominal" / "spigarelli_2026"
ZENODO = "https://zenodo.org/api/records/21221532/files/"
SOURCES = {
    "NameAgreement_Data.csv": (
        ZENODO + "NameAgreement_Data.csv/content",
        "e988eb7a1afd1ae48797030e33c8c18626d08d1a45dd9f6185ed65ad4fcc0746"),
    "ResponseLatencies_CompleteData.csv": (
        ZENODO + "ResponseLatencies_CompleteData.csv/content",
        "c50ffae4c59472a37e5a9debe280714a144a86ec517d60ef140265851882f632"),
    "Participant_NameAgreement.csv": (
        ZENODO + "Participant_NameAgreement.csv/content",
        "1de43ab006b85bd8bf5a2ac2b034b8f7b580204483f2379f019d683899670cad"),
    "H_Data.csv": (
        ZENODO + "H_Data.csv/content",
        "e7d30d2924a813f86af36e6776ded3a3f4d75500861c92676306823999213298"),
}
KEY = ["id", "item"]
EXPECTED = set()
PERMITTED = {0, 1}
NO_NAME = {"pasdereponse", "reponseincomplete"}
COVS = {"Age (years)": "cov_age", "Education (years)": "cov_education_years",
        "Sex": "cov_sex", "Laterality": "cov_laterality", "MOCA": "cov_moca"}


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



def read(name, **kw):
    return pd.read_csv(fetch(name), sep=";", encoding="utf-8-sig", dtype=str, **kw)


def grid(name):
    """A video x participant sheet as {(video number, participant): cell}, and labels."""
    raw = read(name, header=None)
    head, body = raw.iloc[0], raw.iloc[1:135]
    cols = [c for c in raw.columns[2:] if str(head[c]).strip().isdigit()]
    cells = {(no, head[c].strip()): v for c in cols for no, v in zip(body[0], body[c])}
    assert body[0].is_unique and len(cells) == 134 * len(cols)
    return cells, dict(zip(body[0], body[1].str.strip()))


def build():
    names, label = grid("NameAgreement_Data.csv")
    latency, label2 = grid("ResponseLatencies_CompleteData.csv")
    assert label.keys() == label2.keys() and len(set(label.values())) == 134
    df = pd.DataFrame([(p, no, v) for (no, p), v in names.items()], columns=["id", "no", "text"])
    assert len(df) == 53600 and df["id"].nunique() == 400
    df["text"] = df["text"].str.strip()
    assert df["text"].isin(NO_NAME).sum() == 3819 + 816
    df = df[~df["text"].isin(NO_NAME)].copy()
    ms = pd.to_numeric(pd.Series([latency.get((n, p)) for n, p in zip(df["no"], df["id"])],
                                 index=df.index), errors="coerce")
    df["rt"] = (ms.where(ms > 0) / 1000).round(3)

    n = df.groupby(["no", "text"])["id"].transform("size")
    df["resp"] = (n == n.groupby(df["no"]).transform("max")).astype(int)
    dominant = df[df["resp"] == 1].groupby("no")["text"].nunique()
    assert (dominant == 1).all()  # no ties
    h = read("H_Data.csv", header=None).iloc[2:136]
    published = dict(zip(h[0], pd.to_numeric(h[1])))
    ours = df.groupby("no")["resp"].sum()
    same = [ours[k] == published[v] for k, v in label.items() if v in published]
    assert (sum(same), len(same)) == (109, 111)

    df["item"] = df["no"].map(label).str.lower()
    people = read("Participant_NameAgreement.csv").dropna(how="all")
    people.columns = people.columns.str.strip()
    people = people.rename(columns={"Participants": "id", **COVS})
    people["id"] = people["id"].str.strip()
    for c in ("cov_age", "cov_education_years"):
        people[c] = people[c].str.replace(",", ".")
    df = df.merge(people, on="id", validate="m:1")
    assert len(df) == 53600 - 4635
    df["id"] = df["id"].astype(int)
    df = df.sort_values(["id", "item"])
    return df[["id", "item", "resp", "text", "rt"] + list(COVS.values())].reset_index(drop=True)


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
