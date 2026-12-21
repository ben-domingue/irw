#!/usr/bin/env python3
# Source: https://zenodo.org/records/8296934
# DOI: 10.5281/zenodo.8296934 (data, version 2.0.0)
#   Wunderlich MM, Krampe H, Fuest K, Leicht D, Probst MB, Runge J, Schmid S, Spies C, Weiß B, Balzer F, Poncette AS,
#   Study Group. Dataset for Evaluating the Construct Validity of the Charité Alarm Fatigue Questionnaire [Data set].
#   Zenodo. https://doi.org/10.5281/zenodo.8296934
# Paper: Wunderlich MM, Krampe H, Fuest K, et al.; CAFQa Study Group Germany. Evaluating the Construct Validity of the
#   Charité Alarm Fatigue Questionnaire using Confirmatory Factor Analysis. JMIR Hum Factors 2024;11:e57658.
#   DOI: 10.2196/57658
# License: CC BY-NC 4.0 (record metadata, set by the depositors on 2026-12-21 after an IRW permission request; the
#   first author also granted permission by email the same day, on condition the derived data is CC BY-NC 4.0 and
#   both the Zenodo record and the paper are cited).
# Data: the 9-item Charité Alarm Fatigue Questionnaire (CAFQa) from two studies of ICU nurses and physicians in
#   Germany: study 1 (9 ICUs of 5 hospitals, Oct 2021 - Jul 2022) and study 2 (members of the German Society of
#   Anaesthesiology and Intensive Care Medicine, Mar - Jul 2023). The paper states the questionnaire was identical in
#   both studies, so they are one table with cov_study.
# Which files: the deposit holds a raw and an analysed file per study. The analysed files (az8_open_data.csv,
#   az8_open_data_dgai.csv) are NOT used: the paper imputed missing answers with predictive mean matching (mice), and
#   those files have no missing item value where the raw files do (6 respondents in study 1, 54 in study 2). This
#   script reads the raw files (az8_open_data_raw.csv, az8_open_data_raw_dgai.csv), which hold what was answered,
#   including respondents the paper left out for stopping early. Rows with no CAFQa answer at all are dropped.
# resp: -2 .. 2 as deposited ("I do not agree at all" .. "I very much agree"). Four items (procedural_instruction,
#   respond_quickly, ward_floor, alarm_limits; the "alarm coping" scale) are reverse scored IN THE DEPOSIT, raw files
#   included: the paper's Table 1 marks them "reversely scored", its item means match these files, and they correlate
#   positively with the other five. They are shipped as deposited, so on those four a higher resp is LESS agreement.
#   Not recoded.
# id: row number in the raw file (1-based, counting empty rows); study 2 ids are 10000 + row number. The deposit has
#   no respondent id.
# Covariates: the two general questions answered as percentages (self-estimated alarm fatigue, perceived rate of
#   false alarms), workdays per month in an ICU, ICU experience, profession, as deposited.
# PII: none (no names, dates, places or free text; hospitals are pooled in the deposit).
# Item text: shipped -- the deposit's description lists each variable name beside its item (the authors' English;
#   administered in German); automated_finding/itemtext_verification/make_itemtext_wunderlich_2024_cafqa.py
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
NAME = "wunderlich_2024_cafqa"
BASE = "https://zenodo.org/api/records/8296934/files/{}/content"
# study -> (raw file, rows in it, id offset)
FILES = {1: ("az8_open_data_raw.csv", 340, 0),
         2: ("az8_open_data_raw_dgai.csv", 1495, 10000)}
ITEMS = ["procedural_instruction", "respond_quickly", "motivation_decrease", "physical_symptoms", "ward_floor",
         "reduce_concentration", "alarm_limits", "interrupt_workflow", "alarms_confuse"]
COVS = {"self_reported_AF": "cov_self_reported_af",
        "estimated_false_alarms": "cov_estimated_false_alarms",
        "monthly_time_on_ICU": "cov_monthly_time_on_icu",
        "ICU_experience": "cov_icu_experience",
        "profession": "cov_profession"}


def main():
    parts = []
    for study, (fname, n_rows, offset) in FILES.items():
        r = requests.get(BASE.format(fname), timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
        r.raise_for_status()
        d = pd.read_csv(io.BytesIO(r.content))
        assert len(d) == n_rows, (fname, len(d))
        assert list(d.columns) == ITEMS + list(COVS), (fname, list(d.columns))  # every source column is accounted for
        assert n_rows < 10000
        d.insert(0, "id", range(offset + 1, offset + n_rows + 1))
        d["cov_study"] = study
        parts.append(d.rename(columns=COVS))
    d = pd.concat(parts, ignore_index=True)
    assert d["id"].is_unique
    covs = ["cov_study"] + list(COVS.values())
    for c in ("cov_self_reported_af", "cov_estimated_false_alarms"):
        assert d[c].dropna().between(0, 100).all(), c
    t = d[["id"] + covs + ITEMS].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
    t["resp"] = pd.to_numeric(t["resp"], errors="raise")
    t = t.dropna(subset=["resp"])
    assert t["resp"].isin([-2, -1, 0, 1, 2]).all(), sorted(t.resp.unique())
    t["resp"] = t["resp"].astype(int)
    t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
    fails = [c for c in run_qc(t, permitted_values=range(-2, 3)) if c.status == "fail"]
    assert not fails, fails
    t.to_csv(OUT / f"{NAME}.csv", index=False)
    print(f"{NAME}: rows={len(t)} ids={t.id.nunique()} items={t.item.nunique()} "
          f"resp={t.resp.min()}-{t.resp.max()}")
    print(t.groupby("cov_study")["id"].nunique().to_dict())


if __name__ == "__main__":
    main()
