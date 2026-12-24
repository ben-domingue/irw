"""
irw_discover_monthly.py
========================
Incremental monthly discovery run for a fixed list of high-hit terms against
the most productive repositories (OSF, Dataverse by default). Meant to be
invoked on a schedule (see the `schedule` skill) so new candidates surface
without re-running the same terms against the same full history every time.

How incrementality works:
  - Each term's `--since` date is looked up from this script's own prior
    entries in search_terms_log.csv, not the whole log. The log is shared
    with other parts of the pipeline (e.g. PLOS batch term reuse) whose
    rows don't represent a repository-API run at all -- scoping the lookup
    to rows this script wrote (output_file starts with "monthly_candidates_")
    avoids picking up an unrelated date and silently under-searching.
  - The lookup is also scoped to the *source set* being queried this run,
    not just the term text: a prior row only counts as covering this run
    if its logged sources= set is a superset of --sources. A term's date
    from an osf+dataverse run does not establish coverage for a later
    zenodo-only run of the same term -- zenodo was never actually checked,
    so using that date would silently skip everything zenodo has ever
    published for the term. (Fixed 2026-08-14 after exactly this happened:
    an ad hoc run against zenodo/dryad/figshare/datacite/scholars_portal/
    surf inherited the same-day osf/dataverse sweep's "already run today"
    date and returned almost nothing until re-run with an explicit
    lookback. See automated_finding PR #1625 / TODO.md.)
  - A term run for the first time at a given source set has no prior row,
    so it falls back to --default-lookback-days (default 90) before today.
  - One row per term is appended to search_terms_log.csv the moment that
    term finishes (not batched to the end of the run), with today's date,
    so next month's invocation advances automatically and an interrupted
    sweep keeps the terms it did complete. Rerun the rest with --terms.
  - A row's sources= lists only the sources that actually completed a
    search of that term -- a source that was hard-blocked, or that hit a
    proxy/timeout/5xx on that particular query, is left out (and named in
    not_searched=). An incomplete search is never written down as an empty
    one, because last_run_date() would then advance the watermark past a
    window nobody queried. See searched_for() in main().

TERM_LIST below is a starting point, not a final answer -- edit it freely.
Pull candidates from search_terms_log.csv (which terms/notes mention high
hit counts) and BATCH_LOG.md (which batches such terms fed) before trusting
it as-is.

Run:
    python irw_discover_monthly.py                      # full run: TERM_LIST + 200 rotated old terms
    python irw_discover_monthly.py --old-terms 0         # TERM_LIST only
    python irw_discover_monthly.py --mode weekly         # HIGH_YIELD_TERMS subset (~15 terms)
    python irw_discover_monthly.py --dry-run             # show since-dates only, no queries
    python irw_discover_monthly.py --sources osf dataverse zenodo figshare

`surf` (DataverseNL) and `scholars_portal` were dropped from
irw_discover_updated.SOURCES on 2026-10-29 for a ~0.4%/0.8% shipped rate
(see the comment on SOURCES there). They were never in DEFAULT_SOURCES
here, and they stay reachable through --sources; don't put them back in
an example without re-measuring.
"""

from __future__ import annotations

import os
import csv
import sys
import argparse
from datetime import datetime, timedelta, timezone
from dataclasses import asdict

from irw_discover_updated import (
    discover, SOURCE_MAP, _load_auto_exclusions, resolve_out_path,
    blocked_sources, unsearched_sources,
)

LOG_PATH = "search_terms_log.csv"
OUT_PREFIX = "monthly_candidates_"

