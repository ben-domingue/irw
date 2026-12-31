#!/usr/bin/env python3
##Krakow participatory budgeting, 2018-2025 (editions 5-12): ranked ballots ->
##IRW rankings tables. Files: Pabulib (Participatory Budgeting Library),
##https://pabulib.org, repository github.com/pabulib/pabulib_files at the commit
##pinned below, pb_files/Poland_Krakow_*.pb (152 files: one citywide contest and
##18 district contests a year). Original data provider: City of Krakow,
##https://budzet.krakow.pl. Terms: pabulib.org/about allows use, adaptation and
##sharing for non-commercial purposes with credit and a link; Pabulib gave written
##permission on 2026-12-31 to reformat and share the files, asking for credit and
##a link to Pabulib and to the City of Krakow. Shared as CC BY-NC 4.0, to
##match the terms on Pabulib's site (Ben, 2026-12-31).
##
##Usage:
##  python3 -I data/rankings/pabulib_krakow.py build <raw dir> <out dir> [--stage]
##`build` downloads the files into <raw dir> if absent (untrusted data; nothing in
##them is executed), writes one table per file and its row in design_tables.csv;
##--stage also writes the dictionary rows.
##
##A .pb file is semicolon-delimited CSV in three sections: META, PROJECTS, VOTES.
##Each ballot ranks exactly 3 projects, first choice first. The order is checked:
##3, 2 and 1 points for positions 1, 2 and 3 must reproduce every project's
##published `score`, and the ballots its published `votes`, or the build stops.
##
##Layout (data/rankings/README.md): one row per ballot x position.
##  id    the ballot, 1..n in file order. The source's voter_id is dropped, so a
##        voter's citywide and district ballots are not linked across tables.
##  task  1
##  item  "<project_id> <title>", whitespace collapsed. The id is kept because
##        titles repeat within a contest (2025, Pradnik Czerwony).
##  resp  position, 1 = first choice
##  cov_voting_method  internet / paper (2018-2022)
##  cov_age            years (2023-2025), 85 = 85 or older (Ben, 2026-12-31: the oldest
##                     voters are otherwise unique by age, sex and district); blank
##                     where the source has none
##  cov_sex            F / M as recorded (2023-2025)
##  cov_district       district of the voter's district ballot (citywide tables only)
##Not stored: voter_id; `points`, which is the constant 3,2,1; project cost,
##category and result, which are in the source file.
from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # python3 -I leaves the script's folder off sys.path
from rank_common import design_counts, fetch, upsert_design, write_table  # noqa: E402

COMMIT = "0242efbd6f304c27b1d9c2438f137f13de000f4f"
RAW = f"https://raw.githubusercontent.com/pabulib/pabulib_files/{COMMIT}/pb_files/"
PAGE = f"https://github.com/pabulib/pabulib_files/blob/{COMMIT}/pb_files/"
YEARS = range(2018, 2026)
DISTRICTS = ["Bienczyce", "Biezanow-Prokocim", "Bronowice", "Czyzyny", "Debniki", "Grzegorzki", "Krowodrza",
             "Lagiewniki-Borek_Falecki", "Mistrzejowice", "Nowa_Huta", "Podgorze", "Podgorze_Duchackie",
             "Pradnik_Bialy", "Pradnik_Czerwony", "Stare_Miasto", "Swoszowice", "Wzgorza_Krzeslawickie",
             "Zwierzyniec"]
COVS = {"voting_method": "cov_voting_method", "age": "cov_age", "sex": "cov_sex",
        "district": "cov_district", "neighborhood": "cov_district"}
MAX_AGE = 85  # ages above this are stored as this
KNOWN = {"voter_id", "vote", "points", *COVS}


def contests() -> list[tuple[str, str, str]]:
    """(table, source file, district or '') for the 152 contests."""
    out = []
    for y in YEARS:
        out.append((f"krakow_{y}_pb_citywide", f"Poland_Krakow_{y}.pb", ""))
        for d in DISTRICTS:
            out.append((f"krakow_{y}_pb_{d.lower().replace('-', '_')}", f"Poland_Krakow_{y}_{d}.pb", d))
    return out


