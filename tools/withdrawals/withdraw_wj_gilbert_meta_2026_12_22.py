"""Withdraw the Woodcock-Johnson item labels of gilbert_meta_81 and gilbert_meta_82.

Both item-text tables carry the label the CKLA study's codebook gives each
item of a Woodcock-Johnson IV subtest ("bear", "earthquake"): the target of
each item of a commercial test (Riverside Insights). The rights register holds
Woodcock-Johnson IV wording (family APPLIED, 2026-11-02, #3017 triage), and
`preschool_sel_wj__items` was withdrawn on that row. These two were live while
the register said hold. Ben ruled on 2026-12-22 (#3564): withdraw the item
text, keep the responses.

Only the `__items` tables in irw_text are deleted. The response tables stay.

Steps, each of which aborts on surprise:
  1. both targets are in the CURRENT release of irw_text (the premise);
  2. a local copy of each is written to data/itemtext/ and its row count is
     checked against the live table, BEFORE any delete;
  3. (APPLY=1 only) delete from the irw_text draft, assert exactly the targets
     left and the KEEP tables survived, and append one ledger row per table.

Dry-run by default. Re-run with APPLY=1 to delete. The tables leave the
warehouse at the next release of irw_text, which Ben publishes.
"""
import csv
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
    "withdraw_wj_gilbert_meta_2026_12_22")
import redivis
from ledger import record

LOCAL = Path("/home/ben/Dropbox/projects/irw/data/itemtext")
SHARD = "irw_text"
TARGETS = {"gilbert_meta_81__items", "gilbert_meta_82__items"}
#: siblings from the same study that are not Woodcock-Johnson and must survive
KEEP = {f"gilbert_meta_{i}__items" for i in range(83, 88)}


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
    with path.open(newline="", encoding="utf-8") as fh:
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
print(f"{SHARD}: {len(names)} published tables, both targets present")

# 2. A local copy BEFORE any delete.
LOCAL.mkdir(parents=True, exist_ok=True)
rows_at = {}
for name in sorted(TARGETS):
    dest = LOCAL / f"{name}.csv"
    tbl = cur.table(name)
    live_n = _retry(tbl.get).properties["numRows"]
    n = _rows(dest) if dest.exists() and dest.stat().st_size > 0 else -1
    if n != live_n:
        _retry(tbl.download, str(dest), overwrite=True)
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
    record(sorted(todo), dataset=SHARD, reason="rights", family="APPLIED",
           refs="#3564, Ben 2026-12-22; register verdict hold (Woodcock-Johnson IV)",
           rows={t: rows_at[t] for t in todo},
           note="hold under the 2026-10-15 rule; local copy in data/itemtext",
           script=__file__)
    print(f"ledger: {len(todo)} row(s) appended to itemtext/withdrawals.csv")
