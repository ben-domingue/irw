#!/usr/bin/env python3
##Household rankings of six kinds of meat in northern Ghana -> one IRW rankings table.
##Source: Sackey, H. N. K., McNamara, J., Milner-Gulland, E. J. & Ntiamoa-Baidu, Y. (2025). "Bushmeat consumption
##frequency and preferences among rural households in a West African savanna landscape", People and Nature 8(10),
##3416-3429 (doi 10.1002/pan3.70213). Data: Dryad doi:10.5061/dryad.p5hqbzm1w, CC0 1.0. File read:
##Dataset_Bushmeat_consumption_frequency_and_preferences_other_meat_types.csv (471 rows, one per household).
##Dryad's download needs a login token, so put the file in <raw dir> by hand first.
##
##A position-column file: the last six columns are the meats and the cell is the choice, "Ist choice" (also spelled
##"Ist choicw") to "6th choice"; the deposit's README says 1st is the most preferred and 6th the least.
##resp = that position, 1 = most preferred.
##
##Not ranked: the README defines only NA (not provided or not applicable). Some cells hold 0, which it does not
##explain. 0 is not one of the six positions, and it takes the place of NA by village: village A has 388 NA
##and 3 zeros, village B has 1 NA and 158 zeros. Both are read as "not ranked" and give no row.
##
##Kept as recorded: repeated positions (README rule R3) and gaps. A repeat may be a tie or a slip on
##the form; the deposit does not say.
##
##Layout: id = the row number of the household in the file (it has no identifier), task = 1 (one question),
##item = the meat. The file's other household columns, ethnic group and place of origin among them, are left out.
##
##Usage: python3 -I sackey_2025_meat_preferences.py build <raw dir> <out dir>
##Table: sackey_2025_meat_preferences.
from __future__ import annotations

import csv
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rank_common import design_counts, upsert_design, write_table  # noqa: E402

TABLE = "sackey_2025_meat_preferences"
DOI = "10.5061/dryad.p5hqbzm1w"
FILE = "Dataset_Bushmeat_consumption_frequency_and_preferences_other_meat_types.csv"
MEATS = ("Fish", "Beef", "Goat and Sheep", "Poultry", "Bushmeat", "Pork")


def position(cell: str) -> int | None:
    cell = cell.strip()
    if cell in ("", "NA", "0"):
        return None
    if re.fullmatch(r"Ist choic[ew]", cell):
        return 1
    m = re.fullmatch(r"([2-6])(nd|rd|th) choice", cell)
    if not m:
        raise ValueError(f"unexpected cell {cell!r}")
    return int(m[1])


def build(raw_dir: Path, out_dir: Path) -> None:
    with open(raw_dir / FILE, newline="", encoding="utf-8-sig") as f:
        data = [{k.strip(): v for k, v in r.items()} for r in csv.DictReader(f)]
    if len(data) != 471:
        raise ValueError(f"{len(data)} rows, expected 471")
    rows, blank = [], Counter()
    for i, r in enumerate(data, start=1):
        for meat in MEATS:
            pos = position(r[meat])
            if pos is None:
                blank[r["Village"], r[meat].strip()] += 1
                continue
            rows.append({"id": i, "task": 1, "item": meat, "resp": pos,
                         "cov_village": r["Village"], "cov_household_size": r["Household size"],
                         "cov_stated_preference": r["Meat preference"]})
    rows.sort(key=lambda r: (r["id"], r["resp"], r["item"]))
    if {v for _, v in blank} - {"NA", "0"}:
        raise ValueError(f"empty cells: {blank}")
    write_table(out_dir / f"{TABLE}.csv", rows)
    by_id = defaultdict(list)
    for r in rows:
        by_id[r["id"]].append(r["resp"])
    full = sum(sorted(v) == [1, 2, 3, 4, 5, 6] for v in by_id.values())
    tied = sum(len(set(v)) < len(v) for v in by_id.values())
    print(f"{len(rows)} rows, {len(by_id)} households, {full} full orders, {tied} with a repeated position, {dict(blank)}")
    upsert_design({
        "table": TABLE, "source_file": FILE, "collection": DOI,
        "jurisdiction": "two villages in the Upper East region, Ghana (household survey)", "date": "unknown",
        "office": "six kinds of meat ranked in order of household preference, 1 = most preferred",
        "method": "survey", "seats": "na", **design_counts(rows), "n_ballots_cast": len(data),
        "n_ballots_eligible_est": len(data), "write_in_allowed": "no", "candidate_order": "unknown",
        "evidence": (f"Dryad {DOI} file {FILE}, CC0 1.0; rank direction and the six meats from the deposit's README.md; "
                     f"paper Sackey et al. 2025, People and Nature 8(10), 10.1002/pan3.70213; date unknown (not stated in "
                     f"the deposit); {full} households rank all six meats; {tied} give a position to more than one meat, kept as "
                     f"recorded; NA and 0 cells are read as not ranked, 0 being undocumented; counts computed by {TABLE}.py")})


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] != "build":
        sys.exit(__doc__ or "usage: build <raw dir> <out dir>")
    build(Path(sys.argv[2]), Path(sys.argv[3]))
