"""Non-blocking intake check: does an incoming core table match a live IRW table?

Computes the six `metadata/metadata.csv` summary columns for a candidate table
(`n_responses`, `n_participants`, `n_items`, `mean_item_rest_r`,
`mean_abs_item_rest_r`, `difficulty_spread`) and compares them at 4 decimals
against the committed `metadata/metadata.csv`.

A match on summary statistics is a twin CANDIDATE, never proof of duplication:
matching on these six columns also flags two versions of one dataset (for
example with different covariate sets or item labels), so `red_up` treats every
match as a non-blocking warning (#3834).

The six definitions mirror `metadata/19_item_classical.py` and
`metadata/table_stats.R` rather than `irw_validate._checks.irw_metadata`, which
drops null responses before counting participants and items.

Can also be run standalone:
    python3 -m red_up.twins FILE [FILE ...] [--metadata PATH]
    python3 -m red_up.twins --groups [--metadata PATH]

Exit codes: 0 ok (including twin-candidate warnings) | 2 bad input.
Offline: pandas (imported lazily) and the standard library only.
"""

from __future__ import annotations

import argparse
import csv
import math
import os
import sys
from collections import defaultdict
from pathlib import Path

SUMMARY_COLUMNS = (
    "n_responses",
    "n_participants",
    "n_items",
    "mean_item_rest_r",
    "mean_abs_item_rest_r",
    "difficulty_spread",
)

READABLE = {".csv", ".tsv", ".txt"}

#: Same 512 MB cap as `irw_validate.MAX_BYTES`: red_up streams larger files
#: rather than loading them into pandas, and records the skip as a warning.
MAX_BYTES = 512 * 1024 ** 2

#: Verified pairs of distinct versions of one dataset kept intentionally
#: (e.g. identical responses with different covariate sets, #3834). Checking
#: either table in a pair will not warn against its known partner.
KNOWN_VERSION_PAIRS: tuple[frozenset[str], ...] = (
    frozenset({"dussel_2022_hads", "dussel_2022_hads14"}),
    frozenset({"dussel_2022_pcl", "dussel_2022_pcl17"}),
)


def known_partners(
    table: str,
    pairs: tuple[frozenset[str], ...] = KNOWN_VERSION_PAIRS,
) -> set[str]:
    """Other table names intentionally paired with `table` in `pairs`."""
    partners: set[str] = set()
    for pair in pairs:
        if table in pair:
            partners.update(pair)
    partners.discard(table)
    return partners


def default_metadata_csv(start: Path | None = None) -> Path:
    """Locate `metadata/metadata.csv`, honoring `IRW_METADATA_CSV` for tests.

    Walks up from this file the same way `targets.find_config()` does, so
    `red_up` finds the repo's metadata file regardless of the caller's cwd.
    """
    env = os.environ.get("IRW_METADATA_CSV")
    if env:
        return Path(env)
    here = (start or Path(__file__)).resolve()
    for parent in here.parents:
        candidate = parent / "metadata" / "metadata.csv"
        if candidate.is_file():
            return candidate
    return Path(__file__).resolve().parent.parent / "metadata" / "metadata.csv"


def _r4(value: float) -> float:
    rounded = float(f"{value:.4f}")
    return 0.0 if rounded == 0 else rounded


def _numeric(series):
    """Cast `resp` to finite float64, NaN where missing or non-numeric (SAFE_CAST)."""
    import pandas as pd

    if pd.api.types.is_numeric_dtype(series):
        out = pd.to_numeric(series, errors="coerce").astype("float64")
    else:
        out = pd.to_numeric(
            series.astype(object).where(series.notna(), None), errors="coerce"
        ).astype("float64")
    return out.where(~out.isin((float("inf"), float("-inf"))))


