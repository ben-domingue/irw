"""Published dominance matrices of 83 species names, typed in from the literature.

Source: https://doi.org/10.5061/dryad.f76f2 (CC0 1.0), `ShizukaMcDonald_Data.zip` (172 matrices from 111
publications) and `Metadata.csv`. Paper: Shizuka & McDonald (2015), "The network motif architecture of dominance
hierarchies", Journal of the Royal Society Interface 12, 20150080, 10.1098/rsif.2015.0080.

The deposit's README: "the cell values represent the number of times the row individual 'beats' the column individual.
Thus, in cases where the data represents direct aggression, the row individual displayed aggression towards the column
individuals. However, where the data represents submissive displays, the row individual received the display".
The authors left out groups of fewer than 6 animals and kept one matrix where a group had several.

Choices:
- One row is one contest: a cell of n gives n equal rows (Ben, 2026-12-24). The ORDER AND THE DATES ARE UNKNOWN; rows
  are in matrix order, so nothing that depends on sequence (Elo) can be read from them.
- One table for all matrices, with `matrix` naming the source's file. Animals only meet others in their own matrix, so
  it is that many unconnected groups; many are small, so fit a matrix at a time.
- agent_a = the winner, agent_b = the loser, so winner is always "agent_a" and there is no homefield column.
- Agents are <matrix>:<animal>, animals as labelled in the matrix's header.
- species (spelling as in the source, outdated in places), taxon and setting are the source's.
- Left out, see SKIP: matrices of groups that other IRW tables already cover, matrices that count an animal beating
  itself, and one whose species does not fit its paper.

Usage: python3 shizuka_2015_dominance.py <dir holding the zip and Metadata.csv> <output dir>
"""
import csv
import io
import sys
import zipfile
from pathlib import Path

TABLE = "shizuka_2015_dominance"
SKIP = {
    "Holekamp1991-1": "Talek hyenas, in talek_hyenas_females_1988_2015 and _males_",
    "Holekamp1993-1a": "Talek hyenas, in talek_hyenas_females_1988_2015 and _males_",
    "Murray2007-3": "Gombe females, in gombe_chimpanzees_females_1969_2013",
    "Blatrix2004-1": "76 contests of an animal with itself: columns shifted in typing",
    "Fairbanks1994-3": "8 contests of an animal with itself",
    "Wittemeyer2007-1": "species given as Pan troglodytes, paper is about African elephants",
}


def main(raw, out):
    raw = Path(raw)
    with open(raw / "Metadata.csv", newline="", encoding="mac_roman") as fh:
        meta = list(csv.DictReader(fh))
    assert len(meta) == 172
    zf = zipfile.ZipFile(raw / "ShizukaMcDonald_Data.zip")
    rows, agents, used, sizes, skipped = [], set(), [], [], set()
    for m in meta:
        name = m["File.Name"].strip().removesuffix(".csv")
        text = zf.read(f"ShizukaMcDonald_Data/{name}.csv").decode("mac_roman")
        grid = [r for r in csv.reader(io.StringIO(text.replace("\r\n", "\n").replace("\r", "\n"))) if any(map(str.strip, r))]
        animals = [c.strip() for c in grid[0][1:]]
        n = [[int(c) if c.strip() not in ("", "NA") else 0 for c in r[1:]] for r in grid[1:]]
        assert len(n) == len(animals) == len(set(animals)) and all(len(r) == len(animals) for r in n), name
        labels = [r[0].strip() for r in grid[1:]]
        # one row label is mistyped in the source (x090 for x09)
        assert labels == animals or name == "Zine2000-1" and [v.replace("x090", "x09") for v in labels] == animals, name
        own = sum(n[i][i] for i in range(len(n)))
        if name in SKIP:
            skipped.add(name)
            continue
        assert own == 0, name
        for w, r in zip(animals, n):
            for l, k in zip(animals, r):
                assert k >= 0
                rows += [[f"{name}:{w}", f"{name}:{l}", "agent_a", 1, 0, name, m["Species"].strip(), m["Taxon"].strip(),
                          m["Group.Type"].strip()]] * k
                if k:
                    agents |= {(name, w), (name, l)}
        used.append(m)
        sizes.append(sum(map(sum, n)))
    assert skipped == set(SKIP)
    print(f"{TABLE}: {len(rows)} contests, {len(agents)} animals, {len(used)} matrices, "
          f"{len({m['Species'].strip() for m in used})} species names, {len({m['Source.Short'] for m in used})} sources; "
          f"contests per matrix {min(sizes)} to {max(sizes)}; at least 100/300/500/1000: "
          f"{[sum(s >= k for s in sizes) for k in (100, 300, 500, 1000)]}")
    with open(Path(out) / f"{TABLE}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["agent_a", "agent_b", "winner", "score_a", "score_b", "matrix", "species", "taxon", "setting"])
        w.writerows(rows)


if __name__ == "__main__":
    main(*sys.argv[1:3])
