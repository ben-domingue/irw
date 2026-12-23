"""Odour ratings of 480 molecules by 55 people (Keller & Vosshall 2016, BMC Neuroscience
17:55, "Olfactory perception of chemically diverse molecules", 10.1186/s12868-016-0287-2).

Source: the article's Additional file 1, `12868_2016_287_MOESM1_ESM.xlsx` ("Study data"),
from the publisher. The copy in the Pyrfume data archive (github.com/pyrfume/pyrfume-data,
`keller_2016/`) is byte-identical (sha256 below).
Licence: the article is CC BY 4.0, and its licence statement adds "The Creative Commons
Public Domain Dedication waiver (http://creativecommons.org/publicdomain/zero/1.0/) applies
to the data made available in this article, unless otherwise stated"; nothing in the article
or the file states otherwise, so the data are CC0 1.0. (The Pyrfume archive as a whole is
MIT; the publisher's file is the one used.) In scope by the 2026-12-22 ruling on irw#3564.

Design. Each of 55 people smelled 1,000 vials over ten visits: 480 molecules, each at two
dilutions in paraffin oil (which two of 1/10, 1/1,000, 1/100,000, 1/10,000,000 depends on
the molecule), plus a second vial of 20 molecules at both of their dilutions (40 repeat
vials). For each vial the person first said whether they could smell anything; if not, the
trial ended. If so, they said whether they knew what the smell was, then set 23 sliders
(0-100): familiarity, strength and pleasantness (slider starts at 50 and must be moved) and
20 descriptors (slider starts at 0 and need not be moved).

Stimulus-norms shape (datastandard.md "Rater data"; irw#2983; ruling on irw#3564):
  id    = the stimulus, molecule x dilution: cid<PubChem CID>_1e-<k> for a 10^-k dilution
          (960 stimuli). Dilution is part of the stimulus because it is a physical parameter
          of what was smelled, and the same molecule is rated differently at its two dilutions.
  item  = the judgement (25): detected, known, intensity, pleasantness, familiarity and the
          20 descriptors.
  rater = the participant, the file's "Subject # (this study)", 1-55.
  resp  = detected: 1 "I smell something", 0 "I can't smell anything" (every trial);
          known: 1 "I know what the odor is", 0 "I don't know what the odor is" (trials with
          detected = 1); the 23 sliders, 0-100 (trials with detected = 1).
  trial_replicate = 1 for the molecule's main vial, 2 for the vial the file labels
          "(replicate)"; trial_vial = the file's vial number, 1-1000. The two vials of a
          repeated stimulus share an id, so id + item + rater repeats for those 40 stimuli
          and trial_replicate (or trial_vial) tells the rows apart. The file does not record
          the order in which a person smelled the vials, so 2 does not mean "later".

Decisions.
  - A blank descriptor on a trial where something was smelled is resp 0: the slider started
    at 0 and was left there. The file has no 0 in any descriptor column (the smallest value
    is 1), so blank is how it stores an unmoved slider.
  - A trial where nothing was smelled has a `detected` row (0) and no other rows: the other
    24 questions were not asked. The paper's stimulus means count such a trial as intensity 0
    (this reproduces its water intensity of 14.44; checked below); a user who wants that
    convention can fill it in from `detected`.
  - Covariates of the stimulus: cov_stim_cid, cov_stim_name (the file's "Odor", without the
    "(replicate)" tag), cov_stim_log10_dilution (-1, -3, -5, -7). Covariates of the rater:
    cov_age (years), cov_gender. Race and ethnicity are in the file and are not carried
    (55 people tested at one clinic). Also not carried: the free-text answers ("THE ODOR
    IS:"), the DREAM-challenge subject number, C.A.S. and catalogue numbers.
  - Two molecules have their C.A.S. number where the CID should be. Their CIDs are filled in
    from PubChem, as the Pyrfume archive does: isobutyl acetate -> 8038 (the file's
    "109-19-0" is not a valid C.A.S. number; isobutyl acetate is 110-19-0) and
    6,10-dimethyl-5,9-undecadien-2-one, C.A.S. 3796-70-1 -> 1549778 (geranylacetone).

    python3 data/keller_2016_odor_ratings.py [--src <12868_2016_287_MOESM1_ESM.xlsx>] -o <out dir>
"""
import argparse
import hashlib
import io
import pathlib
import sys

import numpy as np
import pandas as pd
import requests

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from irw_validate import validate_frame  # noqa: E402

TABLE = "keller_2016_odor_ratings"
URL = ("https://static-content.springer.com/esm/art%3A10.1186%2Fs12868-016-0287-2/"
       "MediaObjects/12868_2016_287_MOESM1_ESM.xlsx")
SHA256 = "efcb1b07558431c869c5578abcd3fa1e4405a38cc68a8b1c1621594c673d9f62"

