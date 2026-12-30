"""Fetch IRW word_norms tables anonymously from Redivis and snapshot metadata.

Read-only: anonymous reads of public Redivis tables (Table.to_pandas_dataframe
with column projection), no token, no query, no export, no write.

Usage:
    nice -n 19 .venv/bin/python -I src/fetch_word_norms.py [--only TABLE ...] [--skip-silicon-crowd]
"""

from __future__ import annotations

import argparse
import csv
import json
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INPUTS_DIR = ROOT / "inputs"
DATA_DIR = ROOT / "data"
SILICON_DIR = INPUTS_DIR / "silicon_crowd"

IRW_RAW_BASE = "https://raw.githubusercontent.com/ben-domingue/irw/main"
IRW_COMMIT_API = "https://api.github.com/repos/ben-domingue/irw/commits/main"
SILICON_RAW_BASE = "https://raw.githubusercontent.com/dwulff/silicon-crowd/main"
SILICON_COMMIT_API = "https://api.github.com/repos/dwulff/silicon-crowd/commits/main"

CORE_VARS = ["id", "item", "resp", "rater"]
OPTIONAL_VARS = ["dontknow", "cov_stimulus_type", "cov_in_norms"]

LOG_FIELDS = [
    "table",
    "dataset",
    "status",
    "columns_read",
    "rows_read",
    "live_numRows_before",
    "live_numRows_after",
    "live_numBytes",
    "updatedAt_before",
    "updatedAt_after",
    "hash_before",
    "hash_after",
    "seconds",
    "error",
]

SILICON_MODELS = ["deepseek", "qwen", "gemma", "phi"]
SILICON_DIMS = ["valence", "arousal", "concreteness", "humor", "aoa"]


def _http_get_bytes(url: str, timeout: int = 60) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "irw-word-norms-analysis/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _github_head_sha(api_url: str) -> str:
    try:
        data = json.loads(_http_get_bytes(api_url, timeout=20).decode("utf-8"))
        return str(data.get("sha", ""))
    except Exception:
        return ""


