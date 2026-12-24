"""Agonistic encounters between sicklefin lemon sharks competing for bait.

Source: Brena, P. F. et al., Dryad doi:10.5061/dryad.4dp8c, read from its Zenodo mirror, record
4973494, CC0 1.0 (Zenodo API, checked 2026-12-24), file _BehaviorsNEW.ods, 368 encounters. Paper:
Brena, Mourier, Planes & Clua (2018), Proceedings of the Royal Society B 285(1875), 20180006,
doi:10.1098/rspb.2018.0006.

Free-ranging sharks were drawn together with bait. One row is one encounter that the source gives a
winner and a loser. agent_a = the winner, agent_b = the loser, so winner is always "agent_a", as in the
family's other animal tables. Agents are the source's codes: F or M for the sex and a number.

Columns beyond the standard: day (the source's day number, 1-51), time (the source's clock within the
day, unit not stated), behavior (Give way, Withdrawal, Display, Approach, Ram or Charge; the source
spells the second "Withrawal").

Choices: 5 rows repeat an earlier one in every column and are kept. No calendar date in the source.
No scores and no homefield column.

Usage: python3 brena_2018_sharks.py <dir holding _BehaviorsNEW.ods> <output dir>
"""
import csv
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

T = "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}"


def main(raw, out):
    root = ElementTree.fromstring(zipfile.ZipFile(Path(raw) / "_BehaviorsNEW.ods").read("content.xml"))
    rows = []
    for row in root.iter(T + "table-row"):
        cells = []
        for c in row:
            cells += ["".join(c.itertext()).strip()] * min(int(c.get(T + "number-columns-repeated", "1")), 5)
        if any(cells):
            rows.append(cells[:5])
    assert rows[0] == ["DAY", "TIME", "WINNER", "BEHAVIOR", "LOSER"] and len(rows) == 369
    data = [[w, l, "agent_a", d, t, b.replace("Withrawal", "Withdrawal")] for d, t, w, b, l in rows[1:]]
    ##the family has no validator (irw_validate checks item/resp tables); structure asserted here
    assert all(all(r) and r[0] != r[1] and r[0][0] in "FM" and r[1][0] in "FM" for r in data)
    with open(Path(out) / "brena_2018_sharks.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["agent_a", "agent_b", "winner", "day", "time", "behavior"])
        w.writerows(data)
    print(f"{len(data)} encounters, {len({x for r in data for x in r[:2]})} sharks")


if __name__ == "__main__":
    main(*sys.argv[1:3])
