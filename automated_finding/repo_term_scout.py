"""
repo_term_scout.py -- cheap per-term yield measurement before a repo sweep.

The repository twin of pmc_term_scout.py. A full search of a term costs a
triage of every candidate it returns, and which terms carry a sweep is not
knowable in advance. This runs discovery only -- the same connectors,
exclusions and relevance filter a real run uses -- and reports, per term:

  relevant   hits that pass the relevance filter and are not already in IRW,
             human_review/ or a staged dictionary row
  new        of those, the ones absent from repo_triage_seen_keys.csv, i.e.
             never triaged. This is the term's marginal yield.

Read-only: it downloads no files, appends nothing to search_terms_log.csv and
touches no ledger, so scouting a term does not move its --since watermark.

    python repo_term_scout.py --terms terms.txt
    python repo_term_scout.py "UTAUT" "measurement invariance" --controls

Read `new` against a control, not as a number. A term searched many times
still shows dozens of never-triaged hits (grit: 76 on 2026-12-23), because
--since runs skip older deposits and triage runs are capped. --controls adds
three such terms so the baseline is in the same file. Read `sample_titles`
too: "resilience" returns urban and protein resilience alongside the scale.

For an instrument acronym or name, `on_target` is the share of `new` hits whose
title looks like it is about that instrument: it has the full name, one of the
name's own content words ("depression" for DASS-21), a word from the `topic`
column of instrument_names.csv, or a measurement word ("scale", "validation"). A low share means the acronym mostly names something
else (TIPI valves). Search the full name then, not the acronym. `attachments`
counts new hits titled as a file of a paper ("Additional file 3 of ..."),
which often hold total scores. Neither column says the data are item-level.

A source that did not answer is named in `unsearched`; that term's counts are
then a floor. Expect about two minutes a term.
"""
import argparse
import csv
import re
import sys
import time
from datetime import date

import irw_discover_updated as D
from irw_batch_updated import load_seen_keys
from term_gap import FILLER, TOPIC_SEP, load_names, norm

FIELDNAMES = ["term", "relevant", "new", "on_target", "attachments",
              "new_by_source", "unsearched",
              "secs", "sample_titles"]
DEFAULT_SOURCES = ["datacite", "mendeley", "figshare", "dataverse", "zenodo", "osf"]
CONTROLS = ["grit", "self-efficacy", "resilience"]


def seen_key(hit) -> str:
    """The key irw_batch_updated.py would file this hit under."""
    return D.canonical_doi(hit.doi) if hit.doi else hit.url


_MEASUREMENT = re.compile(
    r"\b(?:scales?|subscales?|questionnaires?|inventor(?:y|ies)|psychometrics?|validation|"
    r"validity|reliability|factor analysis|factor structure|measurement invariance|"
    r"item response|rasch|likert|surveys?)\b", re.I)
_ATTACHMENT = re.compile(
    r"^\s*(?:additional[ _]file|supplementa\w+|(?:data[ _]?sheet|table|image|"
    r"presentation|figure)[ _]?s?\d|s\d+[ _](?:file|table|data|appendix))|_MOESM\d", re.I)


def names_for(term: str, names: dict) -> list:
    """The full names behind a term, whether it is the acronym or a name, each
    with its topic words appended."""
    if term in names:
        return names[term]
    return [f for fs in names.values() for f in fs
            if f" {norm(term)} " == f" {norm(f.split(TOPIC_SEP)[0])} "][:1]


def on_target(title: str, full_names: list) -> bool:
    """Is this title about the instrument, as far as a title can say?"""
    title = re.sub(r"<[^>]+>", " ", title)
    if _MEASUREMENT.search(title):
        return True
    # Six letters, so "depressive" and "resiliencia" count.
    words = {w[:6] for w in norm(title).split()}
    return any(w[:6] in words for f in full_names for w in norm(f).split()
               if len(w) > 3 and w not in FILLER)


def summarize(term: str, hits: list, seen: set, unsearched: set, secs: float,
              full_names: list = ()) -> dict:
    new = [h for h in hits if seen_key(h) not in seen]
    by = {}
    for h in new:
        by[h.source] = by.get(h.source, 0) + 1
    share = (f"{sum(on_target(h.title, full_names) for h in new) / len(new):.0%}"
             if full_names and new else "")
    return {"term": term, "relevant": len(hits), "new": len(new),
            "on_target": share,
            "attachments": sum(bool(_ATTACHMENT.search(h.title)) for h in new),
            "new_by_source": ";".join(f"{k}={v}" for k, v in sorted(by.items())),
            "unsearched": ",".join(sorted(unsearched)),
            "secs": round(secs),
            "sample_titles": " || ".join(h.title[:90] for h in new[:6])}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("queries", nargs="*")
    ap.add_argument("--terms", help="file of terms, one per line")
    ap.add_argument("--sources", nargs="+", default=DEFAULT_SOURCES,
                    choices=sorted(D.SOURCE_MAP))
    ap.add_argument("--controls", action="store_true",
                    help=f"also scout {', '.join(CONTROLS)} as a baseline")
    ap.add_argument("--out", default=f"repo_term_scout_{date.today()}.csv")
    args = ap.parse_args()

    terms = list(args.queries)
    if args.terms:
        terms += [t.strip() for t in open(args.terms, encoding="utf-8") if t.strip()]
    if args.controls:
        terms = CONTROLS + terms
    terms = list(dict.fromkeys(terms))
    if not terms:
        ap.error("no terms given")

    srcs = [D.SOURCE_MAP[s] for s in args.sources]
    exclude, seen = D._load_auto_exclusions(), load_seen_keys()
    names = load_names(topics=True)
    out = D.in_runs_dir(args.out)
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDNAMES, lineterminator="\n")
        w.writeheader()
        for i, t in enumerate(terms, 1):
            t0 = time.time()
            hits = D.discover([t], exclude, True, sources=srcs)
            row = summarize(t, hits, seen, D.unsearched_sources(t), time.time() - t0,
                            names_for(t, names))
            w.writerow(row)
            fh.flush()
            print(f"  {i:3}/{len(terms)}  new={row['new']:4}  "
                  f"relevant={row['relevant']:4}  "
                  f"on_target={row['on_target'] or '-':>4}  {t}"
                  + (f"  (unsearched: {row['unsearched']})" if row["unsearched"] else ""),
                  file=sys.stderr, flush=True)
    print(f"\n{len(terms)} terms scouted -> {out}")


if __name__ == "__main__":
    main()
