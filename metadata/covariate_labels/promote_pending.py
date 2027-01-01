#!/usr/bin/env python3
"""Pipeline stage 23 of the covariate_labels generator (#1775): move labels
built for tables that were not live yet into the live files once they are.

A data PR adds tables that are not in metadata/metadata.csv until they are
released and the pipeline next runs, and ``build.py`` keeps live tables only.
So the PR runs ``build.py --pending <stem>``, which writes the new tables'
rows to the committed ``pending.csv`` and ``pending_coverage.csv``. This
stage reads those and metadata.csv only -- no harvest logs, no network -- so
it runs in CI, in the same pipeline run that makes the tables live:

* a pending table that is now live moves into ``metadata/covariate_labels.csv``
  and ``coverage.csv``, unless those already hold that table x covariate pair
  (then the live files win: they came from a fuller build);
* ``manual.csv`` rows for a live table whose pair is not in the live files
  yet are added, as ``build.py`` would add them;
* rows in the live files for a table that is no longer live (withdrawn) are
  dropped, as ``build.py`` would drop them;
* everything else in the pending files stays, waiting for its release.

Before this existed the gap ratchet failed main on the first pipeline run
after every release of a coded-covariate script (73 tables on 2026-12-16,
#3953), because nothing that runs after release could rebuild the labels.

    python3 metadata/covariate_labels/promote_pending.py
"""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
_spec = importlib.util.spec_from_file_location("covlab_build", HERE / "build.py")
cb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cb)


def promote(live, labels, coverage, pending, pending_coverage, manual):
    """Returns (labels, coverage, pending, pending_coverage, moved tables)."""
    labels = [r for r in labels if r["table"] in live]
    coverage = [r for r in coverage if r["table"] in live]
    have = {(r["table"], r["covariate"]) for r in labels} | {(r["table"], r["covariate"]) for r in coverage}
    moved = {r["table"] for r in pending + pending_coverage if r["table"] in live}
    labels = labels + [r for r in pending if r["table"] in live and (r["table"], r["covariate"]) not in have]
    coverage = coverage + [r for r in pending_coverage
                           if r["table"] in live and (r["table"], r["covariate"]) not in have]
    pending = [r for r in pending if r["table"] not in live]
    pending_coverage = [r for r in pending_coverage if r["table"] not in live]
    # build.py's own rule: a hand-entered pair is added unless the pair already has label rows.
    cb.add_manual(labels, coverage, manual, live)
    # A manual pair can also add a coverage row for a pair a build already recorded as
    # excluded; that is what build.py does too, so the two stay identical.
    labels.sort(key=lambda r: (r["table"], r["covariate"], cb.code_key(r["code"])))
    coverage.sort(key=lambda r: (r["table"], r["covariate"]))
    return labels, coverage, pending, pending_coverage, moved


def main():
    live = cb.read_live(REPO / "metadata" / "metadata.csv")
    out = REPO / "metadata" / "covariate_labels.csv"
    cov_path = HERE / "coverage.csv"
    labels0, coverage0 = cb.read_csv(out), cb.read_csv(cov_path)
    pending0, pending_cov0 = cb.read_csv(cb.PENDING), cb.read_csv(cb.PENDING_COVERAGE)
    labels, coverage, pending, pending_cov, moved = promote(
        live, list(labels0), list(coverage0), pending0, pending_cov0, cb.read_manual(HERE / "manual.csv"))
    if (labels, coverage) != (labels0, coverage0):
        cb.write_csv(out, labels, cb.COLUMNS)
        cb.write_csv(cov_path, coverage, cb.COVERAGE_COLUMNS)
    if (pending, pending_cov) != (pending0, pending_cov0):
        cb.write_csv(cb.PENDING, pending, cb.COLUMNS)
        cb.write_csv(cb.PENDING_COVERAGE, pending_cov, cb.COVERAGE_COLUMNS)
    waiting = {r["table"] for r in pending + pending_cov}
    dropped = {r["table"] for r in labels0 + coverage0} - live
    print(f"covariate_labels: {len(moved)} table(s) promoted from pending "
          f"({len(labels) - len(labels0)} label rows, {len(coverage) - len(coverage0)} coverage rows); "
          f"{len(waiting)} still waiting for release")
    for t in sorted(moved):
        print(f"  promoted {t}")
    for t in sorted(dropped):
        print(f"  dropped {t} (no longer live)")


if __name__ == "__main__":
    sys.exit(main())
