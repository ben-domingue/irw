"""Exact prompt token counts for a stratified sample of item-text tables.

    python3 cost_estimate/01_sample_tokens.py      (from oneoff/llm-respondents/)

Reads cost_estimate/itemtext_listing.csv (every published item-text table with
its Redivis row and byte counts, from the shard listings). Samples tables
across the size distribution, renders the whole-form prompt with the template's
own code, and counts input tokens with the free count_tokens endpoint (one
Sonnet-family count and one Haiku count per table). Multi-section forms are
rendered as one form with every distinct instructions/section_prompt in front,
which is close enough for pricing. Writes cost_estimate/sample_tokens.csv.
"""
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
warnings.filterwarnings("ignore")

import irw
import numpy as np
import pandas as pd

from llmresp import administer
from llmresp.forms import SYSTEM_PROMPT, Form, _clean, render_whole_form

HERE = Path(__file__).resolve().parent
lst = pd.read_csv(HERE / "itemtext_listing.csv").dropna(subset=["numRows"])
rng = np.random.default_rng(20260930)
small = lst[lst.numRows <= 1000]
# 20 per decile of row count among ordinary tables, plus 12 from the 1,000-5,000 band.
small = small.assign(dec=pd.qcut(small.numRows.rank(method="first"), 6, labels=False))
pick = pd.concat([g.sample(20, random_state=int(rng.integers(1e9))) for _, g in small.groupby("dec")] +
                 [lst[(lst.numRows > 1000) & (lst.numRows <= 5000)].sample(12, random_state=1)])

irw.use_version(485, quiet=True)
try:
    irw.utils.redivis.item_text.disable_itemtext_disclaimer()
except Exception:
    pass
cl = administer.client()
out = []
for r in pick.itertuples():
    rec = {"table": r.table, "numRows": r.numRows, "numBytes": r.numBytes}
    try:
        it = irw.itemtext(r.table)
        if isinstance(it, str):
            raise ValueError("no item text")
        it["item"] = it["item"].astype(str)
        has_opt = "option_text" in it and it["option_text"].map(_clean).notna().any()
        items = list(dict.fromkeys(it["item"]))
        heads = []
        for col in ("instructions", "section_prompt"):
            if col in it:
                heads += [h for h in dict.fromkeys(it[col].map(_clean)) if isinstance(h, str)]
        text, opts, omap = {}, {}, {}
        for item in items:
            sub = it[it["item"] == item]
            sub = sub.sort_values("resp") if "resp" in sub else sub
            t0 = _clean(sub["item_text"].iloc[0]); text[item] = t0 if isinstance(t0, str) else ""
            o = [x for x in (sub["option_text"].map(_clean) if has_opt else []) if isinstance(x, str)]
            opts[item] = list(dict.fromkeys(o)) or ["correct answer", "incorrect answer"]
        form = Form(r.table, 485, "\n\n".join(heads) or None, None, items, text, opts, omap)
        u, s = render_whole_form(form)
        p = administer._params(pd.Series({"model_id": "claude-sonnet-5-5", "thinking": "adaptive", "effort": "high"}), u, s)
        kw = {k: p[k] for k in ("model", "system", "messages", "output_config", "thinking")}
        rec["tok_sonnet"] = cl.messages.count_tokens(**kw).input_tokens
        kw["model"] = "claude-haiku-4-5"; kw.pop("thinking"); kw["output_config"] = {"format": kw["output_config"]["format"]}
        rec["tok_haiku"] = cl.messages.count_tokens(**kw).input_tokens
        rec.update(J=len(items), K=float(np.mean([len(v) for v in opts.values()])), has_options=has_opt,
                   sections=len(heads), chars=len(u))
    except Exception as e:
        rec["error"] = f"{type(e).__name__}: {str(e)[:120]}"
    out.append(rec)
    print(len(out), r.table, rec.get("J"), rec.get("tok_sonnet"), rec.get("error", ""), flush=True)
pd.DataFrame(out).to_csv(HERE / "sample_tokens.csv", index=False)
