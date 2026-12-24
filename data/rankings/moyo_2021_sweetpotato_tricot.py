#!/usr/bin/env python3
##Tasting trials of boiled sweetpotato in Ghana and Uganda (tricot) -> six IRW rankings tables.
##Source: Moyo, M., Ssali, R., Namanda, S., Nakitto, M., Dery, E. K., Akansake, D., Adjebeng-Danquah, J., van Etten,
##J., de Sousa, K., Lindqvist-Kreuze, H., Carey, E. & Muzhingi, T. (2021). "Consumer Preference Testing of Boiled
##Sweetpotato Using Crowdsourced Citizen Science in Ghana and Uganda", Frontiers in Sustainable Food Systems 5, 620363
##(doi 10.3389/fsufs.2021.620363). Data: Zenodo doi:10.5281/zenodo.4117591, CC BY 4.0. File read:
##data/spotato_data.csv inside the deposit's zip (1,433 rows, one per participant).
##
##The option set differs by respondent: the study gave each participant three varieties out of the trial's fixed list
##(README, "Assigned option sets"). They named the best and the worst of the three, which gives the full order:
##resp 1 = best, 2 = the variety not named, 3 = worst. trial_options_shown lists the three in the source's order A|B|C.
##Every option shown is ranked, so nothing here is "shown, not ranked".
##
##One contest per table: Uganda's trial has six varieties; Ghana ran two trials, each with its own list of 13 (five
##varieties are in both). Within each, the community tasting (boiled for the participants at a central place) and
##the home tasting (raw roots cooked at home) had different participants. That gives six tables.
##
##Left out: best_taste, worst_taste, best_color and worst_color (Uganda only). The form asked only whether the overall
##best (worst) was also best (worst) for taste and colour, and the authors' 01_clean_combine_data.R fills in an
##order; after two "No" answers three orders are possible and the script picks one (for colour, 270 of 418 participants).
##Also left out: the free-text best_describe and worst_describe, and the community and region names.
##
##cov_age (Ghana) is kept only where the file holds an age in years; other forms of entry are blank.
##
##Layout: id = the row number within the table, task = 1, item = the variety as spelled in the file.
##
##Usage: python3 -I moyo_2021_sweetpotato_tricot.py build <raw dir holding spotato_data.csv> <out dir>
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rank_common import design_counts, upsert_design, write_table  # noqa: E402

DOI = "10.5281/zenodo.4117591"
FILE = "spotato_data.csv"
# table suffix: (country, geno_test, trial, participants, varieties)
TABLES = {"ug_community": ("Uganda", "NA", "community", 144, 6),
          "ug_home": ("Uganda", "NA", "home", 274, 6),
          "gh_adv_community": ("Ghana", "advanced_trial", "community", 442, 13),
          "gh_adv_home": ("Ghana", "advanced_trial", "home", 66, 13),
          "gh_var_community": ("Ghana", "variety_trial", "community", 455, 13),
          "gh_var_home": ("Ghana", "variety_trial", "home", 52, 13)}


def na(v: str) -> str:
    return "" if v == "NA" else v


def build(raw_dir: Path, out_dir: Path) -> None:
    with open(raw_dir / FILE, newline="", encoding="utf-8-sig") as f:
        data = list(csv.DictReader(f))
    used = 0
    for suffix, (country, geno, trial, n, nopt) in TABLES.items():
        people = [r for r in data if (r["country"], r["geno_test"], r["trial"]) == (country, geno, trial)]
        rows = []
        for i, r in enumerate(people, start=1):
            shown = [r["item_A"], r["item_B"], r["item_C"]]
            best, worst = r["best_overall"], r["worst_overall"]
            if len(set(shown)) != 3 or "NA" in shown or best == worst or not {best, worst} <= set("ABC"):
                raise ValueError(f"row {r['id']}: {shown} {best} {worst}")
            middle = (set("ABC") - {best, worst}).pop()
            for pos, letter in enumerate((best, middle, worst), start=1):
                row = {"id": i, "task": 1, "item": r[f"item_{letter}"], "resp": pos,
                       "trial_options_shown": "|".join(shown), "cov_gender": na(r["gender"]),
                       "cov_district": na(r["district"])}
                if country == "Ghana":
                    row["cov_age"] = r["age"] if re.fullmatch(r"\d{2}", r["age"]) else ""
                rows.append(row)
        if (len(people), len({r["item"] for r in rows})) != (n, nopt):
            raise ValueError(f"{suffix}: {len(people)} people")
        used += n
        table = f"moyo_2021_sweetpotato_{suffix}"
        write_table(out_dir / f"{table}.csv", rows)
        print(f"{table}: {len(rows)} rows, {n} participants, {nopt} varieties")
        what = {"NA": "the trial", "advanced_trial": "the advanced trial", "variety_trial": "the variety trial"}[geno]
        upsert_design({
            "table": table, "source_file": FILE, "collection": DOI,
            "jurisdiction": f"{country} ({trial} tasting, {what})", "date": "unknown",
            "office": f"boiled sweetpotato: three of {nopt} varieties ranked by overall preference, 1 = best",
            "method": "survey", "seats": "na", **design_counts(rows), "n_ballots_cast": n, "n_ballots_eligible_est": n,
            "write_in_allowed": "no", "candidate_order": "rotated",
            "evidence": (f"Zenodo {DOI} file data/{FILE}, CC BY 4.0; paper 10.3389/fsufs.2021.620363; option set assigned: "
                         f"each participant was given 3 of the {nopt} varieties (trial_options_shown, in the source's order A, B, "
                         f"C) and named the best and the worst, the third being placed second; date unknown (not in the "
                         f"file); the deposit holds only participants with a complete answer; counts agree with the deposit's "
                         f"Table2 and Table3 outputs; computed by moyo_2021_sweetpotato_tricot.py")})
    if used != len(data) or used != 1433:
        raise ValueError(f"{used} of {len(data)} participants used")


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] != "build":
        sys.exit("usage: build <raw dir> <out dir>")
    build(Path(sys.argv[2]), Path(sys.argv[3]))