def fingerprint(df, count_na_token: bool = True) -> dict[str, int | float | None]:
    """Compute the six summary columns for a frame with `id`, `item`, `resp`.

    Undefined classical statistics are returned as `None`.
    """
    import pandas as pd

    resp = df["resp"]
    has_resp = resp.notna()
    if not count_na_token and not pd.api.types.is_numeric_dtype(resp):
        has_resp = has_resp & (resp.astype(object).astype(str) != "NA")
    fp: dict[str, int | float | None] = {
        "n_responses": int(has_resp.sum()),
        "n_participants": int(df["id"].dropna().astype(str).nunique()),
        "n_items": int(df["item"].dropna().astype(str).nunique()),
        "mean_item_rest_r": None,
        "mean_abs_item_rest_r": None,
        "difficulty_spread": None,
    }

    d = pd.DataFrame({
        "id": df["id"].astype(object),
        "item": df["item"].astype(object),
        "y": _numeric(resp),
    })
    d = d[d["id"].notna() & d["y"].notna()].copy()
    if d.empty:
        return fp
    d["id"] = d["id"].astype(str)
    d["item"] = d["item"].astype(str)

    g = d.groupby("id")["y"]
    cnt, tot = g.transform("count"), g.transform("sum")
    d["rest"] = (tot - d["y"]).where(cnt > 1)

    stats = d.groupby("item")["y"].agg(["mean", "min", "max"])
    lo, hi = stats["min"].min(), stats["max"].max()
    if math.isfinite(lo) and math.isfinite(hi) and hi > lo:
        spread = (stats["mean"].max() - stats["mean"].min()) / (hi - lo)
        if math.isfinite(spread):
            fp["difficulty_spread"] = _r4(spread)

    r = d[d["rest"].notna()].copy()
    if not r.empty:
        r["xx"] = r["y"] ** 2
        r["yy"] = r["rest"] ** 2
        r["xy"] = r["y"] * r["rest"]
        s = r.groupby("item").agg(
            n=("y", "size"),
            sx=("y", "sum"),
            sy=("rest", "sum"),
            sxx=("xx", "sum"),
            syy=("yy", "sum"),
            sxy=("xy", "sum"),
        )
        vx = s["n"] * s["sxx"] - s["sx"] ** 2
        vy = s["n"] * s["syy"] - s["sy"] ** 2
        cv = s["n"] * s["sxy"] - s["sx"] * s["sy"]
        # BigQuery CORR returns NaN when n < 2, either variance is 0, or cov == 0.
        ok = (s["n"] >= 2) & (vx > 0) & (vy > 0) & (cv != 0)
        rr = cv[ok] / (vx[ok] * vy[ok]) ** 0.5
        rr = rr[rr.notna() & ~rr.isin((float("inf"), float("-inf")))]
        if len(rr):
            mean_r = float(rr.mean())
            mean_abs_r = float(rr.abs().mean())
            if math.isfinite(mean_r) and math.isfinite(mean_abs_r):
                fp["mean_item_rest_r"] = _r4(mean_r)
                fp["mean_abs_item_rest_r"] = _r4(mean_abs_r)
    return fp


def read_candidate(path: Path | str):
    """Read a delimited candidate file the way `irw_validate` reads an upload.

    Re-reads `resp` with `keep_default_na=False` so literal `"NA"` tokens are
    preserved as strings while empty fields become missing, matching
    `irw_validate.core.validate_file`.
    """
    import pandas as pd

    path = Path(path)
    if path.suffix.lower() not in READABLE:
        raise ValueError(f"unsupported file type {path.suffix!r}; use .csv, .tsv or .txt")
    df = pd.read_csv(path, sep=None, engine="python", encoding="utf-8-sig")
    if "resp" in df.columns:
        raw = pd.read_csv(
            path,
            sep=None,
            engine="python",
            encoding="utf-8-sig",
            usecols=["resp"],
            dtype={"resp": object},
            keep_default_na=False,
        )["resp"]
        raw = raw.where(raw != "", None)
        try:
            raw = pd.to_numeric(raw, errors="raise")
        except (ValueError, TypeError):
            pass
        df["resp"] = raw
    return df


def key(fp: dict) -> tuple[float, ...] | None:
    """Canonical 6-tuple lookup key at 4 decimals, or None if incomplete."""
    vals = []
    for col in SUMMARY_COLUMNS:
        raw = fp.get(col)
        if raw is None:
            return None
        try:
            num = float(raw)
        except (TypeError, ValueError):
            return None
        if not math.isfinite(num):
            return None
        vals.append(_r4(num))
    return tuple(vals)


def read_corpus_index(path: Path | str) -> dict[tuple[float, ...], list[str]]:
    """Map 6-column summary key -> sorted table names from `metadata.csv`.

    Rows with blank, `"NA"`, non-numeric, or non-finite summary cells are
    skipped. Raises ValueError if the file lacks the required header columns.
    """
    index: dict[tuple[float, ...], list[str]] = defaultdict(list)
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        fields = set(reader.fieldnames or ())
        required = {"table", *SUMMARY_COLUMNS}
        missing = sorted(required - fields)
        if missing:
            raise ValueError(f"missing required column(s): {', '.join(missing)}")
        for row in reader:
            table = (row.get("table") or "").strip()
            if not table:
                continue
            vals = []
            for col in SUMMARY_COLUMNS:
                text = (row.get(col) or "").strip()
                if text == "" or text.upper() == "NA":
                    vals = None
                    break
                try:
                    num = float(text)
                except ValueError:
                    vals = None
                    break
                if not math.isfinite(num):
                    vals = None
                    break
                vals.append(_r4(num))
            if vals is not None:
                index[tuple(vals)].append(table)
    return {k: sorted(set(v)) for k, v in index.items()}


def load_corpus_index(
    metadata_csv: Path | str | None = None,
) -> tuple[dict[tuple[float, ...], list[str]] | None, str | None]:
    """Load `metadata.csv` without raising. -> (index, error_reason)."""
    path = Path(metadata_csv) if metadata_csv is not None else default_metadata_csv()
    if not path.is_file():
        return None, f"metadata.csv not found at {path}"
    try:
        return read_corpus_index(path), None
    except (OSError, ValueError, KeyError, csv.Error, UnicodeError) as exc:
        return None, f"could not read metadata.csv at {path}: {exc}"


