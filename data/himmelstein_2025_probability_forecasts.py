"""Probability forecasts from the Forecasting Proficiency Test (Himmelstein et al. 2025,
PsyArXiv, 10.31234/osf.io/a7kdx_v8). irw#1266. Companion to
himmelstein_2025_quantile_forecasts.py (same people, same source).

Source: https://github.com/forecastingresearch/fpt, `data_forecasting/` (repository last
pushed 2025-08-28). Files, all read from one directory (--src):
  scores_probability with pre-set bins.csv   (processed_data)
  scores_binary probability.csv              (processed_data)
  Resolutions.csv                            (raw_data)
  Study 2 Wave 17 Final.csv                  (raw_data; only its header, for the bin ranges)
The repository lists no licence; redistribution is by the author's written permission
(M. Himmelstein, 2026-12-12).

Two tables. Both: id = subject_id (the same ids as the other himmelstein tables), resp = the
probability as typed, 0-100, wave = survey number (the source merges its screening survey,
wave 0, into wave 1), cov_superforecaster = 1 for source group "sup".

himmelstein_2025_bin_probability: 30 questions, each with the range of outcomes cut into five
  bins; the five probabilities had to total 100. item = question x bin (G1189_bin1 ..).
  Waves 1 and 7. The processed file divides by 100; resp is put back on the typed scale.
  itemcov_bin_range is the bin's label in the survey, itemcov_resolution the outcome on
  31 May 2024, itemcov_resolved = 1 for the bin the outcome fell in; item_family = question.
  The screening survey's G1920 bins share the same limits but put a value equal to a limit in
  the lower bin, not the upper one; the main surveys' labels are used.

himmelstein_2025_binary_probability: nine yes/no questions, five waves. Each shares its code
  with a quantile question but asks about a different, possibly related event (G1948 is
  firearm background checks; its yes/no question is about a mass shooting). Hence the
  "_binary" in the item names. itemcov_resolved = 1 if the event happened.
  Three questions asked about a date that moved from 1 May 2024 (waves 2, 4, 6) to 31 May
  2024 (wave 7): G1920, G1948, G2404. They are different events, with different outcomes for
  two of the three, so each is two items (_may01, _may31), tied by item_family. The only
  wording deposited for wave 1 is that of the combined wave 1 and 7 export, which says 31 May;
  the source scores wave 1 against the 1 May outcome, and that is followed here. The authors
  confirmed that wave 1 respondents saw 1 May (S. Ma Zhu, 2026-12-30). The source's code says
  four questions changed; the deposited wording shows three. S. Ma Zhu thinks the fourth was
  C1039 (rain in Phoenix) but could not check; the deposited wording gives 31 May for it in
  every wave, so it stays one item. Its outcome is the same for both dates.
  A tenth yes/no question (C1084) was asked, but the source drops it for want of an outcome
  and it is not in the processed file.

Not built: the probabilities over bins piped from a person's own quantile forecasts (waves 2,
4, 6; the bins differ by person) and the conditional forecasts.

    python3 data/himmelstein_2025_probability_forecasts.py --src <dir> -o <out dir>
"""
import argparse
import csv
import hashlib
import pathlib
import re
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from irw_validate import validate_frame  # noqa: E402

BINS = "scores_probability with pre-set bins.csv"
BINARY = "scores_binary probability.csv"
RESOLUTIONS = "Resolutions.csv"
WAVE17 = "Study 2 Wave 17 Final.csv"
MD5 = {
    BINS: "2ce2b337fc10fda41371e3db91f7c17e",
    BINARY: "bd2da5472e3d8f277027b790ea832db5",
    RESOLUTIONS: "c9519fefbf322f553100940be1498149",
    WAVE17: "08a283ae9ce60ef8d29ef23a13729345",
}
MOVED = ["G1920", "G1948", "G2404"]


def bin_ranges(path):
    """{(question, "1".."5"): label} from the survey export's question-text row."""
    csv.field_size_limit(10 ** 9)
    with open(path, newline="", encoding="utf-8") as f:
        r = csv.reader(f)
        head, text = next(r), next(r)
    found = {}
    for col, t in zip(head, text):
        m = re.fullmatch(r"([GMC]\d+)_p_(\d+)", col)
        if m:
            found.setdefault(m[1], []).append((int(m[2]), " ".join(t.rsplit(" - ", 1)[-1].split())))
    # The fifth bin is numbered 19 for some questions; order is what identifies a bin.
    assert len(found) == 30 and all(len(v) == 5 for v in found.values())
    return {(q, str(i)): lab for q, v in found.items() for i, (_, lab) in enumerate(sorted(v), 1)}


