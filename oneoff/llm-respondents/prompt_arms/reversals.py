"""Context reversals (whole form minus item alone), December next to the rerun.

A shift is the mean of the paired (same replicate) differences, per model, prompt arm,
item and option order. A cell has a fixed answer when every planned replicate (40, or 20
within one order) gave the same option. December was always asked in the printed order; its
printed and reversed subsets are the replicates that the rerun asks in that order, so each
rerun row stands next to December's value for the same profiles. Works on December alone.

Usage (from oneoff/llm-respondents/):
    python -m prompt_arms.reversals [--raw prompt_arms/raw/reruns]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from .design import DATA_DIR, N_REPLICATES, OUT_DIR, PROMPT_ARMS, Form, load_form, load_models
from .reruns import (
    DEEPSEEK,
    ITEMS,
    RERUN_RAW,
    REVERSAL_MODELS,
    USAGE_CSV,
    order_assignment,
    read_jsonl,
)
from .runner import export_irw_csvs

DECEMBER_CSV = DATA_DIR / "psychotools_conspiracist__prompt_arms_llm.csv"
RERUN_CSV_NAME = "psychotools_conspiracist__prompt_arms_reruns_llm.csv"
KEY = ["model", "arm", "item"]
EXPECTED = {"all": N_REPLICATES, "printed": N_REPLICATES // 2, "reversed": N_REPLICATES // 2}


def load_december(path: Path = DECEMBER_CSV) -> pd.DataFrame:
    """December's long rows. cov_option_order is NOT the order December used (always printed):
    it is the order the rerun gives the same (arm, replicate), so that the subsets match."""
    df = pd.read_csv(path, dtype={"id": str, "item": str})
    orders = order_assignment()
    return df.assign(cov_option_order=[orders[k] for k in zip(df["cov_prompt_arm"], df["cov_replicate"])])


def load_rerun(raw_dir: Path = RERUN_RAW, form: Form | None = None) -> pd.DataFrame | None:
    """Rerun records as IRW long rows on the original scale, with the option order of each."""
    files = sorted(raw_dir.glob("*__results.jsonl"))
    if not files:
        return None
    orders = {}
    for path in files:
        for r in read_jsonl(path):
            pid = f"{r['model_label']}__{r['prompt_arm']}__r{int(r['replicate']):02d}"
            orders[(pid, r["mode"])] = r["option_order"]
    long_df = export_irw_csvs(form or load_form(), load_models(), raw_dir=raw_dir, data_dir=raw_dir / "export")[0]
    long_df["cov_option_order"] = [orders[k] for k in zip(long_df["id"], long_df["cov_mode"])]
    return long_df


def reversal_table(long_df: pd.DataFrame, models, items) -> pd.DataFrame:
    df = long_df[long_df["cov_model_label"].isin(models) & long_df["item"].isin(items)]
    rows = []
    for (model, arm, item), cell in df.groupby(["cov_model_label", "cov_prompt_arm", "item"]):
        for order, expected in EXPECTED.items():
            sub = cell if order == "all" else cell[cell["cov_option_order"] == order]
            if sub.empty:
                continue
            resp = {
                mode: sub[sub["cov_mode"] == mode].set_index("cov_replicate")["resp"].astype(float)
                for mode in ("whole_form", "item_alone")
            }
            pairs = pd.concat(resp, axis=1).dropna()
            row = {"model": model, "arm": arm, "item": item, "order": order, "n_pairs": len(pairs)}
            for mode, short in (("whole_form", "wf"), ("item_alone", "ia")):
                v = resp[mode]
                fixed = len(v) == expected and v.notna().all() and v.nunique() == 1
                row[f"{short}_mean"] = pairs[mode].mean()
                row[f"{short}_fixed"] = int(v.iloc[0]) if fixed else pd.NA
            row["shift"] = (pairs["whole_form"] - pairs["item_alone"]).mean()
            rows.append(row)
    out = pd.DataFrame(rows)
    return out.astype({"wf_fixed": "Int64", "ia_fixed": "Int64"}) if rows else out


def with_december(dec: pd.DataFrame, new: pd.DataFrame) -> pd.DataFrame:
    """New rows (all / printed / reversed) beside December's same replicates."""
    on = [*KEY, "order"]
    old = dec.rename(columns={c: f"dec_{c}" for c in dec.columns if c not in on})
    return new.merge(old, on=on, how="left")


def fixed_counts(table: pd.DataFrame) -> pd.DataFrame:
    """Items with one fixed answer in all replicates, per model, prompt arm and order."""
    names = {
        "dec_ia_fixed": "dec_item_alone",
        "ia_fixed": "item_alone",
        "dec_wf_fixed": "dec_whole_form",
        "wf_fixed": "whole_form",
    }
    cols = [c for c in names if c in table]
    flags = table[cols].notna().rename(columns=names).assign(items=1)
    return flags.groupby([table["model"], table["arm"], table["order"]], sort=False).sum()


