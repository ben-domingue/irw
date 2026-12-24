#!/usr/bin/env python3
##Preference ranking of six handrail materials by older adults in Slovenia and Norway -> one IRW rankings table.
##Source: Lipovac, D., Wie, S., Nyrud, A. Q. and Burnard, M. D. (2022). "Perception and evaluation of (modified)
##wood by older adults from Slovenia and Norway", Wood and Fiber Science 54, 45-59 (doi 10.22382/wfs-2022-05).
##Data: Zenodo doi:10.5281/zenodo.5793185, CC BY 4.0. File read: wood_perception_data.csv (1,200 rows).
##Columns are described in the deposit's wood_perception_analysis.Rmd.
##
##100 adults aged 60+ (50 per country) rated six handrails twice, first by touch only and then by touch and
##sight, and FINALLY ranked the six in order of preference. The file is long, one row per subject x study part x
##material, and repeats the one ranking on both parts; the script checks that the two copies agree and writes the
##ranking once. `rank` runs 1 to 6, "lower number denotes higher rank" (Rmd). Every subject ranks all six.
##The eleven semantic-differential ratings in the same file are not rankings and are not in this table.
##
##Layout: id = the subject re-keyed 1..n in file order, task = 1, item = the material as the file codes it
##(pine, spruce, pine_acet = acetylated pine, pine_thermal and spruce_thermal = thermally modified, steel),
##resp = the rank, 1 = most preferred. cov_gender, cov_age, cov_country and cov_forestry_work (yes for the six
##subjects the file notes as having done forestry-related work). Ages of 90 and over are written "90+".
##
##Usage: python3 -I lipovac_2022_handrail_materials.py build <raw dir> <out dir>
##Table: lipovac_2022_handrail_materials.
from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rank_common import design_counts, fetch, upsert_design, write_table  # noqa: E402

TABLE = "lipovac_2022_handrail_materials"
DOI = "10.5281/zenodo.5793185"
FILE = "wood_perception_data.csv"
URL = f"https://zenodo.org/records/5793185/files/{FILE}?download=1"


def build(raw_dir: Path, out_dir: Path) -> None:
    with open(fetch(URL, raw_dir / FILE), newline="", encoding="utf-8-sig") as f:
        data = list(csv.DictReader(f))
    ranks: dict[str, dict[str, int]] = {}
    person: dict[str, dict] = {}
    for r in data:
        got = ranks.setdefault(r["subject"], {}).setdefault(r["material"], int(r["rank"]))
        if got != int(r["rank"]):
            raise ValueError(f"subject {r['subject']}: two ranks for {r['material']}")
        cov = {"cov_gender": r["gender"], "cov_age": "90+" if int(r["age"]) >= 90 else r["age"],
               "cov_country": r["country"],
               "cov_forestry_work": "yes" if r["notes"] == "forestry_related_work" else "no"}
        if person.setdefault(r["subject"], cov) != cov:
            raise ValueError(f"subject {r['subject']}: covariates vary")
    rows = []
    for i, (s, rk) in enumerate(ranks.items(), start=1):
        if sorted(rk.values()) != [1, 2, 3, 4, 5, 6]:
            raise ValueError(f"subject {s}: not a permutation of 1..6")
        rows += [{"id": i, "task": 1, "item": m, "resp": p, **person[s]}
                 for m, p in sorted(rk.items(), key=lambda x: x[1])]
    write_table(out_dir / f"{TABLE}.csv", rows)
    counts = design_counts(rows)
    upsert_design({
        "table": TABLE, "source_file": FILE, "collection": DOI,
        "jurisdiction": "Slovenia and Norway (adults aged 60 and over)", "date": "unknown",
        "office": "six handrail materials ranked in order of preference after touching and seeing them",
        "method": "survey", "seats": "na", **counts, "n_ballots_cast": len(ranks),
        "n_ballots_eligible_est": len(ranks), "write_in_allowed": "no", "candidate_order": "unknown",
        "evidence": (f"Zenodo {DOI} file {FILE}, CC BY 4.0; rank direction from the deposit's "
                     f"wood_perception_analysis.Rmd; paper Lipovac et al. 2022, Wood and Fiber Science 54, "
                     f"10.22382/wfs-2022-05, whose abstract states 100 participants; date unknown (no fielding date in "
                     f"the deposit); seats na (a survey); the file repeats the one ranking on the tactile and the "
                     f"tactile-visual part and the copies agree for every subject; candidate_order unknown (the "
                     f"file's `order` column is the order of the rating tasks, not of the ranking); counts computed "
                     f"by {TABLE}.py")})
    print(f"{TABLE}: {len(rows)} rows, {counts['n_ballots_with_marks']} ids")


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] != "build":
        sys.exit(f"usage: {TABLE}.py build <raw dir> <out dir>")
    build(Path(sys.argv[2]), Path(sys.argv[3]))
