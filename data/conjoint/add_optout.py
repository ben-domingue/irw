#!/usr/bin/env python3
"""Add the opt-out flag (trial_optout, trial_optout_<name>) to built conjoint tables (#3681).

    python3 data/conjoint/add_optout.py table.csv [table.csv ...]

Run it after a table's build script and before the upload. Files are edited in
place; every other cell is written back as it was read. For each choice column
whose design_outcomes.csv row says `opt_out = yes`, in a table with two or more
profiles per task:

    1   the task was answered and no profile was chosen
    0   a profile was chosen
    NA  the choice was not answered

This is right only when "no profile chosen" can mean nothing but an offered
answer that picks no profile (neither, the status quo, no preference, don't
know). Tables where it can mean something else are in NOT_STATED and are left
without a flag. In a single-profile accept/reject table the flag would always be
1 - choice, so it is not added.
"""
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

#: Tables whose source does not state the opt-out, and why.
NOT_STATED = {
    "bari_2025_deposit_inclusion": "the reading of the rank codes, and so the no-product answer, is inferred",
    "bhandari_2026_clientelism_consumers": "'Both' and 'Neither' are each 0 on both profiles; the raw answer is in "
                                           "trial_choice_response / trial_wrong_response",
    "huebscher_2018_austerity_de": "'neither' is inferred from a 0 on both packages; no wording in the deposit",
    "huebscher_2018_austerity_es": "as huebscher_2018_austerity_de",
    "huebscher_2018_austerity_it": "as huebscher_2018_austerity_de",
    "huebscher_2018_austerity_pt": "as huebscher_2018_austerity_de",
    "huebscher_2018_austerity_uk": "as huebscher_2018_austerity_de",
    "mares_2020_lesser_evil": "response code 3 is undocumented",
    "pan_2025_diplomatic_visits": "the opt-out is inferred from tasks with neither politician chosen",
    "shockley_2024_qatar_residency": "35 tasks with no choice; rejecting both and skipping cannot be told apart",
    "visconti_2021_chile_candidates": "response code 3 is undocumented",
}


def optout_outcomes(table, records=HERE / "design_outcomes.csv"):
    """The choice columns of `table` whose design offered an opt-out."""
    with open(records, newline="", encoding="utf-8") as f:
        return [r["outcome"] for r in csv.DictReader(f) if r["table"] == table and r["opt_out"] == "yes"]


def add_flags(header, rows, outcomes):
    """(header, rows) with one flag per outcome, after the last trial_ column or at the end."""
    col = {c: i for i, c in enumerate(header)}
    if len({r[col["profile"]] for r in rows}) < 2:
        return header, rows, []
    added = []
    for o in outcomes:
        flag = "trial_optout" + o[len("choice"):]
        if flag in col:
            raise ValueError(f"{flag} is already in the table")
        task = {}
        for r in rows:
            task.setdefault((r[col["id"]], r[col["task"]]), []).append(r[col[o]])
        value = {}
        for k, v in task.items():
            got = [float(x) for x in v if x != ""]
            if got and (len(got) < len(v) or sum(got) not in (0, 1)):
                raise ValueError(f"{o}: task {k} is answered on some profiles only, or has several chosen")
            value[k] = "" if not got else str(int(sum(got) == 0))
        at = max([i for i, c in enumerate(header) if c.startswith("trial_")], default=len(header) - 1) + 1
        header = header[:at] + [flag] + header[at:]
        rows = [r[:at] + [value[r[col["id"]], r[col["task"]]]] + r[at:] for r in rows]
        col = {c: i for i, c in enumerate(header)}
        added.append(flag)
    return header, rows, added


def main(paths):
    if not paths:
        print(__doc__.strip())
        return 2
    for p in map(Path, paths):
        if p.stem in NOT_STATED:
            print(f"{p.stem}: no flag ({NOT_STATED[p.stem]})")
            continue
        outcomes = optout_outcomes(p.stem)
        if not outcomes:
            print(f"{p.stem}: no outcome with opt_out = yes in design_outcomes.csv")
            continue
        with open(p, newline="", encoding="utf-8") as f:
            header, *rows = csv.reader(f)
        header, rows, added = add_flags(header, rows, outcomes)
        if added:
            with open(p, "w", newline="", encoding="utf-8") as f:
                csv.writer(f, lineterminator="\n").writerows([header, *rows])
        print(f"{p.stem}: {', '.join(added) or 'single-profile design, no flag needed'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
