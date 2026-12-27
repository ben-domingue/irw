# `red_up` — one uploader for every IRW Redivis dataset

```
red_up .                              # menu, then a confirmation
red_up ~/some/batch
red_up a.csv b.csv
red_up . --dataset item_response_warehouse_6 --yes
red_up . --dry-run
```

Exit codes: `0` ok · `1` an upload or row-count check failed · `2` bad input.

## Why this exists

Until now there were **thirteen** near-identical copies of the same ~150-line
script — six in `data/add2redivis/`, four for item text, `src/upload.py`, a
stale one in `automated_finding/irw_output/`, and `data/itemtext/upload.py`.
They differed in one line: the dataset they hardcoded. So the destination was
chosen by *which file you happened to run*, and the only written routing rule
(`irw-automated-finding/SKILL.md`) had gone stale — it still pointed at shard 4.

`red_up` replaces all of them. It is roadmap item 1 (`ben-domingue/irw#1703`),
sub-items 1.1 and 1.2.

## What it does

**Finds the files.** A path argument, resolved to an absolute path *before*
anything else. The old scripts `chdir`'d into their own directory first, so
`python3 upload.py .` never meant your shell's directory.

**Picks a default dataset.** Any `*__items.csv` present ⇒ the newest item-text
shard, unless `ITEMTEXT_DEFAULT` in `targets.py` pins one (currently none, so
new item text goes to `irw_text_4`, registered 2026-10-30 with `irw_text_3` at
954 tables; before that `irw_text_3`, from 2026-09-25); otherwise the core shard pinned by `CORE_DEFAULT`, or
the newest core shard when that is `None` (currently
`None`, so new response data goes to `item_response_warehouse_16`, registered
2026-12-27 together with `item_response_warehouse_15`, with shard 14 at 988 tables;
before that `item_response_warehouse_14`, registered
2026-12-26 with shard 13 at 990 tables; before that `item_response_warehouse_13`, released
2026-12-19 with shard 12 at 966 tables; before that `item_response_warehouse_12`, registered
2026-12-09 and the default since 2026-12-14, when shard 11 was at the 1000-table
cap; before that, unpinned 2026-10-15 with shards 5
and 6 both near the cap, shard 8 registered 2026-10-21 with shard 7 at
961, shard 9 registered 2026-11-09 with shard 8 at 864 released, and shard 10
registered 2026-11-23 with shard 9 at 990 in its draft, and shard 11
registered 2026-11-27, the default again from that day once shard 10 was published at the 1000-table cap). A table that already exists is still updated where it lives. The menu shows every dataset in
`metadata/redivis_config.R` — Enter takes the default.

Response data, item text, conjoint and rankings are **shard lists**, because
Redivis caps a dataset at 1000 tables (`ARCHITECTURE.md` §2). Another item-text,
conjoint or rankings shard is a one-line edit to `IRW_TEXT_DATASETS` /
`IRW_CONJ_DATASETS` / `IRW_RANK_DATASETS`; nothing in this package changes.
Conjoint and rankings uploads name their shard with `--dataset` (a rankings
table has `id`/`item`/`resp`, so nothing in its shape says it is not response
data; `--dataset irw_rank` is what routes it to the rankings validator);
`CONJ_DEFAULT` in `targets.py` (None: the newest shard, `irw_conjoint_2` since
2026-10-09) and `RANK_DEFAULT` (None: the newest shard, `irw_rank_2` since
2026-11-01, with `irw_rank` held at ~950 by naming it explicitly) record where
NEW tables of each family go, and a table already in another shard of its
family is updated there.

**Refuses to pass the table cap.** Redivis caps a dataset at 1000 tables and
refuses the 1001st mid-run, after the earlier tables have gone in. Before
uploading, red_up counts each destination's tables (its open draft if there is
one, else the release) and stops if the run's NEW tables would pass 1000; above
990 it warns that the next shard is due. Updates add no table.