# Candidate terms for the monthly run -- work this out with Ben before
# scheduling for real. search_terms_log.csv's `notes` field doesn't record
# per-term hit counts consistently enough to rank terms by historical yield,
# so this draft leans on two things BATCH_LOG.md does say explicitly:
#   - bare/root terms outperform qualified ones ("grit" surfaced hits
#     "grit scale" missed on page 1 -- see the 2026-07-xx entry on relevance
#     ranking vs phrase matching), so terms below are unqualified constructs,
#     not "X scale"/"X questionnaire" forms.
#   - these specific constructs are called out as having produced real,
#     processed hits in past batches (not just present in the relevance
#     filter's CONSTRUCT_TERMS vocabulary, which is necessary but not
#     sufficient evidence of yield).
# Unvetted beyond that -- edit freely.
TERM_LIST = [
    # Personality / individual differences
    "personality",
    "self-esteem",
    "grit",
    "self-efficacy",
    "emotion regulation",
    "resilience",
    "procrastination",
    "perfectionism",
    "narcissism",
    "dark triad",
    "locus of control",
    "self-control",
    "optimism",
    "attachment",
    "social desirability",
    "alexithymia",
    "shyness",
    "authenticity",
    "creativity",
    "curiosity",
    "rumination",
    # Clinical / psychopathology
    "depression",
    "anxiety",
    "burnout",
    "perceived stress",
    "loneliness",
    "post-traumatic stress",
    "childhood trauma",
    "insomnia",
    "eating disorder",
    "substance use",
    "internet addiction",
    "gaming disorder",
    "phobia",
    "obsessive-compulsive",
    "suicide risk",
    "dissociation",
    "health anxiety",
    "math anxiety",
    "impostor syndrome",
    # Health / well-being
    "well-being",
    "life satisfaction",
    "quality of life",
    "health literacy",
    "illness perception",
    "fatigue",
    "sleep quality",
    "medication adherence",
    "body image",
    "eating behavior",
    "flourishing",
    "happiness",
    "hope",
    "vitality",
    "positive affect",
    "gratitude",
    # Social / relationships
    "social support",
    "relationship satisfaction",
    "empathy",
    "trust",
    "conspiracy beliefs",
    "vaccine trust",
    # Academic / cognitive
    "academic motivation",
    "working memory",
    "executive function",
    "test anxiety",
    "self-regulated learning",
    "growth mindset",
    "academic buoyancy",
    "learning motivation",
    "meaning in life",
    "stroop",
    "flanker",
    "simon task",
    "go/no-go",
    "stop signal",
    "task switching",
    "prospective memory",
    # Work / organizational
    "job crafting",
    "work engagement",
    "psychological capital",
    "organizational justice",
    "psychological safety",
    "job satisfaction",
    "workplace incivility",
    "microaggressions",
    "turnover intention",
    "abusive supervision",
    "surface acting",
    "coping",
    # Consumer / economic / decision
    "financial literacy",
    "risk perception",
    "science literacy",
    "purchase intention",
    "technology acceptance",
    "delay discounting",
    # Sport / physical
    "sport motivation",
    "physical activity enjoyment",
    # Educational measurement / ability testing.
    # Added 2026-08-25 after the discovery audit found this list carried no
    # ability or achievement coverage at all -- 3,764 logged queries and not
    # one for rasch, item bank, concept inventory, spatial ability, student
    # assessment, essay scoring or test equating, in any mode. That is the
    # IRW's own core domain and it is where large, item-rich, IRT-relevant
    # data lives. The one-off 2026-08-25 sweep over these terms recovered
    # alexandrowicz_2018_cesd and sumner_2022_* (see BATCH_LOG.md).
    "reading comprehension",
    "listening comprehension",
    "vocabulary test",
    "spelling test",
    "literacy assessment",
    "mathematics achievement",
    "numeracy",
    "science achievement",
    "achievement test",
    "student assessment",
    "classroom assessment",
    "multiple choice exam",
    "essay scoring",
    "knowledge test",
    "language proficiency",
    "concept inventory",
    "reasoning test",
    "spatial ability",
    "cognitive ability",
    "emotion recognition accuracy",
    # Psychometric method terms -- a paper doing IRT/DIF/equating work almost
    # always deposits the item-level responses it modelled.
    "rasch analysis",
    "item bank",
    "differential item functioning",
    "test equating",
    "computerized adaptive testing",
    # Misc
    "youth development",
    "employability skills",
]

