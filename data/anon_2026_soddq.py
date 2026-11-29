#!/usr/bin/env python3
# Source: https://zenodo.org/records/24501126
# DOI: 10.5281/zenodo.24501126 (data)
#   Anonymous (2026). Introducing the Self-Other Distinction Difficulties Questionnaire (SODDQ): Scale Development
#     and Validation in a US Sample [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24501126
# License: CC BY 4.0 (Zenodo record metadata)
# Data: SODDQ_anonymized.sav, a Qualtrics export of 602 US adults recruited on Prolific (all Finished, all with
#   outlier_decision = 0). The record describes a 91-item SOD difficulties pool reduced to the 42-item SODDQ, validated
#   against the SODS, the QCAE, the LPFS-BF 2.0, the NIH Toolbox social relationship items and the PSS. Half the sample
#   (Sample = "QCA", 303) took the QCAE, the other half ("E4N", 299) a 12-item 1-7 block the deposit names E4N only.
#   The .sav carries no item wording and no value labels.
# Tables:
#   _soddq_item_pool (the 91 SOD_* development items, 1-4; item = the deposit's column name, which encodes the item
#     number, the facet (Qa1 Cogn_Alter, Qa2 Affect_Alter, Qa3 Cogn_Ego, Qa4 Affect_Ego, Qa5 SelfOther_Awar) and the
#     keying flag (R / NR). R items are stored raw: 59 of 68 correlate negatively with the NR-item mean.)
#   _sods (SODS_1-11, 0/1), _lpfs_bf (LFPS_1-12 in the file, renamed LPFS_1-12, 1-4),
#   _pss (PSS_1-10, 0-4), _qcae (QCAE_1-31, 1-4; QCAE half only), _e4n (E4N_1-12, 1-7; E4N half only).
# Reversals restored to raw: the file stores PSS 4, 5, 7, 8 as PSS_n_rev (the PSS-10's four positively worded items;
#   they correlate +0.41..+0.47 with the other items) -> raw = 4 - x. QCAE 17 and 29 are stored as QCAE_n_revdone, and
#   QCAE item 2 is stored reversed under the name QCAE_31_A (identical to the deposit's own AE_PR_QCAE_2_REVdone) ->
#   raw = 5 - x. Restored, the three correlate -0.04..-0.20 with the other QCAE items, as negatively keyed items do.
# id: a row index (ResponseId and PROLIFIC_PID are not carried).
# Covariates: cov_age (years). The other demographics are numeric codes with no labels in the file; not carried.
# Not carried: dates, durations, timing pages, attention checks (SOD_control*, QCAE_control, E4N_control), the
#   free-text E4Nopen/feedback fields, an unlabelled multi-select (e4nElement), the NIH Toolbox social-relationship items (six single items from different
#   scales, three stored pre-reversed), momentary stress/mood (3 single items), the unlabelled policy-support and
#   politics sliders, and every derived score (totals, subscales, centred and squared terms, filters, groupings).
# Screens: no whole-row duplicates (0, pinned). PII: PROLIFIC_PID dropped.
# Item text: not shipped -- the deposit has codes only.
import io
import re
import sys
from pathlib import Path

import pandas as pd
import pyreadstat
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = "https://zenodo.org/api/records/24501126/files/SODDQ_anonymized.sav/content"
N_ROWS = 602
EXPECTED_DUP_ROWS = 0
COVS = {"age": "cov_age"}


def load(content):
    tmp = Path("/tmp") / "anon_2026_soddq.sav"
    tmp.write_bytes(content)
    d, _ = pyreadstat.read_sav(str(tmp))
    tmp.unlink()
    return d


def prep(d):
    for i in (4, 5, 7, 8):
        d[f"PSS_{i}"] = 4 - d.pop(f"PSS_{i}_rev")
    d["QCAE_2"] = 5 - d.pop("QCAE_31_A")
    for i in (17, 29):
        d[f"QCAE_{i}"] = 5 - d.pop(f"QCAE_{i}_revdone")
    d = d.rename(columns={f"LFPS_{i}": f"LPFS_{i}" for i in range(1, 13)})
    return d


