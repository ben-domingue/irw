"""Withdraw one table from each of the four exact-duplicate pairs in irw#3834.

Ben, 2026-12-14. Every pair is identical on all rows and columns.

  retired                              kept / successor
  QaSLu_lopez_2024                     QaSLU_Prado_2024 (has the build script; its item
                                       text matches the deposit's QaSLu-45 PDF)
  nelson2019_ipqrd                     nelson_2019_ipqrde
  schaap_2025_cbi_s                    schaap_2026_cbi (cites the paper; has siblings)
  PROMISPME_Forrest_2021_Family_Proxy  NOT its twin: the build wrote the CHILD data under
                                       this name. The parent-proxy data is live as
                                       forrest_2021_family_belonging_proxy and
                                       forrest_2021_family_involve_proxy.

Also withdraws the item text of the first two. Aborts unless each target still equals its
twin, and every table in KEEP is live. Asserts each draft lost exactly its targets.
Resumable. Dry run by default; APPLY=1 deletes from the DRAFTS, which must then be
RELEASED to take effect.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]
import irw_secrets  # noqa: E402

os.environ["REDIVIS_API_TOKEN"] = irw_secrets.load_write_token("withdraw_twins_3834")
import redivis  # noqa: E402
from ledger import record  # noqa: E402

OWNER = "datapages"
C, T = "item_response_warehouse", "irw_text"
BASE = ["id", "item", "resp"]
# (dataset, target, twin dataset, twin, columns compared, reason, note)
TARGETS = [
    (C, "QaSLu_lopez_2024", C, "QaSLU_Prado_2024", BASE, "duplicate",
     "identical to QaSLU_Prado_2024 (same deposit)"),
    (C, "PROMISPME_Forrest_2021_Family_Proxy", C, "PROMISPME_Forrest_2021_Family_Children",
     BASE, "wrong_data",
     "held the child self-report data, not the parent-proxy data; the proxy data is in "
     "forrest_2021_family_belonging_proxy and forrest_2021_family_involve_proxy"),
    (f"{C}_3", "nelson2019_ipqrd", f"{C}_3", "nelson_2019_ipqrde",
     BASE + ["cov_marital_status"], "duplicate",
     "identical to nelson_2019_ipqrde (same source file)"),
    (f"{C}_7", "schaap_2025_cbi_s", f"{C}_9", "schaap_2026_cbi", BASE, "duplicate",
     "identical to schaap_2026_cbi (same source file)"),
    # Item text: row counts only. The QaSLu wording differs, which is why Prado's is kept.
    (T, "qaslu_lopez_2024__items", T, "qaslu_prado_2024__items", None, "duplicate",
     "item text of a retired duplicate; qaslu_prado_2024__items has the deposit's wording"),
    (f"{T}_2", "nelson2019_ipqrd__items", f"{T}_2", "nelson_2019_ipqrde__items", None,
     "duplicate", "item text of a retired duplicate; same wording as nelson_2019_ipqrde__items"),
]
KEEP = [(f"{C}_4", "forrest_2021_family_belonging_proxy"),
        (f"{C}_4", "forrest_2021_family_involve_proxy")]


def ds(dataset, version):
    return redivis.organization(OWNER).dataset(dataset, version=version)


def names(dataset, version):
    return {t.name for t in ds(dataset, version).list_tables()}


def query(sql):
    return redivis.query(sql).to_pandas_dataframe()


def n_rows(dataset, table):
    return int(query(f"SELECT COUNT(*) AS n FROM `{OWNER}.{dataset}:current.{table}`")["n"].iloc[0])


def n_distinct_diff(a, b, cols):
    """Distinct rows in one table and not the other, both directions."""
    sel = ", ".join(f"CAST({c} AS STRING) AS {c}" for c in cols)
    q = [f"SELECT {sel} FROM `{OWNER}.{d}:current.{t}`" for d, t in (a, b)]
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

counts = {}
for d, t, td, tw, cols, _, _ in TARGETS:
    if t not in live[d]:
        sys.exit(f"ABORT: {t} is not live in {d}")
    a, b = n_rows(d, t), n_rows(td, tw)
    diff = n_distinct_diff((d, t), (td, tw), cols) if cols else 0
    if a != b or diff:
        sys.exit(f"ABORT: {t} {a:,} rows, {tw} {b:,}, {diff} rows differ; not the duplicate recorded")
    counts[t] = a
    print(f"{d}.{t} = {td}.{tw}: {a:,} rows" + (", contents identical" if cols else " each"))

if os.environ.get("APPLY") != "1":
    print("DRY RUN: nothing deleted. Re-run with APPLY=1.")
    sys.exit(0)

for d in sorted({x[0] for x in TARGETS}):
    rows = [x for x in TARGETS if x[0] == d]
    draft = open_draft(d)
    before = {t.name for t in draft.list_tables()}
    todo = {x[1] for x in rows} & before
    for t in sorted(todo):
        draft.table(t).delete()
    after = names(d, "next")
    assert before - after == todo and not {x[1] for x in rows} & after, \
        f"MISMATCH in {d}: removed {sorted(before - after)}"
    for _, _, td, tw, *_ in rows:
        assert td != d or tw in after, f"{tw} went missing from the {d} draft"
    for x in rows:
        if x[1] in todo:
            record([x[1]], dataset=d, reason=x[5], refs="#3834; Ben 2026-12-14",
                   rows={x[1]: counts[x[1]]}, note=x[6], script=__file__)
    print(f"OK {d}: removed {sorted(todo)}; {len(after)} tables left in the draft")
print("NOT released. The drafts must be published to take effect.")
