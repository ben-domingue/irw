---
name: irw-automated-finding
description: This skill should be used when the user asks to "find new datasets for IRW", "run discovery", "search for item response datasets", "triage candidates", "retriage human_assistance rows", "process the queue", or otherwise references the automated_finding pipeline (irw_discover_updated.py, irw_batch_updated.py, irw_retriage_ha.py, irw_discover_plos.py, irw_discover_pmc.py, irw_process_queue.py) or its TODO.md/BATCH_LOG.md. Also applies to searching individual open-access journals (e.g. PLOS ONE, or any journal in irw_discover_pmc.py's JOURNALS list) directly, as opposed to data repositories, and to the journal_scout/ yield-measurement study used to decide which journals are worth adding to that list.
---

# IRW Automated Finding Pipeline

Orchestrates the multi-step pipeline in `automated_finding/` that finds,
triages, and standardizes candidate datasets for the Item Response Warehouse.
The scripts and full column/flag reference already live in
`automated_finding/README.md` — read it before running anything unfamiliar.
The output format itself — schema, naming, edge cases, and what counts as
a legitimate candidate in the first place (e.g. what `id` is allowed to
identify, what a "response" is) — is defined in `datastandard.md` at the
repo root; this file does not restate it. That makes `datastandard.md`
the authority not just when writing a script (Step 3), but for any
triage/review judgment call about whether a candidate fits — check it
before inventing a fit-or-skip rule that isn't written down anywhere.
This file is the orchestration layer: which step to run, in what order,
and the pipeline-specific hard rules that must not be skipped.

Work from inside `automated_finding/`.

## Prerequisites

`irw_batch_updated.py` and `irw_triage_updated.py` need `pandas`, `openpyxl`
(for `.xlsx` sources), `pyreadstat` (for `.sav`/`.sas7bdat` sources, via
`pd.read_spss`/`pd.read_sas`), and `pyreadr` (for `.RData`/`.rds` sources —
`.dta` needs neither extra package, `pd.read_stata` is pandas-native).
`irw_discover_updated.py` only needs `requests`, which is commonly already
present. A fresh machine may not have these installed — check with
`python3 -c "import pandas, openpyxl, pyreadstat, pyreadr"` before running
the triage steps. If missing and `pip install` refuses with
"externally-managed-environment",
`pip3 install --user --break-system-packages pandas openpyxl pyreadstat pyreadr`
is a reasonable, reversible fix (installs to the user's own site-packages,
no sudo, no system package changes) rather than fighting with a venv.
`irw_discover_plos.py` additionally needs `xlrd` (for old-style `.xls`
Supporting Information files — `openpyxl` only handles `.xlsx`); install the
same way if missing.

**This is enforced, not advisory.** Every entry point calls
`preflight_deps()` (in `irw_triage_updated.py`) as the first statement of
`main()`: it checks the optional readers, attempts a
`pip install --user --break-system-packages` for whatever is missing, and
aborts the run with `SystemExit` if any are still absent. Do not remove or
work around that call. The reason is concrete — a missing reader does not
fail loudly, it makes `load_table()` raise per-file, which the callers
record as a per-row `download_failed` that looks exactly like a dead URL,
and the DOI/key is then written to the seen ledger so the candidate is never
retried. The 2026-08-24 repos run and the 2026-08-25 PLOS run each lost
double-digit candidates this way (see `BATCH_LOG.md`).

**Cloud/CCR runs start from a bare sandbox.** `preflight_deps()`'s
auto-install handles this, but if the sandbox blocks outbound pip the run
will now abort rather than silently produce an all-`no_usable_file` result —
that abort is the correct outcome, and the fix is to install the packages in
the environment, not to skip the check.

## Before doing anything

0. **Reserved sources.** Some sources are held back and must not be found,
   triaged, staged or named anywhere in this repo (`automated_finding/reserved.py`,
   which holds only keyed hashes). The scripts drop them silently, but nothing
   catches a table built by hand except CI, and by then the branch is public.
   So, with the key in place (`~/.config/irw/reserved_key`, from Ben):
   - run `python automated_finding/reserved.py selftest` before a run; if it
     says the key is missing or wrong, stop and tell Ben. Don't work around it.
   - before writing a data script, a dictionary row, a BATCH_LOG entry or a PR
     body for a source, check its DOI/URL:
     `echo "<doi or url>" | python automated_finding/reserved.py check-stdin`.
     Exit 1 means reserved: drop it and don't mention it anywhere, including
     the log, the PR and your summary.
   - before pushing, run `python automated_finding/reserved.py check-diff origin/main`.
1. Read `TODO.md` — the short list of currently open action items (on-hold
   datasets, unresolved `worth_retrying` cases, pending uploads). Check
   whether anything you're about to do overlaps with it.
2. Read `BATCH_LOG.md` — the running, append-only log of every discovery
   run, batch, and decision made so far. Check it before starting new work
   so effort isn't duplicated (e.g. a search term or DOI already covered).
   `TODO.md` is for "what's still open"; `BATCH_LOG.md` is for "what's
   already been decided" — read both, but they answer different questions.
3. Read `search_terms_log.csv` — the permanent record of every query already
   run through `irw_discover_updated.py`. Only add genuinely new terms.
4. **The old queue Google Sheet (both its "human eye" and "to be processed"
   tabs) is deprecated as of 2026-08-12** — it grew to ~4,846 rows on the
   "human eye" tab alone and became unmanageable. Don't read from it, write
   to it, or tell the user to paste anything into it. Rows that flag
   `human_review` now go straight into a permanent CSV under
   `human_review/` in this repo — see Step 2/2b below for exactly which
   rows that means and the naming convention. `biblio_*.csv` rows (for
   Redivis/dictionary-sheet entries) still follow the older "prepare a CSV
   directly in `automated_finding/`, tell the user what to paste in" pattern
   — that part is unaffected by this change, only the human-review
   destination changed. Earlier batches used a scratchpad/`/tmp` path for
   staging CSVs (e.g. `/tmp/biblio_batchN.csv`) — don't repeat that: the
   scratchpad directory is tied to the session that created it, so the user
   can't reliably find it afterward (confirmed 2026-07-15 — biblio rows for
   a resolved batch had to be relocated into `automated_finding/` after the
   user couldn't locate them). `license_blocked_candidates.csv` and prior
   `biblio_*.csv` files already follow this repo-tracked pattern.
5. **Know where files go: every per-run output belongs in `runs/`.**
   The candidate lists, triage outputs, retriage outputs, and sanity-check
   CSVs this pipeline generates all live in `automated_finding/runs/` —
   never at the top level of `automated_finding/`. Pass `--out
   runs/<name>.csv` explicitly; the scripts also route a bare `--out
   name.csv` into `runs/` themselves (`in_runs_dir()` in
   `irw_discover_updated.py`), and resolve a bare *input* filename to
   `runs/<name>.csv` if it isn't at cwd (`resolve_in_path()`), so an older
   command still works. `runs/` is gitignored in full — don't `git add -f`
   anything in it, and don't report a run as "committed" on the strength of
   a file being written there.

   **A per-run CSV is not supposed to be committed anywhere.** If you find
   `git add` refusing one because `runs/` is ignored, that is the rule
   working, not an obstacle: do not copy the file up to
   `automated_finding/` to get it committable, and do not `-f` it. Five
   scheduled routines did exactly that between 2026-08-25 and 2026-09-07
   before the top-level names were ignored too. What a run should commit is
   the standing record only — the `search_terms_log.csv` and seen-key
   appends, the `BATCH_LOG.md` write-up, and any rows Step 2b appended to
   `data/conjoint/candidates.csv` (the conjoint ledger; it lives outside
   `automated_finding/`, so add it by path). Put the flag breakdown and
   anything a human needs to act on in the PR description and BATCH_LOG,
   not in a committed CSV.

   What stays at the top level of `automated_finding/` is the standing,
   cumulative record — never write these into `runs/`:
   `search_terms_log.csv`, `plos_seen_dois.csv`, `pmc_seen_dois.csv`,
   `repo_triage_seen_keys.csv`, `repo_triage_key_queries.csv`,
   `license_blocked_candidates.csv`,
   `plos_deferred_candidates.csv`, any `pii_blocked_candidates.csv`, the
   `biblio_*.csv` handed to the user for the dictionary sheet, plus
   `BATCH_LOG.md`, `TODO.md`, and the `human_review/` directory. (The
   conjoint ledger, `data/conjoint/candidates.csv`, is standing too.)

   **A batch's unworked leads and its unrun ranked terms are standing
   records too** (added 2026-09-20). A sweep's per-run triage CSV is
   disposable only once every actionable row has landed somewhere durable,
   and "the four largest leads are named in BATCH_LOG" is not that: the
   other twenty exist solely in a gitignored file, while their DOIs are
   already in `pmc_seen_dois.csv`, so a later run skips them and they are
   permanently invisible. That is the identical shape to the #2203 defect,
   where only 260 of 3,167 ledger DOIs could be re-mined because the rest's
   verdicts died with their `runs/` CSVs. So write the leads to a tracked
   `leads/<mode>_leads_<date>.csv` carrying a `status` column
   (`unworked`/`shipped`/`blocked_licence`/`skipped_pii`/`rejected_content`)
   and a note, and if the batch ranked more terms than it ran, write the
   ranking to a tracked backlog CSV with a column marking which were run.
   `leads/pmc_leads_2026-09-20.csv` and `pmc_term_backlog.csv` are the worked
   examples. Rule of
   thumb: if deleting it after the batch write-up would lose information,
   it does not belong in `runs/`.
6. **Pick a discovery mode before running anything.** There are three
   independent, non-overlapping discovery sources, each with its own
   script, journal/repo scope, and term-recycling pool — check which one
   the user means (they may say "PLOS", name a specific journal from
   `irw_discover_pmc.py`'s `JOURNALS`, or just say "find candidates" /
   "run discovery", which defaults to the repo-based mode below). If it's
   genuinely ambiguous, ask rather than guessing:

   1. **PLOS journals** — `irw_discover_plos.py`. See "Alternate discovery
      source: single-journal search (PLOS ONE)" below.
   2. **The Europe-PMC-covered journals** — `irw_discover_pmc.py` (PeerJ,
      Scientific Reports, and the rest of `JOURNALS` — deliberately *not*
      PLOS, which stays on mode 1). See "Alternate discovery source:
      Europe-PMC-based multi-journal search" below.
   3. **Data repositories** (Dataverse/Zenodo/OSF/Dryad/Figshare/...) —
      `irw_discover_updated.py`, Steps 1-4 immediately below.

   These three pull from disjoint search surfaces, so a term already run
   against one is *not* a duplicate query against another — each has its
   own term-recycling rule (see the "Term selection" note in each mode's
   section) rather than one shared one.

## Step 1 — Discover (mode 3: data repositories)

```bash
python irw_discover_updated.py "search term 1" "search term 2" --out runs/candidates.csv
```

- Exclusion (`_load_auto_exclusions()`) now checks two sources: DOIs already
  in the IRW dictionary, and DOIs already logged in any `human_review/*.csv`
  (added 2026-08-12, replacing the old "human eye" sheet dedup that never
  actually existed as an automated check). This means a candidate a person
  already reviewed and passed on in a past batch won't resurface in a new
  discovery run. `irw_discover_plos.py` and `irw_discover_pmc.py` share the
  same function, so this applies to all three discovery modes automatically.
- Pick terms not already in `search_terms_log.csv`. Good sources of new terms:
  named instruments not yet covered, constructs adjacent to recent batches,
  or a domain the user names explicitly.
- **Before inventing terms, ask the corpus (#4100).** `python term_gap.py`
  lists instrument acronyms and phrases that shipped tables carry in their
  construct names but that no logged term contains. It is offline and takes
  seconds. Its output is candidates, not terms: put the ones you would
  consider in a file and run `python repo_term_scout.py --terms <file>
  --controls`, which runs discovery only and writes nothing to the log or the
  ledger. Search a candidate when its `new` count is in the range of the
  three control terms and its `sample_titles` are survey or test data. A
  count alone is not enough: a much-searched term still shows dozens of
  untriaged hits, and "resilience" returns urban and protein resilience.
  A source named in `unsearched` did not answer, so that row is a floor.
  For an instrument, scout the acronym and its `full_name`: they return mostly
  different deposits. Start with rows whose `name_searched` is `no` or
  `journals only`, and drop an acronym whose `on_target` share is low (MAAS: 6%).
  The first pass (2026-12-23) found whole unsearched families: instrument
  acronyms (DASS-21, PSS-10, HADS), technology acceptance (UTAUT), and method
  terms that name how a deposit was analysed ("measurement invariance",
  "scale development", "PLS-SEM").
- **Caveat on terms logged before 2026-07-14**: `irw_batch_updated.py`
  couldn't see `.sav`/`.dta`/`.sas7bdat`/`.RData` files at all before that
  date (fixed — see `BATCH_LOG.md`'s "Pipeline fix" note) — any landing page
  whose *only* file was one of those formats was silently triaged as
  `no_usable_file` without ever being opened. All 575 pre-fix **English**
  terms were re-run against this fix (2026-07-15): found 186 previously-
  invisible alt-format candidates out of 10198 (1.8%), yielding 21 new
  tables across 9 datasets — that's done, don't repeat it. The ~1500
  logged **non-English** terms have not been re-run this way; a per-language
  pilot to gauge whether it's worth doing at scale is queued in `TODO.md`
  (deliberately after other open items) rather than done yet — check there
  for the current state of that decision.
- **Translate every term into at least these 8 languages and include all
  variants in the same discovery run**: Spanish, German, French, Chinese
  (Simplified), Japanese, Arabic, Dutch, Korean (the set used in batch 9).
  Non-English repositories (especially Dataverse installations run by
  non-US institutions) surface real candidates that the English term alone
  misses. Batch 9 did this (9 languages × 30 topics); batches 10–13 regressed
  to English-only by omission, not by decision — don't repeat that. A batch
  of N English terms should become N × 9 discovery queries (English +
  8 translations), all logged and run together, not as a separate follow-up.
- After the run, append every term (English and each translation) to
  `search_terms_log.csv` as its own row.
- For a **recurring, incremental** run of a fixed term list against OSF/
  Dataverse (e.g. a scheduled monthly check) rather than a one-off manual
  run, use `irw_discover_monthly.py` instead — it computes `--since` per
  term from its own prior runs so each pass only surfaces what's new. See
  `README.md`'s `irw_discover_monthly.py` entry for details; edit its
  `TERM_LIST` before relying on it, it's a starting draft.
  Since 2026-12-16 a full run also searches the 200 least-recently-searched
  repo-mode terms from `search_terms_log.csv` that are not in `TERM_LIST`
  (`--old-terms N`, 0 to turn off), so terms from hand sweeps get re-checked
  for new deposits. They run after `TERM_LIST` and log like any other term,
  so a rotated term goes to the back of the queue.

## Step 2 — Triage

```bash
python irw_batch_updated.py runs/candidates.csv --limit 10 --out runs/triage_test.csv   # sanity check first
python irw_batch_updated.py runs/candidates.csv --out runs/irw_triage.csv --retriage   # full run
python irw_batch_updated.py runs/candidates.csv --out runs/irw_triage.csv --retriage --resume   # if interrupted
```

**The scheduled repos run also passes `--backlog repo_triage_backlog.csv`**
(#3388). It triages candidates an earlier capped or failed run still owes before
the new ones, and writes back what this run's `--limit` left. Without it the
remainder past the cap is lost for good. PLOS/PMC/one-off runs leave it off.

**Pass `--retriage` on any scheduled or unattended run.** It chains Step 2b
in-process over this run's `human_assistance` rows, writing
`<out>.retriage_ha.csv`. Without it the step was reliably skipped — see
Step 2b.

- **Expect this to be slow.** Each candidate is a real network download plus
  a parse; a ~500-row candidate file has taken on the order of 2 hours
  wall-clock, dominated by per-domain rate limiting and the occasional large
  `.xlsx` (slow via `openpyxl`, can spike memory into the GBs transiently —
  not a hang, just let it run). Launch the full run in the background and
  check `wc -l irw_batch_checkpoint.jsonl` for progress rather than waiting
  on it synchronously.
- **On a large candidate pool (thousands of rows) where you only need a
  narrow yes/no signal** (e.g. "does this resolve to an alt-format file at
  all?"), a full triage is overkill and can take 1-2 days. Use
  `resolve_data_files()` from `irw_batch_updated.py` directly in a small
  throwaway script for a metadata-only pass (lists filenames via each repo's
  API, no download/parse) to narrow the pool first, then run full triage
  only on what's left. This cut a 10198-candidate pool to 186 in ~82 minutes
  during the 2026-07-15 re-discovery (see `BATCH_LOG.md`).
- **If one source (e.g. Dataverse) is rate-limiting or timing out mid-run**,
  don't stall on it or drop it outright — split into a fast-sources-first
  pass and a deferred pass for the degraded source once it recovers, then
  merge results. Used successfully 2026-07-15; see `BATCH_LOG.md`'s
  "English-terms re-discovery" entry for the concrete phase-1/phase-2
  pattern.
- Sort `runs/irw_triage.csv` by `flag`, `good` first.
- `good` rows → go straight to Step 3 (write a processing script), unless
  Step 2b routed the row to the conjoint ledger (see Step 2b). There is
  no "stage it in the queue sheet first" step — that tab exists but this
  pipeline doesn't write to it (confirmed 2026-07-14: none of batches 14-16's
  processed DOIs were ever added to it). Don't add that step back in.
- `human_assistance` rows → run Step 2b before deciding what to do with them.
- Once every `good`/`worth_retrying` row has a processing script (or a
  documented skip reason) and every `human_review` row has been written to
  `human_review/` (see Step 2b), delete the local triage CSV — it's
  temporary; `search_terms_log.csv` is the permanent record.
- **Non-human/animal subjects are not, by themselves, a reason to skip.**
  `datastandard.md`'s `id`-column definition already establishes this —
  `id` is "the focal unit being measured — typically a person, but
  sometimes another entity" (its own example is a word in a lexical
  task). A repeated-measures item/trial battery on animals fits the
  standard id/item/resp long format exactly as well as a human Likert
  survey does. Skip a candidate for the same reasons you'd skip a human
  one (composite-only data, N too small, no real item structure, no
  per-subject repeats) — not simply because the subject isn't human.
  (2026-08-10: a cichlid mate-preference candidate was dropped pre-review
  on "non-human" grounds alone during PLOS batch 21's worth_retrying pass
  — that reasoning wasn't grounded in `datastandard.md` and was wrong;
  re-evaluate any future non-human candidate on content merits per the
  actual standard, not an invented species restriction.)

## Step 2b — Retriage `human_assistance` (REQUIRED, not optional)

Normally you get this for free: `irw_batch_updated.py --retriage` chains it,
and the two scheduled article connectors
(`irw_discover_plos_monthly.py`, `irw_discover_pmc_monthly.py`), which
triage in-process and never touch `irw_batch_updated.py`, run it
unconditionally at the end of every run. Run it by hand only for a triage
CSV that was produced without either:

```bash
python irw_retriage_ha.py --input runs/irw_triage.csv --output runs/irw_retriage_ha.csv
```

**A triage run is not finished until this has happened.** It was worded as
"recommended" until 2026-09-07, and the scheduled routines duly skipped it
week after week, committing triage CSVs with no `refined_flag` column at
all. `#2076` fixed that on the `irw_batch_updated.py` path only, which is
not the path the scheduled PLOS/PMC connectors take — so the 2026-09-08
PLOS weekly run skipped the step again, nineteen hours after "REQUIRED"
merged. Both connectors call it directly now. That is not a cosmetic gap: until the bucket is sub-classified, the
`not_item_response` rows can't be dropped, the `human_review` rows can't be
archived to `human_review/`, and the remainder can't be told apart from
either — so the whole `human_assistance` bucket silently becomes nobody's
job. If you are reporting on a run, "Step 2b: skipped" is a defect to state
plainly, not a detail to omit.

Sub-classifies each `human_assistance` row into `conj` / `not_item_response` /
`aggregate_continuous` / `wrong_file_selected` / `recoverable_format` /
`worth_retrying` / `human_review` (see README for what each means and the
typical action). Usually resolves ~60% of the bucket automatically.

**Conjoints go to the `conj` source (#2887), not core and not "out of
scope".** The same step scans every row of the triage, `good` included, and
appends each conjoint to `data/conjoint/candidates.csv` as `todo`, or as
`held: <reason>` when the triage already shows a failed intake rule (a licence
other than CC0, CC BY or CC BY-SA; fewer than 100 respondents). Check the
`[conj] routed N` line. A conjoint is detected from its title ("conjoint",
"discrete choice experiment") or from `task` and `profile` columns together;
one you only recognise on reading (randomized candidate, immigrant, vaccine or
policy profiles that respondents choose between or rate) you route by hand
with `route_conjoints()` (README, "Conjoint experiments"). Do not write a core
processing script for it, do not reduce it to a bare `id`/`item`/`resp` file
(the LGBTQ-judges deposit DVN/CDLVDH, batch 19), and do not skip it. Building
a ledger row is separate work under `data/conjoint/README.md`: labels as
displayed or hold, `stage_dict_row.py --source conj`, design records.

**Only rows whose `refined_flag` is literally `human_review` go into
`human_review/`.** Since 2026-09-09 the script does this for you: at the
end of every run it writes them to
`human_review/human_review_<source>_<date>.csv`, merging and de-duplicating
on `doi` if that file already exists, and `--no-archive` opts out. It used
to be a step the caller had to remember, and the 2026-09-09 PMC weekly run
is what happens when nobody does — Step 2b's own output lives in `runs/`,
which is gitignored, so its three `human_review` rows died with the
container. Check the `[human_review] archived N row(s)` line is in the run
output; if you are writing one of these by hand instead, name it
`human_review/human_review_<mode>_batch<N>.csv` (e.g.
`human_review_pmc_batch1.csv`, `human_review_plos_batch27.csv`,
`human_review_batch14.csv` for the repository-discovery mode) — a
permanent, git-tracked archive, replacing the old "human eye" queue-sheet
tab (deprecated 2026-08-12). These files are never deleted and nothing
needs to be pasted anywhere; they double as the exclusion list new
discovery runs check (see Step 1). The other five buckets are **not**
human-review rows and must **not** go in `human_review/` — they still need
machine-side follow-up (a re-download, a re-read with a different
delimiter, a second look for a wave column, etc.) before anyone can decide
anything, so they stay exactly where they already lived: dropped
(`not_item_response`, and `aggregate_continuous` when it's a genuine
composite), or kept on disk as the batch's own retriage CSV with an open
`TODO.md` entry until acted on (`recoverable_format`, `wrong_file_selected`,
`worth_retrying`, and `aggregate_continuous` when it turns out to be a
legitimate continuous per-item response).

**Keep the `query` column.** Candidates and triage output name the search
term(s) that found each deposit (#4100), and `repo_triage_key_queries.csv`
keeps them for good: commit it whenever you commit
`repo_triage_seen_keys.csv`. Carry the column into the batch's `leads/` file and through any hand-made
or merged candidates CSV; without it a shipped table cannot be credited to
a term.

**Every refined flag is also written back to the seen ledger** (since
2026-10-18, by `chain_step2b`, into the `refined_flag` column of
`repo_triage_seen_keys.csv` / `pmc_seen_dois.csv` / `plos_seen_dois.csv`).
Before that, Step 2's verdict was recorded permanently and Step 2b's was
not: the key went into the ledger as `human_assistance`, every later run
skipped it, and the bucket that would have made it a lead existed only in
the gitignored `runs/`. The repos ledger accumulated **2,223** such keys
that way; re-mining the Dataverse share of them in 2026-10 returned 42 live
tables from ~500 keys (irw#3051, and irw#2203 is the same shape on the PMC
ledger). So:

- A run that is **meant** to leave the ledger alone passes
  `--ignore-seen-keys` / `--ignore-seen-dois`, and the write-back is
  skipped with it. That is the re-mine case and it is correct.
- Check the `[step 2b] N refined flag(s) recorded in <ledger>` line is in
  the run output. If instead you see `Step 2b's refined flags were NOT
  recorded`, a new entry point is calling `chain_step2b` without
  `ledger=`/`key_field=` — fix that, don't work around it.
- To reopen a bucket once the resolver or reader that produced it improves:
  `python seen_ledger.py drop <ledger> --refined-flag recoverable_format
  --apply`, and the next run re-triages those keys.

**When reviewing `human_review` rows by hand, check the reason string
first.** Rows whose only reason is "Could not confidently identify item
columns" are disproportionately real, recoverable datasets, not ambiguous
ones — see README's Step 1b for why and the two specific fixes to try
(header-row offset, text-Likert item columns) before spending real time on
one.

## Step 2c — Claude checks the `human_review` archive

`human_review/` holds about 1,650 rows that the code could not classify.
Until now each one waited for a person to open the raw file. Step 2c lets
Claude look first:

```bash
python irw_claude_assist.py --archive --limit 25 --backend cli
```

For each unchecked row it downloads the file, profiles the columns (names,
types, sample values, three rows; never the full data), and gives Claude the
profile with `datastandard.md` as the system prompt. Claude returns either a
column mapping or a flag with a `flag_kind`. The code, not Claude, applies the
mapping and runs `run_qc()`. Results go to `leads/claude_assist_ledger.csv`,
one row per output scale, and a DOI already in the ledger is skipped unless
`--recheck`. `--backend cli` uses the logged-in `claude -p`; `--backend api`
wants `ANTHROPIC_API_KEY`.

| `verdict` | Meaning | What to do |
|---|---|---|
| `not_item_response` | Claude, high confidence: no person x item data in this file | Nothing. The row is closed; `detail` says why. |
| `lead` | Mapped and QC clean | Build it in Step 3 from `mapping_json`. |
| `needs_human` | QC failed on the mapping, mapping rejected by the code, wrong file or sheet read, below the 100-id floor, or a flag short of high confidence | Open it, as before, but start from Claude's `detail` and `reasoning`. |
| `already_worked` | The deposit is cited by a `data/*.py` script, `metadata/biblio.csv` or a `leads/human_review_recheck_*.csv` ledger; Claude is not asked | Nothing; `detail` names the file. Discovery's DOI exclusion misses these because the dictionary often holds the paper DOI, not the deposit's: 250 of the 1,660 archive rows on 2026-11-06. |
| `not_checked` | Never reached Claude: several data files, no tabular file, blocked licence, download error | As before. Several data files is deliberate: the standard says not to guess. |

**A `lead` is a proposal, not a table.** The script never writes IRW output.
Step 3 still writes `data/<name>.py`, reads the paper or codebook for scale
identities and ranges, and runs Step 4. The mapping saves the column work; it
does not replace the check. Scale names from Claude (`scale_a`, `risk`) are
placeholders, and its `valid_min`/`valid_max` may be inferred from the data
rather than read from the source, which `reasoning` usually says.

**What the code refuses to do on Claude's say-so** (pinned by
`tests/test_claude_assist.py`): drop a response for being outside the
declared range (it fails QC as `resp_out_of_range`); drop a response for not
being a number (`resp_nonnumeric`, the literal-"NA" lesson from #2029); map
text responses through `value_labels` that miss a category (refused); or use a
column name that is not in the file (refused).

**Validation at intake (2026-11-06).** On 32 archive rows already worked by
hand (16 shipped, 16 rejected): Claude flagged 3 shipped datasets, all at
medium confidence, each naming the real difficulty the builder solved
(a mixed conspiracy block, a carried-forward PHQ-9 in an EMA panel, a wide
pre/post design), so none would have been closed. All 4 high-confidence
flags were rejected datasets. 5 rejected datasets mapped cleanly: they were
turned down for reasons outside the file (duplicate rows or no inter-item structure, one per
series, a duplicate deposit), which is why a `lead` is a proposal. On a
dataset built by hand (zenodo 14870714, `sanchezgarcia_2025_*`) the mapping
matched the build exactly: 4 scales, 80 items, 4 covariates, the same
reverse-coded copies and composites dropped.

Written by Stacy Cremer in June 2026 and brought in on 2026-11-06.

## Step 3 — Write the processing script and QC it

**Note:** the README still documents an older `irw_process_queue.py` →
`irw_output/queue/` → `cleaned_index.csv` flow. Per `BATCH_LOG.md`'s
"Workflow notes (2026-06-24)", that intermediate stage was eliminated —
`irw_process_queue.py` is stale and should not be run. `irw_output/queue/`
and `cleaned_index.csv` no longer exist. The README hasn't been updated to
match; treat `BATCH_LOG.md`'s latest workflow notes as authoritative over the
README when they conflict.

**Before writing a new script, check the DOI hasn't already been shipped
via a different pathway.** `pmc_seen_dois.csv`/the PLOS equivalent only
catch re-*discovery* within the same connector, and only once that file
exists and is up to date — they don't catch a DOI that was already turned
into a `data/*.py` script through a different route (e.g. a manual
worth_retrying/deferred-candidate pass) earlier the same day, before that
run's bookkeeping was committed. Run
`grep -rl "DOI: <the doi>" ../data/*.py` (scripts embed the source DOI in
their header comment, see e.g. `data/moon_2023_pregnancy_stress.py`) before
writing a new script for any candidate — if a script already exists for
that DOI, stop and reconcile with the existing one instead of writing a
second, independent script. (2026-08-12: this exact gap let
`10.7717/peerj.16295` get shipped twice — once via a deferred-candidate
resolution pass, again ~3.5 hours later via the next weekly discovery run,
because `pmc_seen_dois.csv` didn't exist yet when the second run's search
executed. Two conflicting `data/moon_2023_*.py` scripts and biblio rows
were both uploaded before the duplication was noticed.)

Current practice (see batches 7–9 in `BATCH_LOG.md` and e.g.
`data/frikha_2023_motivation.py`, `data/germann_2026_terrorism.py`): for each
`good` or `worth_retrying` candidate, write one bespoke script directly in
`data/`, named `authorname_year_construct.py`.

**Read `datastandard.md` at the repo root before writing the script** — it is
the single source of truth for the required schema, column order, file
naming, output location, and the step-by-step conversion logic (load raw
data → identify id/covariates/items → melt to long → clean `resp` → enforce
column order → save). Follow it rather than improvising; this SKILL.md only
covers pipeline orchestration, not the data standard itself.

There is no separate "processing queue" run or intermediate holding
directory — the script IS the queue-processing step, and its output in
`irw_output/` is upload-ready (not a rough draft), so get the QC checks in
Step 4 right the first time.

**While you have the raw file open, note whether the item text is there** —
variable/value labels, stem-bearing column headers, a codebook in the deposit.
Step 3.5 turns that into a shipped item text table in the same batch, and it
is far cheaper to see now than to rediscover later. Record the verdict in the
script's header comment alongside the existing `Source:`/`DOI:`/`Data:`/
`License:` lines, whichever way it goes:

```
Item text: shipped (SPSS variable + value labels)
Item text: not shipped — labels are positional ("FTD-SS Item 1"); needs the published FTD-SS
```

That header is the only permanent per-candidate record of the source, so a
"not shipped" line is what stops the next pass re-deriving the same answer.

## Step 3.5 — Item text, when it's cheap

Item text ships **in the same batch as the response table**, not in a later
`irw-auto-itemtext` pass. Step 3 is the only moment when the raw deposit, the
source paper, and the item-code derivation are all in hand at once — a later
pass has to re-find the paper from the dictionary DOI and reverse-engineer
`data/<table>.py` to learn how the codes were assigned. It is also the safest
moment: of 50 tables audited by the itemtext pipeline, 10 had positional or
script-generated item codes and *every mapping defect found in review was one
of them*. Here you wrote that mapping, so it is known rather than
reconstructed.

**THE PRIME COMMANDMENT — `item` is the join key.** Every `item` value in the
item text table must appear in the response table, spelled exactly as the
response table spells it, and the two sets must match. Same for `resp`. Never
invent either one. A perfectly transcribed instrument whose `item` values
don't line up cannot be linked to a single response and is worthless.

**Keep the source header as `item` when the source has one.** Renaming columns
to a positional code (`{c: f"sas_{i}" for i, c in enumerate(cols)}`,
`f"{prefix}{i+1}"`) throws away a name that was right there and gains nothing:
the order is then the only thing tying code to wording, and a one-position slip
is invisible to every set-comparing gate. If a header is unusable as a code
(a full stem with punctuation, a duplicate), derive the code from it
reversibly and say how in the script header. `itemtext/check_label_claims.py`
screens every mapping row whose script assigns codes by position, and asks its
evidence to say how item k was tied to the k-th column (#2049).

### Do it only when the text is already in hand

Attempt extraction only from what Step 3 already gave you. Do **not** let item
text slow the batch down — the goal is still to maximize data in the IRW.

**Cheap — extract now:**

- SPSS/Stata variable labels *and* value labels (`pyreadstat` exposes both:
  `meta.column_names_to_labels`, `meta.variable_value_labels`). Check both
  levels — the stem is usually in the variable label, the response options in
  the value labels.
- Spreadsheet column headers that are full item stems.
- A codebook / questionnaire / data-dictionary file already in the same
  deposit.
- An appendix or supplementary file of the open-access paper already fetched.

**Not cheap — record and move on:**

- The paper is paywalled, or the instrument is a multi-hop citation away.
- The labels are positional ("FTD-SS Item 1", "Q1"), so the *published*
  instrument is needed to know what was asked.
- The wording exists only in a table *image* (OCR) or a third-party
  reproduction.

**A non-English administration is not a reason to skip.** This bullet used to
end "or a translated substitute". Since the administered-language columns
entered the schema on 2026-09-01 (#1774/#1777) that wording contradicts the
standard, and read literally it would have skipped seven correctly-extracted
tables in the PLOS weekly batch (#1783). Language handling is a *schema* rule,
not a triage rule, and it is owned by `itemtext_standard.md` -- see
"Administered language" there, and core model section 4 of
`irw-auto-itemtext`'s SKILL.md. Follow it there rather than re-deriving it
here.

**A translated instrument whose own terms are unestablished is ALSO already
ruled, and it is the case this pipeline meets most.** The register clearing an
instrument clears the instrument, not every translation of it: the DASS FAQ,
for one, conditions its public-domain grant on translations being public domain
too. That does not block the table and it is not a ruling request. Per
`itemtext_standard.md`'s 2026-09-08 ruling (irw#2121), two instruments are in
play and the test is the terms of **the thing you actually copied** -- so the
original-language wording ships as a stand-in (`text_source=
translated_substitute`, `language` still naming the administered language,
`_translated` empty) while the adaptation's wording is held. Both limits bind:
the adaptation must be a straight translation rather than a revision, and the
original's own terms must be quoted in the provenance `note`, not asserted.
`gerou_2023_dass21` (2026-10-19b) is the worked example from this pipeline:
Lyrakos & Arvaniti's Greek DASS-21 held, the public-domain English shipped, all
21 stems read across the two languages first. **Write the hold as a register
row for the TRANSLATION** so the next reader meets it beside the instrument's
`ship`, and do not stall the batch on it.

When you skip, say **where the text actually is** in the `data/<table>.py`
header and in the `BATCH_LOG.md` entry, so a later pass starts from an answer
instead of re-deriving one. That is the whole cost of skipping — one sentence.

**Say which label levels you checked, not just what you concluded.** A skip
verdict is the one output here that nothing downstream re-tests: no gate runs
on a table that was never attempted, so the prose in the header is the whole
record. `estevez_2021_*` (#1770) was skipped on "no variable labels and no
value labels for any item"; the file carried value labels for all 82 shipped
items, and the verdict had been written from the variable-label level alone.
Name both levels — "no variable labels; value labels present but only on the
covariates", "both levels empty" — so the next reader can tell a checked
absence from an unchecked one.

Two carve-outs: **never extract item text for `enem*` tables** (Ben handles
those separately), and a table skipped for PII/license/N<100 has its item text
skipped with it.

### Name the instrument from the stems before you ship it — REQUIRED

**The deposit's own label is not an identification.** Of the 35 `__items`
tables staged on 2026-10-18, five were concealed by the label this step wrote
for them, because the label came from the deposit's metadata rather than from
reading the stems:

| the label written | what the stems actually were |
|---|---|
| "as administered by Hung 2026" | the Tuckman Procrastination Scale (1991), verbatim; and Leppink et al. 2013 cognitive load, with the IL/EL/GL subscale structure intact |
| "Implicit theories of intelligence (growth mindset) items" | Dweck's ITIS, verbatim |
| the construct, "academic self-efficacy" | the MSLQ self-efficacy subscale, with "English class" substituted for "this class" |
| "Teacher support items" | a teacher-support scale that is **not** the Metheny TSS the register carries |

A label written from deposit metadata describes who deposited the file. The
rights rule turns on who wrote the items, and those are different facts. Read
two or three distinctive stems and search them verbatim before you write the
label, then record either an identification (author, year, instrument) or the
fact that you looked and the stems match nothing published. "Author-developed"
is a claim that needs the same evidence as any other.

**`mapping_basis` and `text_source` are extraction bases, not rights bases.**
`study_materials` says where the words were found. `canonical_instrument` says
they are the instrument's own wording, which is the opposite of a permission —
it was the starkest row in the 2026-10-18 batch. And a deposit's CC licence
covers the depositors' own material, not a third-party instrument they
reproduced inside it. None of the 35 staged rows recorded a rights basis at
all, because the three bases available look like they answer the question.

So write both into the row's `note`, first thing, in this shape:

```
instrument: Tuckman Procrastination Scale, Tuckman 1991 (stems searched verbatim); rights: none found -- HELD
instrument: stems match no published scale (searched 3 verbatim); rights: study-authored under the deposit's CC BY
```

**Check the identified name against `itemtext/instrument_rights_register.csv`
by name — do not just run the gate.** Two reasons, both load-bearing:

- `load_register()` keeps only `hold`/`note` verdicts, so a `ship` ruling is
  **invisible** to the gate. Running the gate can discover a prohibition and
  never a permission. On 2026-10-18 that cost a correct table: the MSLQ is
  registered `ship` (public domain, U-Michigan NCRIPTAL, citation only) with a
  note saying adaptations ship too, and it was held anyway.
- A miss is not an all-clear, and a hit is a lead rather than a verdict. The
  register's `match_item_code` patterns miss freely (`^mslq` cannot match
  `ASE1`) and its short stems over-fire (`nervous and` hit a Foreign Language
  Speaking Anxiety item).

**If the instrument has no row, silence does not ship** (ben-domingue,
2026-10-15, on Stanford library copyright counsel's advice) — and writing the
missing row, verdict included, is normal work for this step, not something to
hand back. 14 of the 15 instruments behind the 2026-10-18 holds had no row at
all, which is why nothing warned.

**One generic sentence matching a held instrument's item does not hold the
table** (ben-domingue, 2026-11-25: "ship. that one question is going to be
quite common"). When an author-developed list contains a single common
sentence that is word-for-word an item of a `hold` instrument -- e.g.
`tothe_2021_other_satisfaction` b4_8 "I am satisfied with my life", an SWLS
stem, in an otherwise original satisfaction list -- ship the stem, and say so
in the provenance `note`. The hold covers the instrument, not every common
sentence it contains. `irw-validate` will still WARN `rights_register` on that
item; that WARN is explained by this ruling. This is about ONE stray generic
line. Several items from the same instrument, or its distinctive wording, is
the instrument -- that is still a hold.

**Hold it before upload, not after.** Pulling a table from an unpublished
draft is one `draft.table(name).delete()`. Pulling a published one took a
dedicated withdrawal script and a corpus-wide sweep. The record for a hold is
a dated per-table list (see `automated_finding/itemtext_hold_2026-10-18.csv`),
the held CSVs moved under `itemtext_output/held_<date>/` **with a
`provenance.csv` marker in that directory** — `red_up`'s `HISTORY_MARKER`
guard is what stops an uploader recursing back into them — and a
`HELD, NOT SHIPPED <date>` note on the provenance row.

### Schema and extraction rules — do not restate them here

The item text schema is defined in
`itemtext/.claude/skills/irw-auto-itemtext/references/itemtext_standard.md`
(paths in this section are from the repo root, `irw/src/`) — field
definitions, the `raw_resp` fallback, the merge logic. The extraction
judgment rules — `instructions` vs. `section_prompt`, when to leave
`item_text` blank rather than invent a stem, matching the source's terseness,
never padding an unlabeled scale point with its own number — are Step 4 of
`irw-auto-itemtext`'s SKILL.md. Read them there and follow them; this file
deliberately does not fork a second copy, for the same reason it defers the
response schema to `datastandard.md`.

The two rules worth repeating because they are what the gate actually
enforces: one row per item × response option, and `section_id` is never blank
(use `<table>_1` throughout when the instrument has no real testlet grouping —
the merge needs a join key).

### Output

Write to `automated_finding/itemtext_output/<table>__items.csv` — double
underscore, and the case of `<table>` exactly as the response table spells it.

Keep that directory to `*__items.csv` and the batch's own bookkeeping files.
An uploader walks a directory recursively, so a stray `provenance.csv` or
`notes.csv` used to be uploaded as if it were data -- this has happened, and it
is why `itemtext/itemtables/clean/` exists on the other side. `red_up` now
excludes anything that is not `*__items.csv` when the target is `irw_text`, and
names what it excluded, so a stray file is visible rather than uploaded. Do not
treat that as licence to leave junk there.

### Gate it against the staged response CSV

The response CSV must be **final** before item text is generated from it — the
item and resp sets are checked against the exact file that will ship. Run all
three, in order, from `itemtext/` (as the itemtext skill's own steps do):

```bash
cd itemtext
S=.claude/skills/irw-auto-itemtext/scripts

# 1. Canonical on-disk nulls. NOT optional: our processing scripts are Python,
#    and Python's csv writer emits "NA" where the corpus convention is a bare
#    NA token. Nothing downstream complains; the audit below will.
Rscript $S/normalize_nulls.R ../automated_finding/itemtext_output

# 2. Hard per-table gate — item set and resp set must match exactly.
Rscript $S/validate_items.R <table> \
    ../automated_finding/itemtext_output/<table>__items.csv \
    --resp-csv ../automated_finding/irw_output/<table>.csv
#    Option rows with no resp or raw_resp FAIL unless the table's public_note
#    says so (then WARN): add --provenance ../automated_finding/itemtext_provenance.csv
#    here and in step 3 so the gate can read the note.

# 3. Batch-wide audit: per-item row-count anomalies, option coverage, blank
#    item_text, duplicate rows with conflicting text.
#    Give the report an explicit path OUTSIDE itemtext_output/ -- it defaults
#    to <dir>/audit_report.csv, which would leave a non-items CSV sitting in
#    the upload folder.
Rscript $S/audit_batch.R ../automated_finding/itemtext_output \
    ../automated_finding/runs/itemtext_audit_report.csv \
    --resp-dir ../automated_finding/irw_output
```

Before handing the batch over, confirm the folder is clean:

```bash
ls automated_finding/itemtext_output | grep -v '__items\.csv$'   # must print nothing
```

`--resp-csv` / `--resp-dir` are what make this work before upload: without
them both scripts read live Redivis data, which a table in this pipeline does
not have yet. A FAIL is disqualifying — fix it or ship the response table
alone. Explain every WARN rather than ignoring it.

### Record how the mapping was checked — REQUIRED (ruled 2026-09-03)

The three gates above compare **sets**. If `item_text` for items 3 and 5 were swapped, the
item set, the resp set, the row counts and the whole audit still pass, and the table ships a
plausible, confidently-wrong mapping that nothing downstream will ever catch. That is what
`irw-auto-itemtext`'s **Step 5b** exists for, and until 2026-09-03 this pipeline ran none of
it: 30 tables shipped with no row in `itemtext/mapping_verification.csv`, the permanent
"one row per table, ever" record of how each mapping was verified.

**For every table you ship item text for**, append a row to
`itemtext/mapping_verification.csv` (`table,batch,mapping_basis,uploaded,route,status,evidence`):

- **`mapping_basis=data_labels`** — a `NOT_NEEDED` row. The source file's own variable labels
  tie code to text, so there is nothing for a statistical route to add. State in `evidence`
  WHICH file and which label level did the tying, and how the item codes were derived (core
  model section 3): `data_labels` describes where the words came from, **not** how the code
  was assigned, so a positional or script-generated code still deserves a sentence.
- **anything else** — do Step 5b properly and write `itemtables/`-style
  `verify_<table>.R` in `automated_finding/itemtext_verification/` (with any
  `make_itemtext_<table>.py` that built the item text), from
  `itemtext/.claude/skills/irw-auto-itemtext/references/verify_template.R`. It must fetch its
  own data, print the numbers it compares, verify the MAPPING rather than the plumbing, and end
  with exactly `VERDICT: PASS` or `VERDICT: FAIL`. Then run `lint_verification.R` over the
  result. `NO_ROUTE` is a legitimate outcome — record it rather than leaving a table looking
  checked. `VERIFIED` means the route distinguishes every item from every other item; pinning a
  subscale or a polarity class is `PARTIAL`.

**You are in the best position of anyone to do this**, which is the reason the requirement
lands here rather than being left to a later sweep: you wrote `data/<table>.py`, so the item-code
derivation is *known* to you rather than reconstructed. A later pass has to re-find the paper
from a dictionary DOI and reverse-engineer a script that is frequently not even named after the
table (`neurips_2020` is built by `data/neurlps_2020.R`; one script often writes a dozen tables).

**Also run the two gates added on 2026-09-02**, both cheap, both added because of defects found
in already-published tables:

```bash
irw-validate automated_finding/itemtext_output/*__items.csv
Rscript itemtext/check_provenance.R <path-to-irw_site-main>/itemtext_issues.qmd
```

`irw-validate` catches `dup_item_resp` (a doubled upload; four live tables carried it, #1816) and
`resp_ambiguous` (one `resp` value carrying two opposite scale directions, #1827).
`check_provenance.R` enforces the provenance vocabulary and reports any table shipping
IRW-generated content — a machine translation, or a `key_source=derived_from_responses` answer
key — with no entry on the public issues page.

### Decide whether the table needs an issues-page entry

The public issues page (`itemtext_issues.qmd` in the datapages/irw repo, checked
out at `irw/irw_site/itemtext_issues.qmd` -- a sibling of `src/`, not
`src/../irw_site/`) lists **concrete mismatches between the item text and the
IRW table**: the table has 6 items and the codebook 5, the paper describes a 1-7
scale and the table is on 1-5, the item codes don't identify what was asked.
That is the whole bar. It is not a place for gaps the source never published,
for ordinary missingness, or for a caveat about the study.

Two things make this a real step rather than a formality:

- **A non-empty `public_note` always forces a public callout**, even when the
  structured fields are clean (`draft_issues_qmd.R`, line ~100). So writing a
  chatty `public_note` publishes it. Put anything that is not a text-vs-table
  mismatch in `note`, which is internal.
- **A `data_labels` + `study_materials` table earns no callout by default** --
  the data file itself ties each code to its text, so there is nothing to
  caveat. If a cheap-gate table seems to need one, re-read the bar first.

`validate_items.R` and `audit_batch.R` will not find these for you: they check
item and resp sets at the **table** level, so a per-item defect can sit under a
PASS. Run this scan over the batch before deciding:

```python
# for each __items.csv with a staged response CSV
# 1. observed resp for an item with no option_text row  -> real mismatch
# 2. blank item_text                                    -> real gap
# 3. one item_text on two different items               -> conflation
# 4. option rows never endorsed for that item           -> NOT an issue
# 5. blank option_text at unlabeled midpoints           -> NOT an issue, required
```

Only 1-3 are issues-page material. 4 and 5 are normal and must not be published:
an unendorsed anchor is a fact about the responses, not a defect in the text, and
an unlabeled scale point is *required* to be blank rather than padded with its
own number (`audit_batch.R` warns when you pad it).

If a table does earn an entry, write the `public_note` as the one sentence that
would go in the callout, and say so in the batch's `TODO.md` handoff -- the page
lives in another repo and is edited there, not here.

### Record the provenance

Append one row per attempted table to `automated_finding/itemtext_provenance.csv`
(tracked, cumulative, never deleted at batch close — same class as
`license_blocked_candidates.csv`). Columns, matching the itemtext pipeline's own
record so the two stay diffable:

```
table,mapping_basis,text_source,source_ref,note,public_note,uploaded
```

- `mapping_basis` — how the item↔text tie was established: `data_labels` /
  `paper_explicit` / `paper_order` / `reconstructed` / `unknown`.
- `text_source` — where the wording came from: `study_materials` /
  `canonical_instrument` / `translated_substitute` / `unknown`.
- `public_note` — a one-sentence caveat for the public issues page, or blank.
- `uploaded` — a date, stamped **only** once Ben confirms. Never ahead of it.

Write it `QUOTE_ALL` with CRLF, matching the file's existing rows.

A cheap-gate table should almost always be `data_labels` + `study_materials`,
which is the one basis exempt from needing a `verify_<table>.R`. If you find
yourself writing anything else, that is a signal the table failed the
cheapness test — re-read the gate above before continuing. Neither column says
anything about rights: see "Name the instrument from the stems" above for what
the `note` has to carry instead.

Nothing needs mirroring into `itemtext/`. That pipeline derives its queue by
diffing live `irw_list_itemtext_tables()` against `irw_list_tables()`, so an
uploaded table drops out of it automatically, and a newly found table was
never in `queue_state.csv` to begin with.

## Step 4 — QC before submitting

Before uploading a file from `irw_output/` to Redivis, run through
`datastandard.md`'s "What to verify before saving" checklist — the QC
warnings recorded in the triage CSV point at exactly what to check.

Run `run_qc()` on the final response table. Supply source-documented
`permitted_values` and `item_constructs` when available; the shared validator's
[response-scale evidence](../../../../irw_validate/README.md#response-scale-evidence)
section defines these Python API inputs and their severity rules. Observed
range differences alone warn. Verify the source before splitting or dropping
items, and resolve documentation-backed failures before writing the output.

If the batch also produced item text, its gate chain (Step 3.5:
`normalize_nulls.R` → `validate_items.R --resp-csv` → `audit_batch.R
--resp-dir`) is part of this checklist, and `itemtext_output/` must contain
nothing but `*__items.csv`. Item text is checked against the *final* response
CSV: if a table's response file changes after its item text was written — a
recoded `resp`, a dropped item, a renamed code — regenerate the item text and
re-run the gates. A stale item text table is worse than none, because it
still joins.

One additional hard rule applies at this stage that isn't in
`datastandard.md`, because it's a pipeline/triage concern rather than an
output-format one:

- **PII in the raw source file — skip the whole candidate, don't
  scrub-and-ship. The test is whether the PII is STRUCTURAL or
  INCIDENTAL.** `datastandard.md`'s "no PII" checklist item is phrased as
  "don't include it in the output," which reads as permission to drop the
  offending column(s) and process the rest. That is not the policy here: when
  a source file carries **structural** PII, the whole candidate is a skip —
  the same tier as an unresolvable license, not a fixable QC warning — and
  dropping the column is not an option.

  **Structural** means the PII is a property of a column: the column's job is
  to collect an identifier, or it is populated with identifiers across the
  file. Real names, email addresses, dates of birth, IP addresses, GPS or
  geo-IP coordinates, full postal codes, phone numbers and national ID
  numbers all qualify when they appear this way, as do free-text clinical
  narratives. Judge the column, not the count: one column answered by three
  respondents is still structural if that column asked for a date of birth. A
  deposit with structural PII has not been de-identified by its depositor,
  which is a fact about the whole deposit and not about one column.

  **Incidental** means one respondent volunteered an identifier inside a
  free-typed field whose purpose is not to collect identifiers — a stray
  email or first name in a comments box, or in a free-text age field. That is
  a data-entry accident on the depositor's side, not a collected identifier.
  It does not disqualify the candidate: the value cannot reach IRW output,
  which is `id`/`item`/`resp` plus `cov_*`, and skipping buys no privacy
  because the deposit stays public either way. **Null the offending cell**
  (don't carry it into a `cov_*` column), say in `BATCH_LOG.md` which cell it
  was and why it was read as incidental, and process the rest.

  **`screen_for_pii` will not find these for you.** Its value checks fire
  only on a column OF identifiers (at least 5 matches and 20% of values), so
  one email typed into a free-text `Edad` (age) column screens clean, as it
  did on `10.7910/DVN/VSFCVG` (2026-10-19). When a questionnaire collects age
  or any other demographic as free text, read that column's distinct values
  yourself before shipping.

  **Narrowed 2026-10-19** from the blanket form, which had been reaffirmed
  earlier the same day. It bit on the Parkins Energy Literacy deposit over
  ONE respondent who typed their own email address and first name into a
  comments box; ben-domingue: "i hadn't realized it is this flimsy. one
  random email we can just not carry fwd. i thought we were talking about
  whole columns of pii." The seam turns on a fact you can check about a
  column, which is what keeps a bright line's resistance to motivated
  reasoning — so check the column and record what you found, rather than
  arguing severity per candidate.

  Two worked examples, both real:

  - **Incidental — ships.** `10.7939/DVN/10302`, Parkins Energy Literacy:
    `comments` ("Is there anything you would like to add?") holds 809
    answers, exactly one of which ends "You can get me at
    B1mxsr86@gmail.com" and gives a first name. The column collects
    comments. Null that cell; the candidate is not disqualified on this
    ground. (It is disqualified on another — see the postal-code note
    below.)
  - **Structural — skipped.** `10.5281/zenodo.13913289`, conspiracy beliefs
    in Italy: the column is named `Q009`, and its SPSS variable label is
    "Date of birth?". It holds 1,472 distinct real dates of birth beside
    municipality and province of residence. The name tells you nothing; the
    label and the values tell you the column's job was to collect a
    birthdate. Whole candidate skipped.

  **GEOGRAPHIC CODES ARE NOT A WHOLE-CANDIDATE SKIP. Ruled 2026-10-20 by
  ben-domingue, superseding the 2026-10-19 postal-code ruling below.** The
  seam is no longer structural-vs-incidental for every identifier class. It
  now turns on WHAT the identifier is:

  - **A name or an email address in the data -> skip the whole candidate.**
    Unchanged, and this is the tier the whole-candidate skip exists for.
  - **A postal code, ZIP, or similar geographic/administrative code -> DROP
    THE COLUMN and ship the rest of the table.** Not a skip. Do not carry it
    forward in any form: not as a `cov_*`, not hashed, not truncated to a
    coarser prefix. Drop it and say so in the script header.

  ben-domingue's words, verbatim: "i want to distinguish between names and
  emails. if those are in data, we should skip the whole table. if zip or
  such codes are there, we should *not include* them in the irw but we can
  post other data from the table".

  This reversed two live skips on the day it was made: `10.7910/DVN/QIEEJU`
  (Henderson, 2,862 respondents x 5 waves, skipped on `inputzip_w1`..`_w5`)
  and `10.5061/dryad.6vs80` (HFMD, 3,500 patients, skipped on an 8-digit
  `addressid`). Both are geographic codes, so both ship without those
  columns. The two skips the same batch made on an `Email Address` column
  (`zenodo.22749041`) and a `NOMBRE` column of schoolchildren's real surnames
  (`zenodo.20809`) stand unchanged, because those are the name/email tier.

  Dates of birth, IP/GPS coordinates, phone numbers and national ID numbers
  were not named in this ruling and stay where the paragraphs below put them.
  A date of birth in particular is neither a name/email nor a geographic code
  — treat it as still disqualifying and ask if it is the only thing blocking a
  strong candidate.

  **A short free-text CLINICAL self-report field is a drop-the-column case
  too. Ruled 2026-10-21 by ben-domingue**, on exactly the question the
  paragraph above tells you to ask. The candidate was
  `10.1371/journal.pone.0211929` (Bottesi et al., the Italian IUS-R validation
  battery): 761 respondents x ~361 item columns over 13 instruments, CC BY,
  and the only thing standing in its way was two free-text follow-ups — "type
  of psychological problem" (58 distinct answers, one of which narrates a
  sibling's death) and "medication taken" (39 distinct, e.g. a named list) —
  plus five of the same shape in its second file. No names, emails, dates of
  birth, locations or IDs anywhere. **Drop the columns, in no form** (not as a
  `cov_*`, not hashed, not bucketed), say so in the script header, and ship
  the rest; the batch shipped 13 tables and 97,231 responses. Keep the binary
  yes/no flags such a field follows up (`probl_psico`, `farmaci`) as
  covariates — it is the free text that goes.

  This narrows, and does not reverse, the "free-text clinical narratives"
  wording further down. What that phrase is for is a clinical NARRATIVE — a
  case note, a presenting-complaint paragraph, a treatment history written as
  prose — not a one-line answer naming a condition or a drug. Judge the
  column: if its job was to collect a condition or medication name and its
  values are a few words each, drop it; if its job was to collect an account
  of a patient, the deposit was never de-identified and the whole candidate is
  a skip.

  The superseded reasoning is kept below because the detector it produced is
  still the right code; only the verdict it feeds changed.

  **Full postal codes are STRUCTURAL. Ruled 2026-10-19 — SUPERSEDED
  2026-10-20, see above; do not re-litigate the part that still stands.** The Parkins deposit's `q37_0` ("What is your postal code?")
  holds 2,917 full six-character Canadian postal codes over 3,000
  respondents, beside age, gender, education and income in the same file. A
  six-character Canadian postal code locates a respondent at block level,
  which is the same re-identification surface as the Qualtrics geo-IP
  coordinates ruled disqualifying on 2026-10-19 (`10.7910/DVN/JC6F9O`), and
  the surrounding demographics are exactly what makes it bite. A
  three-character forward sortation area is not the same thing and is not
  covered by this. The deposit is a skip until a version without the column
  is available. `screen_for_pii` had no postal-code detector at all and
  returned clean on that file; it now content-checks for full codes
  (`_holds_full_postal_codes`, guarded by `tests/test_pii_postal_codes.py`),
  on the values rather than the label, because "What is your postal code?" is
  the label on a de-identified FSA column too.

  Log every skip in `BATCH_LOG.md` with what the PII was and why it read as
  structural, same as a license-blocked candidate, but there is no
  `pii_blocked_candidates.csv` standing file — a structural-PII skip can only
  be un-blocked by the depositor publishing a different file, so nothing
  needs to persist past the batch writeup.

  **Any PII screen must print how many columns it examined and assert that
  the count is non-zero.** A screen that selects nothing reports clean, which
  is the worst possible shape for a safety check. The specific trap, hit
  2026-10-19 on the Parkins deposit: a screen selecting text columns with
  `df[c].dtype == object` finds **zero** columns on a frame from
  `pyreadstat.read_sav()`, because its text columns are pandas
  `StringDtype`. On that file `dtype == object` gives 0 and
  `pd.api.types.is_string_dtype(df[c])` gives 11 — and the 11 included both
  the postal-code column and the comments box. Select with
  `is_string_dtype`, never `dtype == object`, and print the denominator so a
  zero is visible instead of silent.

  The decision that originally set the whole-candidate tier was 2026-08-12,
  after two PMC-connector candidates surfaced real PII: a participant email
  column on a study of LGB medical students' mental health (skipped outright,
  given the compounding sensitivity of email plus stigmatized-identity data
  on a narrow population) and a real `date of birth` column on an otherwise
  unremarkable nursing-profession opinion survey (also skipped, even though
  it looked "lower severity"). Both are structural under the narrowed rule
  and both stay skipped.

  **Narrowed 2026-09-20 for ONE identifier class: a platform participant
  ID.** ben-domingue ruled that a Prolific/MTurk-style account ID does not
  disqualify a candidate — it is replaced, and the dataset ships. The
  reasoning is that such a column is a pure identifier: it is never an item
  and never a covariate, so IRW's output is unchanged whether it is there or
  not, and IRW's `id` is a row index anyway. This carve-out is about an
  identifier that is never an item and never a covariate, not about whether
  the PII is structural — a column of names, emails, birthdates, IP/GPS,
  full postal codes, national ID numbers or free-text clinical narratives is
  structural and still disqualifies the whole candidate. (For the last of
  those, read the 2026-10-21 narrowing above first: a one-line condition or
  medication answer is a droppable column, a clinical narrative is not.)

  **Replace it with the row index, never a hash of it.** A hash looks
  anonymous and is not: 24-hex Prolific IDs are enumerable from other public
  deposits, so anyone holding such a list can hash it and re-link. The row
  index has no preimage, links a respondent across the tables built from one
  wide file, and links to nothing outside the deposit.

  The candidate that prompted this ruling did not ship, for an unrelated
  reason worth knowing before the next one: `10.1038/s41598-023-33749-0` is
  a CC BY 4.0 article whose data sits on a PRIVATE OSF node with no licence,
  reachable only through the `?view_only=` review link its Data Availability
  statement publishes. The article's licence does not reach it — the
  source-licence rule (ECR-R, 2026-09-04) points at the unlicensed node — so
  it is a licence skip, logged in `license_blocked_candidates.csv`. Check
  `public:` on an OSF node before treating its contents as openly licensed;
  `api.osf.io/v2/nodes/<id>/` 401s without a token when the node is private,
  and a tokenless file download returns an HTML page rather than failing.
- **License.** Only proceed if the license is explicitly verified on the
  source page itself: `cc0`, `cc-by`, `cc-by-sa`, **`cc-by-nc`, `cc-by-nc-sa`**
  or equivalent. **NC proceeds** — `datastandard.md` "Before you start" has
  ruled that since 2026-10-01, with the restriction propagating into
  `Derived_License` rather than disappearing, and ben-domingue confirmed on
  2026-10-19 that the leads filter follows the standard rather than its own
  narrower 2026-09-20 list (`OK_LICENCE` in `remine_ledger.py`; the
  `--allow-nc` flag is now an accepted no-op). **ND still stops**, whatever
  else it carries, because reshaping to IRW's long format is a modification.
  A triage `license` of `unknown` does not count as verified — skip. A bare
  OSF-style UUID is *not* automatically unverified, though: OSF nodes report
  their license as a raw license-object id (e.g.
  `563c1cf88c5e4a3877f9e96a`), not a name. Resolve it first —
  `GET https://api.osf.io/v2/licenses/{id}/` returns the actual license name
  — before deciding it's unverified. Only skip once that lookup fails to
  produce an explicit open license. If the dataset is otherwise strong,
  skipping isn't the only option — emailing the author for permission
  (template in `processing_notes/Licensing.txt`) is fine, but don't process
  the data until permission or updated license terms come back confirmed.
- **Log it before dropping it.** When a `good` (or otherwise structurally
  strong) candidate is skipped purely because of a missing/unresolvable
  license — not a content problem — append a row to
  `license_blocked_candidates.csv` (title, URL, paper DOI if any, n/items/
  density, contributors + OSF profile links, email if a linked *published*
  paper's Crossref/PMC metadata has one — OSF's API never exposes email
  directly, don't guess one) before moving on. This is a standing list, not
  a per-batch temp file — don't delete it. It exists so a strong,
  ready-to-process candidate isn't lost the moment its triage CSV gets
  cleaned up.
- **Sample size floor is N(unique id)>=100, flat, no ask-first band.**
  Originally a hard floor of 50 with a 50-99 ask-first band (set
  2026-08-01), simplified 2026-08-12 (memory `feedback_min_sample_size`) —
  the middle band was adding a round trip per candidate for marginal
  value. Check unique `id` count before writing a script; N<100 → skip
  outright and log why, the same as any other skip, no need to surface it
  to ben-domingue first. Don't reintroduce a 50-99 holding pattern in
  `TODO.md` — a batch that logs candidates as "awaiting a ben-domingue
  go/no-go" between N=50 and 100 is re-litigating an already-decided
  question (happened once, 2026-08-12, PLOS batch 27/PMC batch 4 — fixed
  same day once caught).
- **Same instrument across multiple samples → one merged file, not
  split files.** When a paper gives the *same* instrument (same items,
  same response scale) to two or more independently-recruited samples,
  ship one file with a `cov_study` covariate distinguishing the samples,
  even if the paper's own Data Availability listing splits them into
  separate SI attachments (e.g. "S1 Data"/"S2 Data"). Only merge when the
  paper's Methods text or a clear structural match (identical item
  columns, identical response range) confirms identical administration —
  see `datastandard.md`'s "Confirmed identical administration" guidance —
  and offset the second sample's `id` past the first sample's actual
  observed max rather than assuming a round-number gap is enough (raw id
  columns can be household-style codes well into six digits, not small
  sequential integers). `powell_2018_empathy.py` did this correctly the
  first time; `wen_2022_pyd.py` split two same-instrument samples into
  separate files and was corrected after the fact (ben-domingue,
  2026-08-12) — see memory `feedback_collapse_same_instrument` for the
  full rationale.

When adding a biblio/dictionary entry for a cleaned dataset, columns are, in
order: `table, table.lower, Description, URL (for data), Reference,
DOI (for paper), Original License, Custom License, Public Reshare?,
Derived License, Custom License, Notes, Contributor, Date`. Note `Custom
License` appears twice and **neither copy is blank** -- position 8 holds the
source's own terms (20 rows) and position 11 the terms IRW redistributes under
(4 rows), all on Public tables, verified 2026-09-06. This file claimed they were
both blank until #1732; do not delete either. `stage_dict_row.py` addresses them
as `custom_license_source` and `custom_license_derived`. `Derived License`
mirrors `Original License`, license values are full display names (`"CC0 1.0"`, not `"cc0"`),
`Contributor` is `"automated"`, and `Public Reshare?` is `"Public"` (not
`"Yes"`).

There is no `cleaned_index.csv` to update (eliminated 2026-06-24) —
`BATCH_LOG.md` is the record of what's been cleaned, uploaded, and
biblio-entered per batch.

## Alternate discovery source: single-journal search (PLOS ONE) (mode 1)

`irw_discover_plos.py` is a different discovery mode from Steps 1-4 above,
not a variant of them — it searches a single open-access *journal* rather
than a data *repository*. Use it when the user asks to search a journal
directly, or references PLOS ONE / Supporting Information files.

**Why this exists**: `irw_discover_updated.py`'s connectors all query
repositories (Dataverse/Zenodo/OSF/Dryad/Figshare/DataCite/...) for
dataset-shaped records. PLOS ONE papers instead commonly attach their raw
data directly to the article as a "Supporting Information" file — that data
is structurally invisible to every repo-based connector, since it was never
deposited in any of those systems. Confirmed in the 2026-07-26 pilot (see
`BATCH_LOG.md`): 32 `good` + 107 `worth_retrying` candidates from 22 terms
against one journal, none overlapping the IRW dictionary.

```bash
python irw_discover_plos.py "PHQ-9" "self-esteem scale" --out runs/plos_triage.csv
python irw_discover_plos.py "term" --limit 10 --out runs/plos_test.csv   # sanity check first
python irw_discover_plos.py "term1" "term2" --out runs/plos_triage.csv --resume   # after an interrupted run
```

- **Term selection: recycle non-PLOS terms from `search_terms_log.csv`
  before inventing new ones.** `search_terms_log.csv` is a shared record
  across *every* discovery mode — each row's `file` column ties it to the
  specific triage output it was run against (a repository-connector
  `candidates.csv`/batch file, or a `plos_batch*_triage.csv`). A term
  already used against Dataverse/Zenodo/OSF/etc. has never been run against
  PLOS ONE, since that's a completely separate search surface
  (`api.plos.org` full-text/Solr vs. repository connector APIs) — reusing
  it is not a duplicate query. Batches 1–11 picked fresh instrument names
  each time and never checked this, which means a large pool of
  already-validated real instrument/construct/task terms (searched
  successfully elsewhere, proven to surface genuine datasets) sat unused
  for PLOS while newly-brainstormed terms — no better a priori, and
  unvalidated — were used instead. Before a new batch: filter
  `search_terms_log.csv` to rows whose `file` does NOT contain "plos",
  exclude any that (case-insensitively) match a term already in a
  `plos_batch*` row, and prioritize picking from what's left (favor terms
  that read as clean instrument/construct/task names) over inventing new
  ones from scratch. Batch 12 (2026-07-30) did this for the first time —
  see `BATCH_LOG.md`'s batch 12 entry for the method and results. The
  candidate pool is large (~1,200 unused-for-PLOS English terms found in
  one pass) — expect several more batches' worth before this pool runs dry.
- Two phases in one script: a cheap Solr search against `api.plos.org`
  (filtered to PLOS ONE's eissn `1932-6203`, not the journal name string —
  PLOS's own metadata inconsistently capitalizes "PLoS ONE" vs "PLOS ONE"),
  then per-candidate it fetches the article page, reads the Data
  Availability statement, and pulls any Supporting Information file with a
  tabular-looking declared format (CSV/XLSX/XLS/SAV/DTA). Same
  `triage_dataset()`/`load_table()` gate the regular pipeline uses.
- Also records any external-repo DOI mentioned in the Data Availability
  statement (`external_link` column), including bare unlinked DOIs like
  `doi: 10.5061/dryad.xxxx` — a lead worth chasing through the regular
  repo-based pipeline instead, not something this script re-downloads.
- **Expect roughly a 1% `good` rate and another ~2-4% recoverable via
  `irw_retriage_ha.py`** on the raw candidate pool (same retriage script,
  no changes needed — it works on this output unmodified). ~77% land in
  `no_usable_file` (data withheld, or the paper's data is only in an
  external repo already reachable via the regular pipeline).
- **Crash isolation is built in**: `pyreadstat`'s `.sav` parser can segfault
  outright on a corrupt file — a C-level crash that bypasses Python's
  try/except, which took down an entire unattended run before this was
  fixed (see `BATCH_LOG.md`). Each candidate now runs in its own worker
  process; a crash or >90s hang is recorded as a `crashed`/`timeout` row and
  the batch continues. Don't remove this to "simplify" the script.
- **Multi-term runs are slow** (single-domain rate limit against
  `journals.plos.org`, one article fetch each) — expect on the order of
  hours for a few thousand candidates. Launch in the background.
- **A `good` flag here needs a human glance more than usual.** The article
  often has multiple Supporting Information files, and the script only
  inspects the first tabular one per candidate — that can be a codebook or
  derived subscale-totals file rather than the raw item data (caught
  exactly this in the pilot: an MBI burnout study's first SI file held only
  aggregate subscale sums; the real 22-item data was in a different SI
  attachment). Before writing a processing script, fetch the article page
  and check `extract_si_files()`'s full list, not just the file the triage
  row used.
- **Generalizing to other journals**: PLOS's other journals (PLOS Medicine,
  PLOS Global Public Health, PLOS Mental Health, PLOS Digital Health) share
  the same `api.plos.org` index — swapping the eissn filter (or dropping it
  to search all PLOS journals at once) is close to zero new code. BMC
  journals (BMC Psychology, BMC Psychiatry, ...) were spot-checked and are
  also server-rendered with a scrapable "Data availability" +
  "Additional file N" structure, but need a new per-site parser. Frontiers
  was spot-checked and is a client-rendered JS SPA — not scrapable the same
  way; would need a headless browser or their internal API. Don't build a
  new-journal connector speculatively — numFound-check the term yield via
  `api.crossref.org` first (publisher-agnostic, works for any journal by
  `container-title` + bibliographic query), same as this pilot did before
  committing to a full run.

## Alternate discovery source: Europe-PMC-based multi-journal search (mode 2)

`irw_discover_pmc.py` generalizes the single-journal-search idea above to
any journal that's well-indexed in Europe PMC, without writing a new
publisher-specific scraper for each one. Use it when the user asks to
search a non-PLOS open-access journal directly, or references the
`journal_scout/` yield study.

**Why this generalizes where `irw_discover_plos.py` couldn't**: that
script works by scraping `journals.plos.org`'s article HTML, which is
PLOS-specific plumbing — the earlier note about BMC needing a new parser
and Frontiers being an unscrapable JS SPA was written against that
approach. `irw_discover_pmc.py` never touches a publisher's own website:
it calls Europe PMC's `{PMCID}/supplementaryFiles` endpoint, which returns
an article's Supporting Information archive the same way regardless of
publisher, as long as the article is deposited in PMC. One connector, many
journals — the engineering cost of adding a journal is close to zero
*if* it's well-indexed in Europe PMC (see the caveat below; several are not).

```bash
python irw_discover_pmc.py "PHQ-9" "self-esteem scale" --out runs/pmc_triage.csv
python irw_discover_pmc.py "term" --limit 10 --out runs/pmc_test.csv   # sanity check first
python irw_discover_pmc.py "term" --journals peerj,heliyon --out runs/pmc_triage.csv   # subset of journals
python irw_discover_pmc.py "term1" "term2" --out runs/pmc_triage.csv --resume   # after an interrupted run
```

- **Term selection**: same rule as the PLOS section above — recycle terms
  from `search_terms_log.csv` that haven't been run against this source
  yet (`file` column won't mention "pmc"), rather than inventing new ones.
  This is a distinct search surface from both the repo connectors and
  `irw_discover_plos.py`, so a term already used against either is not a
  duplicate query here.
- **Which journals are in `JOURNALS`, and why not more**: the list is the
  "harvest now" / "sample manually first" tiers from a dedicated yield
  study — `journal_scout/journal_yield_summary.md` (2026-08-11/12), which
  measured `pct_with_data_like_supp` on a reproducible 100-article sample
  per candidate journal against a PLOS ONE positive control, plus license
  mix and Europe-PMC-index reliability. **Don't add a journal to
  `JOURNALS` without a yield measurement backing it up** — the same
  "don't build a new-journal connector speculatively" rule from the PLOS
  section applies here, just at the level of adding an ISSN to a list
  instead of writing a scraper. The PLOS family (PLOS ONE and siblings)
  scored well in that study too but was deliberately kept on
  `irw_discover_plos.py` rather than migrated, to avoid running two
  discovery paths over the same journals.
- **Not every OA journal is reachable this way, even if it's fully open
  and CC-BY.** The yield study found several journals (Frontiers in
  Education, Journal of Statistical Software, Large-scale Assessments in
  Education, Collabra: Psychology, Education Sciences/MDPI) whose true
  publication volume — cross-checked against Crossref — is 6x-600x what
  Europe PMC's own ISSN search reports. Those journals are essentially
  invisible to Europe PMC's index regardless of their real yield, so this
  connector cannot reach them; check `journal_scout/journal_yield_summary.md`
  before assuming a plausible-looking journal is a `JOURNALS` candidate.
- **License is fetched per-candidate, not scraped from an HTML page**:
  `fetch_core_license()` reads the `license` field off Europe PMC's
  `resultType=core` record — same source `journal_scout`'s Step 4 used.
  Unlike PLOS's `extract_license()` (regex over the article page), this
  doesn't need the article's HTML at all.
- **No Data Availability / external-repo-link tracking** (PLOS's
  `external_link` column has no equivalent here) — this connector's whole
  point is the attached-SI-file path; chasing a DAS-mentioned external repo
  is the regular repo-based pipeline's job, and would need a full-text XML
  fetch per candidate this script doesn't do today. If that turns out to
  matter, it's a known gap, not an oversight — see the script's docstring.
- **Same crash isolation as `irw_discover_plos.py`**: `load_table()` can
  still hit a native segfault on a corrupt `.sav`/`.xlsx`, so each
  candidate runs in its own worker process, same as the PLOS script. The
  isolation harness is duplicated in `irw_discover_pmc.py` rather than
  imported from `irw_discover_plos.py` — each discovery script stays
  self-contained, matching the "no shared dependencies between scripts"
  norm the rest of the pipeline follows.
- **Re-running `journal_scout/`**: the study itself (resolve → yearly
  counts → sample → license → assemble) is five scripts in
  `journal_scout/`, each caching its raw API responses under
  `journal_scout/cache/` (gitignored, regenerable) with skip-if-exists —
  rerunning after editing `journal_scout/journals_candidates.py` only
  re-fetches what changed. See the scripts' own docstrings for the
  per-step detail; `journal_yield_summary.md` documents what couldn't be
  measured and why (the PMC Journal List's deposit-scope field has no
  scrapable/API path, so a same-source IN_PMC-ratio proxy is used instead;
  `SPRINGER_API_KEY`-gated Springer OA counts were skipped since no key is
  set in this environment).

## Lessons that cost real work (added 2026-08-26)

Each of these came from a live failure in one session. They are cheap to
follow and expensive to rediscover.

**Run your own output through `run_qc()`.** A Step 3 script writes straight
to `irw_output/` and never touches triage, so *none* of the QC checks run on
it. The 2026-08-26 Eugene-Springfield build exposed mixed item blocks and two
administrative columns (`submiss`, `smiss` -- missing-response counts) carried
as items. Import `run_qc`, review its warnings against the source and assert no
`fail` before writing. Range differences and item prefixes alone are warnings;
they do not establish a construct boundary or justify dropping an item.

**A script that drops columns must balance its books.** After melting, assert
that every source column is either in the output or was skipped for a printed
reason. The same build silently lost ~1.0M responses -- two entire mailings of
person-descriptive adjectives -- because each adjective is its own column, so
under a group-by-prefix rule each became a one-item group and fell below the
minimum block size. 1,205 skip lines scrolled past unread. Worse, the loss was
invisible in the totals: it landed in the same change that correctly dropped
~1.1M possession counts, so the grand total barely moved.

**Assert output filenames are unique.** Two blocks that resolve to the same
table name overwrite each other with no error. Caught only because a table
appeared twice in a build log.

**Rank candidate pools by instrument shape, not response count.** Sorting
leads by `n_responses` puts census-scale replication files on top -- millions
of "participants" by a dozen "items" -- and none of it is item-response data.
This produced a "top eight leads, nothing shippable" result twice before the
pattern was recognised. Filter to roughly `100 <= N <= 50,000` and
`8 <= items <= 700`, or score by the presence of a coherent block of columns
sharing a prefix and a small ordinal range.

**Take landing URLs from the lead row; never reconstruct them.** A figshare
URL rebuilt from a Frontiers supplementary DOI fetched a completely unrelated
genomics table. Supplementary DOIs do not encode the figshare article id.

**Read author names off the deposit record.** A script was written as
`zhang_2024_*` on an assumption; the contributor was Jinchang Peng.

**Two response categories belong in core, not nominal.** With exactly two
options the ordered/unordered distinction is vacuous -- a dichotomy is
trivially ordinal and standard dichotomous IRT applies. An option-coded
column is a nominal-standard candidate only at **three or more** categories.

**Stage biblio rows with `stage_dict_row.py`. Do not paste, import, or write a
`make_biblio_*.py`.** Since #1732 the dictionary has the same write path as tags:
automated rows go to `automated_finding/dictionary_auto.csv`, a git-tracked file,
and `metadata/02_biblio.R` unions it into the sheet export on every run. One row
per invocation, JSON on stdin:

    echo '{"table": "foo_2026", "description": "...", "doi": "10.xxxx/yyy",
           "url": "https://...", "reference": "...",
           "original_license": "CC BY 4.0", "derived_license": "CC BY 4.0",
           "public_reshare": "Public",
           "codebook_url": "https://osf.io/abcde/files/osfstorage/..."}' | python3 stage_dict_row.py

**Put the new table in its collections, in the same PR.** Read
`collections/registry.csv` against each new table.

- *Column rules* (`rct`, `longitudinal`, `response_time` ...) fill themselves.
  Do nothing.
- *Construct-name rules* (`depression`, `math`, `anxiety` ...) read the table's
  Construct Name tag. Name the construct and the instrument there, never the
  study's title.
- *`curated` rules* need a row in `collections/curated/<slug>.csv` (table,
  basis, note). Check two kinds. Single instruments (`phq9`, `gad7`, `rses`,
  `swls` ...): the full scale, at least 80% of its items, or one whole subscale;
  short forms and reworded versions are out. Designs (`trials`,
  `psychophysics`, `lexical_decision`, `mental_rotation`, `stimulus_norms`,
  `word_norms`, `continuous_response`, `standardized_testing`,
  `cognitive_ability`): nothing else catches a miss in these.

The table does not have to be released yet: stage 10 holds the row back until it
is, as long as the table is in `dictionary_auto.csv`. Membership is a helpful
suggestion, not a certificate, so decide from the definition and move on.

**Always give `codebook_url`** (#2770): the URL of the source's own codebook
FILE you read to write the script (codebook, data dictionary, variable list,
or a README that documents the columns), or `"none"` when the source ships
none. Never the deposit's landing page (that is `url`), and never a guess. It
is written to `automated_finding/codebook_at_ingest.csv`, not the dictionary,
and the table page links it from its Codebook section
(`how_found = recorded_at_ingest`, the strongest evidence there is). Without
it the weekly sweep (pipeline stage 15) can only find a codebook by its file
name.

**Give `script` whenever the build script is not named exactly after the
table** (a battery script writing several tables, or names assembled at run
time like `f"rcv_{jur}_{date}_{office}"`): `"script": "data/foo_2026_battery.py"`,
a repo path that exists. It goes to `automated_finding/script_at_ingest.csv`,
which pipeline stage 13 folds into `table_scripts.csv`, so the MCP's
`get_processing_notes` and the table page's Codebook section can find the
script. Code reading cannot see run-time names; on 2026-11-16 ~2,400 live
tables had no findable script for that reason.

**Coded covariates: run the label harvest before opening the data PR.** If the
new script reads an SPSS or Stata file (`.sav`, `.dta`) and ships `cov_*`
columns, their value labels (1 = hombre, 2 = mujer) reach the table page only
through `metadata/covariate_labels/`:

    python3 metadata/covariate_labels/harvest.py --commit HEAD <script stem>
    python3 metadata/covariate_labels/build.py --pending <script stem>

`--commit HEAD` matters: the default re-runs scripts from origin/main, where
the new script is not yet. `--pending` matters too: the new tables are not live
yet, and a plain `build.py` keeps live tables only, so it silently writes
nothing for them. `--pending` puts them in `metadata/covariate_labels/pending.csv`
and `pending_coverage.csv`; commit both in the same PR. Pipeline stage 23 moves
them into `covariate_labels.csv` in the run that makes the tables live. The
harvest logs exist only on the machine that ran the harvest, so nothing later
can rebuild them, and skipping this fails main's gap ratchet after the release
(73 tables on 2026-12-16, #3953). It is a manual stage because it re-runs build
scripts (#1775). If the build flags a covariate as `excluded` ("ambiguous source
column", or a script-assigned column like `cov_study`), check the shipped code
counts against the source in the log and add hand-checked `manual.csv` rows;
`--pending` picks those up too.

**Comps, nominal, simsyn and conjoint tables too** (#2628, #2887): add
`--source comps`, `--source nom`, `--source sim` or `--source conj`, which
writes `dictionary_auto_comps.csv`, `_nom.csv`, `_sim.csv` or `_conj.csv`.
Same fields, same refusals. Never hand Ben rows to
paste into the competitions, nominal or simsyn sheet; a row staged here reaches
that source's biblio on the first pipeline run after the table is released.

The merge is **column-wise**: a human cell in the sheet wins the cell it
occupies, and an automated cell fills a cell the human left blank. So staging a
row for a table the humans have already described is not an error and not a
conflict -- their values simply win, and yours fill the gaps.

What this ends, and why the procedure it replaces ran to seventy lines: the
paste path could not carry a comma inside a `Description` (Sheets' paste ignores
RFC4180 quoting), could not carry the mandated-blank columns as a TSV
(text-to-columns collapses repeated delimiters, shifting `Contributor` and
`Date` three columns left), auto-converted `Date` unreliably, and once failed on
a well-formed 55-row batch for a cause never found (`BATCH_LOG.md`,
2026-08-26). All of it is now the script's problem: it writes RFC4180 with LF
terminators. It deliberately does **not** escape a leading `=`, `+`, `-` or `@`
-- that was a paste-path mitigation, and since nothing is pasted any more,
prefixing an apostrophe corrupts rather than protects: three `Notes` cells in
the sheet legitimately begin "-1 sentinel values ..." or "-9 sentinel ...".
It also refuses a blank `Public Reshare?`, which used to mean the row
silently never reached biblio at all, and a `Public` row with no
`Derived License`.

The review surface is `git diff` on `dictionary_auto.csv` and
`metadata/biblio.diff.csv` in the weekly pipeline PR -- not a re-export of the
sheet. `metadata/biblio_provenance.csv` records which cells the automated file
supplied, so a bad batch can be found and reverted.

**On Dataverse, download `format=original`, not the `.tab` conversion.** One
batch hit three distinct defects from the conversion alone: SPSS user-missing
cells arrive as `0` (a spurious sixth category on a 1-5 scale), a workbook's
trailing codebook-legend row is coerced to missing and silently dropped, and
`.sav` variable labels -- which is where a deposit admits to being
`SMEAN(...)`-imputed -- do not survive at all. The conversion is lossy in ways
that look like clean data.

**A fractional value in a Likert column is an imputation until proven
otherwise.** Chase it: if the non-integer cells each equal the column's mean
over the integer cells (or its reflection, when a reverse-code was applied
after imputation), the file is mean-imputed and those cells must be dropped,
not shipped.

Test the pattern per item before dropping anything (Ben approved "flag and
remove", 2026-10-06). **Exactly one distinct non-integer value per item** is
item-mean imputation, and dropping the non-integer cells removes every imputed
cell. Under multiple or person-mean imputation, imputed cells can be whole
numbers, so dropping the fractions misses some: hold that deposit rather than
ship it. **Halves and thirds are not imputation at all**: in pone.0263022 they
were the averages of repeat attempts by the same respondent (built as
`meyer_2022_*`, with those respondents' rows dropped whole). Check for them
before calling fractions imputation.

**An item's observed range is not its permitted response set.** A rarely used
extreme can make one item's observed range narrower than another's. The shared
checks now warn on that pattern in either direction, so the pattern alone
needs no failure exemption. Complete documented permitted sets can resolve
width warnings; an observed value outside such a set fails. Use explicit
source-backed construct mappings for construct findings, as described in
[response-scale evidence](../../../../irw_validate/README.md#response-scale-evidence).
Never infer a codebook from the observed categories or split a scale solely
because its items use different formats.

**Demographics deposited as regression dummies are recoverable.** Take the
index of whichever indicator is 1, and the omitted index where none is -- the
omitted index *is* the reference category. That turns "skip, dummy expansion"
into eight real covariates.

**Get sheet column layouts from the live sheet, not from `metadata/`.**
`metadata/biblio.csv` and `metadata/nominal_biblio.csv` are Redivis snapshots
*regenerated from* the sheets; their headers are sanitised
(`DOI__for_paper_`) and identical to each other, so neither is a paste format.
Fetch the sheet's own CSV export and read row 1. The nominal sheet in
particular is close to the core dictionary but not the same: `table lower`
with a space, a single `Custom License` rather than two, and `Derived_License`
with an underscore.

## After finishing a batch

1. Append a dated entry to `BATCH_LOG.md` summarizing what ran and what was
   decided (new search terms used, candidate counts, good/skip decisions,
   batch/table names) — following the existing style already in the file.
   This is what lets the next run (by Claude or a human) avoid repeating
   work. Include one item text line per shipped table: shipped (and from
   what), or not shipped and where the text actually is.
2. Reconcile `TODO.md`: remove any item the batch resolved, add any new
   open item the batch surfaced (an on-hold dataset, an uninvestigated
   `worth_retrying` case, a pending upload). The pending-upload checkbox
   covers **both** folders in one confirmation, e.g.
   `- [ ] biblio_X.csv (N rows) + M item text tables need uploading/pasting`.
   `TODO.md` should always reflect
   only what's currently actionable — don't let resolved items linger there
   the way they used to linger unchecked in the old combined file.
3. Delete temp files once their content is captured elsewhere — this
   pipeline generates several per batch, all of them under `runs/`
   (`runs/candidates*.csv`, `runs/irw_triage*.csv`, `runs/irw_retriage*.csv`,
   any `runs/triage_test*.csv` sanity check, plus
   `irw_batch_checkpoint.jsonl` at top level) and they're disposable *once* every
   actionable row has landed in `BATCH_LOG.md`, a `data/*.py` script, or a
   CSV handed to the user for the dictionary sheet. Don't delete a biblio
   CSV until the user has confirmed the rows were actually pasted into the
   dictionary sheet — check whether that item is still open in `TODO.md`,
   don't assume from an earlier "yes." **Never delete a
   `human_review/human_review_*.csv` or `license_blocked_candidates.csv`** —
   unlike the per-batch temp files, these are standing, cumulative records
   (like `search_terms_log.csv`), not disposable once a batch is written up.
   `human_review/` files in particular need no confirmation step at all —
   there's no sheet to paste them into anymore (deprecated 2026-08-12), the
   file written during the batch *is* the permanent record.
   **Never delete `itemtext_provenance.csv`** either — it is a standing
   record, not a per-batch temp file.

### Uploading a batch that includes item text

The two folders go to two different Redivis datasets, in this order:

| Folder | Dataset | Upload with |
|---|---|---|
| `irw_output/` | the newest warehouse shard | `red_up irw_output` |
| `itemtext_output/` | `irw_text` | `red_up itemtext_output` |

`red_up` picks both defaults itself -- a directory of `*__items.csv` goes to
`irw_text`, anything else to the newest shard -- and shows the target for
confirmation before it writes. Do not hardcode a shard number here again: this
table used to name `item_response_warehouse_4` and went stale two shards ago.
`red_up` also checks every shard for a table of the same name first, because a
copy in a newer shard shadows the older one rather than replacing it. See
`src/red_up/README.md`.

**Response tables first.** Item text that references a table which isn't live
yet is a dangling reference.

**A held or rejected response table holds its item text with it.** If Ben
doesn't ship a table, don't ship its `__items.csv` — say so explicitly rather
than letting it ride along.

Stamp `uploaded=<date>` in `itemtext_provenance.csv` per table, only after
Ben confirms, never ahead of it. Uploading is always human-triggered; don't
run either upload script yourself.
