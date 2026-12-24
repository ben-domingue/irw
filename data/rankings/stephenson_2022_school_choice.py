#!/usr/bin/env python3
##Submitted preference reports in a school-choice laboratory experiment -> one IRW rankings table.
##Source: Stephenson, D. (2022). "Assignment feedback in school choice mechanisms", Experimental Economics 25,
##1467-1491 (doi 10.1007/s10683-022-09767-6). Data: Zenodo doi:10.5281/zenodo.6791431, CC BY 4.0 (the same
##files are Dryad doi:10.5061/dryad.r7sqv9sfk). File read: Analysis.zip, member Analysis/data/PeriodData.csv
##(5,184 rows: 18 sessions x 12 periods x 24 subjects), the author's cut of SchoolChoiceData.csv at second 60,
##the end of each period.
##
##In each 60-second period a subject could change the report at any time; the report standing at the end of the
##period decided the assignment, and that final report is the ranking in this table. Reports made earlier in a
##period are not here. The options are three schools, "a", "b" and "c" on screen, each with 8 places.
##
##Coding of `report` (1-6): 1 abc, 2 acb, 3 bac, 4 bca, 5 cab, 6 cba. No data file prints the key, but the experiment's
##own server program holds it: Program.zip of the deposit, SchoolChoiceServer.exe, has the strings "Reports", abc,
##acb, bac, bca, cab, cba one after another in that order (searched as bytes, never run). Also checked by replaying the three mechanisms (Boston, deferred acceptance, top trading cycles) on the coded reports, the
##priorities in PeriodData.r and the lottery numbers: with this key all 5,184 recorded assignments are
##reproduced, and swapping 1/2 or 3/4 breaks hundreds. Swapping 5 and 6 changes no assignment
##(322 of 5,184 reports), so for those two codes the key rests on the program.
##
##These are STRATEGIC reports, not sincere preferences: truth-telling is not always optimal under Boston or
##under the priorities used, and the true payoff order is known and kept as trial_true_order.
##
##Layout: id = subject re-keyed across sessions (the source numbers subjects 1-24 within a session), task = the
##period 1-12, item = the school (a, b, c), resp = its position in the final report. cov_session, cov_mechanism
##(boston, defAccept, topTrading) and cov_feedback (realTime, discrete) are fixed within a subject; trial_type
##(the subject's payoff and priority type that period), trial_true_order and trial_lottery vary by period.
##
##Usage: python3 -I stephenson_2022_school_choice.py build <raw dir> <out dir>
##Table: stephenson_2022_school_choice.
from __future__ import annotations

import csv
import io
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rank_common import design_counts, fetch, upsert_design, write_table  # noqa: E402

TABLE = "stephenson_2022_school_choice"
DOI = "10.5281/zenodo.6791431"
URL = "https://zenodo.org/records/6791431/files/Analysis.zip?download=1"
MEMBER = "Analysis/data/PeriodData.csv"
REPORTS = {1: "abc", 2: "acb", 3: "bac", 4: "bca", 5: "cab", 6: "cba"}


def build(raw_dir: Path, out_dir: Path) -> None:
    with zipfile.ZipFile(fetch(URL, raw_dir / "Analysis.zip")) as z, z.open(MEMBER) as f:
        data = list(csv.DictReader(io.TextIOWrapper(f, encoding="utf-8")))
    if len(data) != 18 * 12 * 24:
        raise ValueError(f"{len(data)} rows, expected 5,184")
    ids: dict[tuple, int] = {}
    for key in sorted({(int(r["session"]), int(r["subject"])) for r in data}):
        ids[key] = len(ids) + 1
    rows, truthful = [], 0
    for r in sorted(data, key=lambda r: (int(r["session"]), int(r["subject"]), int(r["period"]))):
        truthful += r["report"] == r["truth"]
        base = {"cov_session": r["session"], "cov_mechanism": r["mechanism"], "cov_feedback": r["feedback"],
                "trial_type": r["type"], "trial_true_order": REPORTS[int(r["truth"])], "trial_lottery": r["lotto"]}
        for pos, school in enumerate(REPORTS[int(r["report"])], start=1):
            rows.append({"id": ids[int(r["session"]), int(r["subject"])], "task": int(r["period"]),
                         "item": school, "resp": pos, **base})
    write_table(out_dir / f"{TABLE}.csv", rows)
    counts = design_counts(rows)
    upsert_design({
        "table": TABLE, "source_file": f"Analysis.zip:{MEMBER}", "collection": DOI,
        "jurisdiction": "laboratory experiment (18 sessions of 24 subjects)", "date": "unknown",
        "office": "three schools (a, b, c) ranked in the report standing at the end of each of 12 periods",
        "method": "rank_order_list", "seats": "na", **counts, "n_ballots_cast": len(ids),
        "n_ballots_eligible_est": len(ids), "write_in_allowed": "no", "candidate_order": "unknown",
        "evidence": (f"Zenodo {DOI} file Analysis.zip, CC BY 4.0; design from the deposit's README.txt and "
                     f"SchoolChoiceInstructions.pdf; paper Stephenson 2022, Experimental Economics 25, "
                     f"10.1007/s10683-022-09767-6; date unknown (not stated in the deposit); seats na (each school has 8 "
                     f"places, set per session, not an election); the report codes 1-6 are "
                     f"abc, acb, bac, bca, cab, cba, the order in which SchoolChoiceServer.exe in the deposit's "
                     f"Program.zip lists them; the key also reproduces all 5,184 recorded assignments when the mechanisms are "
                     f"replayed (a check that does not separate 5 from 6); {truthful} of {len(data)} "
                     f"reports equal the true order; candidate_order unknown (whether the six reports sat in the same order on every screen is not stated); "
                     f"counts computed by {TABLE}.py")})
    print(f"{TABLE}: {len(rows)} rows, {counts['n_ballots_with_marks']} ids, truthful {truthful}/{len(data)}")


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] != "build":
        sys.exit(f"usage: {TABLE}.py build <raw dir> <out dir>")
    build(Path(sys.argv[2]), Path(sys.argv[3]))
