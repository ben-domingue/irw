"""Remove one of the two pooled source studies from the live imps2025_hf table.

imps2025_hf (Hearts and Flowers, built for the IMPS 2025 datathon) pools two
studies, which separate cleanly on the `cohort` column:

  cohort == "plus"  806 ids, 59,411 rows, grades 3-5   -> REMOVED
  cohort == "k"     1,669 ids, 55,412 rows, Pre-K/TK    -> kept (ids prefixed "k ")

The "plus" study is removed because it may not be redistributed (reason
`consent` in the ledger). The build script, data/imps2025_hf.R, is changed in
the same pull request to read the "k" study only, so a rebuild cannot bring the
removed rows back.

WHY FROM THE PUBLISHED TABLE. The table is filtered from what is live rather
than rebuilt, so every kept row is byte-for-byte what users already have. The
published CSV is downloaded with table.download() and filtered with the csv
module because IRW's null is the literal string "NA", which a pandas round-trip
would turn into an empty cell (see withdraw_bfi2.py); the kept lines are then
written out verbatim, so the header quoting and line endings are unchanged too. push_one then replaces
the table (delete, recreate, upload; the description is kept) and confirms the
row count with count(*).

Historical versions of item_response_warehouse_2 up to the last release still
serve the removed rows; see irw#2282.

Dry-run by default; re-run with APPLY=1. Takes effect when Ben releases the draft.
"""
import csv
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import irw_secrets
os.environ["REDIVIS_API_TOKEN"] = irw_secrets.load_write_token("redact_imps2025_hf_plus")
import redivis
from red_up.push import push_one
import ledger

OWNER = "datapages"
SHARD = "item_response_warehouse_2"
NAME = "imps2025_hf"
DROP_COHORT = "plus"
KEEP_COHORT = "k"
EXPECT_TOTAL, EXPECT_DROP, EXPECT_KEEP = 114_823, 59_411, 55_412
EXPECT_DROP_IDS, EXPECT_KEEP_IDS = 806, 1_669
SCRATCH = Path(os.environ.get("SCRATCH", "/tmp/redact_imps2025_hf_plus"))

apply = os.environ.get("APPLY") == "1"
cur = redivis.user(OWNER).dataset(SHARD, version="current")
if not cur.table(NAME).exists():
    sys.exit(f"ABORT: {NAME} is not published in {SHARD}")

SCRATCH.mkdir(parents=True, exist_ok=True)
src = SCRATCH / f"{NAME}.orig.csv"
out = SCRATCH / f"{NAME}.csv"
cur.table(NAME).download(str(src), overwrite=True)

with open(src, newline="") as fh:
    rows = list(csv.reader(fh))
header, body = rows[0], rows[1:]
for col in ("id", "cohort"):
    if col not in header:
        sys.exit(f"ABORT: {NAME} has no `{col}` column: {header}")
ci, ii = header.index("cohort"), header.index("id")

cohorts = {r[ci] for r in body}
if cohorts != {DROP_COHORT, KEEP_COHORT}:
    sys.exit(f"ABORT: unexpected cohort values {sorted(cohorts)}")
kept = [r for r in body if r[ci] == KEEP_COHORT]
dropped = [r for r in body if r[ci] == DROP_COHORT]
kept_ids = {r[ii] for r in kept}
dropped_ids = {r[ii] for r in dropped}

assert len(body) == EXPECT_TOTAL, f"published rows {len(body):,} != {EXPECT_TOTAL:,}"
assert len(dropped) == EXPECT_DROP, f"rows to drop {len(dropped):,} != {EXPECT_DROP:,}"
assert len(kept) == EXPECT_KEEP, f"rows to keep {len(kept):,} != {EXPECT_KEEP:,}"
assert len(dropped_ids) == EXPECT_DROP_IDS, f"ids to drop {len(dropped_ids)}"
assert len(kept_ids) == EXPECT_KEEP_IDS, f"ids to keep {len(kept_ids)}"
assert not kept_ids & dropped_ids, "an id appears in both studies"
assert all(i.startswith("k ") for i in kept_ids), "a kept id lacks the 'k ' prefix"

# Write the kept lines of the published file verbatim (its header is quoted and
# its line ending is LF; a csv.writer would change both). This is only safe if
# every record is one physical line, so check that first.
orig_lines = src.read_text().splitlines()
assert len(orig_lines) == len(rows), "a quoted field spans lines; filter by line is unsafe"
orig_kept = [ln for ln, r in zip(orig_lines[1:], body) if r[ci] == KEEP_COHORT]
out.write_text("\n".join([orig_lines[0]] + orig_kept) + "\n")

# What stays must be exactly the original kept rows, cell for cell and in order,
# and no row of the removed study may survive.
with open(out, newline="") as fh:
    back = list(csv.reader(fh))
assert back[0] == header, "header changed"
assert back[1:] == kept, "kept rows changed in the round trip"
assert not any(r[ci] == DROP_COHORT for r in back[1:]), "a removed row survived"
assert out.read_text().splitlines() == [orig_lines[0]] + orig_kept, "not byte-identical"

print(f"published {NAME}: {len(body):,} rows, {len(kept_ids) + len(dropped_ids):,} ids")
print(f"  remove cohort={DROP_COHORT!r}: {len(dropped):,} rows, {len(dropped_ids):,} ids")
print(f"  keep   cohort={KEEP_COHORT!r}: {len(kept):,} rows, {len(kept_ids):,} ids")
print(f"  wrote {out}")

if not apply:
    print("\nDRY RUN: nothing uploaded, no draft opened. Re-run with APPLY=1.")
    sys.exit(0)

base = redivis.user(OWNER).dataset(SHARD)
base.create_next_version(if_not_exists=True)
nxt = redivis.user(OWNER).dataset(SHARD, version="next")
before = {t.name for t in nxt.list_tables(max_results=5000)}
if NAME not in before:
    sys.exit(f"ABORT: {NAME} is not in the {SHARD} draft")

# Replace only a draft copy that still matches what was published, so a pending
# change to this table from another session is never overwritten.
live = cur.table(NAME).get().properties
draft = nxt.table(NAME).get().properties
for key in ("numRows", "hash"):
    if live.get(key) != draft.get(key):
        sys.exit(f"ABORT: {NAME} differs in the draft ({key}: "
                 f"{draft.get(key)} vs published {live.get(key)})")

res = push_one(nxt, out, NAME, EXPECT_KEEP)
if res.error:
    sys.exit(f"ABORT: replace failed for {NAME}: {res.error}")
print(f"replaced: {NAME} -- {res.actual:,} rows confirmed by count(*)")
after = {t.name for t in redivis.user(OWNER).dataset(SHARD, version="next").list_tables(max_results=5000)}
assert after == before, "unexpected table-set change in the draft"

ledger.record([NAME], dataset=SHARD, reason="consent", kind="partial",
              refs="#2282", rows={NAME: EXPECT_DROP},
              note=f"removed one of two pooled source studies (cohort == {DROP_COHORT!r}, "
                   f"{EXPECT_DROP} rows, {EXPECT_DROP_IDS} ids); "
                   f"cohort == {KEEP_COHORT!r} kept ({EXPECT_KEEP} rows)",
              script=__file__)
print(f"\nOK: {NAME} replaced in the {SHARD} draft; ledger row written.")
