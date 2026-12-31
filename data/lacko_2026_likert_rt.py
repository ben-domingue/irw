#!/usr/bin/env python3
# Source: https://doi.org/10.5281/zenodo.25256746 (D1_data.xlsx - D6_data.xlsx), data for
#   Lacko, Prosek & Kubelkova (2026), "Six datasets of Likert-type responses and
#   response times across diverse psychological domains", PsyArXiv hupw6.
# Licence: CC BY 4.0 (Zenodo record).
#
# Six unrelated samples, one table per instrument per sample. Ids carry the study
#   prefix (D3_0001), link the tables of one study and mean nothing across studies.
#   D1 Czech students, laboratory or online: BRS, ALSS
#   D2 Czech young adults, laboratory: three BFI-2 conscientiousness items
#   D3 Czech quota sample, two waves about three months apart: ten instruments
#   D4 Czech convenience sample: BFI-2-S, PID5BF+M
#   D5 Slovak quota sample: Cognitive Flexibility Scale
#   D6 Slovak convenience sample: CFS and three intergroup scales
#
# resp: the original category. Nothing is reverse-scored; the deposit's codebooks
#   give the keys (sheet Items). In D1 and D2 the middle category, 4, is labelled "Nevim"
#   (I don't know). The authors score it as the midpoint and it is kept.
# rt: seconds. The depositors blanked times outside 1-60 s. In D1, D2 and D4-D6 the
#   response stays and only rt is empty; in D3 they removed the whole record. On
#   multiple-item pages (D3, and the "multiple" format in D1) rt is the interval
#   between successive final clicks, and the first one runs from page load.
# Copied records (D4): six participants repeat a neighbouring one on every answer and
#   every response time, to the millisecond (66 of 66 items in five cases, 20 of 20 in
#   one). They are copies of one session and are dropped (COPIES), keeping the record
#   with the fuller age and gender. The paper counts them, so its D4 sample is 168.
# Rows with no response are dropped, including the few that have only an rt.
#
# Item text: not shipped. The codebooks have the wording (sheet Wording; for PID5BF+M
#   only item descriptions), but it belongs to named scales with no grant found. See the
#   lacko_2026 rows of itemtext/instrument_rights_register.csv.
#
# wave (D3): 1 = t1, 2 = t2.
# trial_condition, trial_block (D1, D2): everyone was scheduled for both conditions
#   in random order. trial_condition is the item format in D1 (single or multiple
#   items per page) and the instruction in D2 (honest, or socially_desirable =
#   present yourself as a job applicant). trial_block is 1 for the condition done
#   first, from the source's first_condition. The three instruments therefore have
#   two rows per person and item. There is no `treat`: conditions vary within person.
# ALSS item alss_06 was left out of the single-item format by mistake (paper, Methods).
# cov_administration (D1): laboratory or online; not randomly assigned as far as the
#   deposit says. cov_education (D1) was recorded for the laboratory arm only.
#
# Usage: python3 data/lacko_2026_likert_rt.py [folder with the .xlsx files]
#   Without a folder the files are downloaded; Zenodo throttles, so it retries.

import io
import sys
import time
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
URL = "https://zenodo.org/api/records/25256746/files/{}/content"

# (study, scale) -> (table, items, top category)
TABLES = {
    ("D1", "BRS"): ("lacko_2026_d1_brs", 8, 7),
    ("D1", "ALSS"): ("lacko_2026_d1_alss", 8, 7),
    ("D2", "BFI_XS_C"): ("lacko_2026_d2_bfi2_conscientiousness", 3, 7),
    ("D3", "NPS"): ("lacko_2026_d3_new_prejudice", 24, 7),
    ("D3", "MRS"): ("lacko_2026_d3_modern_racism", 7, 7),
    ("D3", "BFI_S"): ("lacko_2026_d3_bfi2s", 30, 7),
    ("D3", "DD"): ("lacko_2026_d3_dirty_dozen", 12, 7),
    ("D3", "LS"): ("lacko_2026_d3_swls", 5, 7),
    ("D3", "COH"): ("lacko_2026_d3_social_cohesion", 5, 5),
    ("D3", "WB"): ("lacko_2026_d3_swemwbs", 7, 5),
    ("D3", "MCSDS"): ("lacko_2026_d3_mcsds", 13, 7),
    ("D3", "SDO"): ("lacko_2026_d3_sdo", 8, 7),
    ("D3", "RWA"): ("lacko_2026_d3_rwa", 15, 7),
    ("D4", "BFI_S"): ("lacko_2026_d4_bfi2s", 30, 5),
    ("D4", "PID"): ("lacko_2026_d4_pid5bfm", 36, 4),
    ("D5", "CFS"): ("lacko_2026_d5_cfs", 12, 6),
    ("D6", "CFS"): ("lacko_2026_d6_cfs", 12, 6),
    ("D6", "CDS"): ("lacko_2026_d6_cds", 6, 5),
    ("D6", "TOL"): ("lacko_2026_d6_tolerance", 9, 7),
    ("D6", "ATRS"): ("lacko_2026_d6_atrs", 6, 7),
}
# Participants, and valid response-time pairs, from the paper and codebooks.
PEOPLE = {"D1": 267, "D2": 114, "D3": 2399, "D4": 168, "D5": 436, "D6": 315}
# D4 record dropped -> the record it copies
COPIES = {"D4_0011": "D4_0010", "D4_0031": "D4_0030", "D4_0032": "D4_0030",
          "D4_0037": "D4_0036", "D4_0073": "D4_0072", "D4_0122": "D4_0123"}
