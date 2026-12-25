#!/usr/bin/env python3
"""Recall per collection, against a name-token baseline (review R-28, #3225).

WHY
---
The review hand-verified 4 instruments and 125 tables and found curated
collections pooling **75 of 125** -- 100% in shards 1/3/4 and 0% in shard 7 --
with 43 of the 50 misses carrying a correct `construct_name` tag, so the tables
are annotated and the collection simply does not have them. That is one number
over four instruments, which is enough to know something is wrong and not
enough to fix anything.

This computes the same quantity for every instrument and construct collection,
from the published metadata, at no API cost: a table is a BASELINE CANDIDATE
when the collection's own tokens -- its id, its label, and the alternatives of
its `cname:` rule -- appear in the table's name or in its `construct name` tag.
Candidates the collection does not contain are its misses.

WHAT IT IS NOT
--------------
It measures recall only, exactly as the review's benchmark did. A name-token
baseline cannot measure precision: it has no way to tell a table that belongs
in `phq9` from one that merely says "phq" in its name, which is why every miss
is printed rather than counted and acted on in bulk. Design collections
(`trials`, `clustered`, `response_time` ...) are excluded: their membership is
a rule over columns, where a name token means nothing. `metadata-complete`
collections are excluded for the same reason -- their rule IS their definition,
so recall against anything else is not a question.

THE LEDGER, AND WHY IT IS A NAG RATHER THAN A PROMOTION
-------------------------------------------------------
`--report` keeps `collection_arrears.csv`: one row per (collection, table) that
names a collection's own instrument and is not in it, with the date it first
did. It is tracked, so the pipeline's own `git diff` is the review surface, the
way every other committed output here is.

It does NOT add anybody to a collection. `collections/README` holds membership
to confirmed-only -- "a published collection is one somebody stands behind" --
and the defect this answers is not that promotion needs approval, it is that
the queue was INVISIBLE: 126 of the 230 misses on 2026-10-29 arrived after the
curated lists were last gone through on 2026-09-30, and nothing anywhere said
so for a month (#3225, ruled by Ben 2026-10-29).

So the exit code reports **new** arrears only. A stage that exits non-zero on a
standing backlog is a stage whose finding everyone learns to ignore -- the
review's own lesson about a check that cries wolf. A row leaves the ledger when
it is promoted or its table is withdrawn, which is what makes the diff readable:
additions are work arriving, deletions are work done.

USAGE (from src/metadata, no credentials needed)

  python3 collection_recall.py                  # the table, worst recall first
  python3 collection_recall.py --misses         # and every missed table name
  python3 collection_recall.py --collection phq9
  python3 collection_recall.py --report         # update the ledger; 1 = new arrears
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

#: Words that carry no instrument identity, so they cannot earn a candidate.
#: "scale", "inventory" and the like appear in hundreds of table names.
STOPWORDS = {
    "the", "and", "for", "scale", "inventory", "questionnaire", "survey",
    "test", "index", "short", "form", "brief", "revised", "version", "items",
    "item", "measure", "total", "score", "scores", "data",
    #: Words that appear in hundreds of IRW table names and in half the
    #: construct vocabulary. `self` and `general` alone took the `gse` baseline
    #: from 8 members to 355 candidates, which is not a recall measurement.
    "self", "general", "generalised", "generalized", "global", "positive",
    "negative", "child", "children", "adult", "student", "students", "study",
    "wave", "time", "pre", "post", "full", "long",
}

#: Collections whose membership is a rule over COLUMNS. A name token says
#: nothing about whether a table has a `rater` column.
SKIP_KINDS = {"design"}

#: Other ways an instrument is written in table names and construct names. The
#: id alone missed them: nine GSE tables sat unlisted because the study wrote
#: "GSES" (2026-12-25 audit). Spelled as `canon()` leaves them.
ALIASES = {
    "bfi44": ["bigfiveinventory44"],
    "brief_cope": ["briefcope"],
    "cesd": ["centerforepidemiologic"],
    "dass21": ["depressionanxietystressscales21"],
    "erq": ["emotionregulationquestionnaire"],
    "fcv19s": ["fearofcovid19scale"],
    "gad7": ["generalizedanxietydisorder7"],
    "gse": ["gses", "generalselfefficacyscale", "generalizedselfefficacyscale"],
    "isi": ["insomniaseverityindex"],
    "lotr": ["lifeorientationtest"],
    "mspss": ["multidimensionalscaleofperceivedsocialsupport"],
    "panas": ["positiveandnegativeaffectschedule"],
    "pcl5": ["ptsdchecklistfordsm5"],
    "phq9": ["patienthealthquestionnaire9"],
    "pss10": ["perceivedstressscale"],
    "rses": ["rosenberg"],
    "sd3": ["shortdarktriad"],
    "swls": ["satisfactionwithlifescale"],
    "tipi": ["tenitempersonalityinventory"],
    "ucla_ls": ["ucla", "uclaloneliness", "reviseducla"],
}

#: The tracked ledger `--report` maintains. Un-ignored by name in src/.gitignore,
#: like every other committed pipeline output.
LEDGER = "collection_arrears.csv"
LEDGER_COLS = ["collection", "table", "coverage", "first_seen", "last_seen"]


def read_csv(name: str) -> list[dict]:
    path = HERE / name
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def read_withdrawn() -> set[tuple[str, str]]:
    """(table, dataset) of tables withdrawn whole and not reinstated.

    metadata.csv can keep a withdrawn table's row, and 10_collections.R leaves
    those tables out of every collection, so each would come back here as a new
    miss. Same test as its `is_withdrawn()`."""
    path = HERE.parent / "itemtext" / "withdrawals.csv"
    if not path.exists():
        return set()
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return {(r["table"].strip().lower(), r["dataset"].strip())
                for r in csv.DictReader(fh)
                if r["kind"].strip() == "whole" and not r["reinstated"].strip()}


def read_excluded(collection: str) -> set[str]:
    """Tables `collections/excluded/<slug>.csv` rules out (#4090), canonised.

    Somebody looked at these and decided they do not belong, so they are not
    arrears: without this every exclusion would come back as a new miss and
    stop the stage."""
    path = HERE.parent / "collections" / "excluded" / f"{collection}.csv"
    if not path.exists():
        return set()
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return {canon(r["table"]) for r in csv.DictReader(fh)}


def canon(text: str) -> str:
    """Lowercase, alphanumerics only -- so `gad-7`, `GAD 7` and `gad7` match."""
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def rule_tokens(rule: str) -> list[str]:
    """The literal alternatives of a `cname:` rule, with the regex stripped out.

    A rule is the collection's own statement of what it is looking for, so its
    alternatives are the best tokens available -- better than the id, which is
    an abbreviation, and better than the label, which is prose.
    """
    if not rule.startswith("cname:"):
        return []
    body = rule[len("cname:"):]
    body = re.sub(r"\(\?[^)]*\)", " ", body)          # (?!...) lookarounds
    out = []
    for alt in re.split(r"\|", body):
        lit = re.sub(r"\\b|\\s|[\\^$()\[\].*+?{}]", " ", alt)
        for word in lit.split():
            #: 4, not 3: a 3-character fragment of a stripped regex ("ing"
            #: out of `read|reading|spelling`) matches a third of the corpus.
            if len(word) >= 4 and word not in STOPWORDS:
                out.append(word)
    return out


def id_tokens(collection: dict) -> list[str]:
    """The collection's own id, as the instrument spells itself.

    The narrow baseline. `swls` matching the token `swls` is the scale naming
    itself; `swls` matching the word "satisfaction" in a construct tag is a
    construct, and there are 260 of those. Both numbers are worth having, so
    both are reported: the broad one bounds how much a generous reading could
    add, the narrow one is the set a maintainer can act on today.
    """
    #: The id as spelled, and nothing shorter. Splitting `bfi10` into `bfi`
    #: puts every BFI-44 table in the BFI-10 collection's candidate set, which
    #: is a different instrument: the prefix of an instrument id names a
    #: family, not the scale.
    toks = {canon(collection["collection"])}
    toks.update(ALIASES.get(collection["collection"], []))
    for tok in rule_tokens(collection.get("rule", "")):
        #: a rule alternative carrying a digit is an instrument name, not a word
        if any(ch.isdigit() for ch in tok):
            toks.add(canon(tok))
    return sorted(t for t in toks if t)


def tokens_for(collection: dict) -> list[str]:
    toks = set(rule_tokens(collection.get("rule", "")))
    for source in (collection["collection"], collection.get("label", "")):
        for word in re.split(r"[^A-Za-z0-9]+", source):
            if len(word) >= 3 and word.lower() not in STOPWORDS:
                toks.add(word.lower())
    #: An id like `bfi44` is also two tokens a table name may spell apart.
    for tok in list(toks):
        m = re.match(r"^([a-z]{2,})(\d{1,3})$", tok)
        if m:
            toks.add(m.group(1))
    return sorted(canon(t) for t in toks if canon(t))


def name_tokens(table: str) -> set[str]:
    """The table name's own tokens, plus its canonical whole form.

    Matching a token rather than a substring is what keeps an acronym honest:
    `gse` as a substring hits nothing useful, but `GSE` as one underscore-
    separated token of `GSE_Zhang_2021` is the instrument saying its own name.
    """
    parts = {p.lower() for p in re.split(r"[^A-Za-z0-9]+", table) if p}
    return parts | {canon(table)}


def matches(token: str, table: str, tag: str) -> bool:
    """Does one collection token identify this table?

    Three rules, loosest last:
      * the token IS one of the name's tokens -- an acronym, any length;
      * it is a substring of the whole canonical name, 5 characters or more --
        `vocabulary` inside `vocab_lexical_2021`;
      * it starts at a word of the construct-name tag, 4 or more. Punctuation
        and spaces inside the token are ignored, so `cesd` finds "CES-D". It
        must start at a word: as a plain substring `rses` was found in
        "nurses" and "reverse-scored", and `cesd` in "resources: development".
    """
    toks = name_tokens(table)
    if token in toks:
        return True
    if len(token) >= 5 and token in canon(table):
        return True
    if len(token) < 4:
        return False
    words = [w for w in re.split(r"[^a-z0-9]+", (tag or "").lower()) if w]
    return any("".join(words[i:]).startswith(token) for i in range(len(words)))


def rule_refuses(rule: str, tag: str) -> bool:
    """Does the rule's own opening `(?!...)` refuse this construct name?

    `math` matches tests and refuses attitudes, anxiety and self-efficacy about
    mathematics. A table its own rule turns away on purpose is not a miss."""
    m = re.match(r"cname:\^(\(\?!.*?\)\))", rule or "")
    return bool(m and tag and not re.match(m.group(1), tag, re.IGNORECASE))


def read_ledger(path: Path) -> dict[tuple[str, str], dict]:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return {(r["collection"], r["table"]): r for r in csv.DictReader(fh)}


def write_ledger(path: Path, rows: list[dict]) -> None:
    #: Sorted by collection then table, so the committed diff shows the row
    #: that moved rather than the whole file. Line ending is whatever the file
    #: already has -- never assume per repository, only per file.
    eol = "\n"
    if path.exists():
        with path.open("rb") as fh:
            if b"\r\n" in fh.readline():
                eol = "\r\n"
    rows = sorted(rows, key=lambda r: (r["collection"], r["table"].lower()))
    #: newline="" and NOT newline=eol. With newline="\r\n" Python also
    #: translates the \n the writer emits, so every record ends "\r\r\n" --
    #: which no csv convention round-trips, and some batch CSVs in this repo
    #: really are in that state from exactly this mistake. The terminator is
    #: the writer's job alone.
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=LEDGER_COLS, lineterminator=eol)
        writer.writeheader()
        writer.writerows(rows)


def report(rows: list[dict], today: str, path: Path) -> int:
    """Update the arrears ledger. Returns 1 when this run found NEW arrears.

    `first_seen` is carried over from the previous ledger, so the age of a
    queue entry survives every run; that age is the whole point, because a
    candidate waiting since 2026-10-05 and one that arrived this morning are
    not the same backlog.

    The 230 rows the ledger was seeded with on 2026-10-29 could not get their
    date this way, since no earlier ledger existed. They were dated from
    evidence instead: 88 of them name a table that was already in metadata.csv
    at the last commit before the curated lists were frozen (`d433ee64`,
    2026-09-28), so their first_seen is that date and it is a FLOOR -- the
    arrear may be older. The other 142 arrived during October and carry the
    seeding date. Nothing invents a date it cannot defend.
    """
    before = read_ledger(path)
    current = []
    for r in rows:
        for table in r["misses"]:
            key = (r["collection"], table)
            prior = before.get(key)
            current.append({"collection": r["collection"], "table": table,
                            "coverage": r["coverage"],
                            "first_seen": prior["first_seen"] if prior else today,
                            "last_seen": today})
    write_ledger(path, current)

    keys = {(r["collection"], r["table"]) for r in current}
    new = sorted(k for k in keys if k not in before)
    gone = sorted(k for k in before if k not in keys)
    print(f"\narrears ledger: {len(current)} row(s) in {path.name} "
          f"({len(new)} new, {len(gone)} resolved since the last run)")
    for coll, table in gone:
        print(f"  resolved  {coll:<16} {table}")
    oldest = min((r["first_seen"] for r in current), default="")
    if oldest and oldest != today:
        waiting = sum(1 for r in current if r["first_seen"] == oldest)
        print(f"  oldest entry {oldest} ({waiting} row(s) waiting since then)")
    if not new:
        print("no new arrears. Promotion stays a human step: "
              "collections/README, invariant 1.")
        return 0
    print(f"\n{len(new)} NEW candidate(s) since the last run -- scout and promote "
          f"the real ones (collections/scout_instruments.py), or exclude the rest with a reason:")
    for coll, table in new:
        print(f"  new       {coll:<16} {table}")
    return 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--misses", action="store_true", help="print every missed table")
    ap.add_argument("--collection", help="one collection only")
    ap.add_argument("--report", action="store_true",
                    help=f"update {LEDGER}; exit 1 when this run found new arrears")
    ap.add_argument("--today", help="date to stamp (tests; default today)")
    args = ap.parse_args(argv)
    if args.report and args.collection:
        ap.error("--report writes the whole ledger, so it cannot be scoped "
                 "to one collection")

    collections = read_csv("collections.csv")
    members = read_csv("collection_members.csv")
    meta = read_csv("metadata.csv")
    withdrawn = read_withdrawn()
    meta = [r for r in meta
            if (r["table"].lower(), r.get("dataset", "")) not in withdrawn]
    tags = read_csv("tags.csv")

    #: Case-insensitive, because `tags.table` is all-lowercase while 295
    #: `metadata` names are mixed case -- an exact join loses those 295 (R-31).
    construct = {canon(r["table"]): (r.get("construct name") or "").lower()
                 for r in tags}
    by_collection: dict[str, set[str]] = {}
    for row in members:
        by_collection.setdefault(row["collection"], set()).add(row["table"])

    rows = []
    for coll in collections:
        if coll.get("coverage") == "metadata-complete" or coll.get("kind") in SKIP_KINDS:
            continue
        if args.collection and coll["collection"] != args.collection:
            continue
        toks = tokens_for(coll)
        if not toks:
            continue
        held = by_collection.get(coll["collection"], set())
        narrow_toks = id_tokens(coll)
        candidates, narrow = set(), set()
        for row in meta:
            tag = construct.get(canon(row["table"]), "")
            if rule_refuses(coll.get("rule", ""), tag):
                continue
            if any(matches(t, row["table"], tag) for t in toks):
                candidates.add(row["table"])
            if any(matches(t, row["table"], tag) for t in narrow_toks):
                narrow.add(row["table"])
        ruled_out = read_excluded(coll["collection"])
        candidates = {t for t in candidates if canon(t) not in ruled_out}
        narrow = {t for t in narrow if canon(t) not in ruled_out}
        misses = sorted(narrow - held)
        broad_misses = sorted(candidates - held)
        recall = (len(held & candidates) / len(candidates)) if candidates else None
        recall_id = (len(held & narrow) / len(narrow)) if narrow else None
        rows.append({"collection": coll["collection"], "coverage": coll["coverage"],
                     "members": len(held), "candidates": len(candidates),
                     "narrow": len(narrow), "misses": misses,
                     "broad_misses": broad_misses,
                     "recall": recall, "recall_id": recall_id, "tokens": narrow_toks})

    rows.sort(key=lambda r: (r["recall_id"] if r["recall_id"] is not None else 2,
                             -len(r["misses"])))
    print(f"{'collection':<20}{'coverage':<19}{'members':>8}{'id-cand':>9}"
          f"{'id-miss':>9}{'id-rec':>8}{'broad-cand':>12}{'broad-rec':>11}")
    for r in rows:
        rec = "-" if r["recall"] is None else f"{r['recall']:.2f}"
        rid = "-" if r["recall_id"] is None else f"{r['recall_id']:.2f}"
        print(f"{r['collection']:<20}{r['coverage']:<19}{r['members']:>8}"
              f"{r['narrow']:>9}{len(r['misses']):>9}{rid:>8}"
              f"{r['candidates']:>12}{rec:>11}")
    total_miss = sum(len(r["misses"]) for r in rows)
    broad_miss = sum(len(r["broad_misses"]) for r in rows)
    print(f"\n{len(rows)} collection(s). {total_miss} table(s) name the "
          f"collection's own instrument and are not in it; {broad_miss} more "
          f"under the generous reading.")
    print("Recall only: a name token cannot establish that a candidate BELONGS, "
          "so read the misses rather than bulk-adding them.")
    if args.misses:
        for r in rows:
            if r["misses"]:
                print(f"\n{r['collection']} ({len(r['misses'])} missed, tokens "
                      f"{', '.join(r['tokens'])}):")
                for name in r["misses"]:
                    print(f"  {name}")
    if args.report:
        today = args.today or dt.date.today().isoformat()
        return report(rows, today, HERE / LEDGER)
    return 0


if __name__ == "__main__":
    sys.exit(main())
