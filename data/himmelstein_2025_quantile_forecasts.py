"""Quantile forecasts from the Forecasting Proficiency Test (Himmelstein et al. 2025,
PsyArXiv, 10.31234/osf.io/a7kdx_v8). irw#1266.

Source: https://github.com/forecastingresearch/fpt, file
`data_forecasting/processed_data/scores_quantile.csv` (md5 88b8870a7f028493384da67ac3c7bb88,
repository last pushed 2025-08-28), one row per person x question x wave. Codebook:
`data_forecasting/codebook.md`. The repository lists no licence; redistribution is by the
author's written permission (M. Himmelstein, 2026-12-12).

1,194 people (1,147 recruited online who completed all waves, 47 superforecasters) forecast
36 questions that resolved on 31 May 2024. For each question they typed the 5%, 25%, 50%, 75%
and 95% quantiles of their forecast, in the question's own unit.

  id              subject_id, the same ids as the released himmelstein-*-2025 tables
  item            question x quantile, e.g. G1189_q50 (180 items)
  resp            the quantile as typed (source columns 1-5)
  wave            survey 1, 2, 4, 6 or 7. The source merges its screening survey (wave 0)
                  into wave 1. The six form X questions were asked at waves 2, 4 and 6;
                  every other question was asked once per person, the wave depending on
                  the person's form order.
  cov_superforecaster   1 = source group "sup", 0 = "reg"
  itemcov_quantile      0.05, 0.25, 0.5, 0.75, 0.95
  itemcov_resolution    the outcome on 31 May 2024
  itemcov_unit          the question's unit
  item_family           the question

Nothing is dropped, trimmed or reordered: 13.6% of forecasts have a quantile lower than the
one before it, and some values are implausibly large. The source's accuracy scores are not
carried; they can be recomputed from resp and itemcov_resolution (checked below).

    python3 data/himmelstein_2025_quantile_forecasts.py --src <scores_quantile.csv> -o <out dir>
"""
import argparse
import hashlib
import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from irw_validate import validate_frame  # noqa: E402

TABLE = "himmelstein_2025_quantile_forecasts"
MD5 = "88b8870a7f028493384da67ac3c7bb88"
QUANTILES = {"1": 0.05, "2": 0.25, "3": 0.5, "4": 0.75, "5": 0.95}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--src", required=True)
    p.add_argument("-o", "--out-dir", required=True)
    a = p.parse_args()
    out = pathlib.Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    assert hashlib.md5(pathlib.Path(a.src).read_bytes()).hexdigest() == MD5
    d = pd.read_csv(a.src)
    assert len(d) == 57306 and d.subject_id.nunique() == 1194 and d.item.nunique() == 36
    assert not d.duplicated(["subject_id", "item", "wave"]).any()
    assert set(d.group) == {"reg", "sup"}

    # Columns 1-5 are the quantiles the codebook says: the source's own S-scores follow.
    for col, q in QUANTILES.items():
        miss = d.resolution_31May2024 - d[col]
        score = (q * miss).where(miss > 0, (q - 1) * miss)
        assert ((score - d[str(q)]).abs() <= 1e-6 * score.abs().clip(lower=1)).all(), q

    df = d.melt(id_vars=["subject_id", "item", "wave", "group", "resolution_31May2024", "unit"],
                value_vars=list(QUANTILES), var_name="col", value_name="resp")
    quantile = df.col.map(QUANTILES)
    df = pd.DataFrame({
        "id": df.subject_id,
        "item": df["item"] + "_q" + (quantile * 100).round().astype(int).astype(str).str.zfill(2),
        "resp": df.resp,
        "wave": df.wave,
        "cov_superforecaster": (df.group == "sup").astype(int),
        "itemcov_quantile": quantile,
        "itemcov_resolution": df.resolution_31May2024,
        "itemcov_unit": df.unit,
        "item_family": df["item"],
    })
    assert len(df) == 57306 * 5 and df["item"].nunique() == 180 and df.resp.notna().all()
    assert not df.duplicated(["id", "item", "wave"]).any()
    assert (df.groupby("item")[["itemcov_resolution", "itemcov_unit"]].nunique() == 1).all().all()
    df = df.sort_values(["id", "wave", "item"]).reset_index(drop=True)

    rep = validate_frame(df, label=TABLE, profile="upload")
    for f in rep.findings:
        print(f"  {f.severity}: {f.check}: {f.message}")
    assert rep.ok, "validator errors"
    df.to_csv(out / f"{TABLE}.csv", index=False)
    print(f"{TABLE}: rows={len(df)} ids={df.id.nunique()} items={df['item'].nunique()} "
          f"resp={df.resp.min()}-{df.resp.max()}")


if __name__ == "__main__":
    main()