def holds(label, x):
    """Does outcome x satisfy a bin label?"""
    ops = {"Less than or equal to": lambda v: x <= v, "Less than": lambda v: x < v,
           "Greater than or equal to": lambda v: x >= v, "Greater than": lambda v: x > v}
    for part in label.split(" and "):
        m = re.fullmatch(r"(less than or equal to|less than|greater than or equal to|greater than)"
                         r" ([\d,.]+)", part.strip(), flags=re.I)
        assert m, label
        if not ops[m[1].capitalize()](float(m[2].replace(",", ""))):
            return False
    return True


def finish(df, table, out):
    assert df.resp.between(0, 100).all() and not df.duplicated(["id", "item", "wave"]).any()
    for c in [c for c in df if c.startswith("itemcov_")]:
        assert (df.groupby("item")[c].nunique() == 1).all(), c
    df = df.sort_values(["id", "wave", "item"]).reset_index(drop=True)
    rep = validate_frame(df, label=table, profile="upload")
    for f in rep.findings:
        print(f"  {f.severity}: {f.check}: {f.message}")
    assert rep.ok, "validator errors"
    df.to_csv(out / f"{table}.csv", index=False)
    print(f"{table}: rows={len(df)} ids={df.id.nunique()} items={df['item'].nunique()} "
          f"resp={df.resp.min()}-{df.resp.max()}")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--src", required=True)
    p.add_argument("-o", "--out-dir", required=True)
    a = p.parse_args()
    src, out = pathlib.Path(a.src), pathlib.Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for f, md5 in MD5.items():
        assert hashlib.md5((src / f).read_bytes()).hexdigest() == md5, f

    # Pre-set bins
    d = pd.read_csv(src / BINS)
    assert len(d) == 14322 and d.subject_id.nunique() == 1194 and set(d.wave) == {1, 7}
    ranges = bin_ranges(src / WAVE17)
    for q, g in d.groupby("item"):
        hit = [b for b in "12345" if holds(ranges[q, b], g.resolution_31May2024.iloc[0])]
        assert hit == [str(g.bin_number.iloc[0])], (q, hit)
    m = d.melt(id_vars=["subject_id", "item", "wave", "group", "resolution_31May2024",
                        "bin_number", "unit"],
               value_vars=list("12345"), var_name="bin", value_name="p")
    resp = (m.p * 100).round(6)
    assert (resp % 1 == 0).all()
    finish(pd.DataFrame({
        "id": m.subject_id,
        "item": m["item"] + "_bin" + m.bin,
        "resp": resp.astype(int),
        "wave": m.wave,
        "cov_superforecaster": (m.group == "sup").astype(int),
        "itemcov_bin_range": [ranges[k] for k in zip(m["item"], m.bin)],
        "itemcov_resolution": m.resolution_31May2024,
        "itemcov_unit": m.unit,
        "itemcov_resolved": (m.bin.astype(int) == m.bin_number).astype(int),
        "item_family": m["item"],
    }), "himmelstein_2025_bin_probability", out)

    # Yes/no questions
    b = pd.read_csv(src / BINARY)
    assert len(b) == 15054 and b.subject_id.nunique() == 1194 and b["item"].nunique() == 9
    r = pd.read_csv(src / RESOLUTIONS).set_index("item")
    late = b.wave == 7
    happened = b["item"].map(r.binary_resolution1).where(~late, b["item"].map(r.binary_resolution2))
    happened = happened.map(lambda v: {"TRUE": 1, "FALSE": 0}[str(v).upper()])
    # These outcomes reproduce the source's Brier scores.
    assert ((2 * (b.forecast / 100 - happened) ** 2 - b.bscore).abs() < 1e-9).all()
    moved = b["item"].isin(MOVED)
    suffix = late.map({True: "_may31", False: "_may01"}).where(moved, "")
    finish(pd.DataFrame({
        "id": b.subject_id,
        "item": b["item"] + "_binary" + suffix,
        "resp": b.forecast,
        "wave": b.wave,
        "cov_superforecaster": (b.group == "sup").astype(int),
        "itemcov_resolved": happened,
        "item_family": b["item"] + "_binary",
    }), "himmelstein_2025_binary_probability", out)


if __name__ == "__main__":
    main()