PAIRS = 283150
RESPONSES = 283442


def read(study, folder):
    name = f"{study}_data.xlsx"
    if folder:
        src = Path(folder) / name
    else:
        for attempt in range(8):
            r = requests.get(URL.format(name), timeout=120)
            if r.status_code != 429:
                break
            time.sleep(60)
        r.raise_for_status()
        src = io.BytesIO(r.content)
    b = pd.read_excel(src, sheet_name=["Participants", "Responses"])
    return b["Participants"], b["Responses"]


def main() -> None:
    folder = sys.argv[1] if len(sys.argv) > 1 else None
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pairs = responses = 0
    seen = set()
    for study, n in PEOPLE.items():
        p, r = read(study, folder)
        assert len(p) == n and p["participant_id"].is_unique
        assert not r.duplicated(["participant_id", "occasion", "item_id"]).any()
        assert r["participant_id"].isin(p["participant_id"]).all()
        covs = {c: f"cov_{c}" for c in ("age", "gender", "education", "administration") if c in p}
        first = p.set_index("participant_id").get("first_condition")
        d = r.merge(p[["participant_id", *covs]], on="participant_id", validate="m:1")
        d = d.rename(columns={"participant_id": "id", "item_id": "item", "response": "resp",
                              "rt_s": "rt", **covs})
        design = []
        if study == "D3":
            d["wave"] = d["occasion"].map({"t1": 1, "t2": 2})
            design = ["wave"]
        elif first is not None:
            d["trial_condition"] = d["occasion"]
            d["trial_block"] = (d["occasion"] != d["id"].map(first)).astype(int) + 1
            design = ["trial_condition", "trial_block"]
        pairs += int((d["resp"].notna() & d["rt"].notna()).sum())
        d = d[d["resp"].notna()].copy()
        responses += len(d)
        assert (d["resp"] % 1 == 0).all() and d["rt"].dropna().between(1, 60).all()
        d["resp"] = d["resp"].astype(int)
        if study == "D4":
            v = {i: g.set_index("item")[["resp", "rt"]].sort_index() for i, g in d.groupby("id")}
            assert all(v[a].equals(v[b]) for a, b in COPIES.items())
            d = d[~d["id"].isin(COPIES)]
        for scale, t in d.groupby("scale", sort=False):
            name, k, top = TABLES[(study, scale)]
            seen.add(name)
            assert t["item"].nunique() == k and t["resp"].min() == 1 and t["resp"].max() == top
            cols = ["id", "item", "resp"] + [c for c in design if c == "wave"] + ["rt"]
            cols += [c for c in design if c != "wave"] + list(covs.values())
            t = t[cols].sort_values(["id"] + design[-1:] + ["item"])
            report = irw_validate.validate_frame(t, label=name, profile="upload")
            for f in report.warnings:
                print(f"    [validate warn] {name} {f.check}: {f.message[:200]}")
            assert report.conforms and not report.errors, [(f.check, f.message) for f in report.errors]
            t.to_csv(OUT_DIR / f"{name}.csv", index=False)
            print(f"{name}: rows={len(t)} ids={t['id'].nunique()} items={k} "
                  f"resp=1-{top} rt_missing={t['rt'].isna().sum()}")
    assert len(seen) == len(TABLES) and (pairs, responses) == (PAIRS, RESPONSES), (pairs, responses)


if __name__ == "__main__":
    main()
