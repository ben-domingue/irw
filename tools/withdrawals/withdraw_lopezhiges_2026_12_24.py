"""Withdraw lopezhiges_2025_fluency_segments after a response-quality review.

Ben's decision, 2026-12-24. The reasons are kept off the public record, as for
earlier response-quality holds (#3478). No recipe, because a recipe would send
users to the same data. The build script and dictionary row stay as history.

Steps, each of which aborts on surprise:
  1. the target is in the CURRENT release of item_response_warehouse_13;
  2. a gzipped local copy is written to data/retired/ and its row count is
     checked against the live table, BEFORE any delete;
  3. (APPLY=1 only) delete from the draft, assert exactly the target left and
     the KEEP tables survived, and append the ledger row.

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
    "withdraw_lopezhiges_2026_12_24")
import redivis
from ledger import record

LOCAL = Path("/home/ben/Dropbox/projects/irw/data/retired")
SHARD = "item_response_warehouse_13"
TARGETS = {"lopezhiges_2025_fluency_segments"}
#: the other timed-segment fluency tables on this shard, which must survive
KEEP = {f"{k}_fluency_segments" for k in
        ("arrogante_sanchez_2022", "martin_rey_2023", "valcarcel_2024",
         "garcia_perez_2025", "ternero_leon_2026", "delaplaza_2026")}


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
print(f"{SHARD}: {len(names)} published tables, target present")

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
    record(sorted(todo), dataset=SHARD, reason="wrong_data", refs="Ben 2026-12-24",
           rows={t: rows_at[t] for t in todo},
           note="response-quality review; reasons kept off the public record; "
                "local copy in data/retired",
           script=__file__)
    print(f"ledger: {len(todo)} row(s) appended to itemtext/withdrawals.csv")
