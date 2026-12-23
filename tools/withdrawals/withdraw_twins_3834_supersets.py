"""Withdraw the poorer table from each of the 12 superset pairs in irw#3834.

Ben, 2026-12-20: where two tables hold the same responses and one has every column of
the other plus more, retire the poorer one. In each pair below the kept table has all
of the retired table's columns and extra covariates; the nine PROMISPME tables also
carry rows with an empty `resp` that the kept tables drop.

  retired                                    kept
  CFC_Balaji_2019                            parc_balaji_2017
  ribar_2026_delta, ribar_2026_bfi2          deltarum_2026_delta, deltarum_2026_bfi2
  PROMISPME_Forrest_2021_<bank>_<edition>    forrest_2021_<bank>_<edition>  (9 pairs)

None of the 12 has a live item-text table. Aborts unless, for each pair, the kept table
has every column of the retired one and the non-empty responses agree on every shared
column, in both directions. Asserts each draft lost exactly its targets.

Local copies first (standing rule, Ben 2026-12-21). SNAPSHOT=1 downloads each retired
table to data/retired/<table>.csv.gz (Dropbox, not git) and checks its row count against
the published table; APPLY=1 refuses to delete a table that has no verified copy. No
recipe: each kept table holds every column and response of the one retired.

Resumable, across releases too: a target that has already left `current` and has its
ledger row is skipped (RELEASED names the version that last held it, for the copy).
Dry run by default; APPLY=1 deletes from the DRAFTS, which must then be RELEASED to
take effect.
"""
import csv
import gzip
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]
import irw_secrets  # noqa: E402

os.environ["REDIVIS_API_TOKEN"] = irw_secrets.load_write_token("withdraw_twins_3834_supersets")
import redivis  # noqa: E402
from ledger import LEDGER, record  # noqa: E402

OWNER = "datapages"
C = "item_response_warehouse"
REFS = "#3834; Ben 2026-12-20"
FORREST = [("Strength_Proxy", "strength_proxy"), ("Strength_Children", "strength_child"),
           ("PosAff_Proxy", "positive_affect_proxy"), ("MP_Proxy", "meaning_purpose_proxy"),
           ("LS_Proxy", "life_satisfaction_proxy"), ("Psych_Proxy", "psych_stress_proxy"),
           ("MP_Children", "meaning_purpose_child"), ("LS_Children", "life_satisfaction_child"),
           ("Psych_Children", "psych_stress_child")]
# (dataset, target, twin dataset, twin)
TARGETS = [(C, "CFC_Balaji_2019", C, "parc_balaji_2017"),
           (f"{C}_9", "ribar_2026_delta", f"{C}_10", "deltarum_2026_delta"),
           (f"{C}_9", "ribar_2026_bfi2", f"{C}_10", "deltarum_2026_bfi2")]
TARGETS += [(C, f"PROMISPME_Forrest_2021_{a}", f"{C}_4", f"forrest_2021_{b}") for a, b in FORREST]
# Tables of the same builds that are NOT retired here and have to survive.
KEEP = [(C, f"PROMISPME_Forrest_2021_{x}") for x in
        ("Family_Children", "GHGlobal_Children", "GHGlobal_Proxy", "Physical_Children",
         "Physical_Proxy", "PosAff_Children")]
# Targets that have already left `current`, and the release that last held them.
RELEASED = {"ribar_2026_delta": "v2.0", "ribar_2026_bfi2": "v2.0"}
LOCAL = Path("/home/ben/Dropbox/projects/irw/data/retired")
MODE = ("apply" if os.environ.get("APPLY") == "1"
        else "snapshot" if os.environ.get("SNAPSHOT") == "1" else "dry")
NONEMPTY = "resp IS NOT NULL AND CAST(resp AS STRING) NOT IN ('NA', '')"


def ds(dataset, version):
    return redivis.organization(OWNER).dataset(dataset, version=version)


def names(dataset, version):
    return {t.name for t in ds(dataset, version).list_tables()}


def columns(dataset, table):
    return {v.name for v in ds(dataset, "current").table(table).list_variables()}


def query(sql):
    return redivis.query(sql).to_pandas_dataframe()


def n_rows(dataset, table, where="TRUE", version="current"):
    return int(query(f"SELECT COUNT(*) AS n FROM `{OWNER}.{dataset}:{version.replace('.', '_')}"
                     f".{table}` WHERE {where}")["n"].iloc[0])


def has_copy(dataset, table, version="current"):
    """True if data/retired holds a copy whose row count equals the published table's.
    SNAPSHOT=1 downloads a missing one first."""
    dest = LOCAL / f"{table}.csv.gz"
    if not dest.exists() and MODE == "snapshot":
        LOCAL.mkdir(parents=True, exist_ok=True)
        tmp = LOCAL / f"{table}.csv.part"
        ds(dataset, version).table(table).download(str(tmp), overwrite=True)
        with open(tmp, "rb") as src, gzip.open(str(dest) + ".part", "wb") as out:
            shutil.copyfileobj(src, out, 1 << 22)
        os.replace(str(dest) + ".part", dest)
        tmp.unlink()
    if not dest.exists():
        print(f"  {table}: NO local copy")
        return False
    with gzip.open(dest, "rt", newline="", encoding="utf-8") as fh:
        n_local = sum(1 for _ in csv.reader(fh)) - 1
    n_pub = n_rows(dataset, table, version=version)
    if n_local != n_pub or n_local <= 0:
        sys.exit(f"ABORT: {dest} has {n_local:,} rows, {table} at {version} has {n_pub:,}")
    print(f"  {table}: local copy matches {version} ({n_local:,} rows)")
    return True