SUBJ, VIAL, CAN, KNOW = "Subject # (this study)", "VIAL #", "CAN OR CAN'T SMELL", "KNOW OR DON'T KNOW THE SMELL"
SLIDERS = {
    "HOW STRONG IS THE SMELL?": "intensity", "HOW PLEASANT IS THE SMELL?": "pleasantness",
    "HOW FAMILIAR IS THE SMELL?": "familiarity",
    "EDIBLE": "edible", "BAKERY": "bakery", "SWEET": "sweet", "FRUIT": "fruit", "FISH": "fish",
    "GARLIC": "garlic", "SPICES": "spices", "COLD": "cold", "SOUR": "sour", "BURNT": "burnt",
    "ACID": "acid", "WARM": "warm", "MUSKY": "musky", "SWEATY": "sweaty",
    "AMMONIA/URINOUS": "ammonia_urinous", "DECAYED": "decayed", "WOOD": "wood", "GRASS": "grass",
    "FLOWER": "flower", "CHEMICAL": "chemical",
}
RATINGS = list(SLIDERS.values())[:3]
DESCRIPTORS = list(SLIDERS.values())[3:]
DILUTION = {"1/10": -1, "1/1,000": -3, "1/100,000": -5, "1/10,000,000": -7}
# the file repeats the C.A.S. number in the CID column for these two; CIDs from PubChem
CID_FIX = {"109-19-0": ("isobutyl acetate", 8038), "3796-70-1": ("6,10-Dimethyl-5,9-undecadien-2-one", 1549778)}
ITEM_ORDER = ["detected", "known"] + RATINGS + DESCRIPTORS


def read_source(src: str | None) -> pd.DataFrame:
    if src:
        raw = pathlib.Path(src).read_bytes()
    else:
        r = requests.get(URL, timeout=600, headers={"User-Agent": "irw-pipeline/1.0"})
        r.raise_for_status()
        raw = r.content
    assert hashlib.sha256(raw).hexdigest() == SHA256, "source file differs from the one this script was written for"
    d = pd.read_excel(io.BytesIO(raw), skiprows=2)
    d.columns = [str(c).split("\n")[0].strip() for c in d.columns]
    return d