# Small, proven-yield subset for a weekly pass. This started as a verbatim
# copy of irw_discover_plos_monthly.py / irw_discover_pmc_monthly.py's
# HIGH_YIELD_TERMS -- those files' comments already anticipate divergence
# ("they don't need to stay in sync going forward"), and this is that
# divergence, taken on 2026-09-07.
#
# Why it has to diverge: the PLOS/PMC connectors match a term against
# article *full text*, where a bare construct word is nearly always used in
# its psychological sense. This connector matches against dataset *titles*
# on DataCite/Dataverse/OSF, where the same word is a naked keyword and
# collides with unrelated fields. Two terms carried the whole cost:
#
#   "grit"       -> 5 of the 2026-09-07 run's 23 candidates, all false: the
#                   GRIT-ADB hydrography database (x2), a GRIT GNSS network
#                   station, and a German library-science article by an
#                   author named Grit Bumann. No grit-titled candidate has
#                   ever reached a good flag. Dropped: the psychological
#                   sense is reliably reached by "growth mindset" and
#                   "academic motivation", which are already here, and the
#                   full ~125-term monthly TERM_LIST still carries it.
#   "resilience" -> 3 of 3 false that week (built-environment overheating,
#                   firm innovation in China, Miami-Dade climate
#                   investment), and historically it pulls coral reefs,
#                   wildfire recovery, irrigation, supply chains and
#                   agricultural yield. Narrowed rather than dropped, since
#                   the psychological construct is genuinely high-yield.
#
# The remaining 13 terms are unambiguous enough as titles to keep bare.
HIGH_YIELD_TERMS = [
    "self-esteem",
    "self-efficacy",
    "depression",
    "anxiety",
    "burnout",
    "perceived stress",
    "well-being",
    "life satisfaction",
    "loneliness",
    "academic motivation",
    "work engagement",
    "psychological resilience",
    "procrastination",
    "growth mindset",
]

# datacite is here so the blocked-source backfill in from_datacite() can
# actually fire on a scheduled run: it lifts a publisher's _DATACITE_SKIP entry
# exactly when that publisher's own connector is blocked, which is worthless if
# datacite is never queried. It also carries its own weight when nothing is
# blocked -- it aggregates ICPSR, UK Data Service, DANS and hundreds of other
# repositories no other connector reaches (its skip list keeps it from
# duplicating the ones that do). Listed last so the sources it backfills for
# get their block detected before it runs; see _effective_datacite_skip().
DEFAULT_SOURCES = ["osf", "dataverse", "datacite"]


def _parse_logged_sources(notes: str) -> set[str] | None:
    """Extract the {'sources=a,b,c'} set this script wrote into a log row's
    notes field, or None if the note has no parseable sources= segment
    (e.g. a legacy row from before this field existed)."""
    for part in notes.split(";"):
        part = part.strip()
        if part.startswith("sources="):
            return set(s.strip() for s in part[len("sources="):].split(",") if s.strip())
    return None


