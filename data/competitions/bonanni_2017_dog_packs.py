"""Submissions between free-ranging dogs in five packs in Rome, from count matrices.

Source: https://doi.org/10.5061/dryad.34k42 (CC0 1.0), file
`1.Total_Number_of_Submissive_interactions_in_dog_packs.xlsx`. Paper: Bonanni et al. (2017), Behavioral Ecology
28, 1004-1020, 10.1093/beheco/arx059.

Each matrix counts how often the dog in the row performed a submissive gesture to the dog in the column. A
submission decides the encounter: the dog that receives it wins.

Choices:
- One row is one submissive interaction: a cell of n gives n equal rows (Ben, 2026-12-24). The ORDER AND THE DATES
  ARE UNKNOWN beyond the pack's study period; rows are in matrix order, so nothing that depends on sequence (Elo) can
  be read from them.
- agent_a = the dog that received the submission (winner), agent_b = the dog that submitted, so winner is always
  "agent_a" and there is no homefield column.
- Agents are <pack>:<dog>. Dogs only met others of their own pack, so the table is five unconnected groups.
- The sixth matrix, the Curva pack, is left out: its observations are included in the Fused pack, which was formed
  from it (the deposit's README).
- The deposit's matrices of aggressive and of dominance displays are not used: a display by one dog does not
  say that the other gave way.

Usage: python3 bonanni_2017_dog_packs.py <dir holding the xlsx> <output dir>
"""
import csv
import sys
from collections import Counter
from pathlib import Path

import openpyxl

TABLE = "bonanni_2017_dog_packs"
FILE = "1.Total_Number_of_Submissive_interactions_in_dog_packs.xlsx"
PACKS = ["La Rustica", "Corridoio", "Curva", "Fused", "Piazza", "Caraffa"]


def main(raw, out):
    ws = openpyxl.load_workbook(Path(raw) / FILE, data_only=True).worksheets[0]
    grid = [list(r) for r in ws.iter_rows(values_only=True)]
    head = next(i for i, r in enumerate(grid) if "Pack name" in r)
    rows, count, agents = [], Counter(), set()
    starts = [c for c, v in enumerate(grid[head]) if v == "Pack name"]
    assert [grid[head + 1][c] for c in starts] == PACKS
    for c, pack in zip(starts, PACKS):
        assert grid[head + 1][c + 2] == "Submission" and grid[head + 1][c + 3] == "Actor"
        dogs = []
        while c + 4 + len(dogs) < len(grid[head + 1]) and grid[head + 1][c + 4 + len(dogs)]:
            dogs.append(grid[head + 1][c + 4 + len(dogs)])
        body = grid[head + 2:head + 2 + len(dogs)]
        assert [r[c + 3] for r in body] == dogs and len(set(dogs)) == len(dogs), pack
        if pack == "Curva":
            continue
        for loser, r in zip(dogs, body):
            for winner, v in zip(dogs, r[c + 4:c + 4 + len(dogs)]):
                if v is None:
                    continue
                assert isinstance(v, int) and v >= 0 and (winner != loser or v == 0), (pack, winner, loser, v)
                rows += [[f"{pack}:{winner}", f"{pack}:{loser}", "agent_a", 1, 0, pack, grid[head + 1][c + 1]]] * v
                count[pack] += v
                if v:
                    agents |= {(pack, winner), (pack, loser)}
    print(f"{TABLE}: {len(rows)} submissions, {len(agents)} dogs, {dict(count)}")
    with open(Path(out) / f"{TABLE}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["agent_a", "agent_b", "winner", "score_a", "score_b", "pack", "study_period"])
        w.writerows(rows)


if __name__ == "__main__":
    main(*sys.argv[1:3])
