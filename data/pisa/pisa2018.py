"""PISA 2018 cognitive tables with `resp_miss`: pisa2018_math, _read, _science, _gc.

    python3 pisa2018.py COG.sav TTM.SAV WORK_DIR OUT_DIR [math read sci gc]

COG.sav is CY07_MSU_STU_COG.sav (SPSS_STU_COG.zip) and TTM.SAV is CY07_MSU_STU_TTM.SAV
(SPSS_STU_TTM.zip), both from https://www.oecd.org/en/data/datasets/pisa-2018-database.html.
WORK_DIR holds parquet copies of the columns used (about 0.7 GB), made on the first run.

What this is. pisa2018.ipynb is the build that made the four tables. It read the
scored-response file with SPSS user-missing values turned into blanks, so "Not Reached"
(6 / 96) and "No Response" (9 / 99) were dropped with everything else. This script is
that build, step for step, with those two codes kept (irw#3564, ruled 2026-12-22):

    No Response (9 / 99)  ->  resp = 0, resp_miss = omitted      (scored 0, as IEA does)
    Not Reached (6 / 96)  ->  resp empty, resp_miss = not_reached

A code is mapped by its own SPSS value label, item by item (7 is "Not Applicable" on most
items and the answer "G" on one). "Not Applicable" (7 / 97: the item was not given to
this student) and "Invalid" (8 / 98) stay dropped, as before. A value inside an item's
user-missing range with any other label, or none, stops the build.

Everything else follows the notebook, so that the table without the rows this adds and
without `resp_miss` is the old table exactly (checked against live before upload):

  * an item is in a table only if the notebook's lists hold timing columns for it
    (this is what the notebook's inner merge did: sub-part columns such as CR545Q03SA
    have none and never reached a table);
  * a scored row, an omitted one included, needs at least one timing value for that
    student and item; its other timing columns are then 0, and a row whose
    time_to_first_action is negative is dropped;
  * a not-reached row is kept whether or not the student has timing for the item (most
    have none: they never saw it). Timing columns are handled as above when there is
    any, and are empty when there is none;
  * coder codes (11, 12, 21, ...) are mapped to credit 0/1/2 per item (irw#1342).
    The mapping is decided from the answered rows alone, as before.

`resp_miss` sits after `resp`. No `resp_raw`: for an omitted row it would only repeat
what `resp_miss` says.

It also runs in far less memory than the notebook (under 6 GB at the peak, for reading;
under 2 GB for the other three): the .sav files are read 50,000 students at a time and
reshaped one item at a time.

Before uploading, compare each table with live: without the rows that have resp_miss
set and without the column, it must be the live table cell for cell. pisa2018_read is
over 512 MB, where irw-validate and red_up check the name only; the script runs the upload
gate itself before it writes, in slices of id.

The item lists are read from pisa2018.ipynb, next to this file, so there is one copy.
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import pyreadstat

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import irw_validate  # noqa: E402

VALIDATE_ROWS = 5_000_000      # validate in slices of id about this big, to bound memory
CHUNK = 50000
MAIN = ["CNT", "CNTSCHID", "CNTSTUID"]
TABLE = {"math": "pisa2018_math", "read": "pisa2018_read", "sci": "pisa2018_science", "gc": "pisa2018_gc"}
# the notebook's extra_items for recode_credit, per domain
EXTRA = {"math": (), "sci": (), "read": ("CR561Q06",),
         "gc": ("CG134Q04", "CG138Q04", "CG123Q03", "CG137Q01")}

# SPSS value label of a user-missing code -> (resp, resp_miss). None = drop the cell.
# Anything not listed stops the build.
MISSING_LABELS = {
    "No Response": (0, "omitted"),
    "Not Reached": (None, "not_reached"),
    "Not Applicable": None,
    "Invalid": None,
}

CREDIT_MAP = {1: 0, 2: 0, 11: 1, 12: 1, 13: 1, 14: 1, 21: 2, 22: 2, 23: 2}


def notebook_lists():
    """main_columns, the four timing lists and the four response lists, from the notebook."""
    ns = {}
    for c in json.load(open(os.path.join(HERE, "pisa2018.ipynb")))["cells"]:
        src = "".join(c["source"])
        if c["cell_type"] == "code" and src.lstrip().startswith(("main_columns =", "math = [", "math_resp = [")):
            exec(src, ns)
    assert ns["main_columns"] == MAIN
    return ns


def convert(cog, ttm, work, ns):
    """One pass over each .sav: keep the notebook's columns, 50,000 students per parquet part.

    The response file is read with its user-missing codes intact (that is the change);
    the timing file is read as the notebook read it, user-missing as blank.
    """
    os.makedirs(work, exist_ok=True)
    wanted = set()
    for d in TABLE:
        wanted |= set(ns[d]) | set(ns[d + "_resp"])
    for name, path, keep_codes in (("ttm", ttm, False), ("cog", cog, True)):
        if os.path.exists(f"{work}/{name}_meta.json"):
            continue
        _, m = pyreadstat.read_sav(path, metadataonly=True)
        cols = MAIN + [c for c in m.column_names if c in wanted]
        for k, off in enumerate(range(0, m.number_rows, CHUNK)):
            d, mm = pyreadstat.read_sav(path, usecols=cols, row_offset=off, row_limit=CHUNK,
                                        user_missing=keep_codes)
            d.to_parquet(f"{work}/{name}_{k:02d}.parquet", index=False)
            print(f"  {name} part {k}: {len(d)} students", flush=True)
        json.dump({"missing_ranges": {c: mm.missing_ranges.get(c) for c in cols},
                   "value_labels": {c: {str(a): b for a, b in mm.variable_value_labels.get(c, {}).items()}
                                    for c in cols}},
                  open(f"{work}/{name}_meta.json", "w"))


def in_ranges(v, ranges):
    hit = np.zeros(len(v), bool)
    for r in ranges or []:
        hit |= (v >= r["lo"]) & (v <= r["hi"])
    return hit


def recode_credit(df, extra_items=()):
    """The notebook's recode_credit (irw#1342), unchanged: coder codes -> 0/1/2, per item."""
    mask = df["item"].str.startswith("D") | df["item"].isin(list(extra_items))
    coded = df.loc[mask].groupby("item", observed=True)["resp"].max()
    coded_items = set(coded[coded >= 10].index)
    skipped = sorted(set(coded.index) - coded_items)
    if skipped:
        print(f"  already scored, left alone ({len(skipped)}): {skipped}")
    hit = df["item"].isin(coded_items)
    df.loc[hit, "resp"] = df.loc[hit, "resp"].replace(CREDIT_MAP)
    constant = df.groupby("item", observed=True)["resp"].nunique()
    constant = sorted(constant[constant < 2].index)
    if constant:
        raise ValueError(f"items left with one response category: {constant}")
    return df


