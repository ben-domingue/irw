"""Withdraw the 20 remaining pisa20* tables from item_response_warehouse.

OECD does not authorise redistribution of PISA microdata through IRW: users are to
obtain the data from OECD and accept its terms of use. The permission ask tracked on
#3562 was answered on 2026-12-18. Ben ruled 2026-12-21: withdraw every OECD-sourced
pisa* table. The six pisa2000_*/pisa2006_* tables left earlier (withdraw_pisa2000_2006.py).

Scope is the 20 tables built by data/pisa/* from OECD's files. Two tables with "pisa"
in the name are NOT targets and are asserted to survive: `cdm_pisa00R` (a subset shipped
in the CDM R package, GPL-3.0) and, on shard 2, `amatus_cipora_2024_pisa_me` (a CC BY
study, not OECD microdata; not on this shard, so not in KEEP).

Local copies first. Each published table is downloaded to data/retired/<table>.csv.gz
(Dropbox, not git) and its row count checked against the published table before any
delete. `SNAPSHOT=1` does only that step, with any token that can read the shard;
`APPLY=1` re-checks the copies and refuses to delete a table that has none.

No item-text table exists for any pisa20* table (catalogue has_item_text is false for
all 20, IRW 862).

Published tables, so the withdrawal takes effect at the NEXT release; Ben publishes.
Dry-run by default; SNAPSHOT=1 saves the copies; APPLY=1 deletes from the draft.
"""
import csv, gzip, os, shutil, sys
from pathlib import Path
sys.path.insert(0, "/home/ben/Dropbox/projects/irw/src")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import irw_secrets
os.environ["REDIVIS_API_TOKEN"] = irw_secrets.load_write_token("withdraw_pisa_oecd_2026_12_21")
import redivis
from ledger import record

DATASET = "item_response_warehouse"
LOCAL = Path("/home/ben/Dropbox/projects/irw/data/retired")
TARGETS = {f"pisa{y}_{s}" for y in (2003, 2009, 2012, 2015, 2018, 2022) for s in ("math", "read", "science")} \
        | {"pisa2003_problem_solving", "pisa2018_gc"}
KEEP = {"cdm_pisa00R"}
assert len(TARGETS) == 20 and not (KEEP & TARGETS)
MODE = "apply" if os.environ.get("APPLY") == "1" else "snapshot" if os.environ.get("SNAPSHOT") == "1" else "dry"

cur = redivis.user("datapages").dataset(DATASET, version="current")
names = {t.name for t in cur.list_tables()}
print(f"{DATASET} current: {len(names)} tables")
if TARGETS - names:
    sys.exit(f"ABORT: not published in {DATASET}: {sorted(TARGETS - names)}")
if KEEP - names:
    sys.exit(f"ABORT: KEEP table missing from current (scope wrong?): {sorted(KEEP - names)}")
stray = {n for n in names if n.lower().startswith("pisa")} - TARGETS
if stray:
    sys.exit(f"ABORT: pisa* tables outside TARGETS: {sorted(stray)}")


def live_rows(name: str) -> int:
    q = redivis.query(f"select count(*) as n from `datapages.{DATASET}.{name}`")
    return int(q.to_pandas_dataframe()["n"].iloc[0])


def local_rows(path: Path) -> int:
    with gzip.open(path, "rt", newline="", encoding="utf-8") as fh:
        return sum(1 for _ in csv.reader(fh)) - 1


rows_at, no_copy = {}, []
for name in sorted(TARGETS):
    n_live = live_rows(name)
    rows_at[name] = n_live
    dest = LOCAL / f"{name}.csv.gz"
    if not dest.exists() and MODE == "snapshot":
        LOCAL.mkdir(parents=True, exist_ok=True)
        tmp = LOCAL / f"{name}.csv.part"
        cur.table(name).download(str(tmp), overwrite=True)
        with open(tmp, "rb") as src, gzip.open(str(dest) + ".part", "wb", compresslevel=6) as out:
            shutil.copyfileobj(src, out, 1 << 22)
        os.replace(str(dest) + ".part", dest)
        tmp.unlink()
    if not dest.exists():
        no_copy.append(name)
        print(f"  {name}: {n_live:,} rows; NO local copy")
        continue
    n_local = local_rows(dest)
    if n_local != n_live or n_local <= 0:
        sys.exit(f"ABORT: {dest} has {n_local:,} rows, published table has {n_live:,}")
    print(f"  {name}: {n_live:,} rows; local copy matches ({dest.stat().st_size / 1e6:,.0f} MB)")

if MODE != "apply":
    print(f"\n{'SNAPSHOT' if MODE == 'snapshot' else 'DRY RUN'} -- nothing deleted, no draft created. "
          f"{len(TARGETS) - len(no_copy)}/20 local copies in {LOCAL}.")
    sys.exit(0)
if no_copy:
    sys.exit(f"ABORT: no local copy for {no_copy}; run with SNAPSHOT=1 first")

base = redivis.user("datapages").dataset(DATASET)
base.create_next_version(if_not_exists=True)
ds = redivis.user("datapages").dataset(DATASET, version="next")
before = {t.name for t in ds.list_tables()}
todo = TARGETS & before
print(f"\ndraft tables before: {len(before)}; to delete: {len(todo)} (already gone: {len(TARGETS - before)})")
for name in sorted(todo):
    ds.table(name).delete()
    print("deleted:", name)
after = {t.name for t in redivis.user("datapages").dataset(DATASET, version="next").list_tables()}
assert before - after == todo, f"MISMATCH: removed={sorted(before - after)}"
assert not (TARGETS & after)
assert KEEP <= after, f"KEEP table lost: {sorted(KEEP - after)}"
print(f"OK: draft now {len(after)} tables; no pisa20* table left; {sorted(KEEP)} intact.")
if todo:
    record(sorted(todo), dataset=DATASET, reason="unlicensed", refs="#3562; Ben 2026-12-21",
           rows={t: rows_at[t] for t in todo},
           note="OECD does not authorise redistribution of PISA microdata through IRW; local copy in data/retired",
           script=__file__)
    print("ledger rows written")