def deepseek_failures(december: pd.DataFrame, rerun: pd.DataFrame, raw_dir: Path) -> pd.DataFrame:
    """Per prompt arm: whole-form requests that failed or were cut off, December and rerun."""
    usage = pd.read_csv(USAGE_CSV)
    usage = usage[(usage["model_label"] == DEEPSEEK) & (usage["mode"] == "whole_form")].set_index("prompt_arm")
    records = read_jsonl(raw_dir / f"{DEEPSEEK}__results.jsonl")

    def unanswered(df: pd.DataFrame, arm: str) -> int:
        df = df[(df["cov_model_label"] == DEEPSEEK) & (df["cov_mode"] == "whole_form") & (df["cov_prompt_arm"] == arm)]
        return int(df["resp"].isna().groupby(df["id"]).all().sum())

    rows = []
    for arm in PROMPT_ARMS:
        recs = [r for r in records if r["prompt_arm"] == arm]
        rows.append(
            {
                "arm": arm,
                "forms_sent": len({r["custom_id"] for r in recs}),
                "dec_failed": int(usage.loc[arm, "n_errors"]),
                "failed": sum(r["error"] is not None for r in recs),
                "dec_no_answer": unanswered(december, arm),
                "no_answer": unanswered(rerun, arm),
                "cut_off": len({r["custom_id"] for r in recs if r.get("cut_off_tries")}),
            }
        )
    return pd.DataFrame(rows)


def _show(title: str, df: pd.DataFrame, index: bool = False) -> None:
    print(f"\n== {title}")
    signed = {c: (lambda x: f"{x:+.2f}") for c in df.columns if "shift" in c}
    print(df.to_string(index=index, formatters=signed, float_format=lambda x: f"{x:.2f}", na_rep="-"))


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Context reversals, December next to the rerun.")
    ap.add_argument("--raw", type=Path, default=RERUN_RAW, help="raw folder of the rerun")
    ap.add_argument("--data", type=Path, default=DATA_DIR, help="where the rerun's IRW long CSV goes")
    ap.add_argument("--out", type=Path, default=OUT_DIR, help="where the tables go")
    args = ap.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)

    december = load_december()
    dec = reversal_table(december, REVERSAL_MODELS, ITEMS)
    rerun = load_rerun(args.raw)
    if rerun is None:
        table = dec[dec["order"] == "all"]
        _show("December reversals (printed order)", table)
        _show("December: items with one fixed answer in all 40 replicates", fixed_counts(table), index=True)
        table.to_csv(args.out / "reversals_december.csv", index=False)
        return

    args.data.mkdir(parents=True, exist_ok=True)
    rerun.to_csv(args.data / RERUN_CSV_NAME, index=False)
    new = reversal_table(rerun, REVERSAL_MODELS, ITEMS)
    if not new.empty:
        table = with_december(dec, new)
        table.to_csv(args.out / "reruns_reversals.csv", index=False)
        print(
            "\nDecember was always asked in the printed order. Its dec_ values in a printed or "
            "reversed row are the same replicates as the rerun's, not a different order."
        )
        cols = [*KEY, "order", "n_pairs", "dec_shift", "shift", "wf_mean", "ia_mean",
                "dec_wf_fixed", "wf_fixed", "dec_ia_fixed", "ia_fixed"]
        for arm, sub in table.groupby("arm", sort=False):
            _show(f"reversals, {arm} prompt", sub[cols])
        _show("items with one fixed answer in all replicates of the row's order", fixed_counts(table), index=True)

    # DeepSeek: only the whole form was rerun, so its item-alone side is December's.
    seek = rerun[rerun["cov_model_label"] == DEEPSEEK]
    if not seek.empty:
        items = load_form().items
        alone = december[(december["cov_model_label"] == DEEPSEEK) & (december["cov_mode"] == "item_alone")]
        old = reversal_table(december, [DEEPSEEK], items)
        both = reversal_table(pd.concat([seek, alone]), [DEEPSEEK], items)
        # the two sources are both printed order, so keep one row per cell
        table = with_december(old, both[both["order"] == "all"])
        table.to_csv(args.out / "reruns_deepseek.csv", index=False)
        cols = [*KEY, "dec_n_pairs", "n_pairs", "dec_wf_mean", "wf_mean", "dec_shift", "shift", "wf_fixed"]
        _show("DeepSeek, whole form 4096 vs 1024 tokens (item alone from December)", table[cols])
        _show(
            "DeepSeek whole-form requests: failed, left without an answer, cut off at least once "
            "(December's log has no stop reason for failed tries)",
            deepseek_failures(december, rerun, args.raw),
        )


if __name__ == "__main__":
    main()