def snapshot_irw_metadata() -> list[dict[str, str]]:
    """Download IRW metadata CSVs and return the 16 word_norms metadata rows."""
    INPUTS_DIR.mkdir(parents=True, exist_ok=True)
    sha = _github_head_sha(IRW_COMMIT_API)
    for rel in [
        "metadata/collection_members.csv",
        "metadata/collections.csv",
        "metadata/metadata.csv",
        "metadata/biblio.csv",
    ]:
        out = INPUTS_DIR / Path(rel).name
        out.write_bytes(_http_get_bytes(f"{IRW_RAW_BASE}/{rel}"))

    (INPUTS_DIR / "irw_snapshot.json").write_text(
        json.dumps(
            {
                "repo": "ben-domingue/irw",
                "branch": "main",
                "commit_sha": sha,
                "fetched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            },
            indent=2,
        )
        + "\n"
    )

    with open(INPUTS_DIR / "collection_members.csv", newline="", encoding="utf-8") as fh:
        wn_tables = sorted(
            r["table"] for r in csv.DictReader(fh) if r["collection"] == "word_norms"
        )
    with open(INPUTS_DIR / "metadata.csv", newline="", encoding="utf-8") as fh:
        meta_by_table = {r["table"]: r for r in csv.DictReader(fh)}

    return [meta_by_table[t] for t in wn_tables if t in meta_by_table]


def fetch_silicon_crowd() -> None:
    """Download Wulff & Cummins (2026) PsychNorms benchmark and persona responses."""
    SILICON_DIR.mkdir(parents=True, exist_ok=True)
    resp_dir = SILICON_DIR / "responses"
    resp_dir.mkdir(parents=True, exist_ok=True)
    sha = _github_head_sha(SILICON_COMMIT_API)

    static_files = {
        "word_norms.csv": "data/benchmarks/word_norms.csv",
        "extended_data_table_1.csv": "results/tables/extended_data_table_1.csv",
        "extended_data_table_2.csv": "results/tables/extended_data_table_2.csv",
        "numbers_in_text.csv": "results/numbers_in_text.csv",
    }
    for local_name, remote_rel in static_files.items():
        dst = SILICON_DIR / local_name
        if not dst.exists():
            dst.write_bytes(_http_get_bytes(f"{SILICON_RAW_BASE}/{remote_rel}"))

    for model in SILICON_MODELS:
        for dim in SILICON_DIMS:
            dst = resp_dir / f"{model}__{dim}__persona.parquet"
            if dst.exists():
                continue
            url = f"{SILICON_RAW_BASE}/data/responses/{model}/{dim}__persona.parquet"
            t0 = time.time()
            dst.write_bytes(_http_get_bytes(url, timeout=120))
            print(
                f"silicon-crowd {model}/{dim}__persona.parquet "
                f"{dst.stat().st_size / 1e6:.2f} MB in {time.time() - t0:.1f}s",
                flush=True,
            )

    (SILICON_DIR / "snapshot.json").write_text(
        json.dumps(
            {
                "repo": "dwulff/silicon-crowd",
                "branch": "main",
                "commit_sha": sha,
                "fetched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            },
            indent=2,
        )
        + "\n"
    )


def select_columns(meta_row: dict[str, str]) -> list[str]:
    avail = [c.strip() for c in meta_row.get("variables", "").split("|") if c.strip()]
    cols = [c for c in CORE_VARS if c in avail]
    cols += [c for c in OPTIONAL_VARS if c in avail]
    return cols


def fetch_one_table(org, dataset: str, table_name: str, cols: list[str], out_path: Path) -> dict:
    tbl = org.dataset(dataset).table(table_name)
    tbl.get()
    before = dict(tbl.properties)
    t0 = time.time()
    df = tbl.to_pandas_dataframe(variables=cols)
    secs = time.time() - t0
    tbl.get()
    after = dict(tbl.properties)
    df.to_parquet(out_path, index=False)
    return {
        "columns_read": "|".join(cols),
        "rows_read": len(df),
        "live_numRows_before": before.get("numRows"),
        "live_numRows_after": after.get("numRows"),
        "live_numBytes": before.get("numBytes"),
        "updatedAt_before": before.get("updatedAt"),
        "updatedAt_after": after.get("updatedAt"),
        "hash_before": before.get("hash"),
        "hash_after": after.get("hash"),
        "seconds": round(secs, 2),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", nargs="*", default=None, help="Fetch only named tables")
    parser.add_argument("--force", action="store_true", help="Re-fetch existing parquet files")
    parser.add_argument(
        "--skip-silicon-crowd",
        action="store_true",
        help="Skip downloading dwulff/silicon-crowd files",
    )
    args = parser.parse_args()

    wn_meta = snapshot_irw_metadata()
    print(f"Snapshotted IRW metadata: {len(wn_meta)} word_norms tables.", flush=True)

    if not args.skip_silicon_crowd:
        fetch_silicon_crowd()

    import redivis

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    org = redivis.organization("datapages")
    only = set(args.only) if args.only else None

    log_path = ROOT / "fetch_log.csv"
    results: dict[str, dict] = {}
    if log_path.exists():
        with open(log_path, newline="", encoding="utf-8") as fh:
            results = {r["table"]: r for r in csv.DictReader(fh)}

    for meta_row in wn_meta:
        name = meta_row["table"]
        dataset = meta_row["dataset"]
        if only and name not in only:
            continue
        out_path = DATA_DIR / f"{name}.parquet"
        if out_path.exists() and not args.force and results.get(name, {}).get("status") == "ok":
            print(f"[cached] {name}", flush=True)
            continue

        cols = select_columns(meta_row)
        rec: dict = {"table": name, "dataset": dataset}
        for attempt in (1, 2):
            try:
                rec.update(fetch_one_table(org, dataset, name, cols, out_path))
                rec.update(status="ok", error="")
                break
            except Exception as exc:
                rec.update(status="failed", error=f"attempt {attempt}: {type(exc).__name__}: {exc}")
                time.sleep(5)
        results[name] = rec
        print(
            f"{name:35s} {rec['status']:6s} rows={rec.get('rows_read')} "
            f"secs={rec.get('seconds')} {rec['error']}",
            flush=True,
        )
        with open(log_path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=LOG_FIELDS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(results[k] for k in sorted(results))


if __name__ == "__main__":
    main()
