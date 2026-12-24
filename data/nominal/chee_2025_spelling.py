#!/usr/bin/env python3
"""chee_2025_spelling_nom: what 210 adults typed when asked to spell 9,480 spoken
English words.

Source: Chee, Q. W., Treiman, R., Yap, M. J., & Goh, W. (2025). What Predicts English
Spelling-to-Dictation Performance? A Spelling Megastudy. OSF,
doi:10.17605/OSF.IO/2WG8V, CC BY 4.0 (the OSF project's licence). Skilled
spellers at the National University of Singapore; each word went to 33-36 people.

Mapping
- id = Subject; item = the target word
- text = FinalRESP, the spelling submitted; '(blank)' for the 120 trials with
  nothing typed, which the authors score 0
- resp = Spell_acc: 1 if the spelling is the target's, else 0 (checked on every row)
- rt = Spell_lat / 1000, the spelling latency in seconds, not trimmed
- trial_duration = Spell_dur / 1000 (first to last key, seconds);
  trial_mean_iki = mean inter-key interval, ms; trial_backspaces
- trial_typo = 1 if the person flagged their own answer as a typing slip;
  trial_confidence = 1-9, empty when they flagged a slip
- trial_session (1-5), trial_number within it
- itemcov_*: length in letters, morphemes, log word frequency; 1 if the word
  takes a capital, 1 if British and American spellings differ

Not carried: the key-by-key record (IKI), other word norms, list and block.
Timing is empty for 6,952 trials the authors mark as not available.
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

TABLE = "chee_2025_spelling_nom"
CACHE = Path.home() / ".cache" / "irw-nominal" / "chee_2025"
SOURCES = {
    "spelling_data.csv": (
        "https://osf.io/download/dbz7q/",
        "6e61e2f85f293d519dda8297f1cabb690fd7f70d89e31f63dff06a967263cf66"),
}
KEY = ["id", "item"]
EXPECTED = set()
PERMITTED = {0, 1}
COLS = {"MIKI": "trial_mean_iki", "BackspaceN": "trial_backspaces", "Typo": "trial_typo",
        "Conf": "trial_confidence", "Session": "trial_session", "TrialNo": "trial_number",
        "Nlett": "itemcov_length", "Nmorph": "itemcov_morphemes", "LgTWF": "itemcov_log_frequency",
        "CAP": "itemcov_capitalised", "USUK": "itemcov_us_uk_differ"}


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
    df = pd.read_csv(fetch("spelling_data.csv"), dtype=str, keep_default_na=False)
    assert len(df) == 328677 and df["Subject"].nunique() == 210 and df["Item"].nunique() == 9480
    same = df["FinalRESP"].str.lower() == df["Item"].str.lower()
    assert (same == (df["Spell_acc"] == "1")).all()
    blank = df["FinalRESP"] == "NULL"
    assert blank.sum() == 120
    df["text"] = df["FinalRESP"].mask(blank, "(blank)")
    df["rt"] = (pd.to_numeric(df["Spell_lat"], errors="coerce") / 1000).round(3)
    df["trial_duration"] = (pd.to_numeric(df["Spell_dur"], errors="coerce") / 1000).round(3)
    df = df.rename(columns={"Subject": "id", "Item": "item", "Spell_acc": "resp", **COLS})
    for c in ["resp", *COLS.values()]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.sort_values(["id", "trial_session", "trial_number"])
    return df[["id", "item", "resp", "text", "rt", "trial_duration",
               *COLS.values()]].reset_index(drop=True)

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