def blocks(d):
    return {
        "anon_2026_soddq_item_pool": [c for c in d.columns if re.match(r"SOD_\d+_Qa", c)],
        "anon_2026_sods": [f"SODS_{i}" for i in range(1, 12)],
        "anon_2026_lpfs_bf": [f"LPFS_{i}" for i in range(1, 13)],
        "anon_2026_pss": [f"PSS_{i}" for i in range(1, 11)],
        "anon_2026_qcae": [f"QCAE_{i}" for i in range(1, 32)],
        "anon_2026_e4n": [f"E4N_{i}" for i in range(1, 13)],
    }


RANGES = {"anon_2026_soddq_item_pool": (1, 4), "anon_2026_sods": (0, 1), "anon_2026_lpfs_bf": (1, 4),
          "anon_2026_pss": (0, 4), "anon_2026_qcae": (1, 4), "anon_2026_e4n": (1, 7)}
N_ITEMS = {"anon_2026_soddq_item_pool": 91, "anon_2026_sods": 11, "anon_2026_lpfs_bf": 12, "anon_2026_pss": 10,
           "anon_2026_qcae": 31, "anon_2026_e4n": 12}
# every other column, by pattern, with the reason it is not shipped
NOT_CARRIED = [
    (r"^(StartDate|EndDate|RecordedDate|Progress|Finished|Durationin.*|DistributionChannel|UserLanguage|Accord|"
     r"ResponseId|PROLIFIC_PID|country|SC0|@.*|orderexcel|filter_\$|outlier_decision|.*_std.*|Sample|QCAEgroup)$",
     "survey administration / platform ids"),
    (r".*[Tt]iming.*", "page timing"),
    (r"^(SOD_control.*|QCAE_control|E4N_control|Score_control|catego\d|truefalse)$", "attention checks"),
    (r"^(E4Nopen|feedback|followup|race_7_TEXT|living_7_TEXT|e4nElement_13_TEXT)$", "free text"),
    (r"^e4nElement$", "unlabelled multi-select checklist"),
    (r"^(gender|sex|education|language|minority|race|latino|relationship|living|work|urban|VAR00001|age_.*)$",
     "unlabelled demographic codes / derived age groupings"),
    (r"^AdultToolbox_SocRel_.*$", "six single items from different NIH Toolbox scales, three pre-reversed"),
    (r"^momentary_.*$", "momentary single items and derived terms"),
    (r"^(policy_support_\d+|politics_\d+|Nproches_.*|Ncohabi)$", "unlabelled sliders / counts"),
    (r"^(Qa\d.*|Q\d_.*|SOD_(?!\d+_Qa).*|SODDQ_.*|SODS_total|LPFS_(self|interpers|total).*|PSS_total.*|StressMedSplit|"
     r"QCAE_(CE|AE).*|QCAE__AE_Pro|QCAEtotal|(AE|CE)_(EC|PR|PX|OS|PT)_QCAE.*|(CE|AE)_QCAE|Relatoolbox_total|"
     r"Ego_min_Alter|Cogn_min_Emo|Total_SOD|Rev_min_NonRev|AffectEgo_min_Alter|EEB|SOD_totalQ1Q4|stdSOD)$",
     "derived scores and subscale copies"),
]


def main():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    d = load(r.content)
    assert len(d) == N_ROWS, len(d)
    assert (d["Finished"] == 1).all() and (d["outlier_decision"] == 0).all()
    d = prep(d).copy()
    dups = int(d.drop(columns=["ResponseId", "PROLIFIC_PID", "StartDate", "EndDate", "RecordedDate"]).duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicate submissions", dups)
    d["id"] = range(1, len(d) + 1)
    for src, cov in COVS.items():
        d[cov] = d[src]
    covs = list(COVS.values())
    bl = blocks(d)
    items_all = [c for v in bl.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    used = set(items_all) | set(COVS) | {"id"} | set(covs)
    unbalanced = [c for c in d.columns if c not in used and not any(re.match(p, c) for p, _ in NOT_CARRIED)]
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    total = 0
    for name, items in bl.items():
        assert len(name) <= 40 and len(items) == N_ITEMS[name], (name, len(items))
        lo, hi = RANGES[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t = t.dropna(subset=["resp"])
        assert t["resp"].between(lo, hi).all(), (name, sorted(t.resp.unique()))
        assert (t["resp"] % 1 == 0).all(), (name, "non-integer resp")
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
        assert not fails, (name, fails)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
