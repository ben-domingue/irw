"""irw_discover_monthly's old-term rotation (2026-12-16): the full run also
searches the least-recently-searched repo-mode terms from the log, and a
rotated term moves to the back of the queue once this script has logged it."""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from irw_discover_monthly import select_old_terms, old_term_since  # noqa: E402

FIELDS = ["date", "query", "output_file", "notes"]


def _write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow(dict(zip(FIELDS, r)))


def test_oldest_first_skips_article_modes_and_excluded(tmp_path):
    log = tmp_path / "log.csv"
    _write(log, [
        ("2026-07-01", "grit", "runs/candidates_a.csv", "repos sweep"),
        ("2026-06-01", "loneliness", "runs/candidates_b.csv", "repos sweep"),
        ("2026-05-01", "phq-9", "runs/plos_batch3_triage.csv", "plos batch"),
        ("2026-05-01", "gad-7", "runs/x.csv", "PMC lane"),
        ("2026-05-01", "[full] 125 terms x journals=all", "runs/y.csv", "summary"),
        ("2026-05-01", "Depression", "runs/candidates_c.csv", "repos sweep"),
        ("2026-04-01", "mattering", "runs/candidates_d.csv", "repos sweep"),
        ("2026-08-01", "mattering", "runs/candidates_e.csv", "repos sweep"),
    ])
    got = select_old_terms(10, {"depression"}, str(log))
    assert got == [("loneliness", "2026-06-01"), ("grit", "2026-07-01"),
                   ("mattering", "2026-08-01")]
    assert select_old_terms(1, set(), str(log)) == [("Depression", "2026-05-01")]
    assert select_old_terms(0, set(), str(log)) == []


def test_rotated_term_moves_to_back(tmp_path):
    log = tmp_path / "log.csv"
    _write(log, [
        ("2026-06-01", "a", "runs/candidates_a.csv", "repos"),
        ("2026-07-01", "b", "runs/candidates_b.csv", "repos"),
        ("2026-12-16", "a", "runs/monthly_candidates_full_2026-12-16.csv",
         "monthly automated run; old-term rotation; 0 candidates; sources=osf,dataverse,datacite; since=2026-06-01"),
    ])
    assert [t for t, _ in select_old_terms(2, set(), str(log))] == ["b", "a"]


def test_since_uses_monthly_watermark_else_earlier_of_hand_date_and_lookback(tmp_path):
    log = tmp_path / "log.csv"
    _write(log, [
        ("2026-11-20", "a", "runs/candidates_a.csv", "repos"),
        ("2026-12-01", "b", "runs/monthly_candidates_full_2026-12-01.csv",
         "monthly automated run; 0 candidates; sources=osf,dataverse,datacite; since=2026-09-01"),
    ])
    srcs = {"osf", "dataverse", "datacite"}
    # hand run is newer than the lookback: the lookback wins (searches more)
    assert old_term_since("a", "2026-11-20", srcs, "2026-09-17", str(log)) == "2026-09-17"
    # hand run is older than the lookback: the hand run's date wins
    assert old_term_since("a", "2026-06-01", srcs, "2026-09-17", str(log)) == "2026-06-01"
    # a covering monthly row is a real watermark
    assert old_term_since("b", "2026-06-01", srcs, "2026-09-17", str(log)) == "2026-12-01"
    # but not for a wider source set it never searched
    assert old_term_since("b", "2026-06-01", srcs | {"zenodo"}, "2026-09-17", str(log)) == "2026-06-01"