def last_run_date(term: str, active_sources: set[str], log_path: str = LOG_PATH) -> str | None:
    """Most recent date this monthly script itself ran `term` against a
    source set that fully covers `active_sources`, or None if it never has.

    Only considers rows whose output_file this script wrote (see
    OUT_PREFIX) -- ignores rows logged by other parts of the pipeline that
    happen to reuse the same term text (e.g. PLOS batches). Critically,
    also only considers rows whose logged sources= set is a superset of
    active_sources: a prior run of "self-esteem" against osf+dataverse
    does NOT establish a --since date for a later run of "self-esteem"
    against zenodo -- that source was never actually checked, and using
    the osf/dataverse row's date would silently skip everything zenodo
    has ever published for the term. A row with no parseable sources=
    (legacy) is treated as not covering anything, so it can't wrongly
    narrow the window either -- it just falls through to the fallback
    lookback, which is always safe (only ever searches more, not less)."""
    best = None
    try:
        with open(log_path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("query", "").strip().lower() != term.strip().lower():
                    continue
                # basename: output_file gained a runs/ prefix 2026-08-18;
                # historical rows are bare filenames.
                if not os.path.basename(
                        row.get("output_file", "")).startswith(OUT_PREFIX):
                    continue
                logged_sources = _parse_logged_sources(row.get("notes", ""))
                if logged_sources is None or not active_sources.issubset(logged_sources):
                    continue
                d = row.get("date", "").strip()
                if d and (best is None or d > best):
                    best = d
    except FileNotFoundError:
        return None
    return best


def append_log_rows(rows: list[dict], log_path: str = LOG_PATH) -> None:
    fieldnames = ["date", "query", "output_file", "notes"]
    file_exists = True
    try:
        open(log_path, "r").close()
    except FileNotFoundError:
        file_exists = False
    with open(log_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        if not file_exists:
            writer.writeheader()
        writer.writerows(rows)



# ---------------------------------------------------------------------------
# Old-term rotation (added 2026-12-16)
# ---------------------------------------------------------------------------
# TERM_LIST is ~125 terms; search_terms_log.csv holds ~6,400 more from hand
# sweeps that no routine ever re-ran, so a deposit published under one of them
# after its single hand run was never looked for. Each full run therefore also
# takes the --old-terms least-recently-searched of those (repo mode only), and
# searches them since their last repo-mode run. Its log rows carry OUT_PREFIX
# like every other row this script writes, so a rotated term moves to the back
# of the queue and its next turn uses last_run_date() like any TERM_LIST term.

_ARTICLE_MODE_MARKERS = ("plos", "pmc")


def _is_repo_mode_row(row: dict) -> bool:
    """A log row that was a repository-connector search (mode 3), not a PLOS/PMC
    journal search and not a bookkeeping summary row ("[full] 125 terms x ...")."""
    q = row.get("query", "").strip()
    if not q or q.startswith("["):
        return False
    text = (row.get("output_file", "") + " " + row.get("notes", "")).lower()
    return not any(m in text for m in _ARTICLE_MODE_MARKERS)


def select_old_terms(n: int, exclude: set[str], log_path: str = LOG_PATH
                     ) -> list[tuple[str, str]]:
    """The n repo-mode terms in the log, outside `exclude` (case-insensitive),
    whose most recent repo-mode search is oldest. Returns (term, last_date)
    pairs, oldest first; ties broken by term so the order is reproducible.
    The term keeps the spelling of its most recent row."""
    if n <= 0:
        return []
    excl = {t.strip().lower() for t in exclude}
    latest: dict[str, tuple[str, str]] = {}
    try:
        with open(log_path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if not _is_repo_mode_row(row):
                    continue
                term = row["query"].strip()
                key = term.lower()
                if key in excl:
                    continue
                d = row.get("date", "").strip()
                if key not in latest or d >= latest[key][0]:
                    latest[key] = (d, term)
    except FileNotFoundError:
        return []
    ranked = sorted(latest.items(), key=lambda kv: (kv[1][0], kv[0]))
    return [(term, d) for _, (d, term) in ranked[:n]]


def old_term_since(term: str, last_any: str, active_sources: set[str],
                   fallback_since: str, log_path: str = LOG_PATH) -> str:
    """--since for a rotated term. A prior run of this script against a covering
    source set is a real watermark (see last_run_date). Failing that, the hand
    run's date is only trusted as far back as the default lookback: a hand run
    may have queried other sources than this one, so the earlier of the two is
    used, which only ever searches more."""
    prior = last_run_date(term, active_sources, log_path)
    if prior:
        return prior
    return min(d for d in (last_any, fallback_since) if d)


from irw_triage_updated import preflight_deps


def main():
    preflight_deps()
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["weekly", "full"], default="full",
                     help="weekly: HIGH_YIELD_TERMS subset (~15 terms), for a frequent "
                          "small-scope pass. full: TERM_LIST (~100 terms), the original "
                          "monthly sweep. Default 'full' preserves this script's original "
                          "behavior for the existing scheduled routine.")
    ap.add_argument("--sources", metavar="NAME", nargs="+", default=DEFAULT_SOURCES,
                     help=f"sources to query (choices: {', '.join(SOURCE_MAP)})")
    ap.add_argument("--default-lookback-days", type=int, default=90,
                     help="--since to use for a term with no prior monthly run")
    ap.add_argument("--dry-run", action="store_true",
                     help="print each term's computed --since date and exit, no queries run")
    ap.add_argument("--out", default=None,
                     help=f"output CSV (default: {OUT_PREFIX}<mode>_<today>.csv)")
    ap.add_argument("--note", default="",
                     help="free text appended to every log row's notes -- say why a "
                          "non-standard run happened (e.g. re-covering a window an "
                          "earlier run lost), so the row is readable a month later")
    ap.add_argument("--terms", metavar="TERM", nargs="+", default=None,
                     help="run only these terms instead of the mode's whole list. "
                          "For re-covering a window a previous run lost -- a term "
                          "not in the mode's list is still accepted (it just gets "
                          "the default lookback, having no prior run to read).")
    ap.add_argument("--old-terms", type=int, default=None, metavar="N",
                     help="also search the N least-recently-searched repo-mode terms "
                          "from search_terms_log.csv that are not in TERM_LIST "
                          "(default: 200 in full mode, 0 in weekly mode or with --terms)")
    args = ap.parse_args()
    note_suffix = f" -- {args.note.strip()}" if args.note.strip() else ""

    unknown = set(args.sources) - set(SOURCE_MAP)
    if unknown:
        ap.error(f"Unknown sources: {', '.join(unknown)}. Choices: {', '.join(SOURCE_MAP)}")
    active_sources = [SOURCE_MAP[s] for s in args.sources]

    terms = HIGH_YIELD_TERMS if args.mode == "weekly" else TERM_LIST
    if args.terms:
        off_list = [t for t in args.terms if t not in terms]
        if off_list:
            print(f"[terms] not in the {args.mode} list, running anyway: "
                  f"{', '.join(off_list)}", file=sys.stderr)
        terms = list(args.terms)
        print(f"[terms] restricted to {len(terms)} of the {args.mode} list")

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    fallback_since = (datetime.now(timezone.utc) - timedelta(days=args.default_lookback_days)).strftime("%Y-%m-%d")

    active_sources_set = set(args.sources)
    since_by_term = {}
    for term in terms:
        prior = last_run_date(term, active_sources_set)
        since_by_term[term] = prior if prior else fallback_since

    n_old = args.old_terms
    if n_old is None:
        n_old = 200 if (args.mode == "full" and not args.terms) else 0
    old_terms = set()
    if n_old > 0:
        picked = select_old_terms(n_old, set(TERM_LIST) | set(HIGH_YIELD_TERMS) | set(terms))
        for term, last_any in picked:
            since_by_term[term] = old_term_since(term, last_any, active_sources_set,
                                                 fallback_since)
            old_terms.add(term)
        if picked:
            print(f"[old terms] +{len(picked)} rotated terms, last searched "
                  f"{picked[0][1]} .. {picked[-1][1]}")
        terms = list(terms) + [t for t, _ in picked]

    if args.dry_run:
        print(f"Mode: {args.mode} ({len(terms)} terms). Sources: {', '.join(args.sources)}")
        for term, since in since_by_term.items():
            if last_run_date(term, active_sources_set):
                origin = "prior monthly run (same source set)"
            elif term in old_terms:
                origin = "rotated old term, hand run's date capped at the default lookback"
            else:
                origin = f"first run at this source set, {args.default_lookback_days}d lookback"
            print(f"  {term!r}: since={since} ({origin})")
        return

    out_path = resolve_out_path(args.out, f"{OUT_PREFIX}{args.mode}_{today}.csv")
    exclude = _load_auto_exclusions()
    if exclude:
        print(f"Excluding {len(exclude):,} DOIs already in the IRW dictionary")

    # One row per (deposit, term): a deposit two terms return has two rows, which
    # irw_batch_updated.py merges into one that names both.
    fieldnames = ["source", "title", "doi", "published", "url", "query"]
    outf = open(out_path, "w", newline="", encoding="utf-8")
    writer = csv.DictWriter(outf, fieldnames=fieldnames, lineterminator="\n")
    writer.writeheader()

    hits_by_term = {term: 0 for term in terms}

    def on_hit(h, term):
        hits_by_term[term] += 1
        writer.writerow(asdict(h))
        outf.flush()

    # One log row appended per term, as soon as that term finishes -- not
    # batched to the end. A ~100-term sweep runs for hours, and a container
    # restart or a killed process partway through used to throw away the
    # record of every term already done, so a rerun either redid them all or
    # (worse) skipped them believing they were logged. Per-term rows make an
    # interrupted sweep cost only the in-flight term: rerun the rest with
    # --terms. Also why searched_for() is computed per term rather than once
    # at the end.
    def searched_for(term: str) -> list[str]:
        """The sources that actually completed a search of `term`.

        Two ways a source contributes nothing:
          * hard-blocked for the whole run (WAF challenge etc.) -- blocked_sources()
          * failed to complete this particular query (proxy down, timeout, 5xx,
            malformed response) -- unsearched_sources(term)
        Either way, claiming it in this term's sources= note would let
        last_run_date() advance the --since watermark past a window nobody ever
        searched: an invisible, permanent hole in coverage. Leaving it out means
        the next run finds no covering row and falls back to the (always-safe,
        only-ever-wider) default lookback.

        The per-term half of this exists because of the 2026-09-02 full sweep:
        the outbound proxy went down mid-run, every connector swallowed the
        ProxyError as if it were "no more results", and 88 of 125 terms logged a
        false "0 candidates; sources=<all 8>" -- advancing their watermark past
        the 2026-06-04-to-now window for good, with 1,330 real candidates found
        on the rerun. Nothing was blocked run-wide, so a whole-run check saw
        nothing wrong. See BATCH_LOG.md.
        """
        skip = (blocked_sources() | unsearched_sources(term)) & set(args.sources)
        return [s for s in args.sources if s not in skip]

    starved = []
    missing_by_source: dict[str, list[str]] = {}
    for term, since in since_by_term.items():
        print(f"\n[term] {term!r} (since {since})", flush=True)
        discover([term], exclude, relevance_on=True, sources=active_sources,
                  on_hit=lambda h, term=term: on_hit(h, term), since=since)
        searched = searched_for(term)
        missing = sorted(set(args.sources) - set(searched))
        if not searched:
            starved.append(term)
        for src in missing:
            missing_by_source.setdefault(src, []).append(term)
        miss_note = f"; not_searched={','.join(missing)}" if missing else ""
        append_log_rows([{
            "date": today,
            "query": term,
            "output_file": out_path,
            "notes": f"monthly automated run{'; old-term rotation' if term in old_terms else ''}; "
                     f"{hits_by_term[term]} candidates; "
                     f"sources={','.join(searched)}; "
                     f"since={since}{miss_note}{note_suffix}",
        }])

    outf.close()

    total = sum(hits_by_term.values())
    print(f"\n{total} candidates found -> {out_path}")
    print(f"Logged {len(since_by_term)} term rows to {LOG_PATH}")

    blocked = blocked_sources() & set(args.sources)
    if blocked:
        print(f"\n!! BLOCKED this run, NOT logged as searched: "
              f"{','.join(sorted(blocked))} -- their since-window is left "
              f"un-advanced so a later run re-covers it", file=sys.stderr, flush=True)
    if starved:
        print(f"!! {len(starved)}/{len(terms)} term(s) had NO source complete a "
              f"search; their rows record 0 sources so no watermark moves: "
              f"{', '.join(starved)}", file=sys.stderr, flush=True)

    # Per-source coverage. The two warnings above catch a source that failed
    # for the WHOLE run (blocked) and a term that no source reached (starved).
    # Neither catches the middle case: one source failing on some terms and
    # succeeding on others. That is silent by construction -- each affected
    # term logs an honest `not_searched=<src>` and its watermark correctly
    # stays put, so nothing is corrupted, but nobody is told either, and the
    # only trace is a substring buried in search_terms_log.csv.
    #
    # It is not hypothetical: the 2026-09-07 weekly repos run lost osf on 5 of
    # 15 terms (self-efficacy, depression, perceived stress, work engagement,
    # growth mindset) and reported success. A source quietly covering two
    # thirds of a sweep, week after week, is exactly the kind of decay that
    # only shows up much later as "discovery yield is down" with no cause
    # attached. Print the coverage every run so a degraded source has to
    # announce itself.
    if missing_by_source:
        print(f"\n!! INCOMPLETE SOURCE COVERAGE ({len(terms)} term(s) this run):",
              file=sys.stderr, flush=True)
        for src, terms_missed in sorted(missing_by_source.items(),
                                        key=lambda kv: (-len(kv[1]), kv[0])):
            shown = ', '.join(terms_missed[:8])
            more = f", +{len(terms_missed) - 8} more" if len(terms_missed) > 8 else ""
            print(f"   {src}: searched {len(terms) - len(terms_missed)}/{len(terms)} "
                  f"term(s); MISSED {shown}{more}", file=sys.stderr, flush=True)
        print("   Those terms' watermarks did not advance, so a later run "
              "re-covers them -- but a source missing most of a run is a bug "
              "to chase, not a transient to ignore. Re-run the missed terms "
              "with --terms once the source is healthy.",
              file=sys.stderr, flush=True)
    elif args.sources:
        print(f"Source coverage: all {len(args.sources)} source(s) completed "
              f"all {len(terms)} term(s).", flush=True)


if __name__ == "__main__":
    main()
