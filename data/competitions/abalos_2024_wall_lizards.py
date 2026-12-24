"""Contests between male wall lizards in ten enclosures.

Source: Abalos, J. et al., Dryad doi:10.5061/dryad.dv41ns26b, read from its Zenodo mirror, record
11350612, CC0 1.0 (Zenodo API, checked 2026-12-24), file contests_with_contest_score3.xlsx, 544
contests. Paper: Abalos, Perez i de Lanuza, Bartolome, Liehrmann, Aubret & Font (2024), Behavioral
Ecology 35(4), doi:10.1093/beheco/arae045.

Ninety males were released into ten enclosures, nine to each, and 86 of them appear in a contest.
agent_a = the winner, agent_b = the loser, so winner is always "agent_a", as in the family's other
animal tables.

Columns beyond the standard: enclosure, day (days since the experiment began), type (the source's
code for the kind of contest), and for each side display_*, bite_* and footshake_* (1 = shown).

Choices:
- No date: the source gives month and day without a year. No scores and no homefield column.
- Lizards only met others in their own enclosure, so the table is ten separate groups.
- Repeat contests between the same two animals on one day are kept; each has its own code.

Usage: python3 abalos_2024_wall_lizards.py <dir holding contests_with_contest_score3.xlsx> <output dir>
"""
import csv
import sys
from pathlib import Path

import pandas as pd


def main(raw, out):
    x = pd.read_excel(Path(raw) / "contests_with_contest_score3.xlsx", sheet_name="contests with contest score")
    assert len(x) == 544 and x.indexFight.is_unique
    df = pd.DataFrame({"agent_a": x.idW, "agent_b": x.idL, "winner": "agent_a", "enclosure": "e" + x.enc.astype(str), "day": x.realDay,
                       "type": x.type, "display_a": x.displayW, "display_b": x.displayL, "bite_a": x.biteW,
                       "bite_b": x.biteL, "footshake_a": x.fsW, "footshake_b": x.fsL})
    ##the family has no validator (irw_validate checks item/resp tables); structure asserted here
    assert df.notna().all().all() and (df.agent_a != df.agent_b).all()
    assert (df.agent_a.str.split("m").str[0] == df.enclosure).all() and (df.agent_b.str.split("m").str[0] == df.enclosure).all()
    print(f"{len(df)} contests, {len(set(df.agent_a) | set(df.agent_b))} lizards, {df.enclosure.nunique()} enclosures")
    with open(Path(out) / "abalos_2024_wall_lizards.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(df.columns)
        w.writerows(df.astype(object).where(df.notna(), "").itertuples(index=False))


if __name__ == "__main__":
    main(*sys.argv[1:3])
