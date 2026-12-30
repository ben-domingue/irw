#!/usr/bin/env python3
"""Count the IRW tables that satisfy a structured filter, and the independent sources behind them.

    python feasibility.py '{"family": "core", "where": ["n_categories==2", "n_participants>=1000"], "has": ["rt"]}'

Filter keys (all optional except family; conditions are ANDed):
  family             core | nominal | comps | conj | rank | cov | simsyn
  where              ["column OP number"], OP in >= <= > < ==; any numeric column of the
                     family's metadata file. Core also has the derived column
                     keying_gap = mean_abs_item_rest_r - mean_item_rest_r (large when some
                     items run against the rest, i.e. are shipped reverse-keyed) and
                     rows_per_cell = responses_per_participant / n_items (above 1 only when the
                     same id answers the same item more than once, so waves are linked people).
  equals             {"column": "text"}; text columns, compared case-insensitively
  has                variables that must all be present (core only: the `variables` column)
  has_any            at least one of these variables
  has_prefix         a variable starting with each of these prefixes
  collection         member of this collection (metadata/collection_members.csv)
  collection_any     member of at least one of these
  not_collection     drop members of any of these
  tag                {"construct type": "substring"}; untagged tables never match (core, nominal)
  itemtext           true: the table has a row in itemtext_metadata.csv
  min_tables_per_source  keep only sources that contribute at least this many matching tables
  needs_check        requirements the metadata cannot express; echoed, never dropped

A source is a set of tables linked by a shared paper DOI or data DOI (a table with neither
falls back to its data URL, then its reference). Tables sharing either DOI are one source, so
the count errs low rather than high.
"""
import argparse, json, re, sys
from pathlib import Path

import pandas as pd

META = Path(__file__).resolve().parent.parent / "metadata"
FAMILIES = {
    "core": ("metadata.csv", "biblio.csv", "tags.csv"),
    "nominal": ("nominal_metadata.csv", "nominal_biblio.csv", "nominal_tags.csv"),
    "comps": ("comps_metadata.csv", "comps_biblio.csv", None),
    "conj": ("conj_metadata.csv", "conj_biblio.csv", None),
    "rank": ("rank_metadata.csv", "rank_biblio.csv", None),
    "cov": ("cov_metadata.csv", "cov_biblio.csv", None),
    "simsyn": ("simsyn_metadata.csv", "simsyn_biblio.csv", None),
}
KEYS = {"family", "where", "equals", "has", "has_any", "has_prefix", "collection", "collection_any", "not_collection",
        "tag", "itemtext", "min_tables_per_source", "needs_check"}
OPS = {">=": "ge", "<=": "le", ">": "gt", "<": "lt", "==": "eq"}
_cache = {}


def read(name, meta=META):
    key = (str(meta), name)
    if key not in _cache:
        d = pd.read_csv(Path(meta) / name, dtype=str, keep_default_na=False, na_values=["", "NA"])
        if "table" in d: d["table"] = d["table"].str.lower()
        _cache[key] = d
    return _cache[key]


def variables(s):
    return {v.strip().lower() for v in str(s).split("|")} if isinstance(s, str) else set()


def norm_doi(s):
    if not isinstance(s, str): return []
    return [m.lower().rstrip(".,;)") for m in re.findall(r"10\.\d{4,9}/[^\s;,]+", s)]


def sources(tables, biblio):
    """Map each table to a source label by union-find over shared identifiers."""
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x

    b = biblio.drop_duplicates("table").set_index("table")
    for t in tables:
        keys = []
        if t in b.index:
            r = b.loc[t]
            keys = ["doi:" + d for c in ("DOI__for_paper_", "DOI__for_data_") for d in norm_doi(r.get(c))]
            if not keys and isinstance(r.get("URL__for_data_"), str): keys = ["url:" + r["URL__for_data_"].strip().lower()]
            if not keys and isinstance(r.get("Reference_x"), str): keys = ["ref:" + r["Reference_x"].strip().lower()]
        for k in keys: parent[find("t:" + t)] = find(k)
    return {t: find("t:" + t) for t in tables}