def check_against_paper(d: pd.DataFrame) -> None:
    """Numbers the article states, recomputed from the file."""
    people = d.drop_duplicates(SUBJ)
    assert (people.Gender == "F").sum() == 33 and people.Age.median() == 35
    assert people.Race.value_counts().to_dict() == {
        "Black": 25, "White": 17, "unknown": 6, "Asian": 5, "American Indian/Pacific Islander": 2}
    assert (people.Ethnicity == "Hispanic").sum() == 12
    smelled = d[CAN] == "I smell something"
    assert smelled.sum() == 41289                                   # N in Figs 2a, 7a
    assert round((d.loc[smelled, KNOW] == "I don't know what the odor is").mean(), 2) == 0.70
    assert (d.drop_duplicates(VIAL)["Odor dilution"] == "1/1,000").sum() == 437
    i0 = d["HOW STRONG IS THE SMELL?"].fillna(0)                    # the paper's convention
    assert round(i0[d.Odor == "Water"].mean(), 2) == 14.45          # "14.44" in the paper
    assert (i0.groupby(d[VIAL]).mean() > 14.44).sum() == 778        # stimuli stronger than water
    top = i0[d["Odor dilution"] == "1/1,000"].groupby(d.Odor).mean().sort_values().index[-5:][::-1]
    assert list(top) == ["Methyl thiobutyrate", "2-Methoxy-3-methylpyrazine", "2,5-Dihydroxy-1,4-dithiane",
                         "butyric acid", "Diethyl disulfide"], list(top)
    fish = d.FISH.notna().groupby(d[SUBJ]).sum()
    assert (fish == 0).sum() == 3 and fish.max() == 505
    chem = d.CHEMICAL.notna().groupby(d[SUBJ]).sum()
    assert chem.min() == 80 and chem.max() == 798
    print("  paper checks pass: 55 people (33 F, median age 35), 41,289 smelled trials, 70% unknown, "
          "water intensity 14.45, 778 stimuli above water, five most intense at 1/1,000")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--src", help="local copy of the Additional file 1 xlsx (default: fetch from the publisher)")
    p.add_argument("-o", "--out-dir", required=True)
    a = p.parse_args()
    out = pathlib.Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    d = read_source(a.src)
    assert d.shape == (55000, 38), d.shape
    assert d[SUBJ].nunique() == 55 and d[VIAL].nunique() == 1000
    assert not d.duplicated([SUBJ, VIAL]).any()
    assert d.CID.nunique() == 480 and d.CID.notna().all()
    assert set(d["Odor dilution"]) == set(DILUTION)
    assert set(d[CAN]) == {"I smell something", "I can't smell anything"}
    assert (d.groupby(SUBJ)[["Age", "Gender"]].nunique() == 1).all().all()
    assert set(d.Gender) == {"F", "M"} and d.Age.between(18, 50).all()
    check_against_paper(d)

    smelled = d[CAN] == "I smell something"
    assert set(d.loc[smelled, KNOW]) == {"I know what the odor is", "I don't know what the odor is"}
    assert d.loc[~smelled, KNOW].isna().all()
    cols = list(SLIDERS)
    assert d.loc[~smelled, cols].isna().all().all()                 # nothing asked when nothing was smelled
    assert d.loc[smelled, cols[:3]].notna().all().all()             # the three required sliders
    v = d[cols].stack().dropna()
    assert (v % 1 == 0).all() and v.between(0, 100).all()
    assert d[cols[3:]].min().min() == 1                             # blank, never 0, is the unmoved slider

    rep_tag = d.Odor.str.endswith(" (replicate)")
    name = d.Odor.str.replace(" (replicate)", "", regex=False)
    k = d["Odor dilution"].map(DILUTION)
    bad = pd.to_numeric(d.CID, errors="coerce").isna()
    assert set(d.CID[bad]) == set(CID_FIX) and (d.CID[bad] == d["C.A.S."][bad]).all()
    for cas, (odor, fix) in CID_FIX.items():
        assert set(name[d.CID == cas]) == {odor} and not (d.CID == fix).any()
    cid = d.CID.replace({cas: fix for cas, (_, fix) in CID_FIX.items()}).astype(int)
    base = pd.DataFrame({
        "id": "cid" + cid.astype(str) + "_1e" + k.astype(str),
        "trial_replicate": np.where(rep_tag, 2, 1),
        "trial_vial": d[VIAL].astype(int),
        "cov_stim_cid": cid,
        "cov_stim_name": name,
        "cov_stim_log10_dilution": k,
        "cov_age": d.Age.astype(int),
        "cov_gender": d.Gender.map({"F": "female", "M": "male"}),
        "rater": d[SUBJ].astype(int),
    })
    # one stimulus = one molecule at one dilution; each vial is one stimulus; 40 stimuli have two vials
    vials = base.drop_duplicates("trial_vial")
    assert len(vials) == 1000 and vials.id.nunique() == 960
    assert (vials.groupby("id").cov_stim_name.nunique() == 1).all()
    assert (vials.groupby("cov_stim_cid").cov_stim_name.nunique() == 1).all()
    assert (vials.groupby("cov_stim_cid").id.nunique() == 2).all()
    per_id = vials.groupby("id").trial_replicate.agg(["size", "max"])
    assert (per_id["size"] == per_id["max"]).all() and (per_id["size"] == 2).sum() == 40
    assert vials[vials.trial_replicate == 2].cov_stim_cid.nunique() == 20

    parts = [base.assign(item="detected", resp=smelled.astype(int))]
    sm = base[smelled]
    parts.append(sm.assign(item="known", resp=(d.loc[smelled, KNOW] == "I know what the odor is").astype(int)))
    for col, item in SLIDERS.items():
        parts.append(sm.assign(item=item, resp=d.loc[smelled, col].fillna(0).astype(int)))
    df = pd.concat(parts, ignore_index=True)
    df["item"] = pd.Categorical(df["item"], ITEM_ORDER, ordered=True)
    df = df.sort_values(["cov_stim_cid", "cov_stim_log10_dilution", "trial_replicate", "rater", "item"])
    df["item"] = df["item"].astype(str)
    df = df[["id", "item", "resp", "trial_replicate", "trial_vial", "cov_age", "cov_gender", "cov_stim_cid",
             "cov_stim_name", "cov_stim_log10_dilution", "rater"]].reset_index(drop=True)

    assert len(df) == 55000 + 24 * 41289 == 1045936
    assert not df.duplicated(["id", "item", "rater", "trial_replicate"]).any()
    assert df.resp.notna().all() and df.resp.between(0, 100).all()
    assert set(df.resp[df.item.isin(["detected", "known"])]) == {0, 1}
    assert df.id.nunique() == 960 and df.rater.nunique() == 55 and df.item.nunique() == 25

    rep = validate_frame(df, label=TABLE, profile="upload")
    for f in rep.findings:
        print(f"  {f.severity}: {f.check}: {f.message}")
    assert rep.ok, "validator errors"
    df.to_csv(out / f"{TABLE}.csv", index=False)
    print(f"{TABLE}: rows={len(df)} stimuli={df.id.nunique()} molecules={df.cov_stim_cid.nunique()} "
          f"raters={df.rater.nunique()} items={df.item.nunique()} resp={df.resp.min()}-{df.resp.max()}")


if __name__ == "__main__":
    main()
