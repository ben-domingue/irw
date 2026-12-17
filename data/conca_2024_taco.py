"""TACO: a Turkish database for abstract concepts (Conca et al. 2024), rater-level ratings.

Source: OSF qnyjf, https://osf.io/qnyjf/, file `Raw_data.xlsx` (sheet `data`; Word_TU,
Dimension, list, P1..P14). The node carries no licence. F. Conca granted reformatting and
resharing by email on 2026-12-13, on terms restricting use to non-commercial purposes.

Stimulus-norms shape (irw#2983): id = the Turkish word as deposited, item = the rated
dimension, resp = the rating as deposited (1..7; valence and arousal 1..9), rater = the
person. One row per rater x word x dimension; blank cells are dropped.

Rater: P1..P14 are column positions, not people. The readme says P1 merges different
subjects across lists, "the same apply to all the other columns and variables", so rater is
<dimension>_L<list>_P<n>. Whether anyone rated more than one dimension is not recoverable.

item spells the deposit's "imgeability" as imageability and uses "_" for spaces.
With --means, per-word means are checked against TACO_dataset.xlsx.

    python3 data/conca_2024_taco.py --src <Raw_data.xlsx> [--means <TACO_dataset.xlsx>] -o <out dir>
"""
import argparse
import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from irw_validate import validate_frame  # noqa: E402

TABLE = "conca_2024_taco"
P = [f"P{i}" for i in range(1, 15)]
MEANS = {"AoA": "AoA", "familiarity": "FAM", "imageability": "IMG", "arousal": "Arousal",
         "valence": "Valence", "mental_state": "Mental State", "political": "Political",
         "quantity": "Quantity", "space": "Space", "social": "Social",
         "theoretical": "Theoretical"}


def check_means(df, path):
    pub = pd.read_excel(path, sheet_name="dataset", keep_default_na=False).set_index("TU words")
    print("  words only in raw / only in means:", sorted(set(df.id) - set(pub.index)),
          sorted(set(pub.index) - set(df.id)))
    m = df.pivot_table(index="id", columns="item", values="resp", aggfunc="mean")
    for d, c in MEANS.items():
        gap = (m[d] - pd.to_numeric(pub[c + "_MEAN"], errors="coerce").reindex(m.index)).abs()
        print(f"  {d}: max |diff| {gap.max():.2g}; words off by >1e-6: {(gap > 1e-6).sum()}",
              gap[gap > 1e-6].round(3).to_dict() if 0 < (gap > 1e-6).sum() < 12 else "")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--src", required=True)
    p.add_argument("--means")
    p.add_argument("-o", "--out-dir", required=True)
    a = p.parse_args()
    r = pd.read_excel(a.src, sheet_name="data", keep_default_na=False, na_values=[""])
    assert list(r.columns) == ["Word_TU", "Dimension", "list"] + P and len(r) == 5533
    assert r.Word_TU.notna().all() and not r.duplicated(["Word_TU", "Dimension"]).any()
    r["item"] = r.Dimension.replace({"imgeability": "imageability"}).str.replace(" ", "_")
    assert set(r["item"]) == set(MEANS)

    x = r.melt(["Word_TU", "item", "list"], P, "p", "resp").dropna(subset=["resp"])
    assert (x.resp % 1 == 0).all()
    df = pd.DataFrame({"id": x.Word_TU, "item": x["item"], "resp": x.resp.astype(int),
                       "rater": x["item"] + "_L" + x.list.astype(str) + "_" + x.p})
    top = df["item"].map(lambda d: 9 if d in ("valence", "arousal") else 7)
    assert ((df.resp >= 1) & (df.resp <= top)).all()
    assert not df.duplicated(["id", "item", "rater"]).any()
    df = df.sort_values(["id", "item", "rater"]).reset_index(drop=True)
    if a.means:
        check_means(df, a.means)

    rep = validate_frame(df, label=TABLE, profile="upload")
    for f in rep.findings:
        print(f"  {f.severity}: {f.check}: {f.message}")
    assert rep.ok, "validator errors"
    out = pathlib.Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / f"{TABLE}.csv", index=False)
    print(f"{TABLE}: rows={len(df)} words={df.id.nunique()} raters={df.rater.nunique()} "
          f"dims={df['item'].nunique()}")


if __name__ == "__main__":
    main()