**Refuses a history tree.** A directory holding a `provenance.csv` is a record
of a past batch, not a place uploads are staged from, and red_up stops rather
than walking one (#2055). This is a guard on the *argument*, which the checks
below are not: they see the files, so they only speak up when two batches
happen to claim one table name. Point at thirty-six batches with distinct
names and every already-shipped table uploads again — and because uploads
append, each one **doubles**. The rule is written about the marker file, not
about `itemtext/itemtables/`, so red_up stays general-purpose;
`--allow-history-dirs` is there for a tree that really does stage that way.

**Excludes what does not belong.** Once a dataset is chosen, files of the wrong
kind are listed and skipped rather than uploaded. This is the guard against the
failure `itemtext/itemtables/clean/` exists to undo: item-text batch
directories legitimately contain `provenance.csv`, `notes.csv` and
`audit_report.csv`, and the old uploaders turned each of them into a Redivis
table. A CSV with *none* of `id`/`item`/`resp` is rejected outright.

**Looks across every shard first.** Which shard a table lives in is not
predictable from its name, and both client packages search newest-first and
return the first match. So uploading an existing table into a *newer* shard
does not replace it — it **shadows** it, leaving two divergent copies with no
error and no suspicious row count. Any such file is flagged `ELSEWHERE` and
defaults to updating the dataset it already lives in.

Every shard of *both* kinds is scanned, so a stray `__items` table that has
landed in a warehouse is still reported. A cross-family match never becomes a
cross-family upload, though: the offered home must itself be able to hold the
file, and when none can, the file is skipped for a human rather than routed
somewhere plausible-looking.

**Replaces properly.** Redivis uploads *append*. `replace_on_conflict` only
replaces an upload of the same name; rows inherited from the previously
released version survive beside it, silently doubling the table (#1677/#1683 —
a batch came back at exactly 2×). Deleting the draft table and recreating it is
the only true replace, and the table description is carried across.

**Proves the row count.** After each table, an actual
`select count(*)` against the draft, compared to the CSV. `numRows` is never
consulted — it reported "no change" for tables that had just doubled.

**Uploads four tables at a time.** Each table is two jobs on Redivis' side
(the import, then the `count(*)`), so a serial run spent ~20 s per table
waiting and ~70 tables took over 20 minutes. `--jobs N` (`-j`, default 4) sets
the pool; `--jobs 1` is the old serial order. Drafts are still opened first and
one at a time, and every table is replaced and verified on its own, so nothing
above changes.

**Never publishes.** Everything lands on the unreleased draft. Publishing stays
a human click after reviewing the diff (`ARCHITECTURE.md` §4).

## Where things come from

| Thing | Source |
|---|---|
| Owner and dataset names | `metadata/redivis_config.R`, *parsed*, not restated (`IRW_CORE_DATASETS`, `IRW_TEXT_DATASETS`, `IRW_CONJ_DATASETS`, `IRW_RANK_DATASETS`, `IRW_AUX_DATASETS`) |
| Write token | `irw_secrets.load_write_token()` → `~/.config/irw/redivis-write.env` |
| Required columns | `datastandard.md`; per source in `targets.REQUIRED_COLUMNS` (`conj`: `id, task, profile`, checked by `irw_validate.conjoint` instead of the core validator; see `data/conjoint/README.md`; `rank`: `id, task, item, resp`, checked by `irw_validate.rankings` plus a design-row gate; see `data/rankings/README.md`) |

There is no dataset list in this package. `redivis_config.R` is already
authoritative (`ARCHITECTURE.md` §5) and the project already carries three
files that each call themselves the single source of truth; they have drifted
once (#1733). A new shard appears in the menu as soon as it is added there.

`--dataset` refuses any name not in that file. `--allow-unregistered` overrides
it, for scratch datasets only.

## Install

```
pip install -e /path/to/irw/src --break-system-packages
```

Editable, and pointing at a real `src` checkout — `red_up` reads
`metadata/redivis_config.R` relative to itself. Afterwards `red_up` is on
`PATH` and `python3 -m red_up` works from anywhere.

## Tests

```
cd src && python3 -m unittest discover -s red_up/tests -t .
```

Offline; no credentials. The Redivis-facing paths are covered by this
procedure instead, which was run when `red_up` was written:

1. Create a throwaway dataset, upload a 500-row CSV, confirm `count(*)` = 500.
2. Re-upload: confirm still 500, not 1000.
3. **Release** that version, re-upload again, confirm still 500. This is the
   #1677/#1683 case — the draft inheriting rows from a released version — and
   it only reproduces after a real release.
4. Set a table description, re-upload, confirm it survives.
5. Delete the dataset.

Step 3 is also how the missing-draft bug was found: `dataset(name,
version="next")` raises `NotFoundError` when the last version has been released
and no new draft is open. All thirteen predecessors fail there; `red_up` opens
the draft itself (`push.open_draft`).

## Not covered

Roadmap 1.3–1.5: merging `misc/validate_irw.R` with
`automated_finding/irw_triage_updated.py::run_qc()` into one validator, the
GitHub Action, and the sweep over `data/pub/`. `checks.run_validator` is the
seam it plugs into.

## The format gate

Since 2026-09-02 `red_up` will not upload a table that
[`irw_validate`](../irw_validate/README.md) blocks — the other half of
"one validator, one uploader, and a gate between them" (#1703). Findings appear
beside the cheap checks, and a blocked file is skipped with its reason shown.

Three things worth knowing:

- **It does not break the streaming design.** The checks above load nothing;
  the validator needs a whole frame, so it is imported lazily and skipped above
  `irw_validate.MAX_BYTES` (512 MB), with a warning recording the skip. A check
  that quietly does not run is worse than one that says it did not.
- **A missing dependency is an error, not a pass.** If `irw_validate` cannot be
  imported, the upload is blocked. Blocking because pandas is not installed is
  annoying exactly once; passing because pandas is not installed is undetectable
  forever.
- **Heuristics warn, they do not block** — see the profile table in
  `irw_validate/README.md` for why.
- **A response table with item text is range-checked against its anchors**
  (#2152). An item's permitted `resp` values are every integer from its lowest to
  its highest labelled (`option_text`) response; a value outside that blocks
  (`resp_outside_permitted`). The item text is a staged `<table>__items.csv` beside
  the file (its own or a sibling directory, as the upload queue lays shards out),
  else the published `__items` table. With neither, nothing changes. The run prints
  which tables were checked and against what. If a rebuild deliberately changes a
  scale, stage the matching item text beside it so the check reads the new anchors.
  See `permitted.py`.
- **Core response tables get a non-blocking summary-fingerprint check**
  (#3834). Each incoming core table's six `metadata/metadata.csv` summary
  columns (`n_responses`, `n_participants`, `n_items`, `mean_item_rest_r`,
  `mean_abs_item_rest_r`, `difficulty_spread`, at 4 decimals) are compared
  against existing tables in `metadata/metadata.csv`. A match emits a
  `twin_candidate` warning naming the matching table(s) and never blocks the
  upload, since matching on summary statistics can flag either an exact
  duplicate or two versions of one dataset (for example with different
  covariates). A table's own name and any verified version partner in
  `twins.KNOWN_VERSION_PAIRS` (e.g. `dussel_2022_hads`/`dussel_2022_hads14` and
  `dussel_2022_pcl`/`dussel_2022_pcl17`) are excluded so re-uploads and known
  version pairs do not keep warning against each other; a missing/unreadable `metadata.csv` or a file above the 512 MB
  cap logs a skip warning and proceeds. Also runnable offline on its own via
  `python3 -m red_up.twins FILE`. See `twins.py`.

## Drafts, and the one-week window

`red_up` only ever writes a **draft** version. Releasing is a human action on
Redivis, and project policy allows changes to sit in a draft for **up to one
week** — releasing after every upload is unmanageable, so batching is expected.

```
python3 -m red_up.drafts              # every dataset, how far behind each one is
python3 -m red_up.drafts --verbose    # and what the draft actually changes
python3 -m red_up.drafts --days 3
```

Exit code 1 means something is past the window.

Two cautions the tool exists to enforce:

- **A successful upload is not a published one.** The `count(*)` check in
  `red_up` verifies the draft. Everything users touch reads the released
  version.
- **Only a wrong answer skips the week.** Not staleness — the test is whether
  the released data would give someone a *wrong* result rather than an
  *incomplete* one. Missing tables and missing rows wait happily; a table
  returning every item twice (`ben-domingue/irw#1816`) does not. See
  `ARCHITECTURE.md` §4.
- **Before the Publish click, run the release gate.**

  ```bash
  python3 metadata/check_release_consistency.py
  ```

  It compares what the repository's records SAY about each table against what
  the catalog actually publishes -- declared column lists against live schemas,
  published counts against row counts, every correction against a release pin
  and a table that still resolves, and the withdrawal ledger against the live
  catalog and against biblio, tags and itemtext_metadata. Exit 1 means a record
  disagrees with the data. Each check is held to an accepted count in
  `metadata/release_gate_baseline.json` and fails only when its count goes UP,
  so today's backlog does not block a release and a NEW mismatch does. Lower a
  baseline when you fix something (`--update-baseline`); raising one to get a
  release through is the move the file exists to prevent.

  This is the control the 2026-10-24 review called the highest-leverage one in
  its report, and the reason is the arithmetic: one gate closes seven of its
  findings, where repairing them one at a time closes seven and prevents none.

- **A released correction gets a line in `metadata/table_changes.csv`.** When
  a release replaces, renames or retires a *published* response table, append
  one row per table (`table, irw_version, date, change, issue, replaces,
  replaced_by`) once the release is live, not at upload; the `irw_version` is
  the first manifest version carrying the new shard tag. The site's Corrections
  page renders the file, and nothing else will tell a user the table changed.
  First-time tables, `__items` tables and rights withdrawals are not recorded
  there (#2168).
- **A caveat about the source gets a line in `metadata/data_notes.csv`.** When
  a table is faithful to its source but a user needs to know something the
  table cannot express (a questionable source key, mean-filled covariates, what
  `wave` means, pooled forms), append a row (`table, note, issue, date`; one
  row per table, exact names, LF line endings). It shows as a plain Notes
  section on the table's landing page, with no banner or `noindex`, and
  `get_processing_notes` returns it. IRW defects go to `known_issues.tsv` in
  irw_site and released fixes to `table_changes.csv`, never here (#2529).

The check counts *time since the last release*, not the age of a table or of the
draft — both of those reset whenever the draft is touched, so both would read as
minutes old on a month-old backlog.
