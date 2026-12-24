#!/usr/bin/env python3
##Ranking of seven definitions of open government by Canadian politicians, journalists and bloggers -> one table.
##Source: Wootten, G. W. and Kiss, S. J. (2018). "The Ambiguous Definition of Open Government: Parliamentarians,
##Journalists and Bloggers Define Open Government in Accordance With Their Interests", Canadian Journal of
##Political Science 52, 479-499 (doi 10.1017/s0008423918000446). Data: Borealis doi:10.5683/SP/R1ETCO, CC0 1.0.
##Files read: survey_16469_R_data_file.csv (LimeSurvey export, 781 rows, no header, single-quoted) with the
##column labels and value labels of 1_data_read_in.R, transcribed below (the R file is read as text, never run).
##
##Columns 15-21 of the export are "[Rank 1]" to "[Rank 7]" and the cell is the option placed there (b1-b7), so
##the position is the column. 373 rows have no mark in any of the seven and are not here; partial rankings are
##kept as recorded, unranked options having no row.
##
##Layout: id = the respondent re-keyed 1..n in file order (the survey's own id is dropped), task = 1, item = the
##option's English label from 1_data_read_in.R (French-language respondents saw a translation), resp = the
##position, 1 = first. cov_role (journalist, politician, blogger) and cov_survey_language (en, fr). The respondents
##come from small, publicly known professional groups, so sex, birth year, base, ideology, office held and dates are left out.
##
##Usage: python3 -I wootten_2018_open_government.py build <raw dir> <out dir>
##Table: wootten_2018_open_government.
from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rank_common import design_counts, fetch, upsert_design, write_table  # noqa: E402

TABLE = "wootten_2018_open_government"
DOI = "10.5683/SP/R1ETCO"
FILE = "survey_16469_R_data_file.csv"
URL = "https://borealisdata.ca/api/access/datafile/72916"
ITEMS = {
    "b1": "Politicians being accessible to the media to answer for their actions",
    "b2": "Having easy access to information like internal government documents, statistics and records",
    "b3": "A policy process that is responsive to public concerns",
    "b4": "Public debate about different policy alternatives",
    "b5": "Having access to technical officials and experts in the bureaucracy to explain complex details of policies",
    "b6": "Politicians using social media to engage in a dialogue with citizens",
    "b7": "Presenting citizens with the trade-offs associated with policy decisions"}
ROLE = {"d3a": "journalist", "d3b": "politician", "d3c": "blogger", "": ""}


def build(raw_dir: Path, out_dir: Path) -> None:
    with open(fetch(URL, raw_dir / FILE), newline="", encoding="utf-8") as f:
        data = list(csv.reader(f, quotechar="'"))
    rows, n, partial = [], 0, 0
    for r in data:
        marks = [(p, r[13 + p].strip()) for p in range(1, 8) if r[13 + p].strip()]
        if not marks:
            continue
        n += 1
        partial += len(marks) < 7
        rows += [{"id": n, "task": 1, "item": ITEMS[o], "resp": p, "cov_role": ROLE[r[25].strip()],
                  "cov_survey_language": r[2].strip()} for p, o in marks]
    write_table(out_dir / f"{TABLE}.csv", rows)
    counts = design_counts(rows)
    upsert_design({
        "table": TABLE, "source_file": FILE, "collection": DOI,
        "jurisdiction": "Canada (survey of parliamentarians, journalists and bloggers)", "date": "unknown",
        "office": "seven competing definitions of open government ranked in order",
        "method": "survey", "seats": "na", **counts, "n_ballots_cast": len(data), "n_ballots_eligible_est": n,
        "write_in_allowed": "no", "candidate_order": "unknown",
        "evidence": (f"Borealis {DOI} file {FILE} (id 72916), CC0 1.0; option text from 1_data_read_in.R (id 72921); "
                     f"paper Wootten and Kiss 2018, Canadian Journal of Political Science, 10.1017/s0008423918000446; "
                     f"date unknown (submission dates run from June 2014 to February 2015, no single day); seats na (a "
                     f"survey); {len(data)} rows in the export, {n} with at least one position filled, {partial} of them "
                     f"partial; candidate_order unknown (not recorded); counts computed by {TABLE}.py")})
    print(f"{TABLE}: {len(rows)} rows, {n} ids, {partial} partial")


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] != "build":
        sys.exit(f"usage: {TABLE}.py build <raw dir> <out dir>")
    build(Path(sys.argv[2]), Path(sys.argv[3]))