def n_distinct_diff(a, b, cols):
    """Distinct non-empty-response rows in one table and not the other, both directions."""
    sel = ", ".join(f"CAST({c} AS STRING) AS {c}" for c in cols)
    q = [f"SELECT {sel} FROM `{OWNER}.{d}:current.{t}` WHERE {NONEMPTY}" for d, t in (a, b)]
    return int(query(f"SELECT (SELECT COUNT(*) FROM ({q[0]} EXCEPT DISTINCT {q[1]})) + "
                     f"(SELECT COUNT(*) FROM ({q[1]} EXCEPT DISTINCT {q[0]})) AS n")["n"].iloc[0])


def open_draft(dataset):
    # The SDK indexes properties["nextVersion"], which the API omits when no draft is open.
    d = redivis.organization(OWNER).dataset(dataset)
    d.get()
    d.properties.setdefault("nextVersion", None)
    d.create_next_version(if_not_exists=True)
    return ds(dataset, "next")


live = {d: names(d, "current") for d in
        {x[0] for x in TARGETS} | {x[2] for x in TARGETS} | {k[0] for k in KEEP}}
for d, t in KEEP + [(x[2], x[3]) for x in TARGETS]:
    if t not in live[d]:
        sys.exit(f"ABORT: {t} is not live in {d}; it has to survive this")

with LEDGER.open(newline="") as fh:
    ledgered = {r["table"] for r in csv.DictReader(fh)}
counts, notes, no_copy = {}, {}, []
for d, t, td, tw in TARGETS:
    if t not in live[d]:
        if t not in RELEASED or t not in ledgered:
            sys.exit(f"ABORT: {t} is not live in {d} and is not recorded as released")
        print(f"{d}.{t} already left current (ledger row present); skipped")
        has_copy(d, t, RELEASED[t])
        continue
    ca, cb = columns(d, t), columns(td, tw)
    if ca - cb:
        sys.exit(f"ABORT: {t} has columns {tw} lacks: {sorted(ca - cb)}; not a superset pair")
    a, b = n_rows(d, t, NONEMPTY), n_rows(td, tw, NONEMPTY)
    diff = n_distinct_diff((d, t), (td, tw), sorted(ca))
    if a != b or diff:
        sys.exit(f"ABORT: {t} {a:,} non-empty rows, {tw} {b:,}, {diff} rows differ; "
                 "not the pair recorded")
    counts[t] = n_rows(d, t)
    empty = counts[t] - a
    notes[t] = (f"same responses as {tw}, which also has {', '.join(sorted(cb - ca))}"
                + (f"; {empty:,} rows with an empty resp dropped" if empty else ""))
    print(f"{d}.{t} ({counts[t]:,} rows, {empty:,} empty) is contained in {td}.{tw}: "
          f"{a:,} non-empty rows agree on {sorted(ca)}; kept table adds {sorted(cb - ca)}")
    if not has_copy(d, t):
        no_copy.append(t)

if MODE != "apply":
    print(f"{'SNAPSHOT' if MODE == 'snapshot' else 'DRY RUN'}: nothing deleted, no draft "
          f"opened. {len(no_copy)} pending target(s) without a local copy in {LOCAL}.")
    sys.exit(0)
if no_copy:
    sys.exit(f"ABORT: no local copy for {no_copy}; run with SNAPSHOT=1 first")

failed = []
pending = [x for x in TARGETS if x[1] in counts]  # released targets need no draft
for d in sorted({x[0] for x in pending}):
    rows = [x for x in pending if x[0] == d]
    try:
        draft = open_draft(d)
    except Exception as exc:  # a draft that will not open blocks only its own dataset
        failed.append(d)
        print(f"SKIPPED {d}: could not open a draft ({exc}); nothing deleted there. Re-run.")
        continue
    before = {t.name for t in draft.list_tables()}
    todo = {x[1] for x in rows} & before
    for t in sorted(todo):
        draft.table(t).delete()
    after = names(d, "next")
    assert before - after == todo and not {x[1] for x in rows} & after, \
        f"MISMATCH in {d}: removed {sorted(before - after)}"
    for kd, kt in KEEP + [(x[2], x[3]) for x in rows]:
        assert kd != d or kt in after, f"{kt} went missing from the {d} draft"
    for x in rows:
        if x[1] in todo:
            record([x[1]], dataset=d, reason="duplicate", refs=REFS,
                   rows={x[1]: counts[x[1]]}, note=notes[x[1]], script=__file__)
    print(f"OK {d}: removed {sorted(todo)}; {len(after)} tables left in the draft")
print("NOT released. The drafts must be published to take effect.")
if failed:
    sys.exit(f"INCOMPLETE: {failed} still to do")
