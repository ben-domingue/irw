"""Price administering every published item-text table to Claude models.

    python3 cost_estimate/02_estimate.py      (from oneoff/llm-respondents/)

Prompt tokens and item counts per table come from the 132-table sample
(01_sample_tokens.py), extrapolated to every table by a ratio estimator within
size bands of Redivis row count. Output tokens per item come from the GCBS run
(prompt v2, direct): per request, divided by its 15 items. Opus's include its
adaptive thinking, the uncertain part; a low/high band halves and doubles it.
Writes cost_estimate/estimate.csv and prints the scenario table.
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
lst = pd.read_csv(HERE / "itemtext_listing.csv").dropna(subset=["numRows"])
s = pd.read_csv(HERE / "sample_tokens.csv")
use = pd.read_csv(HERE.parent / "data" / "psychotools_conspiracist__usage.csv")

BANDS = [0, 25, 50, 100, 250, 1000, np.inf]
lst["band"] = pd.cut(lst.numRows, BANDS)
s["band"] = pd.cut(s.numRows, BANDS)
ratio = s.groupby("band", observed=True).apply(lambda g: pd.Series({
    "tok_s": g.tok_sonnet.sum() / g.numRows.sum(), "tok_h": g.tok_haiku.sum() / g.numRows.sum(),
    "J": g.J.sum() / g.numRows.sum()}))
lst = lst.join(ratio, on="band")
lst["in_sonnet"] = lst.numRows * lst.tok_s          # Opus 5.5 counts the same as Sonnet 5.5
lst["in_haiku"] = lst.numRows * lst.tok_h
lst["items"] = (lst.numRows * lst.J).clip(lower=1)

# Measured on GCBS (15 items, 40 runs per model and arm).
u = use.set_index(["model_id", "arm"])
per_item_out = {m: u.loc[(m, "whole_form"), "output_tokens"] / 40 / 15 for m in u.index.levels[0]}
ia_out = {m: u.loc[(m, "item_alone"), "output_tokens"] / 40 / 15 for m in u.index.levels[0]}
ia_in_per_item = u.loc[("claude-sonnet-5-5", "item_alone"), "input_tokens"] / 40 / 15  # ~487 incl. header
PRICE = {"claude-haiku-4-5": (1, 5), "claude-sonnet-5-5": (2, 10), "claude-opus-5-5": (4, 20), "claude-fable-5-1": (10, 50)}
# Fable 5.1 was not run; assume Opus's tokens with thinking doubled (it always thinks, at higher default effort).
per_item_out["claude-fable-5-1"] = 2 * per_item_out["claude-opus-5-5"]


def cost(d: pd.DataFrame, model: str, reps: int, item_alone: bool = False, think_mult: float = 1.0) -> float:
    pin, pout = PRICE[model]
    tin = d.in_haiku if model == "claude-haiku-4-5" else d.in_sonnet
    out_rate = per_item_out[model] * (think_mult if model != "claude-haiku-4-5" else 1)
    usd = (tin * pin + d["items"] * out_rate * pout) / 1e6 * reps
    if item_alone:
        ia_in = d["items"] * ia_in_per_item * (0.8 if model == "claude-haiku-4-5" else 1)
        usd += (ia_in * pin + d["items"] * ia_out.get(model, per_item_out[model]) * think_mult * pout) / 1e6 * reps
    return float(usd.sum())


groups = {"ordinary (<=1,000 rows)": lst[lst.numRows <= 1000], "large (>1,000 rows)": lst[lst.numRows > 1000]}
scen = [
    ("Haiku 4.5 x 120 runs", [("claude-haiku-4-5", 120)], False),
    ("3 models x 40 runs (today's design, whole form)", [(m, 40) for m in ("claude-haiku-4-5", "claude-sonnet-5-5", "claude-opus-5-5")], False),
    ("3 models x 40 runs + item-alone arm", [(m, 40) for m in ("claude-haiku-4-5", "claude-sonnet-5-5", "claude-opus-5-5")], True),
    ("3 models x 100 runs", [(m, 100) for m in ("claude-haiku-4-5", "claude-sonnet-5-5", "claude-opus-5-5")], False),
    ("Fable 5.1 x 40 runs (rough)", [("claude-fable-5-1", 40)], False),
]
rows = []
for name, spec, ia in scen:
    for gname, d in groups.items():
        lo = sum(cost(d, m, r, ia, 0.5) for m, r in spec)
        mid = sum(cost(d, m, r, ia, 1.0) for m, r in spec)
        hi = sum(cost(d, m, r, ia, 2.0) for m, r in spec)
        rows.append({"scenario": name, "tables": gname, "n_tables": len(d),
                     "batch_low": lo / 2, "batch_mid": mid / 2, "batch_high": hi / 2, "direct_mid": mid})
est = pd.DataFrame(rows)
est.to_csv(HERE / "estimate.csv", index=False)
pd.set_option("display.width", 200)
print(f"{len(lst)} tables; est. items {lst['items'].sum():,.0f} (ordinary {groups['ordinary (<=1,000 rows)']['items'].sum():,.0f}); "
      f"prompt tokens per form: median {lst.in_sonnet.median():,.0f}")
print("output tokens per item (GCBS):", {k: round(v, 1) for k, v in per_item_out.items()})
print(est.round(0).to_string(index=False))