def read_pb(path: Path) -> tuple[dict, list[dict], list[dict]]:
    sections: dict[str, list[list[str]]] = {"META": [], "PROJECTS": [], "VOTES": []}
    current = None
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.reader(f, delimiter=";"):
            if not row:
                continue
            if row[0].strip() in sections and not any(row[1:]):
                current = row[0].strip()
            else:
                sections[current].append(row)

    def records(name):
        head, *body = sections[name]
        bad = [r for r in body if len(r) != len(head)]
        if bad:
            raise ValueError(f"{path.name}: {len(bad)} ragged {name} rows")
        return [dict(zip(head, r)) for r in body]

    meta = {r[0]: ";".join(r[1:]) for r in sections["META"][1:]}
    return meta, records("PROJECTS"), records("VOTES")


def top_code(age: str) -> str:
    return str(min(int(age), MAX_AGE)) if age else ""


def iso(d: str) -> str:
    day, month, year = d.split(".")
    return f"{year}-{month}-{day}"


def convert(table: str, path: Path, district: str) -> tuple[list[dict], dict, dict]:
    meta, projects, votes = read_pb(path)
    if (meta["vote_type"], meta["min_length"], meta["max_length"]) != ("ordinal", "3", "3"):
        raise ValueError(f"{path.name}: not a rank-exactly-3 contest")
    if int(meta["num_votes"]) != len(votes) or int(meta["num_projects"]) != len(projects):
        raise ValueError(f"{path.name}: counts differ from the file header")
    unknown = set(votes[0]) - KNOWN
    if unknown:
        raise ValueError(f"{path.name}: vote columns with no rule: {unknown}")
    if any(v.get("points", "3,2,1") != "3,2,1" for v in votes):
        raise ValueError(f"{path.name}: points other than 3,2,1")
    if len({v["voter_id"] for v in votes}) != len(votes):
        raise ValueError(f"{path.name}: a voter_id repeats")
    items = {p["project_id"]: f"{p['project_id']} {' '.join(p['name'].split())}" for p in projects}
    if len(set(items.values())) != len(projects):
        raise ValueError(f"{path.name}: item labels are not unique")

    covs = {src: dst for src, dst in COVS.items() if src in votes[0]}
    rows, n_votes, score = [], Counter(), Counter()
    for i, v in enumerate(votes, start=1):
        choice = v["vote"].split(",")
        if len(set(choice)) != 3 or not set(choice) <= set(items):
            raise ValueError(f"{path.name}: ballot {i} is not three listed projects")
        cov = {dst: top_code(v[src]) if dst == "cov_age" else v[src] for src, dst in covs.items()}
        for pos, p in enumerate(choice, start=1):
            n_votes[p] += 1
            score[p] += 4 - pos
            rows.append({"id": i, "task": 1, "item": items[p], "resp": pos, **cov})
    for p in projects:
        k = p["project_id"]
        if (int(p["votes"]), float(p["score"])) != (n_votes[k], score[k]):
            raise ValueError(f"{path.name}: project {k}: published votes/score {p['votes']}/{p['score']}, "
                             f"ballots give {n_votes[k]}/{score[k]}")

    c = design_counts(rows)
    where = f"district of {meta['district']}" if district else "citywide projects"
    unranked = len(projects) - c["n_candidates"]
    evidence = (f"Pabulib file {path.name}, commit {COMMIT[:8]}; voting {iso(meta['date_begin'])} to "
                f"{iso(meta['date_end'])} (date is the last day); every ballot ranks exactly 3 projects "
                f"(min_length = max_length = 3); {len(projects)} projects on the ballot"
                + (f", {unranked} of them ranked by nobody (n_candidates counts those ranked)" if unranked else "")
                + "; method: positions 1, 2, 3 give 3, 2, 1 points and projects are funded in order of points "
                "within the budget (rule greedy); seats na (the budget, not a "
                "number of winners, limits the result); published votes and score of every project reproduced from "
                "the ballots; candidate_order not documented; counts computed by pabulib_krakow.py")
    if meta.get("comment"):
        evidence += f"; source comment: {meta['comment']}"
    design = {"table": table, "source_file": path.name, "collection": "github.com/pabulib/pabulib_files",
              "jurisdiction": f"Kraków, Poland ({where})", "date": iso(meta["date_end"]),
              "office": f"participatory budget projects, edition {meta['edition']} ({meta['instance']})",
              "method": "positional", "seats": "na", "n_positions": 3, "n_candidates": c["n_candidates"],
              "n_ballots_cast": len(votes), "n_ballots_eligible_est": len(votes),
              "n_ballots_with_marks": c["n_ballots_with_marks"], "n_duplicate_marks": c["n_duplicate_marks"],
              "n_overvotes": 0, "n_writeins": 0, "write_in_allowed": "no", "candidate_order": "unknown",
              "evidence": evidence}
    info = {"where": where, "year": meta["instance"], "edition": meta["edition"], "begin": iso(meta["date_begin"]),
            "end": iso(meta["date_end"]), "n": len(votes), "projects": len(projects), "covs": list(covs.values())}
    return rows, design, info


