#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35439016, "SPI Master Sheet - Master Data (Long).csv"
#   and the Stage 2 cohort file, for Tobel et al. (2026), varieties of mental simulation,
#   PsyArXiv 9nuyc.
# Licence: CC BY 4.0 (figshare).
#
# Simulative Profile Index: imagery in 7 senses, in 5 contexts (deliberate, unintentional,
# dreaming, a negative and a positive written scenario), each rated 0-5 for vividness,
# complexity and agency (control): 105 items. 0 means no imagery. Adults on Prolific, 2026.
# Item code: context_sense_dimension. The file gives the scenarios by position; the script
#   turns that into negative or positive with scenario_order.
# People: the file has 535 responses and the paper analyses 498. The other 37 were a test run,
#   30 returned, 4 rejected, 1 timed out and 1 unmatched submission. The file does not flag them.
#   The test run is taken to be response 1: it is from the first day and all zeros, and the
#   paper knows of only one all-zero participant, who is also in the file. It is dropped; the
#   other 36 are still here.
# cov_age, cov_sex: known only for the 144 people in the Stage 2 file.
# id is the file's response number. Prolific, study and session codes and comments are dropped.
# Item text: shipped, from the preprint's supplement.
#
# Usage: python3 data/tobel_2026_spi.py <folder with the two .csv files>

import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"


def long(d, items, extra=()):
    """Wide to long: one row per person and item, unanswered rows dropped."""
    t = d.melt(id_vars=["id", *extra], value_vars=list(items), var_name="item", value_name="resp")
    return t[t["resp"].notna()]


def ship(t, name, ids, k, lo, hi):
    lead = [c for c in ("id", "item", "resp", "resp_raw", "wave", "treat", "rt", "date") if c in t]
    order = {i: n for n, i in enumerate(dict.fromkeys(t["item"]))}
    t = t[lead + [c for c in t if c not in lead]].copy()
    t = t.sort_values(["id"] + [c for c in ("wave",) if c in t], kind="stable")
    assert (t["resp"] % 1 == 0).all()
    t["resp"] = t["resp"].astype(int)
    got = (t["id"].nunique(), len(order), t["resp"].min(), t["resp"].max())
    assert got == (ids, k, lo, hi), (name, got)
    assert not t.duplicated(["id", "item"] + [c for c in ("wave",) if c in t]).any()
    report = irw_validate.validate_frame(t, label=name, profile="upload")
    for f in report.warnings:
        print(f"    [validate warn] {name} {f.check}: {f.message[:220]}")
    assert report.conforms and not report.errors, [(f.check, f.message) for f in report.errors]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t.to_csv(OUT_DIR / f"{name}.csv", index=False)
    print(f"{name}: rows={len(t)} ids={ids} items={k} resp={lo}-{hi}")


def main(src):
    d = pd.read_csv(next(src.glob("SPI Master Sheet*.csv")))
    c = pd.read_csv(next(src.glob("SPI_PSI_VVIQ_cohort*.csv")))
    assert d["response_index"].nunique() == 535 and c["prolific_pid"].is_unique
    first = d[d["response_index"] == 1]
    assert (first[["vividness", "complexity", "agency"]] == 0).all().all()
    d = d[d["response_index"] != 1].copy()
    neg_first = d["scenario_order"].str.contains("neg→pos")
    pos1 = d["context_key"] == "scen_pos1"
    scen = d["context_key"].isin(["scen_pos1", "scen_pos2"])
    d["context"] = d["context_key"].where(~scen, np.where(pos1 == neg_first, "negative", "positive"))
    d["id"] = d["response_index"]
    d = d.merge(c[["prolific_pid", "age", "sex"]], left_on="prolific_id", right_on="prolific_pid",
                how="left", validate="m:1")
    print("people with age and sex:", d.loc[d["age"].notna(), "id"].nunique())
    d["cov_age"], d["cov_sex"] = d["age"], d["sex"]
    d["cov_form_order"] = d["form_order"]
    d["cov_scenario_order"] = np.where(d["scenario_order"].str.contains("neg→pos"), "negative first", "positive first")
    keep = ["id", "context", "modality", "cov_age", "cov_sex", "cov_form_order", "cov_scenario_order"]
    t = d.melt(id_vars=keep, value_vars=["vividness", "complexity", "agency"],
               var_name="itemcov_dimension", value_name="resp")
    t["itemcov_context"], t["itemcov_sense"] = t["context"], t["modality"].str.lower()
    t["item"] = t["context"] + "_" + t["itemcov_sense"] + "_" + t["itemcov_dimension"]
    t = t.drop(columns=["context", "modality"])
    t = t[[c for c in t if not c.startswith("itemcov_")] + [c for c in t if c.startswith("itemcov_")]]
    ship(t, "tobel_2026_spi", 534, 105, 0, 5)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
