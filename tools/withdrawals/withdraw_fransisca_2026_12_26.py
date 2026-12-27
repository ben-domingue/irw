"""Withdraw the five fransisca_2026_* tables after a response-quality review.

Ben's decision, 2026-12-26. The reasons are kept off the public record, as for
earlier response-quality holds (#3478). No recipe, because a recipe would send
users to the same data. The build script and dictionary row stay as history.

Steps, each of which aborts on surprise:
  1. the targets are in the CURRENT release of item_response_warehouse_9;
  2. a gzipped local copy is written to data/retired/ and its row count is
     checked against the live table, BEFORE any delete;
  3. (APPLY=1 only) delete from the draft, assert exactly the targets left and
     the KEEP tables survived, and append the ledger rows.

Dry-run by default. Re-run with APPLY=1 to delete.
"""
import csv
import gzip
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
import irw_secrets
os.environ["REDIVIS_API_TOKEN"] = irw_secrets.load_write_token(
    "withdraw_fransisca_2026_12_26")
import redivis
from ledger import record

LOCAL = Path("/home/ben/Dropbox/projects/irw/data/retired")
SHARD = "item_response_warehouse_9"
TARGETS = {f"fransisca_2026_{k}" for k in
           ("alliance_attitude", "brand_credibility", "brand_equity",
            "brand_familiarity", "brand_fit")}
#: neighbours from the same intake batch on this shard, which must survive
KEEP = {"arifah_2026_brand_awareness",
        "arifah_2026_brand_trust",
        "arifah_2026_purchase_intention",
        "arifah_2026_social_media_marketing",
        "prihatna_2025_ease_of_use",
        "prihatna_2025_product_assortment",
        "prihatna_2025_purchase_intention",
        "prihatna_2025_social_influence",
        "prihatna_2025_usefulness",
        "prihatna_2026_intention_ewallet",
        "prihatna_2026_intention_mobile_banking",
        "prihatna_2026_observability",
        "prihatna_2026_usefulness"}


def _retry(fn, *a, tries=5, **kw):
    """The SDK masks a throttle as AttributeError on a None response."""
    for i in range(tries):
        try:
            return fn(*a, **kw)
        except AttributeError:
            if i == tries - 1:
                raise
            time.sleep(5 * (i + 1))


def _rows(path):
    with gzip.open(path, "rt", newline="", encoding="utf-8") as fh:
        return sum(1 for _ in csv.reader(fh)) - 1


# 1. The premise.
cur = redivis.user("datapages").dataset(SHARD, version="current")
names = {t.name for t in _retry(cur.list_tables)}
if len(names) < 50:
    sys.exit(f"ABORT: {SHARD} listed {len(names)} tables; treating as a failed listing")
if TARGETS - names:
    sys.exit(f"ABORT: not in the current release of {SHARD}: {sorted(TARGETS - names)}")
if KEEP - names:
    sys.exit(f"ABORT: KEEP tables missing from {SHARD}: {sorted(KEEP - names)}")
print(f"{SHARD}: {len(names)} published tables, targets present")

# 2. A local copy BEFORE any delete.
LOCAL.mkdir(parents=True, exist_ok=True)
rows_at = {}
for name in sorted(TARGETS):
    dest = LOCAL / f"{name}.csv.gz"
    tbl = cur.table(name)
    live_n = _retry(tbl.get).properties["numRows"]
    n = _rows(dest) if dest.exists() and dest.stat().st_size > 0 else -1
    if n != live_n:
        raw = LOCAL / f"{name}.csv"
        _retry(tbl.download, str(raw), overwrite=True)
        with gzip.open(dest, "wb") as out:
            out.write(raw.read_bytes())
        raw.unlink()
        n = _rows(dest)
    if n <= 0 or n != live_n:
        sys.exit(f"ABORT: local copy {dest} has {n} rows, live has {live_n}")
    rows_at[name] = n
    print(f"  {name}: {n} rows, local copy verified at {dest}")

if os.environ.get("APPLY") != "1":
    print("\nDRY RUN -- premise confirmed and local copies verified. "
          "Nothing deleted, no draft created. Re-run with APPLY=1.")
    sys.exit(0)

# 3. Delete from the draft, assert, record.
base = redivis.user("datapages").dataset(SHARD)
_retry(base.create_next_version, if_not_exists=True)
ds = redivis.user("datapages").dataset(SHARD, version="next")
before = {t.name for t in _retry(ds.list_tables)}
todo = TARGETS & before
print(f"\n{SHARD} draft tables before: {len(before)}; to delete: {len(todo)}")
for name in sorted(todo):
    _retry(ds.table(name).delete)
after = {t.name for t in _retry(
    redivis.user("datapages").dataset(SHARD, version="next").list_tables)}
assert before - after == todo, f"MISMATCH: {sorted(before - after)}"
assert not (TARGETS & after), "a target is still in the draft"
assert KEEP <= after, f"KEEP tables gone: {sorted(KEEP - after)}"
print(f"OK: {SHARD} draft now {len(after)} tables, no target remains, KEEP intact.")
if todo:
    record(sorted(todo), dataset=SHARD, reason="wrong_data", refs="Ben 2026-12-26",
           rows={t: rows_at[t] for t in todo},
           note="response-quality review; reasons kept off the public record; "
                "local copy in data/retired",
           script=__file__)
    print(f"ledger: {len(todo)} row(s) appended to itemtext/withdrawals.csv")
