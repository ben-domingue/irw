"""Withdraw the item text of mpsycho_lakes: the wording sits on the wrong items.

The columns of MPsychoR::Lakes are named by subscale and number (`cog1` to
`phy3`), and no source says which adjective pair each one holds. Read in the
order of the printed form (Lakes 2012, Appendix A), the direction of the answers
fits on 16 of 16 columns; in the order IRW published, on 8 of 16 (irw#4232,
checked by Milan). So the published wording is very likely on the wrong items,
but no source gives the right key. Ben ruled on 2026-12-30 (irw#4233): withdraw
the item text until somebody finds the key.

Only the `__items` table in irw_text is deleted. The response table stays.

Steps, each of which aborts on surprise:
  1. the target is in the CURRENT release of irw_text (the premise);
  2. a local copy is written to data/itemtext/ and its row count is checked
     against the live table, BEFORE any delete;
  3. (APPLY=1 only) delete from the irw_text draft, assert exactly the target
     left and the KEEP tables survived, and append the ledger row.

Dry-run by default. Re-run with APPLY=1 to delete. The table leaves the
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
    "withdraw_mpsycho_lakes_2026_12_30")
import redivis
from ledger import record

LOCAL = Path("/home/ben/Dropbox/projects/irw/data/itemtext")
SHARD = "irw_text"
TARGETS = {"mpsycho_lakes__items"}
#: the other MPsychoR item-text tables on this dataset, which must survive
KEEP = {"mpsycho_asti__items",
        "mpsycho_ceaq__items",
        "mpsycho_condom__items",
        "mpsycho_learnemo__items",
        "mpsycho_rmotivation__items",
        "mpsycho_rogers_ocd__items",
        "mpsycho_wenchuan__items",
        "mpsycho_wilpat__items",
        "mpsycho_youthdep__items"}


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
print(f"{SHARD}: {len(names)} published tables, target present")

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
    record(sorted(todo), dataset=SHARD, reason="wrong_data",
           refs="#4232 #4233, Ben 2026-12-30",
           rows={t: rows_at[t] for t in todo},
           note="wording very likely on the wrong items and no source gives the key; "
                "local copy in data/itemtext",
           script=__file__)
    print(f"ledger: {len(todo)} row(s) appended to itemtext/withdrawals.csv")
