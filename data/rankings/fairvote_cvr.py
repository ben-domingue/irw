#!/usr/bin/env python3
##FairVote ranked-choice cast vote records -> IRW rankings tables.
##Source: four Harvard Dataverse collections deposited by FairVote, all CC0 1.0,
##no restricted files, no terms:
##  doi:10.7910/DVN/AMK8PJ  single-winner RCV (instant runoff)   607 files
##  doi:10.7910/DVN/STVUET  proportional RCV (STV)                 40 files
##  doi:10.7910/DVN/04LOQX  sequential RCV                         10 files
##  doi:10.7910/DVN/JFM3UW  single-winner RCV, 2025 onwards (created 2026-12-17); it repeats
##                          2025 files that AMK8PJ also holds, which stay under AMK8PJ here
##(file counts of the first three are as first read, October 2026)
##Every file is one contest: one row per ballot, columns rank1..rankK holding the
##candidate's name as printed or one of the tokens skipped / overvote / writein
##(spelling varies: writein, Write-in, Write-In), plus in some files ballot-level
##columns (ballotID, precinct, ward, Ballot.Style, ballot_type, countingGroup,
##district, votingLocation, tally_type, source_file). The deposits ship no codebook;
##the token vocabulary is what was observed across the files read (KNOWN_TOKENS),
##and any other lowercase single-word value is reported as a suspected token.
##
##Usage:
##  python3 fairvote_cvr.py manifest                   # add new files to fairvote_manifest.csv from the Dataverse API
##  python3 fairvote_cvr.py build <raw dir> <out dir> <table> [<table> ...]
##  python3 fairvote_cvr.py build <raw dir> <out dir> --all
##
##`build` downloads each file (Dataverse tab export, by file id from the manifest)
##into <raw dir> if it is not already there, writes <out dir>/<table>.csv, and
##appends/updates the table's row in design_tables.csv beside this script. Downloads
##are untrusted data: nothing in them is executed.
##
##Layout (data/rankings/README.md): one row per ballot x marked position.
##  id    ballot, re-keyed 1..n in file order (the source's ballotID/Index is dropped)
##  task  1 throughout (one contest per table)
##  item  candidate code c01, c02, ... in case-insensitive alphabetical order of the
##        names as printed in this file; or the reserved values (write-in), (overvote)
##  resp  the position marked, 1 = first choice, as recorded; skips leave a gap
##  cov_* every other source column, snake_cased, repeated on each of the ballot's rows
##        (a Count column of all 1s is dropped; see convert())
##        Leading and trailing whitespace is stripped from cov_ values only (#3024).
##Skipped cells are not rows. A ballot with no marks has no rows; the design record
##keeps n_ballots_cast and n_ballots_with_marks. Duplicate marks (one candidate at
##two positions) are kept as two rows. Candidate names are not stored anywhere: the
##mapping is reproducible from the public file and the rule above.
from __future__ import annotations

import csv
import json
import re
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "fairvote_manifest.csv"
DESIGN = HERE / "design_tables.csv"
API = "https://dataverse.harvard.edu/api"
COLLECTIONS = [("10.7910/DVN/AMK8PJ", "irv"), ("10.7910/DVN/STVUET", "stv"), ("10.7910/DVN/04LOQX", "sequential"),
               ("10.7910/DVN/JFM3UW", "irv")]

##A contest whose count is not its collection's. D.C. Code 1-1001.08a(e): the at-large Council general
##election fills two seats by defeating the last-placed candidate until two remain. FairVote holds the
##same file in its single-winner deposit and in 10.7910/DVN/QI5BBS, "bottoms up" (#4153).
METHOD = {"WashingtonDC_20261103_CityCouncilAtLarge.tab": "bottoms_up"}

##Tokens seen in rank cells, lower-cased with spaces and hyphens removed.
KNOWN_TOKENS = {"skipped": None, "undervote": None, "overvote": "(overvote)", "writein": "(write-in)",
                ##Utah's exports (Vineyard 2021) print an unresolved write-in as "uwi" (#3024, 2026-11-01).
                "uwi": "(write-in)"}
##Source columns that identify the ballot row or the file, not a covariate.
ID_COLS = {"ballotid", "index", "cast.vote.record", "cast_vote_record", "source_file", "id", "cvr_id",
           ##More names for the same thing, met in the last FairVote slices (#3024, 2026-11-01): a Dominion
           ##cast vote record's own numbers (Albany 2022, Boulder 2023), Redondo Beach's ballot id, and the
           ##unnamed index columns of the Cambridge 2021 files. A row's identifier is never a covariate.
           "ballot_id", "cvr_number", "imprinted_id", "record_id", "unnamed_0", "unnamed: 0", "another_id", "id3",
           ##Washington DC 2026: the ballot's audit number and its cast vote record hash (#4153).
           "audit_number", "tabulator_cvr",
           ##Cambridge 2025: one value per ballot (#4153).
           "id1",
           ##New York City 2025 and the US Virgin Islands 2024 (cvr), Moab 2021 (vote): the number of the
           ##ballot's own record (#4153).
           "cvr", "vote"}
