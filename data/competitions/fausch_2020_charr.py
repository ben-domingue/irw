"""Contests between stream charr in two pools in Hokkaido, from win-loss count matrices.

Source: https://doi.org/10.5061/dryad.83bk3j9q4 (CC0 1.0), `Dominance_matrices.xlsx`, one sheet for
each of five pool-periods. Paper: Fausch, Nakano, Kitano, Kanno & Kim (2021), Journal of Animal Ecology 90,
515-527, 10.1111/1365-2656.13384 (online 2020).

The file's metadata: "The entries in each cell are the number of one-sided contests where the
winner (shown in the rows) excluded the loser (in columns) from the winner's defended space.
Encounters where neither fish won, called draws, were excluded."

Choices:
- One row is one contest: a cell of n gives n equal rows (Ben, 2026-12-24). The ORDER AND THE DATES ARE
  UNKNOWN; rows are in matrix order, so nothing that depends on sequence (Elo) can be read from them.
- agent_a = the winner, agent_b = the loser, so winner is always "agent_a" and there is no homefield column.
- Agents are <pool-period>:<fish>. The source's fish codes are a species letter (L or M) and a length in cm,
  with a letter added when two fish share one, so the same code in two sheets need not be the same fish. The five
  sheets are therefore five unconnected groups, although some fish in B1991early and B1991late are surely the same.
- species_a / species_b are that letter; benthic_a / benthic_b are 1 for fish the source marks "Benthic" (more
  than 25% of foraging from the stream bed). period is the pool-period.
- main() checks every row and column sum against the totals in the sheets.

Usage: python3 fausch_2020_charr.py <dir holding the xlsx> <output dir>
"""
import csv
import sys
from pathlib import Path

import openpyxl

TABLE = "fausch_2020_charr"
SHEETS = {"Pool A 1991": "A1991", "Pool A 1992": "A1992", "Pool B 1991 early": "B1991early",
          "Pool B 1991 late": "B1991late", "Pool B 1992": "B1992"}
EXPECTED = {"A1991": 219, "A1992": 159, "B1991early": 75, "B1991late": 117, "B1992": 191}


def main(raw, out):
    wb = openpyxl.load_workbook(Path(raw) / "Dominance_matrices.xlsx", data_only=True)
    assert set(wb.sheetnames) == set(SHEETS)
    rows, agents = [], set()
    for sheet, period in SHEETS.items():
        grid = [list(r) for r in wb[sheet].iter_rows(values_only=True)]
        top = next(i for i, r in enumerate(grid) if "Fish ID" in r)
        idc = grid[top].index("Fish ID")
        end = grid[top].index("Total")
        fish = grid[top][idc + 1:end]
        body = grid[top + 1:top + 1 + len(fish)]
        assert [r[idc] for r in body] == fish and len(set(fish)) == len(fish)
        # "Benthic" is written in the first cell of the row, which is the loser column of the top-ranked fish
        benthic = {r[idc]: int(r[idc + 1] == "Benthic") for r in body}
        n = [[0 if v in (None, "Benthic") else v for v in r[idc + 1:end]] for r in body]
        totals = grid[top + 1 + len(fish)]
        assert totals[idc] == "Total" and totals[idc + 1:end] == [sum(c) for c in zip(*n)], sheet
        assert [r[end] for r in body] == [sum(r) for r in n], sheet
        assert sum(map(sum, n)) == EXPECTED[period] and all(n[i][i] == 0 for i in range(len(n)))
        for i, w in enumerate(fish):
            for j, l in enumerate(fish):
                rows += [[f"{period}:{w}", f"{period}:{l}", "agent_a", 1, 0, period, w[0], l[0], benthic[w],
                          benthic[l]]] * n[i][j]
                if n[i][j]:
                    agents |= {(period, w), (period, l)}
    print(f"{TABLE}: {len(rows)} contests, {len(agents)} fish")
    with open(Path(out) / f"{TABLE}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["agent_a", "agent_b", "winner", "score_a", "score_b", "period", "species_a", "species_b", "benthic_a",
                    "benthic_b"])
        w.writerows(rows)


if __name__ == "__main__":
    main(*sys.argv[1:3])