def run(f, meta=META, examples=10):
    unknown = set(f) - KEYS
    if unknown: raise ValueError(f"unknown filter keys: {sorted(unknown)}")
    mfile, bfile, tfile = FAMILIES[f["family"]]
    d = read(mfile, meta).copy()
    d = d.drop_duplicates("table")
    if f["family"] == "core":
        d["keying_gap"] = pd.to_numeric(d["mean_abs_item_rest_r"], errors="coerce") - pd.to_numeric(d["mean_item_rest_r"], errors="coerce")
        d["rows_per_cell"] = pd.to_numeric(d["responses_per_participant"], errors="coerce") / pd.to_numeric(d["n_items"], errors="coerce")
    unmeasured = {}
    for c in f.get("where", []):
        m = re.fullmatch(r"\s*(\w+)\s*(>=|<=|==|>|<)\s*(-?[\d.]+)\s*", c)
        if not m: raise ValueError(f"cannot parse condition: {c}")
        col, op, val = m.groups()
        if col not in d: raise ValueError(f"{mfile} has no column {col}")
        x = pd.to_numeric(d[col], errors="coerce")
        if x.isna().any(): unmeasured[col] = int(x.isna().sum())
        d = d[getattr(x, OPS[op])(float(val))]
    for col, val in f.get("equals", {}).items():
        if col not in d: raise ValueError(f"{mfile} has no column {col}")
        d = d[d[col].fillna("").str.lower() == str(val).lower()]
    if any(k in f for k in ("has", "has_any", "has_prefix")):
        if "variables" not in d: raise ValueError(f"{mfile} does not list variables; use needs_check")
        V = d["variables"].map(variables)
        keep = V.map(lambda v: all(h.lower() in v for h in f.get("has", []))
                     and (not f.get("has_any") or any(h.lower() in v for h in f["has_any"]))
                     and all(any(x.startswith(p.lower()) for x in v) for p in f.get("has_prefix", [])))
        d = d[keep.astype(bool)]
    if "collection" in f or "collection_any" in f:
        cm = read("collection_members.csv", meta)
        want = f.get("collection_any", []) + ([f["collection"]] if "collection" in f else [])
        missing = set(want) - set(cm["collection"])
        if missing: raise ValueError(f"no such collection: {sorted(missing)}")
        d = d[d["table"].isin(cm.loc[cm["collection"].isin(want), "table"])]
    if "not_collection" in f:
        cm = read("collection_members.csv", meta)
        missing = set(f["not_collection"]) - set(cm["collection"])
        if missing: raise ValueError(f"no such collection: {sorted(missing)}")
        d = d[~d["table"].isin(cm.loc[cm["collection"].isin(f["not_collection"]), "table"])]
    if "tag" in f:
        if not tfile: raise ValueError(f"family {f['family']} has no tags")
        tg = read(tfile, meta)
        for col, val in f["tag"].items():
            if col not in tg: raise ValueError(f"{tfile} has no column {col}")
            d = d[d["table"].isin(tg.loc[tg[col].fillna("").str.lower().str.contains(val.lower(), regex=False), "table"])]
    if f.get("itemtext"):
        d = d[d["table"].isin(read("itemtext_metadata.csv", meta)["table"])]
    src = sources(d["table"], read(bfile, meta))
    s = d["table"].map(src)
    k = f.get("min_tables_per_source")
    if k:
        keep = s.map(s.value_counts()) >= k
        d, s = d[keep], s[keep]
    # examples: one per source first, so ten names are not ten tables of one project
    ex = d.assign(_s=s).drop_duplicates("_s")["table"].sort_values()
    step = max(1, len(ex) // examples)
    return {"filter": f, "n_tables": int(len(d)), "n_sources": int(s.nunique()),
            "largest_source_tables": int(s.value_counts().max()) if len(s) else 0,
            "examples": list(ex[::step][:examples]), "unmeasured": unmeasured,
            "needs_check": f.get("needs_check", [])}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("filter", help="JSON filter, or - for stdin")
    a = ap.parse_args()
    print(json.dumps(run(json.loads(sys.stdin.read() if a.filter == "-" else a.filter)), indent=1))