##Alaska 2026 lists, for a first choice read as ambiguous or overvoted, the names of the candidates marked.
##Candidate names are not stored in the tables (see Layout), so these columns are left out (#4153).
NAME_COLS = {"rank1_ambiguous_candidates", "rank1_overvote_candidates"}
RANK = re.compile(r"^rank(\d+)$", re.I)
##One file (Easthampton 2021 Mayor) names its rank columns X1..X4; used only when no rank<n> column exists (#3024, 2026-11-01).
RANK_X = re.compile(r"^X(\d+)$")

JUR = {"NewYorkCity": "nyc", "SanFrancisco": "sf", "Minneapolis": "mpls", "SanLeandro": "sanleandro",
       "PierceCounty": "pierce", "PortlandME": "portlandme", "PortlandOR": "portlandor", "TakomaPark": "takoma",
       "USVirginIslands": "usvi", "StLouisPark": "stlouispark", "RedondoBeach": "redondo",
       "WoodlandHills": "woodlandhills", "LasCruces": "lascruces", "SantaFe": "santafe", "ElkRidge": "elkridge"}
ABBREV = [("citycouncil", "council"), ("boardofeducation", "boe"), ("schoolcommittee", "school"),
          ("boroughpresident", "bp"), ("chartercommission", "charter"), ("housedistrict", "hd"),
          ("senatedistrict", "sd"), ("district", "d"), ("democratic", "dem"), ("republican", "rep"),
          ("governorlieutenantgovernor", "gov"), ("lieutenantgovernor", "ltgov"), ("councilmember", "council"),
          ("supervisor", "sup"), ("partialterm", "pt"), ("official", ""), ("citywide", ""), ("county", ""),
          ("atlarge", "al"), ("special", "sp"),
          ##Washington DC 2026, to stay within 40 characters (#4153).
          ("delegatetoushouse", "delegate"), ("educationboard", "boe")]
##Some deposited files hold round-by-round vote totals (candidate, r1_count, r1_transfer, ...), not
##ballots (#4153). They are named *_tab1, but so is a ballot file of Portland, Maine (2021 Charter
##Commission), so the name only says which headers to read.
MAYBE_TOTALS = re.compile(r"_tab\d+\.tab$", re.I)


def is_round_totals(header: str) -> bool:
    cols = [c.strip().strip('"') for c in header.split("\t")]
    return cols[0] == "candidate" and "r1_count" in cols


def table_name(filename: str) -> str:
    """rcv_<jurisdiction>_<yyyymmdd>_<office>, <= 40 chars, from the FairVote file name."""
    parts = filename[:-4].split("_")
    jur = JUR.get(parts[0], parts[0].lower())
    office = re.sub(r"[^a-z0-9]", "", "".join(parts[2:]).lower())
    for a, b in ABBREV:
        office = office.replace(a, b)
    name = f"rcv_{jur}_{parts[1]}_{office}"
    assert len(name) <= 40, name
    return name


def snake(col: str) -> str:
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", col).replace(".", "_").replace(" ", "_").lower()
    return "cov_" + re.sub(r"_+", "_", s).strip("_")


# ---------------------------------------------------------------- manifest
UA = {"User-Agent": "irw-rankings/0.1 (+https://github.com/ben-domingue/irw)"}


def _open(url: str):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA))


def merge_manifest(old: list[dict], found: list[dict]) -> tuple[list[dict], list[str], list[str]]:
    """(rows, new tables, notes). A recorded row is the file its table was built from, so it is
    never rewritten: a file met again (a later version, or the same contest in a second deposit)
    only adds a note when its bytes differ."""
    by_table = {r["table"]: r for r in old}
    new, notes = [], []
    for r in found:
        have = by_table.get(r["table"])
        if have is None:
            by_table[r["table"]] = r
            new.append(r["table"])
        elif have["md5"] != r["md5"]:
            assert have["filename"] == r["filename"], f"table-name collision: {have['filename']}, {r['filename']}"
            notes.append(f"{r['table']}: {r['collection']} v{r['dataset_version']} has different bytes "
                         f"(file id {r['file_id']}) from the recorded {have['collection']} v{have['dataset_version']}")
    gone = {r["table"] for r in old} - {r["table"] for r in found}
    notes += [f"{t}: recorded, but in no collection now" for t in sorted(gone)]
    return sorted(by_table.values(), key=lambda r: r["table"]), sorted(new), notes