def find_twins(
    fp: dict,
    index: dict[tuple[float, ...], list[str]],
    exclude=(),
) -> list[str]:
    """Sorted table names in `index` matching `fp`, excluding names in `exclude`."""
    k = key(fp)
    if k is None:
        return []
    return sorted(set(index.get(k, [])) - set(exclude))


def find_candidate_twins(
    df,
    index: dict[tuple[float, ...], list[str]],
    exclude=(),
) -> list[str]:
    """Find matching corpus tables, checking both NA-token conventions when needed."""
    import pandas as pd

    out = set(find_twins(fingerprint(df, count_na_token=True), index, exclude))
    resp = df["resp"] if "resp" in df.columns else None
    if (
        resp is not None
        and not pd.api.types.is_numeric_dtype(resp)
        and (resp.astype(object) == "NA").any()
    ):
        out |= set(find_twins(fingerprint(df, count_na_token=False), index, exclude))
    return sorted(out)


def groups(index: dict[tuple[float, ...], list[str]]) -> list[list[str]]:
    """All summary-identical groups of two or more tables in `index`."""
    return sorted(tables for tables in index.values() if len(tables) >= 2)


def _blank_columns(fp: dict) -> list[str]:
    return [col for col in SUMMARY_COLUMNS if fp.get(col) is None]


def format_twin_warning(hits: list[str]) -> str:
    names = ", ".join(hits)
    return (
        f"twin_candidate: summary fingerprint matches existing table(s) in "
        f"metadata.csv: {names} -- verify before publishing (summary matches "
        f"can be either exact duplicates or two versions of one dataset, "
        f"e.g. different covariates; see #3834)"
    )


def check_file(
    path: Path | str,
    table: str,
    *,
    index: dict[tuple[float, ...], list[str]] | None = None,
    metadata_csv: Path | str | None = None,
    max_bytes: int = MAX_BYTES,
    known_pairs: tuple[frozenset[str], ...] = KNOWN_VERSION_PAIRS,
) -> list[str]:
    """Non-blocking intake check for one candidate file. Returns warnings only.

    Never raises and never returns blocking errors: missing or unreadable
    metadata, oversized files, missing pandas, or unreadable inputs produce a
    one-line skip warning instead of breaking an upload.
    """
    if index is None:
        index, err = load_corpus_index(metadata_csv)
        if err is not None:
            return [f"twin_check: skipped ({err})"]

    path = Path(path)
    try:
        size = path.stat().st_size
    except OSError as exc:
        return [f"twin_check: skipped (could not read {path.name}: {exc})"]
    if size > max_bytes:
        return [
            f"twin_check: skipped ({size / 1024**2:.0f} MB exceeds "
            f"{max_bytes / 1024**2:.0f} MB cap)"
        ]

    try:
        df = read_candidate(path)
    except ImportError as exc:
        return [f"twin_check: skipped (pandas unavailable: {exc})"]
    except Exception as exc:
        return [f"twin_check: skipped (could not read {path.name}: {exc})"]

    missing = [col for col in ("id", "item", "resp") if col not in df.columns]
    if missing:
        return [f"twin_check: skipped (missing required column(s): {', '.join(missing)})"]

    try:
        exclude = {table} | known_partners(table, known_pairs)
        hits = find_candidate_twins(df, index, exclude=exclude)
    except Exception as exc:
        return [f"twin_check: skipped (fingerprint failed for {path.name}: {exc})"]

    return [format_twin_warning(hits)] if hits else []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="red_up.twins",
        description="Warn when a candidate table matches live IRW tables on the "
                    "six metadata.csv summary columns (non-blocking).",
    )
    parser.add_argument("files", nargs="*")
    parser.add_argument("--metadata", default=None,
                        help="path to metadata.csv (default: repo metadata/metadata.csv)")
    parser.add_argument("--groups", action="store_true",
                        help="print the corpus twin groups and exit")
    args = parser.parse_args(argv)

    index, err = load_corpus_index(args.metadata)
    if err is not None:
        print(f"error: {err}; pass --metadata PATH", file=sys.stderr)
        return 2

    if args.groups:
        for grp in groups(index):
            print(" ".join(grp))
        return 0

    if not args.files:
        parser.print_usage(sys.stderr)
        return 2

    for raw_path in args.files:
        path = Path(raw_path)
        try:
            df = read_candidate(path)
            if not {"id", "item", "resp"} <= set(df.columns):
                raise ValueError("needs the columns id, item, resp")
        except Exception as exc:
            print(f"error {raw_path}: {exc}", file=sys.stderr)
            return 2
        exclude = {path.stem} | known_partners(path.stem)
        hits = find_candidate_twins(df, index, exclude=exclude)
        if hits:
            print(f"WARN  {raw_path}: {format_twin_warning(hits)}")
        else:
            blank = _blank_columns(fingerprint(df))
            note = (
                f": fingerprint incomplete (blank: {', '.join(blank)}), no match possible"
                if blank else ""
            )
            print(f"ok    {raw_path}{note}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
