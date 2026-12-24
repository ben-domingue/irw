#!/usr/bin/env python3
"""wandji_2026_logic_mcq_nom: the option chosen by engineering undergraduates in
Cameroon on 30 French multiple-choice questions in mathematical logic.

Source: Wandji, A., & Moukouop Nguena, I. (2026). Réponses d'étudiants à des QCM
de logique mathématique générés automatiquement en français (collecte
principale, décembre 2026). Zenodo, doi:10.5281/zenodo.25389518. CC BY 4.0
(Zenodo record and README).

A session had 30 questions: 24 from a bank that teachers had validated, and 6
written by the generator during the session. Only the bank questions are
carried. Each of the 1,856 generated questions was seen by one student once, so
it is not an item anyone else answered.

Mapping
- id    = id_participant (the deposit's own pseudonym)
- item  = code_item
- text  = option_choisie, the wording of the option chosen. The position on
          screen was shuffled, so the wording is the category.
- resp  = est_correct; the script checks it against the key in items.csv
- wave  = 1, or 2 for the second session of the ten students who took both the
          pilot and the main collection
- rt    = temps_reel_s, seconds from display to validation (not trimmed)
- trial_number = place in the session; trial_position_chosen / _correct =
          on-screen position, 0 = first; trial_changes = option changes before
          validating; trial_active_time = seconds with the test tab in front
- cov_level (L1-L3), cov_site, cov_phase; itemcov_objective, itemcov_bloom,
  itemcov_complexity, itemcov_n_options

Left out: the authors' estimated response times, their analysis flags (fast,
slow, main sample) and the closing questionnaire. Everyone in the file is kept,
unfinished sessions included.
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

TABLE = "wandji_2026_logic_mcq_nom"
CACHE = Path.home() / ".cache" / "irw-nominal" / "wandji_2026"
ZENODO = "https://zenodo.org/api/records/25389518/files/"
SOURCES = {
    "reponses.csv": (ZENODO + "reponses.csv/content",
                     "ccd136ccbbf35fd95a263959a1b78c9f3d4b7d13cbd8cbb205784c56b77a0759"),
    "items.csv": (ZENODO + "items.csv/content",
                  "30f9ba57c5a4abd7359b021e3694be45d2285ea940c05b5885c4e55bb7cf5689"),
}
KEY = ["id", "item", "wave"]
EXPECTED = {"dup_id_item"}  # ten students sat two sessions, told apart by wave
PERMITTED = {0, 1}
RENAME = {"id_participant": "id", "code_item": "item", "est_correct": "resp",
          "option_choisie": "text", "temps_reel_s": "rt", "rang": "trial_number",
          "position_choisie": "trial_position_chosen",
          "position_correcte": "trial_position_correct",
          "nb_changements": "trial_changes", "temps_actif_s": "trial_active_time",
          "niveau_etudes": "cov_level", "site": "cov_site", "phase": "cov_phase",
          "objectif_code": "itemcov_objective", "mode_bloom": "itemcov_bloom",
          "niveau_complexite": "itemcov_complexity", "nb_choix": "itemcov_n_options"}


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
    raw = pd.read_csv(fetch("reponses.csv"))
    key = pd.read_csv(fetch("items.csv")).set_index("code_item")["reponse_correcte"]
    assert len(raw) == 9294
    raw = raw[raw["source"] == "banque"].copy()
    assert len(raw) == 7438 and raw["code_item"].nunique() == 30
    assert ((raw["option_choisie"] == raw["code_item"].map(key)) == (raw["est_correct"] == 1)).all()
    ## the pilot came first, and every second session is a main-collection one
    sess = raw[["id_participant", "id_session", "phase"]].drop_duplicates()
    sess = sess.sort_values(["id_participant", "id_session"])
    sess["wave"] = sess.groupby("id_participant").cumcount() + 1
    second = sess[sess["wave"] == 2]
    assert len(second) == 10 and sess["wave"].max() == 2 and (second["phase"] == "collecte").all()
    first = sess[(sess["wave"] == 1) & sess["id_participant"].isin(second["id_participant"])]
    assert (first["phase"] == "pilote").all()
    raw = raw.merge(sess[["id_session", "wave"]], on="id_session", validate="m:1")
    df = raw.rename(columns=RENAME).sort_values(["id", "wave", "trial_number"])
    df["text"] = df["text"].str.strip()
    lead = ["id", "item", "resp", "text", "wave", "rt"]
    return df[lead + [c for c in RENAME.values() if c not in lead]].reset_index(drop=True)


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