def manifest() -> None:
    found, totals = [], []
    for doi, method in COLLECTIONS:
        with _open(f"{API}/datasets/:persistentId/?persistentId=doi:{doi}") as r:
            v = json.load(r)["data"]["latestVersion"]
        assert v["license"]["name"].startswith("CC0"), (doi, v["license"])
        for f in v["files"]:
            df = f["dataFile"]
            if MAYBE_TOTALS.search(df["filename"]):
                with _open(f"{API}/access/datafile/{df['id']}") as r:
                    header = r.readline().decode("utf-8")
                if is_round_totals(header):
                    totals.append(df["filename"])
                    continue
            found.append({"table": table_name(df["filename"]), "filename": df["filename"], "file_id": df["id"],
                          "collection": doi, "dataset_version": v["versionNumber"],
                          "method": METHOD.get(df["filename"], method),
                          "filesize": df["filesize"], "md5": df.get("md5", "")})
    old = list(read_manifest().values()) if MANIFEST.exists() else []
    rows, new, notes = merge_manifest(old, found)
    with open(MANIFEST, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for n in sorted(totals):
        print("  SKIP", n, "(round totals, not ballots)")
    for n in notes:
        print("  NOTE", n)
    for t in new:
        print("  NEW", t)
    print(f"{len(rows)} files ({len(new)} new) -> {MANIFEST}")


def read_manifest() -> dict:
    with open(MANIFEST, newline="") as f:
        return {r["table"]: r for r in csv.DictReader(f)}


# ---------------------------------------------------------------- build
def fetch(file_id: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 0:
        return
    with _open(f"{API}/access/datafile/{file_id}") as r, open(dest, "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)


def convert(src: Path, meta: dict) -> tuple[list[dict], dict, list[str]]:
    """One FairVote tab file -> (long rows, design record, warnings)."""
    with open(src, newline="", encoding="utf-8") as f:
        reader = csv.reader(f, delimiter="\t")
        header = next(reader)
        raw = list(reader)
    rank_re = RANK if any(RANK.match(h) for h in header) else RANK_X
    rank_cols = sorted(((int(rank_re.match(h).group(1)), i) for i, h in enumerate(header) if rank_re.match(h)))
    assert rank_cols, f"{src.name}: no rank columns in {header}"
    cov_cols = [(snake(h), i) for i, h in enumerate(header)
                if not rank_re.match(h) and h.lower() not in ID_COLS and snake(h)[4:] not in ID_COLS | NAME_COLS]
    ##The 2023 Minneapolis files lead with a Count column: the number of identical ballots
    ##the row stands for. It is 1 on every row of every file read so far, so it says nothing
    ##and is dropped rather than stored as cov_count. A value other than 1 is a ballot
    ##weight, and the layout for weights is not settled (#3024), so stop there rather than
    ##pass a weight off as a covariate or silently count the row once.
    ccol = next((i for c, i in cov_cols if c == "cov_count"), None)
    if ccol is not None:
        other = sorted({row[ccol] for row in raw} - {"1"})
        assert not other, (f"{src.name}: Count holds {other[:5]}, not 1 throughout; these are "
                           f"ballot weights and the weights layout is unsettled (#3024)")
        cov_cols = [(c, i) for c, i in cov_cols if c != "cov_count"]
    ##A stray space must not make a separate covariate key (#3024). Only cov_ cells are
    ##touched: rank cells (item, resp) and the id columns stay as recorded.
    for row in raw:
        for _, i in cov_cols:
            row[i] = row[i].strip()

    def classify(v: str):
        key = re.sub(r"[\s\-_]", "", v).lower()
        if key in KNOWN_TOKENS:
            return "token", KNOWN_TOKENS[key]
        return "name", v

    names, suspects = set(), set()
    for row in raw:
        for _, i in rank_cols:
            kind, val = classify(row[i])
            if kind == "name":
                names.add(val)
                if re.fullmatch(r"[a-z]+", val):
                    suspects.add(val)
    code = {n: f"c{k:0{max(2, len(str(len(names))))}d}"
            for k, n in enumerate(sorted(names, key=lambda s: (s.casefold(), s)), 1)}

    out, with_marks, dup_marks, overvotes, writeins = [], 0, 0, 0, 0
    marked_flags = []
    for bid, row in enumerate(raw, 1):
        cov = {c: row[i] for c, i in cov_cols}
        marked, seen = 0, set()
        for pos, i in rank_cols:
            kind, val = classify(row[i])
            if kind == "token" and val is None:
                continue
            item = code[val] if kind == "name" else val
            if item == "(overvote)":
                overvotes += 1
            elif item == "(write-in)":
                writeins += 1
            if item in seen:
                dup_marks += 1
            seen.add(item)
            marked += 1
            out.append({"id": bid, "task": 1, "item": item, "resp": pos, **cov})
        with_marks += marked > 0
        marked_flags.append(marked > 0)
    # NYC's exports list every ballot of the primary, including precincts where this
    # contest was not on the ballot (D49: 213 of 312 precincts have no marked ballot).
    # n_ballots_eligible_est counts ballots whose precinct has at least one marked
    # ballot; it equals n_ballots_cast when the file has no precinct column.
    pcol = next((i for c, i in cov_cols if c in ("cov_precinct", "cov_precincts")), None)
    if pcol is None:
        eligible = len(raw)
    else:
        live = {row[pcol] for row, m in zip(raw, marked_flags) if m}
        eligible = sum(row[pcol] in live for row in raw)
    design = {"table": meta["table"], "source_file": src.name, "collection": meta["collection"],
              "jurisdiction": src.name.split("_")[0], "rules_jurisdiction": "", "date": re.sub(r"(\d{4})(\d{2})(\d{2})", r"\1-\2-\3", src.name.split("_")[1]),
              "office": src.name[:-4].split("_", 2)[2], "method": meta["method"], "seats": "unknown",
              "n_positions": max(p for p, _ in rank_cols), "n_candidates": len(names),
              "n_ballots_cast": len(raw), "n_ballots_eligible_est": eligible, "n_ballots_with_marks": with_marks,
              "n_duplicate_marks": dup_marks, "n_overvotes": overvotes, "n_writeins": writeins,
              "write_in_allowed": "yes" if writeins else "unknown", "candidate_order": "unknown",
              "evidence": f"file {src.name} (Dataverse file id {meta['file_id']}, collection {meta['collection']} "
                          f"v{meta['dataset_version']}); method from the collection; counts computed by fairvote_cvr.py"}
    warn = [f"{src.name}: suspected unlisted token(s) coded as candidates: {sorted(suspects)}"] if suspects else []
    return out, design, warn


##Fields a person fills from the jurisdiction's own documents (seats, write_in_allowed,
##candidate_order, evidence) and the counting-rules key (rules_jurisdiction, #3301; empty
##unless the rules are written under another key). The script's values for them are
##placeholders, so a rebuild keeps whatever is already recorded for the table and only
##refreshes the counts.
HUMAN_FIELDS = ("seats", "write_in_allowed", "candidate_order", "evidence", "rules_jurisdiction")


def upsert_design(record: dict) -> None:
    rows = []
    kept = None
    if DESIGN.exists():
        with open(DESIGN, newline="") as f:
            for r in csv.DictReader(f):
                if r["table"] == record["table"]:
                    kept = r
                else:
                    rows.append(r)
    if kept is not None:
        for field in HUMAN_FIELDS:
            if field in kept:
                record[field] = kept[field]
    rows.append(record)
    rows.sort(key=lambda r: r["table"])
    ##The file's columns are the record's, in the record's order; a column one has and the
    ##other lacks means this script and design_tables.csv have drifted, so stop.
    stray = {k for r in rows for k in r} ^ set(record)
    assert not stray, f"design_tables.csv and fairvote_cvr.py disagree on columns: {sorted(stray)}"
    with open(DESIGN, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(record), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def build(raw_dir: Path, out_dir: Path, tables: list[str]) -> int:
    man = read_manifest()
    raw_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    bad = 0
    for t in tables:
        meta = man[t]
        src = raw_dir / meta["filename"]
        fetch(meta["file_id"], src)
        rows, design, warnings = convert(src, meta)
        cols = list(rows[0]) if rows else ["id", "task", "item", "resp"]
        with open(out_dir / f"{t}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        upsert_design(design)
        print(f"{t}: {design['n_ballots_cast']} ballots, {design['n_ballots_with_marks']} with marks, "
              f"{design['n_candidates']} candidates, {design['n_positions']} positions, {len(rows)} rows")
        for wmsg in warnings:
            print("  WARN", wmsg)
            bad += 1
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["manifest"]:
        manifest()
        return 0
    if argv[:1] == ["build"] and len(argv) >= 4:
        raw_dir, out_dir, rest = Path(argv[1]), Path(argv[2]), argv[3:]
        tables = sorted(read_manifest()) if rest == ["--all"] else rest
        return build(raw_dir, out_dir, tables)
    print(__doc__ or "", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