def build(dom, work, out_dir, ns):
    meta = json.load(open(f"{work}/cog_meta.json"))
    ranges, labels = meta["missing_ranges"], meta["value_labels"]
    proc = set(ns[dom])
    # response column -> (item name, its timing columns), as the notebook's merge paired them
    plan = []
    for r in ns[dom + "_resp"]:
        join = "C" + r[1:-1]
        pcs = {s: join + s for s in ("F", "A", "TT", "V") if join + s in proc}
        if pcs:
            plan.append((r, r[:-1], pcs))
    # which timing part holds which student, so each response part reads only the parts it needs
    ttm_files = sorted(glob.glob(f"{work}/ttm_*.parquet"))
    ttm_ids = [pd.read_parquet(f, columns=["CNTSTUID"]).CNTSTUID for f in ttm_files]
    assert pd.concat(ttm_ids).is_unique
    ttm_cols = [c for c in pq.read_schema(ttm_files[0]).names if c in proc]
    cog_cols = set(pq.read_schema(f"{work}/cog_00.parquet").names)
    parts = []
    for f in sorted(glob.glob(f"{work}/cog_*.parquet")):
        cog = pd.read_parquet(f, columns=MAIN + [r for r, _, _ in plan]
                              + sorted({c for _, _, p in plan for c in p.values()} & cog_cols))
        assert cog.CNTSTUID.is_unique
        need = [g for g, ids in zip(ttm_files, ttm_ids) if ids.isin(cog.CNTSTUID).any()]
        t = pd.concat([pd.read_parquet(g, columns=["CNTSTUID"] + ttm_cols) for g in need]
                      or [pd.DataFrame(columns=["CNTSTUID"] + ttm_cols, dtype=float)], ignore_index=True)
        t = t.set_index("CNTSTUID").reindex(cog.CNTSTUID.values)   # the notebook's left merge on the timing file
        for r, item, pcs in plan:
            x = cog[r].to_numpy(float)
            um = in_ranges(x, ranges[r]) & ~np.isnan(x)
            resp = np.where(um, np.nan, x)
            miss = np.full(len(x), None, object)
            for code in np.unique(x[um]):
                lab = labels[r].get(str(float(code)))
                if lab not in MISSING_LABELS:
                    raise SystemExit(f"{r}: user-missing code {code:g} is labelled {lab!r}; not mapped")
                if MISSING_LABELS[lab] is None:
                    continue
                score, reason = MISSING_LABELS[lab]
                if score is not None and not any("no credit" in l.lower() for l in labels[r].values()):
                    raise SystemExit(f"{r}: no 'No credit' category, so {lab!r} cannot be scored {score}")
                resp[x == code] = np.nan if score is None else score
                miss[x == code] = reason
            ev = {}
            for s, c in pcs.items():
                v = (t[c] if c in t.columns else cog[c]).to_numpy(float).copy()
                if c in cog.columns:                    # timing columns that live in the response file
                    v[in_ranges(v, ranges[c])] = np.nan
                ev[s] = v
            has = np.zeros(len(x), bool)
            for v in ev.values():
                has |= ~np.isnan(v)
            nr = miss == "not_reached"
            keep = (~np.isnan(resp) & has) | nr
            cols = {}
            for s, name in (("A", "num_actions"), ("V", "num_visits"), ("TT", "rt"), ("F", "time_to_first_action")):
                v = ev.get(s, np.full(len(x), np.nan))
                cols[name] = np.where(has, np.nan_to_num(v, nan=0.0), np.nan)
            cols["rt"] = cols["rt"] / 1000
            cols["time_to_first_action"] = cols["time_to_first_action"] / 1000
            keep &= ~(cols["time_to_first_action"] < 0)
            d = pd.DataFrame({"CNT": cog.CNT.values[keep], "CNTSCHID": cog.CNTSCHID.values[keep],
                              "id": cog.CNTSTUID.values[keep], "item": item, "resp": resp[keep],
                              "resp_miss": miss[keep], **{k: v[keep] for k, v in cols.items()}})
            parts.append(d)
        print(f"  {os.path.basename(f)} done", flush=True)
    df = pd.concat(parts, ignore_index=True)
    del parts
    for c in ("CNT", "item", "resp_miss"):
        df[c] = df[c].astype("category")
    # the credit recode is decided on answered rows only, as the notebook decided it
    answered = df.resp_miss.isna()
    scored = recode_credit(df.loc[answered, ["item", "resp"]].astype({"item": str}), EXTRA[dom])
    df.loc[answered, "resp"] = scored["resp"]
    for c in ("CNTSCHID", "id", "resp", "num_actions", "num_visits"):
        df[c] = df[c].astype("Int64")
    assert not (df.resp.isna() & df.resp_miss.isna()).any()
    assert (df.loc[df.resp_miss == "omitted", "resp"] == 0).all()
    assert df.loc[df.resp_miss == "not_reached", "resp"].isna().all()
    df = df.sort_values(["id", "item"], kind="stable")
    # the upload gate, on whole students, a slice of id at a time
    k = -(-len(df) // VALIDATE_ROWS)
    for i in range(k):
        part = df[df["id"] % k == i].astype({"CNT": str, "item": str, "resp_miss": object})
        report = irw_validate.validate_frame(part, label=TABLE[dom], profile="upload")
        assert report.conforms and not report.errors, \
            (TABLE[dom], [(f.check, f.message) for f in report.errors])
        del part
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, TABLE[dom] + ".csv")
    df.to_csv(path, index=False)
    print(f"{TABLE[dom]}: rows={len(df)} ids={df.id.nunique()} items={df.item.nunique()} "
          f"resp={df.resp.min()}-{df.resp.max()} resp_miss={df.resp_miss.value_counts().to_dict()} "
          f"not_reached_with_timing={int((df.resp_miss.eq('not_reached') & df.rt.notna()).sum())}")


if __name__ == "__main__":
    cog_path, ttm_path, work_dir, out = sys.argv[1:5]
    lists = notebook_lists()
    convert(cog_path, ttm_path, work_dir, lists)
    for domain in sys.argv[5:] or list(TABLE):
        build(domain, work_dir, out, lists)
