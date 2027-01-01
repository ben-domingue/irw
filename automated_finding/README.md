# IRW Automated Finding Pipeline

Automated tools for finding, screening, and standardizing datasets for the IRW.
The pipeline has **two distinct steps** with different people and cadences in mind.

This file is the **script and column/flag reference** — exact CLI flags, what
each triage column means, what each QC warning means. For orchestration —
what order to run things in, and the hard rules that must not be skipped
(the 9-language discovery requirement, the license-verification procedure,
what's current vs. retired) — see
`.claude/skills/irw-automated-finding/SKILL.md`, not this file. That skill
is what an agent actually follows step-by-step; this README is what it
consults for the details. Where the two disagree, the skill wins — it gets
updated whenever practice changes, and duplicated instructions here have
drifted stale before (e.g. the 9-language requirement below was silently
dropped for three batches until caught).

---

## Step 1 — Find and triage candidates

**Who:** Anyone with Python and internet access.
**When:** Periodically, or when targeting a new domain/instrument.
**Output:** A CSV ranking candidates by how cleanly they map to IRW format.

```bash
# 1. Search across repositories. Exclusion is automatic and live: the script
#    fetches DOIs already in the IRW dictionary from the Google Sheet, plus
#    every DOI already logged in human_review/*.csv, on every run (see
#    _load_auto_exclusions() in irw_discover_updated.py) — there is no local
#    metadata file to regenerate first.
python irw_discover_updated.py "PHQ-9" "reading assessment" --out runs/candidates.csv

# 2. Test on 10 rows before running everything
python irw_batch_updated.py runs/candidates.csv --limit 10 --out runs/triage_test.csv

# 3. Full run — safe to interrupt and resume
python irw_batch_updated.py runs/candidates.csv --out runs/irw_triage.csv --retriage
python irw_batch_updated.py runs/candidates.csv --out runs/irw_triage.csv --retriage --resume

# 4. Open runs/irw_triage.csv, sort by flag ('good' first), review candidates.
#    `good`/`worth_retrying` rows go straight to Step 2 (write a processing
#    script) -- there is no "add to a queue tab" staging step for these; see
#    the note below. For human_review rows from irw_retriage_ha.py, write
#    them to human_review/human_review_<mode>_batch<N>.csv in this repo — a
#    permanent, git-tracked archive (replacing the old "human eye" sheet,
#    deprecated 2026-08-12; see "Keeping the queue current" below).

# 5. Once actionable rows are captured, delete the local triage CSV.
#    It is a temporary working file — search_terms_log.csv is the permanent record.
```

The triage step downloads each candidate and runs automated checks — it does
**not** save any data files. Its only output is `runs/irw_triage.csv` (a temporary
working file — delete it once `good`/`worth_retrying` candidates have a
processing script and human_review rows have been written to `human_review/`).

## Where files live

Per-run output — candidate lists, triage and retriage CSVs, sanity-check
files — is written to **`runs/`**, which is gitignored in full. The top
level of `automated_finding/` holds only scripts and standing, cumulative
records. That split, introduced 2026-08-18, is what keeps the directory
readable: before it, every scheduled cloud run committed another
`*_candidates_*.csv` / `*_retriage_*.csv` pair to the top level.

| Location | Holds | Lifecycle |
|---|---|---|
| `runs/` | `candidates*.csv`, `irw_triage*.csv`, `irw_retriage*.csv`, `triage_test*.csv`, the dated `*_monthly_*` outputs | Disposable once the batch is written up in `BATCH_LOG.md`. Gitignored. |
| top level | `search_terms_log.csv`, `plos_seen_dois.csv`, `pmc_seen_dois.csv`, `repo_triage_seen_keys.csv`, `repo_triage_key_queries.csv`, `license_blocked_candidates.csv`, `plos_deferred_candidates.csv`, `itemtext_provenance.csv`, `cov_vocabulary.json`, `biblio_*.csv`, `BATCH_LOG.md`, `TODO.md` | Standing records — never delete, never move into `runs/`. Tracked. |
| `human_review/` | `human_review_<mode>_batch<N>.csv` | Permanent archive of genuinely-ambiguous rows. Tracked. |
| `leads/` | `<mode>_leads_<date>.csv`, `lead_worklist_*.csv` — the tracked, per-lead verdicts (`status` column) from a batch that ranked more leads than it ran | Standing records. Tracked. |
| `leads/claude_assist_ledger.csv` | Step 1c's verdict per `human_review` DOI and output scale, with Claude's mapping and QC result | Standing record; a recheck replaces that DOI's rows. Tracked. |
| `itemtext_verification/` | `verify_<table>.R` (Step 5b mapping checks) and `make_itemtext_<table>.py` (scripts that built a table's item text) | Cited by path from `itemtext_provenance.csv`. Tracked. |
| `naming_audit/` | the #1686 table-name audit: tool, `FINDINGS.md`, `decision.md`, `HANDOFF.md`, `naming_audit_suspects.csv` | Closed study, kept as evidence. Tracked. |
| `journal_scout/` | the yield study used to decide which journals go on `irw_discover_pmc.py`'s list | Tracked. |
| `archive/` | single-use scripts and fix files that have already done their job | Kept for provenance, not rerun. Tracked. |
| `irw_output/` | downloaded/converted data | Regenerable, gitignored. |
| `itemtext_output/` | `<table>__items.csv` generated alongside the batch's response tables (Step 3.5) | Regenerable, gitignored. **Only `*__items.csv`** — an uploader walks this directory recursively; `red_up` excludes anything else when the target is `irw_text`, but keep it clean. |

Every script routes its `--out` through `in_runs_dir()` in
`irw_discover_updated.py`, so a bare filename (`--out candidates.csv`) is
placed in `runs/` automatically; a path with a directory component
(`--out /tmp/x.csv`) is honored as given. Input paths go through
`resolve_in_path()`, which falls back to `runs/<name>` when a bare filename
isn't at the working directory — so older commands still work.

**Note on the "to be processed" tab:** the queue sheet has a second tab by
this name, and older docs described writing `good` rows there as a staging
step before processing. That hasn't been the actual practice since batch 7
(confirmed 2026-07-14 by checking batches 14-16's processed DOIs against the
tab — none were ever added) — the automated pipeline goes straight from a
`good` triage flag to a processing script in `data/`, whose output lands
directly in the dictionary sheet. `irw_discover_updated.py` also dropped it
as a dedup-exclusion source the same day (2026-07-14) — it's a manually
maintained tab for other, non-pipeline contributors, not something this
pipeline's own candidates ever land in, so excluding on it no longer made
sense. **As of 2026-08-12 the entire queue sheet — this tab included — is
deprecated**, see "Keeping the queue current" below. This pipeline never
read or wrote this tab in the first place, so nothing here changes for it;
it's flagged deprecated purely for whoever else was using it.

**Every new search term must also be run translated into several other
languages in the same discovery run** — non-English repositories surface real
candidates the English term alone misses. The current language set and the
exact rule are maintained in `SKILL.md` (Step 1), not here, since this list
has drifted out of sync with actual practice before.

`search_terms_log.csv` is the permanent record of all queries that have been
run. Update it whenever you add new search terms.

**A term logged before 2026-07-14 is not a complete "already covered" signal.**
`irw_batch_updated.py` couldn't see `.sav`/`.dta`/`.sas7bdat`/`.RData` files
before that date (fixed — see `SKILL.md` Step 1 and `BATCH_LOG.md`'s
"Pipeline fix" note), so a pre-fix run of that term only ruled out
`.csv`/`.xlsx`-visible candidates, not ones whose only file was one of those
formats. Don't assume this needs fixing by re-running every historical term
wholesale, though — check `TODO.md` for the current state of a small pilot
re-run that's assessing whether that's actually worth the cost first.

`license_blocked_candidates.csv` is a similar standing record, but for
datasets: whenever an otherwise-strong candidate gets skipped purely for a
missing/unresolvable license (not a content problem), it's logged there —
title, URL, size, contributors — before it's dropped, so it isn't lost the
moment the triage CSV that found it gets cleaned up. See `SKILL.md` Step 4
for what to capture.

### Step 1b — Retriage human_assistance rows (optional)

After a full triage run the `human_assistance` bucket is usually large (hundreds
of rows). Most of it is recoverable without re-downloading anything:

```bash
python irw_retriage_ha.py --input runs/irw_triage.csv --output runs/irw_retriage_ha.csv
# (normally unnecessary -- Step 2's --retriage chains this automatically)
```

This reads the 400-char `reasons` strings already in the triage CSV and
sub-classifies each `human_assistance` row into one of seven buckets:

| refined_flag | Typical cause | Action |
|---|---|---|
| `conj` | A conjoint experiment: "conjoint" or "discrete choice experiment" in the title (or a factorial survey / vignette experiment: "factorial survey", "factorial vignette", "vignette experiment", "randomized vignettes"; a bare "vignette" is not enough), or `task` and `profile` columns together. Checked first, ahead of the parse rules | Nothing: already appended to `data/conjoint/candidates.csv` (see "Conjoint experiments" below). Never build it as a core table and never skip it as out of scope |
| `not_item_response` | HTML-markup scraped tables, data dictionaries, implausible participant counts | Drop |
| `aggregate_continuous` | >50 unique resp values after melt; extreme dup_id_item ratio | Drop *if* it's a composite/subscale score smuggled in as an item — but a genuinely continuous per-item response (e.g. a 0–100 slider) is valid IRW data and should not be dropped just for tripping this heuristic; check which case it is before deciding |
| `wrong_file_selected` | Codebook file downloaded instead of data matrix (common with SAPA-Project) | Re-resolve landing page manually |
| `recoverable_format` | Semicolon-delimited file read with comma delimiter | Re-read with `sep=';'`, re-triage |
| `worth_retrying` | dup_id_item with plausible longitudinal structure (ratio 1–8×, n≥50) | Re-download; look for wave/timepoint column |
| `human_review` | Genuinely ambiguous | Needs a human to look at the raw file |

In practice ~60% of `human_assistance` rows are resolved automatically, leaving
a much smaller set for manual review.

**Not all `human_review` rows are equally "ambiguous" — the reason string matters.**
`irw_retriage_ha.py` can only sub-classify rows where `coerce_to_irw()` produced
*some* long-format dataframe to compute QC metrics on (dup_id_item ratios, etc.).
When `coerce_to_irw()` fails outright — fewer than 2 columns pass the
`_ordinalish()` numeric-coercion check, so its only note is "Could not
confidently identify item columns" — there's no dataframe to sub-classify, so
the row falls into the `human_review` catch-all regardless of whether the
underlying data is great or worthless. A 2026-07-30 audit of the "Human eye"
queue sheet found this sub-population is *not* "genuinely ambiguous": every
single row a human marked eligible (13/13, e.g. issues #1559–#1565) had this
exact reason string, and in every case the cause was one of two recoverable,
recurring patterns — not a content problem:
- **Header row isn't row 0** (Qualtrics/SurveyMonkey/journal-supplement exports
  with a title/question-text/ImportId row above the real header) — pandas'
  default `header=0` read yields `Unnamed: N` columns and non-numeric junk in
  every data row, so nothing looks ordinal. Also hit repeatedly in past PLOS
  batches (`cormier_2024_*`, `jordan_2020_*` — see `BATCH_LOG.md`). Fix: reread
  with `header=None` and slice, or try `header=1..4`, before concluding the
  file isn't usable — see `datastandard.md`'s "Excel files with header rows
  above the column names".
- **Item columns are the literal question text** (often non-English), with
  Likert responses stored as text labels ("Strongly Agree") rather than numeric
  codes — `_ordinalish()` only recognizes numeric-coercible columns, so a
  real, well-formed instrument reads as "no item columns found." This is
  actually a positive signal of genuine item-response data, not noise.

When triaging a `human_review` row, check its original `reasons` string first:
if it's specifically "Could not confidently identify item columns" (rather
than a dup_id_item conflict or similar), open the raw file and check for these
two patterns before spending time on anything else — they resolve fast and
disproportionately turn into real, eligible datasets.

### Step 1c — Claude checks the `human_review` archive

`irw_claude_assist.py --archive --limit 25 --backend cli` asks Claude to map
or reject unchecked `human_review/` rows and records each verdict
(`not_item_response`, `lead`, `needs_human`, `not_checked`) in
`leads/claude_assist_ledger.csv`. It never writes IRW tables; a `lead` still
gets a `data/<name>.py` script. Run it before opening `human_review` rows by
hand. Details: SKILL.md, Step 2c.

---

## Step 2 — Write a processing script per dataset

**Who:** Someone doing the actual IRW data work.
**When:** Right after Step 1's triage flags a candidate `good` or
`worth_retrying` — there is no intermediate queueing step (see the "to be
processed" tab note above).
**Output:** One bespoke script per dataset in `data/`, writing upload-ready
CSVs directly to `irw_output/`.

> **This section used to describe a different flow** — `irw_process_queue.py`
> → `irw_output/queue/` → human cleanup → `irw_output/cleaned/` +
> `cleaned_index.csv`. That intermediate stage was eliminated 2026-06-24 (see
> `BATCH_LOG.md`'s "Workflow notes"). `irw_process_queue.py`, `irw_output/queue/`,
> and `cleaned_index.csv` no longer exist — do not run or look for them.
> Current practice is below.

For each `good` or `worth_retrying` row in the triage output, write one
standalone script directly in `data/`, named `authorname_year_construct.py`
(see e.g. `data/frikha_2023_motivation.py`, `data/germann_2026_terrorism.py`).
The script downloads the raw file from its source (Dataverse/Figshare/OSF/
Zenodo API), converts it to IRW format, and writes one CSV per measurement
scale straight to `automated_finding/irw_output/`, named
`authorname_year_construct.csv`. There is no separate "processing queue" run
or intermediate holding directory — the script *is* the queue-processing
step, and its output is upload-ready, not a rough draft.

For the exact schema, column order, file naming, and conversion logic,
follow **`datastandard.md`** at the repo root — it is the canonical
output-format spec and supersedes anything here that conflicts with it.

### QC before submitting

Before uploading a file from `irw_output/` to Redivis, run through
`datastandard.md`'s "What to verify before saving" checklist. The QC
warnings printed during triage (and recorded in the triage CSV, glossary
below) point at exactly what to check in each file.

Run `run_qc()` on the finished response table as well. Observed range differences
are warnings; source-documented response violations or construct separation can
fail. Supply documented permitted values and construct mappings through the
Python API when available; see [response-scale evidence](../irw_validate/README.md#response-scale-evidence)
for the inputs, thresholds and profile behavior. Verify the source before
splitting a table or removing an item.

Then lint the finished tables — this is a check on output, not a converter,
and it never rewrites a file:

```bash
python irw_lint_covariates.py irw_output/*.csv
# and, when you still have the raw source to hand, the stronger form:
python irw_lint_covariates.py irw_output/hao_2025_anxiety.csv --raw raw/hao.xlsx
```

`irw_lint_covariates.py` catches the covariate mistakes that survive every
structural check — a demographic column that was dropped, melted into
`item`/`resp` as though it were a scale item, or left without its `cov_`
prefix. It exits non-zero on any `error`-severity finding, so it can gate a
batch. See its entry under Scripts for the checks and the vocabulary.

One more hard rule applies at this stage that lives in `SKILL.md`, not
`datastandard.md`, because it's a pipeline/triage concern rather than an
output-format one: a triage `license` of `unknown` is not verified and means
skip, but a bare OSF-style UUID is *not* automatically unverified — resolve
it via `GET https://api.osf.io/v2/licenses/{id}/` before deciding. See
`SKILL.md` Step 4 for the full procedure.

There is no `cleaned_index.csv` to update — `BATCH_LOG.md` is the record of
what's been processed, uploaded, and biblio-entered per batch.

---

## Keeping the queue current

**The [queue Google Sheet](https://docs.google.com/spreadsheets/d/1hiJb3-Cv7SpNwwtwAGmdqn-fZyJ4624P5HE6VZZTOw8/edit) — both tabs — is deprecated as of 2026-08-12.**
Its "human eye" tab had grown to ~4,846 rows and become unmanageable. Neither
tab should be read from or written to anymore, by this pipeline or anyone
else:

| Tab | Former purpose | Status |
|---|---|---|
| **to be processed** | A place other (manual, non-pipeline) contributors queued datasets. This automated pipeline never wrote to it or read it. | Deprecated 2026-08-12 along with the rest of the sheet — see above. |
| **human eye** | Datasets with `refined_flag = human_review` that needed a person to open the raw file and decide if they're worth processing. | Deprecated 2026-08-12. Replaced by `human_review/human_review_<mode>_batch<N>.csv` files in this repo — a permanent, git-tracked archive rather than a shared sheet. Only rows whose `flag`/`refined_flag` is literally `human_review` go here; other Step 1b buckets (`worth_retrying`, `recoverable_format`, etc.) still need machine follow-up and are tracked in `TODO.md` instead, same as before. |

| Source | When it's checked | What it excludes |
|---|---|---|
| IRW dictionary / Redivis (`datapages/irw_meta`) | Step 1 (discovery), automatically; also worth a manual double check in Step 2 before writing a script | DOIs already in the IRW |
| `human_review/*.csv` | Step 1 (discovery), automatically, via the same `_load_auto_exclusions()` call | DOIs already logged as a human_review row in a past batch |

No local metadata files needed, but this check is now manual per dataset —
there is no longer a pipeline step that runs it automatically. Before writing
a processing script, check the dataset's DOI against the
[dictionary](https://docs.google.com/spreadsheets/d/1nhPyvuAm3JO8c9oa1swPvQZghAvmnf4xlYgbvsFH99s)
(or `irw_metadata()` in R) to make sure it isn't already in the IRW.

---

## Triage CSV column reference

| Column | What it means |
|---|---|
| `source` | Repository (`dataverse`, `figshare`, `zenodo`, `osf`, `dryad`) |
| `title` | Dataset title from the repository |
| `doi` | DOI; used for deduplication and exclusion |
| `url` | Landing-page URL |
| `flag` | Routing decision — see below |
| `reasons` | Why the flag was assigned; pipe-separated QC findings |
| `n_participants` | Distinct `id` values |
| `n_items` | Distinct `item` values |
| `n_responses` | Total non-NA rows |
| `density` | IRW density: `(√n_resp / n_part) × (√n_resp / n_item)` — 1.0 = complete matrix |
| `license` | Normalized license string (e.g. `cc-by`, `cc0`, `unknown`) |
| `data_file` | Filename that was downloaded and triaged |
| `n_other_files` | Additional tabular files on the landing page (>0 = multi-file, needs a human) |

### Flag values

| Flag | Meaning | Action |
|---|---|---|
| `good` | Confident column mapping, no QC errors | Strong candidate — write a processing script (Step 2) |
| `human_assistance` | Got data, but mapping or QC needs a person | Read `reasons`; may still be worth adding |
| `not_item_response` | Data shaped like IRW format but isn't response data | Skip |
| `below_min_n` | Fewer than 100 distinct respondents | Skip — no human review needed, N isn't adjudicable |
| `resp_scale_mixed` | Non-nested observed ranges with at least 15% of items differing from the modal min/max pair (`warn`) | Different item formats within one construct can be legitimate; width alone does not justify splitting |
| `resp_scale_constructs` | Complete explicit construct evidence with distinct observed group ranges (`fail`) | Verify the documented constructs before splitting; old width-check waivers do not apply to this separate check |
| `resp_scale_nested_support` | Different observed min/max ranges form a nested chain after isolated outliers are checked (`warn`) | Check category coverage; unused extremes do not establish different scales |
| `item_scale_outlier` | Fewer than 15% of items differ from the modal min/max pair, including nested ranges (`warn`; names the items) | Inspect the source before removing or recoding any item |
| `resp_outside_permitted` | An observed response violates a documented permitted set (`fail`) | Resolve the coding discrepancy against the source; do not redefine permitted values from the observations |
| `pii_suspected` | A raw column label looks like a direct identifier (person-qualified name, email, phone, DOB, address, national ID) | Skip the **whole candidate** — the PII rule is not a drop-the-column fix. Read the flagged column names in `reasons` and override only if it is a false positive |
| `no_usable_file` | Landing page *was* read and holds no tabular file | Skip |
| `already_in_irw` | The Data Availability link points at a deposit that is already in the IRW dictionary, under a different paper. Candidate exclusion matches the *paper* DOI and cannot see this: one deposit routinely serves two papers | Skip — the data is already in the corpus. If the new paper documents the instrument better than the shipped table does, that is a metadata fix, not a new table |
| `external_unresolved` | PLOS only: no tabular SI file, and the Data Availability link is on a host with no resolver (ICPSR, institutional repositories, GitHub, ...). Links on figshare/OSF/Zenodo/Dryad/Mendeley/any Dataverse are triaged through `irw_batch_updated`'s resolvers instead | Open the link by hand if the study looks like item data; sticky, so it will not resurface |
| `file_too_large` | Tabular file exceeds its ceiling — `MAX_FILE_BYTES` (200MB), or 25MB for `.rdata`/`.rda`/`.rds` via `FORMAT_MAX_BYTES` — not downloaded. Also logged to `oversized_candidates.csv` | Revisit manually later if the dataset looks valuable |
| `license_restricted` | License (ND, All Rights Reserved) blocks redistribution. NC is not restricted since 2026-10-01 (`datastandard.md`) | Skip |
| `download_failed` | Couldn't reach the data (network/HTTP error, unparseable listing, or a source-wide block) | **Retryable** — see the note below |
| `error` | Unexpected pipeline error | **Retryable** — check `reasons` |


`download_failed` and `error` are `TRANSIENT_FLAGS`: they mean "we could not
reach the data", not "we evaluated the data". Candidates carrying them are
deliberately **not** written to `repo_triage_seen_keys.csv`, so a later run
picks them up again once the source is reachable — a source outage delays
candidates rather than retiring them. Every other flag is a real verdict
about the dataset and is sticky. Keep that distinction when adding flags:
routing a transport failure to a sticky flag silently discards datasets. (It
did — see BATCH_LOG.md 2026-08-17, where a WAF block was being recorded as
`no_usable_file`.)

**Sticky, but reversible (#2222).** All three seen ledgers
(`repo_triage_seen_keys.csv`, `plos_seen_dois.csv`, `pmc_seen_dois.csv`) record
the run's `flag` next to the key, so an exclusion resting on a heuristic verdict
such as `no_usable_file` can be undone. When a resolver improves, or a reviewer
spots a wrong reject, remove the affected rows and the next run re-triages them:
`python seen_ledger.py drop pmc_seen_dois.csv --flag no_usable_file [--before YYYY-MM-DD] --apply`
(dry run without `--apply`). Rows from before 2026-09-30 have a blank flag
unless a run CSV still recorded the verdict.

**Which term found it (#4100).** Discovery writes a `query` column to the
candidates CSV, and `irw_batch_updated.py` carries it into the triage CSV and the
backlog. For every key it adds to `repo_triage_seen_keys.csv` it also appends
`key,date,query` to `repo_triage_key_queries.csv`; commit the two together.
Several terms are joined with ` | `, and a deposit that several terms returned is
triaged once. Keep the column when writing a `leads/` file. Nothing before
2026-12-24 is recorded, a term that returns a deposit already in the ledger is
not credited, and PLOS and PMC runs do not record terms yet.

`external_unresolved` is **sticky on purpose** (Ben, 2026-09-16). It sits on
the line between the two: the deposit was never opened, but the reason is that
no resolver exists for that host, which is a fact about our coverage rather
than a transient outage. Making it inconclusive would re-surface and re-triage
the same ICPSR/GESIS/institutional-repository links on every run that finds
them, for a recovery that only arrives if someone writes a resolver. The
standing record of what was skipped is the run CSV, not the ledger — so when a
resolver *is* added, re-triage from those CSVs rather than expecting the
candidates to come back on their own.

A source that hard-blocks mid-batch (WAF challenge) is detected once and its
remaining rows are skipped for the rest of the run, recorded retryably rather
than retried one doomed request at a time.

### QC warning glossary

Starred names (`*`) are additional checks beyond the R validator subset.
Response-scale findings and documentation-input warnings are described in the
[shared validator](../irw_validate/README.md#response-scale-evidence).

`composite_items*` reports item-label naming-pattern matches, their count
and examples. Labels alone do not establish that responses are computed
scores, and the finding does not instruct contributors to drop rows.
Intentional score derivation can be explained in the processing-script
header; this adds no review step at upload. Both all-label and subset matches
are raw warnings (#2369). An otherwise eligible all-match candidate can route
to `good`; other failures and routing conditions still require assistance.
A candidate held only for low coercion confidence remains `human_assistance`,
but retriage can now classify it as `worth_retrying` rather than `human_review`
because this check no longer adds a QC failure. The independent discovery
content gate is unchanged.

Upload/legacy still report warnings; core still omits this check. Strict mode
continues to block warnings. The CLI's errors-only override cannot waive this
warning, so an all-match triage case previously accepted with `--strict`,
`--override-check 'composite_items*'` and `--override <reason>` now exits 1. See the
[override contract](../irw_validate/README.md#the-override).

Score-word matching is token-wise: `*_total`, `*_score` and `subscale_*`
match, as can sentence labels containing "mean" or "sum"; `meaning_1` and
`scoreboard_2` do not. The pre/post branch matches the whole stripped label,
case-insensitively: `pre`, `post`, `baseline`, and `followup`/`follow-up`/
`follow_up`/`follow up`, optionally followed by exactly one `-`, `_` or space
and one or two letters/digits. This keeps `pre-A`, `post_F`, `pre_1` and
`post-12`, but excludes `poster`, `preen`, `preto`, `Pre63`, `PRE1`, empty
suffixes such as `pre-`, and longer labels such as `pre_anxiety_3`.
The matcher narrowed in #2314; #2369 changes only all-match severity, retaining
those matching rules, counts and messages.

| Warning | Meaning |
|---|---|
| `resp_direction*` | Cannot auto-verify coding direction within items — confirm no unreversed items |
| `resp_ordinal*` | >50 unique resp values after melt — likely aggregate/continuous data, not item responses. Verify which: a composite/subscale sum is not a response and must be dropped; a genuinely continuous per-item response (e.g. a 0–100 slider) is legitimate — keep `resp` as a float, don't coerce to integer |
| `multi_scale*` | Item prefixes repeat in groups (`warn`); verify their constructs in the source before any split. Prefixes are whitespace-trimmed before grouping, so `question ` and `question` are one group (#2314) |
| `imputed_values*` | Two signals. A column name matching `_imp`/`_imputed`/`_filled`/`_flag` says imputed columns may be present, and IRW requires their removal. Separately, a report that some items' responses are concentrated on one value (>60%): that is an observation about the distribution and **not** evidence of imputation — binary and ordered-category items reach those shares legitimately (#2314) |
| `date_numeric*` / `date_range*` | `date` column not numeric or too small for Unix seconds |
| `rt_units*` / `rt_negative*` | `rt` looks like milliseconds, or has negative values |
| `item_level_cols*` | Item-level columns (`itemcov_`, `rater`, `item_family`) excluded from melt — verify alignment |
| `cov_prefix` | Unrecognized columns — prefix with `cov_` if person-level covariates |
| `treat_binary*` | `treat` has values other than 0/1 |
| `dup_id_item` | Duplicate id+item rows (error without a longitudinal column). The warning names the occasion columns actually tested and the excess rows that survive them, individually and combined — it does not call a repeat benign just because a `wave` column exists (#2314) |
| `license_unknown*` | License not recognised as a known open license — verify before submission |
| `density*` | Very sparse matrix — fine for adaptive designs, otherwise verify |

An unresolved license doesn't have to be a dead end: if the dataset is otherwise
strong, emailing the author for permission (template in
`processing_notes/Licensing.txt`) is an option — just don't process the data
until permission or updated license terms come back confirmed.

---

## Scripts

### `irw_discover_updated.py`
Searches, by default, Harvard Dataverse, Zenodo, OSF, Dryad, Figshare,
DataCite, Mendeley Data and PsychArchives (`SOURCES`). OpenAIRE, DataverseNL
(`surf`), Scholars Portal/Borealis and AUSSDA are wired but opt-in only
(`OPTIONAL_SOURCES`, reachable with `--sources`).

Two source changes on 2026-10-29, both measured rather than guessed, and both
written up at `SOURCES` in the script:

- **`surf` and `scholars_portal` dropped from the default set.** Shipped-table
  rate across all 6,593 rows of `leads/*.csv`: mendeley 16.6%, datacite 13.3%,
  figshare 11.0%, dataverse 8.1%, zenodo 4.3%, osf 3.6% — then
  scholars_portal 0.8% (1 of 123) and surf 0.4% (1 of 279), the latter while
  taking a sixth of each sweep's candidate budget.
- **`psycharchives` added.** ZPID's psychology repository was reaching us only
  through DataCite, where all 35 of its DOIs died as "licence unknown" or
  `no_usable_file` for zero shipped tables — both verdicts artefacts of having
  no resolver and no licence read, not of the deposits. Its Research Data
  collection holds 1,051 records, ~52% of the first 400 explicitly CC-BY or
  CC-BY-SA. DSpace 6, so search is `/rest/filtered-items` with
  `<field> contains <term>` AND `dc.type equals researchData`, run once per
  field over title and abstract; files and `dc.rights.uri` come from
  `_psycharchives_files()` in `irw_batch_updated.py`. ZPID's Open Test Archive
  (`dc.type` of `test`, 444 records, 164 CC-BY-SA) is deliberately NOT
  surfaced — blank instruments are item text, so they belong to the itemtext
  pipeline and its rights register, not to a response-data sweep.

Tiered relevance filter:
named instruments always pass; psychometric and construct terms pass unless
blocked by epi/clinical study language; supplementary file titles
(`Table N_…`, `Data Sheet N_…`) are always blocked.
Auto-excludes known DOIs by fetching the IRW dictionary sheet live on every
run (`_load_auto_exclusions()`) — no local file needed. (The "to be
processed" queue sheet was dropped as an exclusion source 2026-07-14 — see
the note in Step 1 above.)
```
--all              disable relevance filter
--out <path>       output path (default: runs/candidates.csv; a bare
                   filename is placed in runs/ automatically)
--since <YYYY-MM-DD>  keep only hits published/created on or after this date
--sources <names>  query only these sources (see SOURCE_MAP in the script)
```
`--since` filters client-side on each hit's `published` date after the
source's normal (unfiltered) pagination — not every source API supports a
date-range query param, but `Hit.published` is a comparable ISO date string
for all of them. A hit with no `published` value is kept, not dropped.

**Blocked sources.** A connector raises `SourceBlocked` when it hits a hard
block (an AWS WAF bot-challenge, say) rather than a transient error.
`discover()` then drops that source for the rest of the run instead of
burning a doomed request per query, and `blocked_sources()` exposes the set
of short names so callers can react. Two consumers today:
- `irw_discover_monthly.py` excludes them from the `sources=` it logs (see
  above), so a block can never masquerade as coverage.
- `from_datacite()` lifts that publisher's entry from `_DATACITE_SKIP`
  (mapping in `_DATACITE_FALLBACK_FOR`), so DataCite backfills a repository
  whose own connector is down. Those records are normally filtered as
  duplicates; while the connector is blocked they are the only way to see
  that repository at all. Self-restoring — nothing blocked, nothing
  un-skipped. The backfill deliberately does **not** count as searching the
  source: DataCite's index is partial, so the `--since` window still reopens.

See BATCH_LOG.md's 2026-08-17 entry for the Harvard Dataverse incident that
prompted both.

**Unavailable sources.** `SourceUnavailable` is the per-query sibling of
`SourceBlocked`: a connector raises it when *this* query did not complete —
a proxy or connection failure, a timeout, a 5xx, a malformed response.
`discover()` records the source against that query (`unsearched_sources(q)`)
and keeps calling it, since the next term may well succeed.

Every connector raises rather than returns on any exception, which is the
whole point: a generator that returns early is indistinguishable from one
that ran out of results, so the old `except Exception: print(...); return`
made "never searched" look exactly like "searched, found nothing." That is
what cost the 2026-09-02 monthly sweep 88 of its 125 terms — the outbound
proxy went down mid-run, all 8 sources swallowed the `ProxyError`, and every
affected term logged a false `0 candidates; sources=<all 8>`, advancing its
`--since` watermark past a window nobody had queried. The rerun found 1,330
candidates in it. An incomplete search is never evidence of an empty one.

### `irw_discover_monthly.py`
Incremental wrapper around `irw_discover_updated.py` for a fixed
`TERM_LIST`, meant to run on a schedule (see the `schedule` skill) rather
than by hand. For each term it looks up the date of its own most recent
prior run from `search_terms_log.csv` (rows it wrote itself, recognized by
an `output_file` starting with `monthly_candidates_` — this avoids
misreading an unrelated row, e.g. a PLOS batch that happens to reuse the
same term text, as a repository-API run) and passes that as `--since`; a
term run for the first time falls back to `--default-lookback-days` (90).
It appends one `search_terms_log.csv` row per term *the moment that term
finishes*, with today's date, so the next scheduled run advances
automatically. Per-term rather than batched at the end: a ~100-term sweep
runs for hours, and a container restart partway through used to discard the
record of every term already done. Now an interruption costs only the
in-flight term — rerun the rest with `--terms`.

Only sources that actually *completed a search of that term* go into its
`sources=` note; anything that hard-blocked (`blocked_sources()`) or failed
that particular query (`unsearched_sources()`) is named under
`not_searched=` instead. This matters because the `sources=` note is what
the next run's `--since` lookup trusts — logging an unreached source as
searched would advance its watermark past a window nobody ever queried and
skip it forever. Leaving it out means the lookup finds no covering row and
falls back to the default lookback, which only ever searches wider.

`--terms <term> ...` restricts a run to a subset of the mode's list (terms
off the list are accepted too, they just get the default lookback), and
`--note <text>` is appended to every log row's notes — together they are how
you re-cover a window an earlier run lost, legibly.

Changing `--sources` has the same effect on purpose: the lookup requires a
prior row whose sources are a *superset* of the current set, so adding a
source makes every term fall back to the 90-day lookback for one run rather
than assume the newcomer was covered by history it never participated in.
`datacite` was added to the defaults on 2026-08-17, so the first run after
that is a heavy one — 100 terms over a 90-day window across three sources.
That is a one-time cost; subsequent runs re-narrow to the incremental
window.
```
--sources <names>            sources to query (default: osf dataverse datacite)
--default-lookback-days <n>  --since to use for a term with no prior run (default: 90)
--out <path>                 output CSV (default: runs/monthly_candidates_<mode>_<today>.csv)
--dry-run                    print each term's computed --since date and exit
```
The default output name is mode- and date-stamped, so two runs of the same
mode on the same UTC day would collide. All three scheduled discovery
scripts (`irw_discover_monthly.py`, `irw_discover_plos_monthly.py`,
`irw_discover_pmc_monthly.py`) therefore route the default through
`resolve_out_path()` in `irw_discover_updated.py`, which appends `-2`,
`-3`, ... rather than overwriting an earlier run's candidates. An explicit
`--out` is taken at face value and *will* overwrite. This matters because a
manual backlog sweep and a cron'd monthly run can land on the same day: on
2026-08-16 the evening PMC monthly run overwrote the morning sweep's 93
triaged rows, and merging the run's PR carried the loss onto `main`
(recovered as `runs/pmc_monthly_candidates_full_2026-08-16.csv` +
`...-2.csv`).
`TERM_LIST` at the top of the script is a starting draft, not a finished
list — it leans on constructs `BATCH_LOG.md` explicitly credits with past
hits, using bare/root forms (e.g. `"grit"` not `"grit scale"`) since
BATCH_LOG.md found qualified forms miss page-1 relevance-ranked results the
bare form catches. Edit it freely; `search_terms_log.csv` doesn't record
per-term hit counts precisely enough to rank terms automatically.

### `irw_discover_plos.py`
Journal connector, not a repository connector: searches PLOS ONE (and the
rest of the PLOS family) via the PLOS Solr API, then reads each article page
for tabular Supporting Information files. Those files are attached to the
article and never appear in Dataverse/Zenodo/OSF/Dryad/Figshare, so
`irw_discover_updated.py` cannot see them. PLOS is 100% CC-BY, so the license
question is settled up front. Candidates go through the same
`triage_dataset()` as everything else, and every attempted DOI is recorded in
`plos_seen_dois.csv` whatever flag it got.
```
--out <path>          triage output (default: runs/)
--limit <n>           stop after N triaged candidates
--resume              continue from checkpoint
--journals <list>     restrict to named PLOS journals
--ignore-seen-dois    re-attempt DOIs already in plos_seen_dois.csv
```

### `irw_discover_pmc.py`
The same idea generalized to any journal well-indexed in Europe PMC, whose
`{PMCID}/supplementaryFiles` endpoint returns the SI archive identically
regardless of publisher — which is what avoids hand-writing a scraper per
publisher (and sidesteps unscrapable JS-only sites). Its `JOURNALS` list is
the "harvest now" / "sample manually first" tiers from
`journal_scout/journal_yield_summary.md`, minus the PLOS family already
covered above. Seen DOIs go to `pmc_seen_dois.csv`. Same flags as
`irw_discover_plos.py`.

### `irw_discover_plos_monthly.py` / `irw_discover_pmc_monthly.py`
Scheduled wrappers for the two journal connectors, mirroring
`irw_discover_monthly.py`'s weekly/full split. Incrementality here is **not**
a `--since` date filter — neither the PLOS Solr API nor the Europe PMC search
endpoint has one wired up — it rides on the persistent seen-DOI stores
(`plos_seen_dois.csv` / `pmc_seen_dois.csv`), which manual runs share.
```
--mode weekly|full    weekly = HIGH_YIELD_TERMS subset; full = the ~100-term
                      construct list imported from irw_discover_monthly.py
--journals <list>     restrict the journal set
--limit <n>           total triaged candidates for the run
--per-term-cap <n>    cap one term's share of that budget
                      (default: max(1, limit // len(terms))) — without it a
                      broad term eats the whole run
--out <path>          triage output
--dry-run             list what would be searched, download nothing
```

### `irw_discover_psyarxiv.py`
New PsyArXiv preprints, read from PsyArXiv's own API (`www.psyarxiv.org/api/v1`, no key). PsyArXiv left OSF in early December 2026, so `api.osf.io` lists none posted after 2026-12-03. No search terms: every preprint in the window is handled once, and its declared data links are opened with the resolvers and triage used for the repositories. It also reads GitHub repositories and tables inside `.zip` files, and opens up to 6 files per deposit.

| File | What it is |
|---|---|
| `PSYARXIV_LEADS.md` | the list to read, generated |
| `leads/psyarxiv_leads.csv` | one row per lead; fill `ben_verdict` (`build`, `skip`, `later`) to settle one |
| `psyarxiv_seen.csv` | every preprint handled, with its best flag; private or failed deposits are retried weekly, up to 4 tries |
| `runs/psyarxiv/` | abstracts and raw results, gitignored |

Extra flags: `not_public` (401, 403, 404 or 410), `no_resolver` (host we cannot read), `no_data_link` (none declared).

**OSF refuses cloud servers** (403, seen 2026-12-31), so the cloud task records those deposits as `needs_local`. From a personal computer, on the task's branch: `python irw_discover_psyarxiv.py fetch --pending`, then steps 2 to 4 below.

**Steps of a run** (a cloud task does this daily, in `automated_finding/`):

1. `python reserved.py selftest`, then `python irw_discover_psyarxiv.py fetch`. The window is the last 7 days, so a missed day costs nothing. If the API cannot be reached, stop and report it.
2. `python irw_discover_psyarxiv.py triage`. Exit code 3 means the time limit was reached: run it again until it finishes.
3. Read every `runs/psyarxiv/abstracts*.txt` yourself; no keyword filter may decide. Write `runs/psyarxiv/verdicts.txt`, one line `id|verdict|reason` for each paper that is a lead in `leads/psyarxiv_leads.csv` or that you judge `likely`. Then `python irw_discover_psyarxiv.py verdicts runs/psyarxiv/verdicts.txt`.
   - `likely`: people (or raters, or models) answered many items, and one row per person and item plausibly exists. Tests, scales, surveys, repeated trials, ratings of many stimuli.
   - `unclear`: cannot tell from the abstract and the file read.
   - `unlikely`: meta-analyses, reviews, simulations, summary scores only, text corpora, imaging, or a reanalysis of data the IRW has. Say which.
   - For a paper with no declared data, `likely` also needs the abstract to say that data are available.
4. `python irw_discover_psyarxiv.py build`.

A lead is a pointer, not a finding: before a table is built, the licence, the identifiers screen and duplicates still get the checks in the skill. The preprint's own licence never covers the data.

### `term_gap.py` / `repo_term_scout.py` — finding terms we are not searching

Search terms were always invented, never derived. These two close the loop
between what shipped and what gets searched.

`term_gap.py` compares every logged query in `search_terms_log.csv` with the
`construct name` of every live table in `metadata/tags.csv` and writes
`runs/term_gap_<date>.csv`: instrument acronyms that appear in several studies
but in no logged term, and 2-3 word phrases common in the construct names of
tables no logged term matches. It also prints, per construct type, the share
of tables no term matches. Offline, a few seconds. On 2026-12-23 it found 52
such acronyms (DASS-21 in 21 studies, PSS-10 in 18, HADS in 16) and showed
that 70% of Opinion/attitude tables arrived under a term that does not name
them, against 22% of Affective/mental health.

An unsearched acronym is often an instrument already searched by name.
`instrument_names.csv` (`acronym,full_name,topic`) holds the names, and the
`name_searched` column says `no`, `journals only`, `yes` or `no name on file`;
gaps sort first. Of the 50 names looked up on 2026-12-24, 28 had been searched in
the repositories, 7 only in PLOS/PMC and 15 nowhere. Add a row for any acronym
reported as `no name on file`.

**Scout the acronym and the full name.** For 16 instruments on 2026-12-24
(five repositories, Dataverse down) the acronyms returned 308 untriaged deposits
and the names 321, with only 78 in common. The scout's `on_target` column is the
share of new titles that look like the instrument: 6% for MAAS (place names, a
fungus), 80% or more for BDI-II, EPDS and WHOQOL-BREF. Drop an acronym with a low
share and search its name only; with fewer than about ten hits, read the titles
instead. `attachments` counts files of a paper ("Table_1_..."), which often hold
total scores.

Its output is candidates. `repo_term_scout.py` says which are worth a search:
it runs discovery only and counts, per term, the relevant hits not in IRW and
how many of those were never triaged. It writes no log row and no ledger key,
so a scout does not move a `--since` watermark.

```
python term_gap.py [--min-studies 4] [--top 200]
python repo_term_scout.py --terms terms.txt --controls
python repo_term_scout.py "UTAUT" "measurement invariance" --sources zenodo osf
```

Read a scout's `new` column against `--controls`, and read `sample_titles`:
a much-searched term still shows dozens of untriaged hits, and a count says
nothing about whether they are survey data. `pmc_term_scout.py` is the same
idea for the Europe PMC connector.

### `irw_batch_updated.py`
Resolves landing pages to data files, downloads, triages, and writes
`triage.csv`. No data files are saved — triage only. Recognizes
`.csv`/`.tsv`/`.xlsx`/`.xls`/`.sav`/`.dta`/`.sas7bdat`/`.rdata`/`.rda`/`.rds`
on a landing page (`TABULAR_EXT`) — the SPSS/Stata/SAS/R formats were added
2026-07-14; see the "Pipeline fix" note in `BATCH_LOG.md` for why and what
it needed (`pyreadstat`/`pyreadr`, see Prerequisites in `SKILL.md`). Files
over `MAX_FILE_BYTES` (200MB) are flagged `file_too_large` and never
downloaded — added 2026-08-02 after `.dta` files up to 1.58GB OOM-killed
the process twice; see `TODO.md`'s (closed) "no file-size guard" note.
`irw_discover_plos.py` shares the same guard via
`polite_get()`/`resolve_data_files()`.

`FORMAT_MAX_BYTES` adds a **tighter, per-format ceiling** on top of that
(`format_ceiling()`), because one global limit is not enough: R
serialization is gzipped on disk and `pyreadr` materialises the whole
object, so `.rdata`/`.rda`/`.rds` expand far more than the 2-4x a `.dta`
or `.xlsx` costs. A 79.7MB `.RData` — well inside the 200MB cap —
SIGKILLed the 2026-08-28 backlog triage at row 345 of 441 with ~14GB free.
Those formats are now capped at **25MB**, checked against the size the repo
API reports *before* the download, and re-checked against the received
bytes when the API reports no size.

Because `file_too_large` is a sticky verdict, capped candidates are also
appended to **`oversized_candidates.csv`** (date, source, title, url, doi,
licence, file, reason) — they are real datasets a person can still process
on a bigger machine, and the ledger would otherwise swallow them silently.

**`--backlog <csv>` carries what a run still owes into the next one** (#3388,
ruled 2026-11-04). The repos routine passes `repo_triage_backlog.csv`. Without
it, a `--limit` run lost everything past the cap: the candidate CSV lives in the
gitignored `runs/` and dies with the cloud container, while every search term's
watermark has already moved to the run date, so the 2026-11-02 run silently
dropped 587 candidates. With it:

- backlog rows are triaged **before** the new candidates (backlog's copy wins a
  duplicate key, keeping `first_seen` and `attempts`);
- rows already in `repo_triage_seen_keys.csv` are dropped on read;
- what the cap did not reach is written back unchanged;
- `download_failed` / `error` rows (kept out of the ledger so they can be
  retried) go back with `attempts` + 1 and are dropped, and listed, after 3. A
  row skipped because its source was blocked earlier in the run is not counted
  as an attempt;
- every other verdict leaves the backlog and enters the ledger as before.

It is an option, not the default, because the PLOS, PMC and one-off runs share
this script. Columns: the candidate CSV's (`source,title,doi,published,url`)
plus `first_seen`, `attempts`.
```
--limit <n>       process only the first N rows (with --backlog, the rest are kept)
--resume          continue from checkpoint after interruption
--out <path>      output path (default: runs/irw_triage.csv)
--backlog <csv>   triage this file's rows first and write back what is still owed
```

### `irw_process_queue.py` — retired, do not run, do not benchmark
Used to bulk-download and heuristically standardize every queued dataset to
`irw_output/queue/`. Eliminated 2026-06-24 in favor of one bespoke script per
dataset in `data/` (see Step 2 above). The file is kept in this directory for
reference only.

It imports (it now defines its own `QUEUE_SHEET_URL`, pointing at the
retired sheet) but its `main()` refuses to run, so it cannot be run even by
accident, and `irw_output/queue/` and `cleaned_index.csv` no longer exist.

It is also **not this pipeline's conversion step and must not be treated as a
baseline for one.** Nothing here converts a dataset to IRW format
automatically: triage evaluates candidates and writes no data files, and the
conversion is a bespoke `data/<author>_<year>_<construct>.py` per dataset.
An outside evaluation in 2026-08 measured a proposed automatic converter
against `irw_process_queue.py` and reported a large win; the comparison was
against retired code, and says nothing about the path actually in use.

### `irw_triage_updated.py`
Evaluate a single file directly (useful for spot-checking). `load_table()`
here is what `irw_batch_updated.py` calls too, so its format support
(`.csv`/`.tsv`/`.xlsx`/`.xls`/`.sav`/`.dta`/`.sas7bdat`/`.rdata`/`.rda`/`.rds`)
is shared between both entry points:
```bash
python irw_triage_updated.py path/to/data.csv
python irw_triage_updated.py https://example.com/data.csv
```

### `irw_lint_covariates.py`
Lints **finished** IRW tables for covariate handling. It reads output, never
writes it, and is meant to run between Step 2 and upload.

```bash
python irw_lint_covariates.py irw_output/*.csv          # lint output
python irw_lint_covariates.py out.csv --raw source.xlsx # also vs. the source
python irw_lint_covariates.py irw_output/*.csv --json   # machine-readable
python irw_lint_covariates.py --mine                    # rebuild the vocabulary
```

Checks, in reporting order:

| code | severity | what it means |
|---|---|---|
| `unprefixed_covariate` | error | an output column is a known covariate but has no `cov_` prefix |
| `covariate_as_item` | error | a demographic was melted into `item`, so its values sit in `resp` — passes every structural check while losing the covariate |
| `missed_covariate` | warn | `--raw` only: the source published a covariate the output has no column for |
| `covariate_varies_within_id` | warn | a `cov_` column takes more than one value within a person (or person-wave, when the table has a `wave` column) — it is item-level (`itemcov_`), timepoint-level (`wave`), or the `id` is colliding |
| `nonstandard_cov_name` | info | the corpus overwhelmingly spells this covariate differently (`cov_edu` → `cov_education`) |

Exit status is 1 if anything `error`-severity was found, 0 otherwise, so
`python irw_lint_covariates.py irw_output/*.csv || ...` gates a batch.

**The vocabulary is mined from `data/`, not hand-typed.** `--mine` sweeps
every `data/*.py`, `*.R`, `*.do` for renames whose target is a `cov_*` column
and records each source name against the canonical term — which is how it
knows `Alter`, `Sexo`, `Idade`, `性别`, and `"12. What is your gender?"` are
all covariates. The result is committed as `cov_vocabulary.json` (~1,200
scripts, ~1,000 terms). Re-run `--mine` when a batch of new scripts lands;
the vocabulary gets better as the corpus grows.

Mined names are noisy, so the lookup drops opaque codes (`q1_1`, `18.1`,
`A2`), id-like names (`PID`), and script locals that leak out of the R
patterns (`df`, `.`, `raw`). Three-letter abbreviations (`ses`, `edu`, `gpa`)
are admitted only once two scripts have used them. If the linter still
misfires on a real item label, tighten `_alias_is_usable()` rather than
hand-editing the JSON — the JSON is regenerated.

The idea and the mining approach are from the covariate vocabulary in
`AryanSudhirDev/automated-finding-v2` (`v2/knowledge/`,
`v2/stages/precoerce.py`), re-implemented here as a check on output instead
of a step inside an automatic converter.

### `irw_claude_assist.py`
Claude-in-the-loop column mapping for `human_review` rows (Step 1c; SKILL.md
Step 2c). By Stacy Cremer.
```
--archive        unchecked rows of human_review/ -> leads/claude_assist_ledger.csv
--input <path>   a triage CSV instead (rows whose flag is in --flags)
--file <path>    one local file
--limit N        stop after N datasets
--recheck        --archive: include DOIs already in the ledger
--backend cli    use the logged-in `claude -p` (default api: ANTHROPIC_API_KEY)
--model <id>     default claude-sonnet-5-5
```

### `irw_retriage_ha.py`
Post-hoc refinement of `human_assistance` rows using metadata already in the
triage CSV — no re-download required. Adds `refined_flag` and `refined_reason`
columns and prints a summary with actionable follow-up lists.
```
--input <path>   triage CSV to read (default: runs/irw_triage.csv)
--output <path>  refined CSV to write (default: runs/irw_retriage_ha.csv)
```
Run this after any full batch triage to reduce the manual review burden before
deciding which `human_assistance` cases to escalate.
Unless `--no-archive`, it also writes the `human_review` rows to
`human_review/` and appends every conjoint in the triage CSV, whatever its
`flag`, to `data/conjoint/candidates.csv`.

### Conjoint experiments (#2887)

A conjoint (profiles with randomly assigned attributes that respondents choose
between or rate) belongs in the `conj` source, Redivis `irw_conjoint`, not in
core: `datastandard.md` ("Conjoint experiments go to their own tranche") and
`data/conjoint/README.md`. Until 2026-10-07 this pipeline skipped them as "out
of scope" or reduced them to a bare `id`/`item`/`resp` file (DVN/CDLVDH, batch
19). Now `irw_retriage_ha.py` routes them to the conjoint ledger,
`data/conjoint/candidates.csv`, the same hand-off `human_review/` is for
ambiguous core rows:

- `find_conjoints()` checks every triage row (a conjoint can triage `good`),
  and `classify()` gives a `human_assistance` conjoint `refined_flag = conj`.
- `route_conjoints()` appends one row per new DOI (`lead` =
  `automated_finding <source> <date>`). A DOI already in the ledger is skipped,
  so a rerun adds nothing and a human's edits are never overwritten.
- Status is `todo`, or `held: <reason>` when the triage already shows an
  intake rule fails: a named licence other than CC0, CC BY, CC BY-SA or CC BY-NC (any ND is held),
  Dataverse's "limited information on how it can be used" text, or fewer than
  100 respondents. A blank or `unknown` licence stays `todo`. Whoever builds a
  `todo` row still confirms the licence from the Dataverse API and checks that
  attribute levels are stored as the displayed text, and holds the row if they
  are not.
- `_load_auto_exclusions()` reads the ledger, so a routed DOI is not
  re-discovered.

The detector only sees titles and column names. A conjoint you recognise by
hand (from the paper, say) is routed the same way:

```bash
python3 -c "import pandas as pd, irw_retriage_ha as R; R.route_conjoints(pd.DataFrame([{
  'source': 'dataverse', 'doi': '10.7910/DVN/XXXXXX', 'title': '...',
  'license': 'cc0', 'n_participants': 1249, 'url': 'https://...'}]))"
```

Building a `todo` row is conjoint work, not this pipeline's: follow
`data/conjoint/README.md` (script in `data/conjoint/`, dictionary row with
`stage_dict_row.py --source conj`, design records, `red_up . --dataset
irw_conjoint`).

### `irw_extract_evaluated_dois.py`
Mines `BATCH_LOG.md` for DOI-like identifiers of every dataset already
evaluated in any prior batch — any outcome (good, skip, human_review,
worth_retrying, processed), not just what's in the IRW dictionary or queue
sheet. Exists because the dictionary/queue exclusion in
`irw_discover_updated.py` can't catch a dataset that was looked at and
explicitly *skipped* — it never lands in either sheet, so it can resurface
as a "new" candidate in a later batch (this happened to DVN/5ZQHV6 twice,
in batches 14 and 15, before this tool existed).
```bash
python irw_extract_evaluated_dois.py                        # print count + list
python irw_extract_evaluated_dois.py --out dois.txt          # write to file
python irw_extract_evaluated_dois.py --check runs/candidates.csv  # report matches in a candidate file
```
Run the `--check` form against a merged candidate file before triaging it,
same as the license/dictionary checks. It's a heuristic (only catches
datasets mentioned with a recognizable ID in `BATCH_LOG.md`'s prose) —
treat a 0-match result as "no repeats caught," not "no repeats exist."

### `seen_set.py` (#3742)
The set of deposits and papers the tracked ledgers already hold, for a scouting
script to check a candidate against: `data/rankings/candidates.csv` and
`data/conjoint/candidates.csv` (column `doi`), and `metadata/conj_biblio.csv`
(`DOI__for_paper_`, `DOI__for_data_`, `URL__for_data_`; an OSF deposit often shows
up only as the data URL). DOIs are lowercased and unwrapped from `doi.org` and
`doi:`, and a `10.17605/osf.io/<node>` DOI, an `osf.io/<node>` URL and a bare node id
are all `osf:<node>`. Empty and `NA` cells are ignored, and a ledger missing one of
its columns raises.
```python
sys.path.insert(0, "<repo>/automated_finding")
import seen_set
seen = seen_set.seen_set("<repo>")      # or rankings=, conjoint=, biblio= paths
seen_set.is_seen(seen, "https://doi.org/10.17605/OSF.IO/AB3CD")
```
`python seen_set.py [REPO_ROOT]` prints the rows read and keys per ledger. The test is
`tests/test_seen_set.py`.

## Tests

CI runs `automated_finding/tests` under unittest discovery
(`python -m unittest discover -s automated_finding/tests -t .`, in
`.github/workflows/tests.yml`), in an environment with **neither pytest nor
openpyxl**. Some existing tests are pytest-style and pass locally under
pytest, so the mismatch only shows in CI. Write new tests as
`unittest.TestCase` classes with `unittest.mock`, with no `pytest` import or
fixture arguments. A test that writes an `.xlsx` needs a guarded openpyxl
import and `@unittest.skipUnless(HAVE_OPENPYXL, ...)`, and the cases that
cover the actual defect should not depend on that file. Run the unittest
command above before pushing.
