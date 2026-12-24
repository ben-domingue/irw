"""
term_gap.py -- which vocabulary does the corpus carry that no search has used?

Every search term so far was thought up by a person or an agent. Nothing ever
asked the corpus. A table that shipped tells us what a productive deposit
calls itself, and `metadata/tags.csv` holds that for every live table as
`construct name`. This compares the two:

  acronyms   instrument acronyms in construct names ("DASS-21", "UTAUT"),
             counted by distinct study, that never appear in a logged term
  phrases    2-3 word phrases common in the construct names of tables that no
             logged term matches -- the tables that arrived by accident
  types      per `construct type`, the share of tables no logged term matches

It reads two files and writes one CSV. No network, no ledger. Its output is a
list of *candidate* terms, not of good ones: a candidate is worth a search
only once `repo_term_scout.py` shows it returns deposits nobody has triaged.

    python term_gap.py                 # -> runs/term_gap_<today>.csv
    python term_gap.py --min-studies 3 --top 300

"Study" is the table name up to its first underscore, so the 30 tables of one
deposit count once.
"""
import argparse
import csv
import collections
import os
import re
from datetime import date

LOG_PATH = "search_terms_log.csv"
TAGS_PATH = os.path.join("..", "metadata", "tags.csv")

# Words that say what kind of thing was searched for, not which thing. Dropped
# from a logged term before matching, so "grit scale" covers "Short Grit Scale
# (Grit-S)" the same way "grit" does.
GENERIC = frozenset(
    "scale scales questionnaire inventory test survey measure index short form "
    "items item task assessment data dataset validation".split())

# Too common in construct names to be a term on their own.
FILLER = GENERIC | frozenset(
    "the of and for in to a an on with by from de la version revised brief "
    "general adult child children self perceived related social health "
    "behavior not about during under based three".split())

# Capitalised tokens that are not instruments.
NOT_ACRONYMS = frozenset(
    "NA II III IV US UK EU AI IT PE CE TC TI PL AR SES IRW ISO PI IN "
    "COVID-19 DSM-5".split())

_ACRONYM = re.compile(r"\b[A-Z][A-Z0-9]{1,7}(?:-[A-Z0-9]{1,4})?\b")


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def core(term: str) -> str:
    """A logged term with its generic words removed."""
    return " ".join(w for w in norm(term).split() if w not in GENERIC)


def study(table: str) -> str:
    return table.split("_")[0]


def load_terms(log_path: str = LOG_PATH) -> set:
    """Every logged query, lower-cased. Read with csv.reader, not DictReader:
    a few rows have five fields (an unquoted comma in the notes)."""
    terms = set()
    with open(log_path, newline="", encoding="utf-8") as f:
        r = csv.reader(f)
        next(r, None)
        for row in r:
            if len(row) < 2:
                continue
            q = row[1].strip().lower()
            if q and not q.startswith("["):
                terms.add(q)
    return terms


def term_cores(terms: set) -> set:
    cores = {core(t) for t in terms if t.isascii()}
    cores.discard("")
    return cores


def is_matched(construct_name: str, cores: set) -> bool:
    """Does any logged term occur, as whole words, in this construct name?"""
    n = f" {norm(construct_name)} "
    return any(f" {c} " in n for c in cores)


def acronym_searched(acronym: str, terms: set) -> bool:
    pat = re.compile(r"(?<![a-z0-9])" + re.escape(acronym.lower()) + r"(?![a-z0-9])")
    return any(pat.search(t) for t in terms)


def find_acronyms(tags: list, terms: set, min_studies: int) -> list:
    by = collections.defaultdict(set)
    for row in tags:
        for a in set(_ACRONYM.findall(row["construct name"])):
            if a not in NOT_ACRONYMS and not re.fullmatch(r"[A-Z]\d", a):
                by[a].add(study(row["table"]))
    out = []
    for a, studies in by.items():
        if len(studies) >= min_studies and not acronym_searched(a, terms):
            out.append({"kind": "acronym", "candidate": a,
                        "n_studies": len(studies),
                        "example_tables": "; ".join(sorted(studies)[:3])})
    return sorted(out, key=lambda r: (-r["n_studies"], r["candidate"]))


def find_phrases(tags: list, cores: set, min_studies: int, top: int) -> list:
    by = collections.defaultdict(set)
    for row in tags:
        if is_matched(row["construct name"], cores):
            continue
        w = norm(row["construct name"]).split()
        grams = set()
        # Single words ("use", "attitude") are too broad to search on.
        for n in (2, 3):
            for i in range(len(w) - n + 1):
                g = w[i:i + n]
                # A phrase must start and end on a content word.
                if g[0] in FILLER or g[-1] in FILLER:
                    continue
                grams.add(" ".join(g))
        for g in grams:
            by[g].add(study(row["table"]))
    rows = [{"kind": "phrase", "candidate": g, "n_studies": len(s),
             "example_tables": "; ".join(sorted(s)[:3])}
            for g, s in by.items() if len(s) >= min_studies]
    return sorted(rows, key=lambda r: (-r["n_studies"], r["candidate"]))[:top]


def type_coverage(tags: list, cores: set) -> list:
    total, unmatched = collections.Counter(), collections.Counter()
    for row in tags:
        k = row.get("construct type", "") or "NA"
        total[k] += 1
        if not is_matched(row["construct name"], cores):
            unmatched[k] += 1
    return [(k, n, unmatched[k]) for k, n in total.most_common()]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--log", default=LOG_PATH)
    ap.add_argument("--tags", default=TAGS_PATH)
    ap.add_argument("--min-studies", type=int, default=4,
                    help="keep a candidate seen in at least this many studies")
    ap.add_argument("--top", type=int, default=200, help="phrases to keep")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    terms = load_terms(args.log)
    cores = term_cores(terms)
    with open(args.tags, newline="", encoding="utf-8") as f:
        tags = [r for r in csv.DictReader(f) if r.get("construct name")]

    print(f"{len(terms):,} logged terms ({len(cores):,} distinct English "
          f"cores) against {len(tags):,} tagged tables\n")
    print(f"{'construct type':48} {'tables':>7} {'no term':>8}")
    for k, n, u in type_coverage(tags, cores)[:12]:
        print(f"{k[:48]:48} {n:7,} {u:7,}  {u / n:4.0%}")

    rows = (find_acronyms(tags, terms, args.min_studies)
            + find_phrases(tags, cores, args.min_studies, args.top))
    out = args.out or os.path.join("runs", f"term_gap_{date.today()}.csv")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["kind", "candidate", "n_studies",
                                           "example_tables"],
                           lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    n_acr = sum(r["kind"] == "acronym" for r in rows)
    print(f"\n{n_acr} unsearched acronyms, {len(rows) - n_acr} phrases -> {out}")
    print("Candidates only. Scout before searching: "
          "python repo_term_scout.py --terms <file>")


if __name__ == "__main__":
    main()
