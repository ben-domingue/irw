"""Withdraw all fifteen Blötner response tables, and their item text.

The author asked on 2026-12-31 that their datasets not be part of IRW. Ben's
decision the same day: pull all of them. This is a courtesy to the author, not a
finding about the data. No recipe, because an author who declines inclusion is
not pointed to by one either. Build scripts and dictionary rows stay as history.

Steps, each of which aborts on surprise:
  1. the targets are in the CURRENT release of the dataset named for them (the
     item-text dataset is found by looking), and the set of tables with
     "blotner" in the name is exactly the target set;
  2. a local copy is written (data/retired/ for responses, gzipped;
     data/itemtext/ for item text) and its row count is checked against the
     live table, for EVERY dataset, BEFORE any delete;
  3. (APPLY=1 only) delete from each draft, assert that exactly the targets left
     relative to the current release, and append the ledger rows.

Dry-run by default. Re-run with APPLY=1 to delete. Does not release.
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
    "withdraw_blotner_2026_12_31")
import redivis
from ledger import record

DATA = Path("/home/ben/Dropbox/projects/irw/data")
RESPONSES = {
    "item_response_warehouse_2": {f"autism_blotner_2025_{k}" for k in (
        "s1_aq", "s1_bes", "s1_tactics", "s1_views",
        "s2_acme", "s2_aq", "s2_ffmi", "s2_qcae")},
    "item_response_warehouse_6": {"blotner_2023_sd4_germany",
                                  "blotner_2023_sd4_usa"},
    "item_response_warehouse_8": {f"blotner_2026_{k}" for k in (
        "bes", "hexaco60", "lsrp", "people_pleasing", "svo")},
}
ITEMTEXT = {"blotner_2026_people_pleasing__items"}
ITEMTEXT_SHARDS = ["irw_text", "irw_text_2", "irw_text_3"]


def _retry(fn, *a, tries=5, **kw):
    """The SDK masks a throttle as AttributeError on a None response."""
    for i in range(tries):
        try:
            return fn(*a, **kw)
        except AttributeError:
            if i == tries - 1:
                raise
            time.sleep(5 * (i + 1))


def _ds(shard, version=None):
    user = redivis.user("datapages")
    return user.dataset(shard, version=version) if version else user.dataset(shard)


def _names(shard, version):
    names = {t.name for t in _retry(_ds(shard, version).list_tables)}
    if len(names) < 50:
        sys.exit(f"ABORT: {shard} {version} listed {len(names)} tables; "
                 "treating as a failed listing")
    return names


def _rows(path):
    op = gzip.open if path.suffix == ".gz" else open
    with op(path, "rt", newline="", encoding="utf-8") as fh:
        return sum(1 for _ in csv.reader(fh)) - 1


# 1. The premise.
published, plan = {}, {}
for shard, want in RESPONSES.items():
    published[shard] = _names(shard, "current")
    found = {n for n in published[shard] if "blotner" in n.lower()}
    if found != want:
        sys.exit(f"ABORT: {shard} serves {sorted(found)}, expected {sorted(want)}")
    plan[shard] = want
located = set()
for shard in ITEMTEXT_SHARDS:
    published[shard] = _names(shard, "current")
    found = {n for n in published[shard] if "blotner" in n.lower()}
    if found:
        plan[shard] = found
        located |= found
if located != ITEMTEXT:
    sys.exit(f"ABORT: item text found {sorted(located)}, expected {sorted(ITEMTEXT)}")
for shard, want in plan.items():
    print(f"{shard}: {len(published[shard])} published tables, {len(want)} target(s)")

# 2. Local copies BEFORE any delete.
rows_at = {}
for shard, want in plan.items():
    text = shard.startswith("irw_text")
    folder = DATA / ("itemtext" if text else "retired")
    folder.mkdir(parents=True, exist_ok=True)
    for name in sorted(want):
        dest = folder / (f"{name}.csv" if text else f"{name}.csv.gz")
        tbl = _ds(shard, "current").table(name)
        live_n = _retry(tbl.get).properties["numRows"]
        n = _rows(dest) if dest.exists() and dest.stat().st_size > 0 else -1
        if n != live_n:
            if text:
                _retry(tbl.download, str(dest), overwrite=True)
            else:
                raw = folder / f"{name}.csv"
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

# 3. Delete from each draft, assert, record.
for shard, want in plan.items():
    _retry(_ds(shard).create_next_version, if_not_exists=True)
    before = _names(shard, "next")
    todo = want & before
    for name in sorted(todo):
        _retry(_ds(shard, "next").table(name).delete)
    after = _names(shard, "next")
    assert before - after == todo, f"MISMATCH: {sorted(before - after)}"
    assert published[shard] - after == want, (
        f"{shard}: release would drop {sorted(published[shard] - after)}")
    print(f"OK: {shard} draft {len(before)} -> {len(after)} tables; "
          f"added since release: {sorted(after - published[shard])}")
    if todo:
        where = "data/itemtext" if shard.startswith("irw_text") else "data/retired"
        record(sorted(todo), dataset=shard, reason="author_request",
               refs="Ben 2026-12-31", rows={t: rows_at[t] for t in todo},
               note=f"the author asked not to be included; local copy in {where}",
               script=__file__)
        print(f"ledger: {len(todo)} row(s) appended")