COV_TEXT = {"cov_voting_method": "cov_voting_method = internet or paper", "cov_age": "cov_age = age in years (85 = 85 or older)",
            "cov_sex": "cov_sex = F or M", "cov_district": "cov_district = the district the voter also voted in"}


def stage(table: str, fname: str, info: dict) -> None:
    row = {
        "table": table,
        "description": (f"Ranked ballots from Kraków's participatory budget {info['year']} (edition {info['edition']}), "
                        f"{info['where']}, voting {info['begin']} to {info['end']}: {info['n']} residents each rank "
                        f"exactly 3 of {info['projects']} projects. One row per ballot x position; item = project "
                        f"number and title (in Polish), resp = position (1 = first choice, worth 3 points; 2nd 2, "
                        f"3rd 1); {'; '.join(COV_TEXT[c] for c in info['covs'])}. Rankings layout (irw_rank family, "
                        f"data/rankings/README.md).").replace("; . Rankings", ". Rankings"),
        "url": PAGE + fname,
        "reference": (f"City of Kraków. Participatory budget {info['year']}, voting data ({info['where']}). "
                      f"https://budzet.krakow.pl/. Files from Pabulib, the Participatory Budgeting Library, "
                      f"https://pabulib.org/ (file {fname})."),
        "original_license": "Permission via Email", "public_reshare": "Public", "derived_license": "CC BY-NC 4.0",
        "notes": ("Script data/rankings/pabulib_krakow.py. Design record data/rankings/design_tables.csv. Included by "
                  "written permission from Pabulib (2026-12-31), which asks for credit and a link to Pabulib and to the "
                  "City of Kraków as the original data provider; the request proposed CC BY 4.0 and the reply asks "
                  "only for attribution, while pabulib.org/about says non-commercial (read 2026-12-31), so the tables are CC BY-NC 4.0. The source's voter_id is left out and ages above 85 are stored as 85. Not on Redivis yet."),
        "source_via": "Pabulib", "codebook_url": "https://pabulib.org/format",
        "script": "data/rankings/pabulib_krakow.py"}
    tool = HERE.parents[1] / "automated_finding" / "stage_dict_row.py"
    base = [sys.executable, str(tool), "--source", "rank"]
    known = (tool.parent / "dictionary_auto_rank.csv").read_text(encoding="utf-8")
    if re.search(rf"^{re.escape(table)},", known, re.M):
        base.append("--replace")
    subprocess.run(base, input=json.dumps(row), text=True, check=True, stdout=subprocess.DEVNULL)


def main(argv: list[str]) -> int:
    if len(argv) < 3 or argv[0] != "build":
        print("usage: pabulib_krakow.py build <raw dir> <out dir> [--stage]", file=sys.stderr)
        return 2
    raw_dir, out_dir = Path(argv[1]), Path(argv[2])
    todo = contests()
    with ThreadPoolExecutor(6) as pool:
        paths = list(pool.map(lambda t: fetch(RAW + t[1], raw_dir / t[1]), todo))
    for (table, fname, district), path in zip(todo, paths):
        rows, design, info = convert(table, path, district)
        write_table(out_dir / f"{table}.csv", rows)
        upsert_design(design)
        if "--stage" in argv[3:]:
            stage(table, fname, info)
        print(f"{table}: {info['n']} ballots, {info['projects']} projects, {len(rows)} rows", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
