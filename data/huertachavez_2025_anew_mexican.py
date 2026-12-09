"""Mexican Spanish adaptation of the Affective Norms for English Words (ANEW)
(Huerta-Chavez, Llamas-Alonso & Angulo-Chavira 2025, Behavior Research Methods,
10.3758/s13428-025-02703-5).

Source: OSF c8hb2, https://osf.io/c8hb2/, file `mexican_spanish_database.csv` (latin-1;
columns ID, Word, V, A, D, Age, Sex). The OSF node carries no licence; redistribution
under CC BY-NC 4.0 was granted by the corresponding author (A. Angulo-Chavira) on
2026-12-08, with citation of the paper and the OSF deposit.

1,028 Spanish words (adapted from the 1,034 ANEW words) rated by 761 people on the three
Self-Assessment Manikin scales; 67,734 rater-word rows, each rater saw a subset of words.

Stimulus-norms shape (irw#2983): id = the Spanish word (as spelled in the deposit, UTF-8),
item = the dimension (valence, arousal, dominance), resp = the rating on the published
1..9 ANEW scales, rater = the deposit's participant ID. One row per rater x word x dimension.

Response direction: resp is RECODED to match the published norms, at the author's request
(email 2026-12-08). The deposit stores 0..8 with valence and arousal reversed; the authors'
script (anew_data_analysis.R) recodes valence = 9 - V, arousal = 9 - A, dominance = D + 1,
and we apply the same recode, so 9 = pleasant, excited, in control. Averaging the recoded
rows reproduces ANEW_mexican_word_average.csv on the node exactly (asserted below when
--avg is given). All 761 raters are kept: the script's Age < 60 filter was a peer-review
check the authors did not adopt, and the posted averages use the full sample (author,
2026-12-08); 8 raters are 60+ (716 rows).

Rater covariates: cov_age (years, with decimals, as deposited), cov_sex (female/male).
Word-level metadata (English source word, ANEW item number, syllables, length,
frequency) is in `mexican_spanish_words.csv` on the node and is not carried.

    python3 data/huertachavez_2025_anew_mexican.py --src <mexican_spanish_database.csv> \
        [--avg <ANEW_mexican_word_average.csv>] -o <out dir>
"""
import argparse
import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from irw_validate import validate_frame  # noqa: E402

TABLE = "huertachavez_2025_anew_mexican"
DIMS = {"V": "valence", "A": "arousal", "D": "dominance"}
# deposit 0..8 -> published 1..9 (anew_data_analysis.R)
RECODE = {"valence": lambda v: 9 - v, "arousal": lambda v: 9 - v, "dominance": lambda v: v + 1}


def check_averages(df: pd.DataFrame, path: str) -> None:
    """Recoded means per word must equal the authors' posted averages (all raters)."""
    avg = pd.read_csv(path, encoding="utf-8").set_index("Word")
    m = df.pivot_table(index="id", columns="item", values="resp", aggfunc="mean")
    n = df[df.item == "valence"].groupby("id").size()
    assert set(m.index) == set(avg.index), "word sets differ"
    assert (n.reindex(avg.index) == avg.N).all(), "per-word N differs"
    gap = max((m[d].reindex(avg.index) - avg[c]).abs().max()
              for d, c in [("valence", "M_Val"), ("arousal", "M_Aro"), ("dominance", "M_Dom")])
    assert gap < 1e-9, f"recoded means differ from posted averages by {gap}"
    print(f"  posted averages reproduced: {len(avg)} words, max |diff| {gap:.1e}")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--src", required=True)
    p.add_argument("--avg", help="ANEW_mexican_word_average.csv, to check the recode")
    p.add_argument("-o", "--out-dir", required=True)
    a = p.parse_args()
    out = pathlib.Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    r = pd.read_csv(a.src, encoding="latin1", dtype=str, keep_default_na=False)
    assert list(r.columns) == ["ID", "Word", "V", "A", "D", "Age", "Sex"]
    assert len(r) == 67734 and r.ID.nunique() == 761 and r.Word.nunique() == 1028
    assert not r.duplicated(["ID", "Word"]).any()
    assert set(r.Sex) == {"Female", "Male"}
    assert (r.groupby("ID")[["Age", "Sex"]].nunique() == 1).all().all()

    long = r.melt(id_vars=["ID", "Word", "Age", "Sex"], value_vars=list(DIMS),
                  var_name="dim", value_name="v")
    resp = pd.to_numeric(long.v, errors="raise").astype("Int64")
    assert resp.between(0, 8).all()
    item = long.dim.map(DIMS)
    for d, f in RECODE.items():
        resp = resp.where(item != d, f(resp))
    assert resp.between(1, 9).all()
    df = pd.DataFrame({"id": long.Word, "item": item, "resp": resp,
                       "cov_age": pd.to_numeric(long.Age, errors="raise"),
                       "cov_sex": long.Sex.str.lower(), "rater": long.ID})
    df = df.sort_values(["id", "item", "rater"]).reset_index(drop=True)
    assert not df.duplicated(["id", "item", "rater"]).any()
    assert len(df) == 3 * len(r)

    if a.avg:
        check_averages(df, a.avg)

    rep = validate_frame(df, label=TABLE, profile="upload")
    for f in rep.findings:
        print(f"  {f.severity}: {f.check}: {f.message}")
    assert rep.ok, "validator errors"
    df.to_csv(out / f"{TABLE}.csv", index=False)
    print(f"{TABLE}: rows={len(df)} words={df.id.nunique()} raters={df.rater.nunique()} "
          f"dims={df.item.nunique()} resp={df.resp.min()}-{df.resp.max()}")


if __name__ == "__main__":
    main()
