#!/usr/bin/env bash
# Orchestrates the metadata/*.R pipeline for the "generate metadata CSVs"
# workflow. Runs the actual numbered scripts in metadata/ (never
# reimplements their logic) and wraps each with a before/after snapshot so
# diff_csv.py can report what changed -- never a silent overwrite.
#
# Default order (2026-08-02):
#   01 (metadata.csv) -> 02 (biblio.csv + comps/nominal/simsyn biblio, one
#   script) -> 03 (tags.csv + nominal_tags.csv) -> 05 (comps_metadata.csv) -> 06
#   (nominal_metadata.csv) -> 07 (simsyn_metadata.csv) -> 08
#   (itemtext_metadata.csv). Stage 09 (hero_stats.json) was retired 2026-10-01
#   (#1940, B3): the site now computes the hero from PUBLISHED irw_meta at render
#   time (datapages/irw landing/hero_stats.R). `--no-09` is still accepted, as a
#   no-op, so existing callers keep working. Mentions of 09 below are historical.
#
# 05 and 06 were dropped from the default order 2026-07-28 (three confirmed
# bugs in 05_comps.R, 06_nominal.R never verified standalone) and restored
# 2026-08-02 after both were fixed/verified -- see TODO.md for the full
# history if either regresses.
#
# 05/06/07 run BEFORE 02 since 2026-10-01 (#2628). 02 unions each source's
# automated dictionary file, and drops rows for tables absent from that
# source's *_metadata.csv -- the liveness oracle. For core that is metadata.csv,
# which 01 has just written; for comps/nominal/simsyn it is what 05/06/07 write.
# Run after 02, those oracles were a run stale, so a newly released table's
# dictionary row would wait an extra pipeline cycle. 05/06/07 read only Redivis,
# and nothing in them reads 02's output, so moving them up costs nothing.
#
# 10_collections.R (issue #1633) runs BETWEEN 08 and 09 -- numeric order is
# deliberately not run order here, as it already isn't for 04. It must follow
# 01 and 03 (it reads metadata.csv and tags.csv off disk) and precede 09, which
# stays last. It needs no credentials and no Redivis access at all, so it is
# the one stage that is fully reviewable offline.
#
# collection_recall.py (stage 21, #3225, added 2026-10-29) runs IMMEDIATELY AFTER
# 10, because it reads what 10 has just written -- collections.csv and
# collection_members.csv -- against metadata.csv and tags.csv, and nothing else.
# It is credential-free for the same reason 10 is. It exists because a curated
# collection is a snapshot: 126 tables that name a collection's own instrument
# arrived after the lists were last gone through on 2026-09-30, and nothing
# reported that for a month. It maintains collection_arrears.csv and exits 1 on a
# NEW arrear only -- a standing backlog that fires every run is a finding nobody
# reads. It never promotes anybody (collections/README, invariant 1).
#
# 11_status.R (issue #1940, added 2026-09-08) runs BETWEEN 10 and 09. It was
# written for #1765/2.5c and then never wired in at all -- it was absent from
# STAGE_SCRIPT, so `run_pipeline.sh 11` answered `warn: unknown stage` and the
# only way to refresh status.json was to remember to run the script by hand.
# Nobody did: by 2026-09-08 status.json on main reported n_tables 4134 in a
# commit whose metadata.csv held 4,238 rows, so every percentage in it was
# computed on a denominator 104 tables short. That is precisely the failure the
# file exists to prevent, which is the argument for running it HERE rather than
# on a clock of its own: computed in the same run that writes its inputs, it
# cannot disagree with the metadata.csv it ships beside.
#
# It must follow 01, 03 and 08 (it reads metadata.csv, tags.csv and
# itemtext_metadata.csv off disk) and it needs no credentials and no Redivis
# access -- the second stage after 10 that is fully reviewable offline.
#
# The reason its outputs are committed while the rest of metadata/**/*.csv is
# gitignored is in 11_status.R's own header: status_history.tsv is append-only
# and the TREND is the deliverable. Note that it appends one row per run, so a
# workflow_dispatch on the same day as the scheduled run adds a second row for
# that date -- deliberate, and why the file is a history rather than a table
# keyed on date.
#
# 12_stragglers.R (issue #1940, added 2026-09-08) runs after 11 and before 09.
# It names tables that are live on Redivis and have had no metadata.csv row for
# several runs. A table missing for one run is NORMAL -- 01 carries a
# refresh.per.run throttle, and #1704 established that a snapshot count of
# missing metadata measures throttle position, not pipeline health. So it alerts
# on a NAMED table that has PERSISTED, never on a count, which is why it needs
# cross-run memory: straggler_watch.tsv (table, first_seen, last_seen, cycles),
# git-tracked for the same .tsv reason 11_status.R documents.
#
# Two things make it unlike 11:
#
#   * it MUST call Redivis (irw::irw_list_tables) -- the question is which live
#     tables are absent from metadata.csv, so metadata.csv cannot be its own
#     catalog. `--live-from FILE` is the offline escape hatch.
#   * it EXITS 1 when a table is stuck. Under `set -e` that would abort the run
#     and take 09 with it, turning a report into an outage. Hence ADVISORY_STAGE
#     above: the exit is caught, recorded and surfaced, never fatal.
#
# Its --min-live guard (default 1000) refuses to touch the watch file when the
# live fetch comes back short, so a truncated Redivis read cannot erase the
# history that makes "persisted" meaningful. Leave it on.
#
# 13_script_index.py (issue #2494, added 2026-09-27) runs after 12 and before
# 09. It writes table_scripts.csv, the table -> data/ script map that the irw
# MCP server's get_processing_notes reads when no script is named after the
# table (battery scripts, and tables renamed after their script was written).
# It reads the catalogue CSVs and straggler_watch.tsv off disk, so it must
# follow 01, 05, 06, 07 and 12, and it needs no credentials. It is the one
# Python stage: the run loop dispatches on the file extension.
#
# 14_column_docs.py (issue #2763, added 2026-10-02) runs last, after 13: it
# reads table_scripts.csv to find each table's script. It writes
# column_docs.csv, one row per (table, column): what the data standard says the
# column is, and the source column the build script renamed it from. The table
# pages render it as a Codebook section. Like 13 it reads files on disk only and
# needs no credentials.
#
# 15_codebook_links.py (issue #2770, added 2026-10-02) runs after 14: it reads
# column_docs.csv and table_scripts.csv for the README check. It sweeps only
# tables not yet in codebook_links_checked.csv (find_codebook_links.py
# --new-only --deep: names, then workbook sheets, zip members and document
# text, #2787), so a week's new tables cost minutes. It calls public file-listing
# APIs and, for item names, Redivis; per-deposit failures are recorded in the
# checked CSV, not raised.
#
# 08_itemtext.R (readability-stats metadata for item text) joined the
# default order 2026-08-02. Split of responsibility, confirmed with Ben:
# this skill produces metadata FOR item text that's already been procured;
# the separate `irw-auto-itemtext` skill is what procures/extracts that item
# text in the first place ({table}__items.csv from source papers) -- no code
# overlap between the two. Only the incremental script is wired in here (it
# already skips tables already in itemtext_metadata); the full-recompute
# variant (`hotfixes/08_itemtext_recompute.R`) stays a deliberate, rare,
# manual operation, not a routine pipeline stage.
#
# 04 (QC) is intentionally excluded here: superseded by audit_tables.R for
# this skill (see SKILL.md workflow 2). hotfixes/ (other than 08's recompute
# variant, see above) are out of scope per Ben (2026-07-27) -- ignored.
#
# Usage:
#   scripts/run_pipeline.sh                 # full default sequence (01 05 06 07 02 03 08 10 11 12 13 14 15)
#   scripts/run_pipeline.sh 01 03           # only metadata.csv + tags.csv
#   scripts/run_pipeline.sh 08              # just the itemtext metadata stage
#   scripts/run_pipeline.sh 10              # just the collections tables
#   scripts/run_pipeline.sh 11              # just the corpus status numbers
#   scripts/run_pipeline.sh 12              # just the straggler watch
#   scripts/run_pipeline.sh --no-09         # accepted no-op since stage 09 was retired (#1940)
#   scripts/run_pipeline.sh --resume        # skip stages already recorded in metadata/pipeline_progress.txt
#
# --resume (2026-10-12): every completed stage appends its number to
# metadata/pipeline_progress.txt (gitignored with the rest of metadata/*.txt).
# A fresh run deletes that file first. With --resume it is kept, the stages it
# names are skipped, and only the rest run. The point is the weekly workflow:
# stages 01 and 16 take over an hour between them, and when 02 then dies on a
# bad LLM answer (#2965) a plain re-dispatch pays that hour again. The workflow
# uploads metadata/ as an artifact on every outcome, and a dispatch with
# `resume_from_run` restores it and passes --resume. Outputs of stages that did
# NOT complete are reset to the committed copy before the snapshot, so a stage
# that died half-way through writing still diffs against last week, not
# against its own partial output.
#
# Requires: Redivis credentials configured externally (per root CLAUDE.md;
# see ~/.redivis_api_token handling below -- 2026-07-28: REDIVIS_API_TOKEN
# deliberately no longer lives in ~/.Renviron, since that also leaks into
# Ben's plain interactive `R` sessions and triggers the redivis package's
# "deprecated and highly discouraged" interactive-token warning). Also
# needs Anthropic credentials for 02_biblio.R's BibTeX-generation fallback
# (it calls Claude Haiku 4.5 and will prompt interactively if it finds none --
# fine for a foreground run, not for unattended use). Either ANTHROPIC_API_KEY,
# which is the local path, or the Workload Identity Federation variables the
# metadata-pipeline workflow sets instead of holding a key; metadata/
# anthropic_auth.R resolves the two. Stage 08 additionally needs
# the `quanteda`/`quanteda.textstats` R packages installed.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../../../.." && pwd)"
METADATA_DIR="$REPO_ROOT/metadata"
SNAPSHOT_DIR="$(mktemp -d)"
trap 'rm -rf "$SNAPSHOT_DIR"' EXIT

# Load REDIVIS_API_TOKEN for this script's own child Rscript processes only
# -- never written to .Renviron, so it never reaches an interactive R
# session. If the token's already in the environment (someone exported it
# themselves) that wins; otherwise read it from a dedicated file. Missing
# file is not fatal here -- the redivis package falls back to cached OAuth
# credentials at ~/.redivis/r_credentials, which may already be valid.
REDIVIS_TOKEN_FILE="${REDIVIS_TOKEN_FILE:-$HOME/.redivis_api_token}"
if [[ -z "${REDIVIS_API_TOKEN:-}" && -f "$REDIVIS_TOKEN_FILE" ]]; then
  export REDIVIS_API_TOKEN
  REDIVIS_API_TOKEN="$(tr -d '[:space:]' < "$REDIVIS_TOKEN_FILE")"
fi

if [[ ! -f "$METADATA_DIR/01_metadata.R" ]]; then
  echo "error: expected $METADATA_DIR/01_metadata.R -- is REPO_ROOT resolution wrong?" >&2
  exit 1
fi

declare -A STAGE_SCRIPT=( [01]=01_metadata.R [02]=02_biblio.R [03]=03_tags.R
                          [05]=05_comps.R [06]=06_nominal.R [07]=07_simsyn.R
                          [08]=08_itemtext.R [10]=10_collections.R
                          [11]=11_status.R [12]=12_stragglers.R
                          [13]=13_script_index.py [14]=14_column_docs.py
                          [15]=15_codebook_links.py [16]=16_conjoint.R
                          [17]=17_coverage.R [18]=18_rankings.R
                          [19]=19_item_classical.py [20]=20_k1.py
                          [21]=collection_recall.py [22]=22_cov.R
                          [23]=covariate_labels/promote_pending.py )

# Stages whose non-zero exit is a FINDING, not a failure. 12 exits 1 when a
# table has been stuck for several runs -- that is the report doing its job, and
# under `set -e` it would otherwise abort the run and take 09 down with it. The
# run loop tolerates the exit and records it; the workflow turns it into a line
# in the pull request body. Nothing else may be added here without the same
# argument: a stage that can fail silently is worse than one that stops the run.
# 17 (coverage audit) is advisory for the markers alone: it always exits 0,
# and the bracket is what carries its summary into the pull request body. It
# cannot fail silently because it has no failure to hide -- it reports, and the
# monthly review reads the report (metadata/coverage_report.md).
# 21 (collection arrears, #3225) is advisory on the same terms as 12: it exits 1
# when this run found a table that names a collection's own instrument and is not
# in it, which is a queue entry, not a broken run. It cannot fail silently --
# collection_arrears.csv is committed, so a run that found nothing and a run that
# did not execute look different in the diff. Promotion stays a human step
# (collections/README, invariant 1): this stage nags, it never adds a member.
declare -A ADVISORY_STAGE=( [12]=1 [17]=1 [21]=1 )
# Flags a stage needs. 21's script is also the hand tool a maintainer runs to read
# recall per collection; `--report` is what makes it maintain the committed ledger
# and exit 1 on a new arrear, so the pipeline asks for it explicitly rather than the
# script guessing from its environment.
# 19 recomputes every table by default, which is what a person regenerating
# item_classical.csv for an upload needs; the pipeline needs only the metadata.csv
# columns, so it asks for the changed tables alone.
declare -A STAGE_ARGS=( [21]="--report" [19]="--changed-only" )
# CSVs each stage is expected to touch (space-separated), for snapshot/diff.
declare -A STAGE_OUTPUTS=(
  [01]="metadata.csv"
  [02]="biblio.csv comps_biblio.csv nominal_biblio.csv simsyn_biblio.csv conj_biblio.csv rank_biblio.csv cov_biblio.csv"
  [03]="tags.csv nominal_tags.csv"
  [05]="comps_metadata.csv"
  [06]="nominal_metadata.csv"
  [07]="simsyn_metadata.csv"
  [08]="itemtext_metadata.csv"
  [10]="collections.csv collection_members.csv recipe_collection_members.csv recipes.csv"
  [21]="collection_arrears.csv"
  [11]=""   # writes status.json + status_history.tsv -- reported separately below
  [12]=""   # writes straggler_watch.tsv -- reported separately below
  [13]="table_scripts.csv"
  [14]="column_docs.csv"
  [15]="codebook_links.csv codebook_links_checked.csv"
  [16]="conj_metadata.csv conj_outcomes.csv"
  [17]="coverage_matrix.csv"   # + coverage_report.md, not diffed (prose)
  [18]="rank_metadata.csv rank_refresh_stamps.csv"
  [22]="cov_metadata.csv"
  [23]=""   # moves rows into covariate_labels.csv and coverage.csv and prints its
            # own summary. Not listed: canonicalize_csv.py would rewrite build.py's
            # LF file to CRLF, flipping all ~19k lines on every run.
  [19]=""   # item_classical_state.csv and _versions.csv are tracked but are
            # bookkeeping, written canonical by the stage, so not diffed.
            # item_classical.csv and its stamps are gitignored (78 MB, see
            # .gitignore) and metadata.csv was snapshotted before stage 01, so
            # diffing it again here would only reprint 01's diff. The stage
            # reports its own coverage line instead.
  [20]="k1_by_table.csv"   # committed, unlike 19's store, and carrying no
            # per-row timestamp -- so this diff is EMPTY unless a table's
            # quasi-identifier values moved, which is the whole reason the file
            # is kept (#3273). A row that changed without a table_changes.csv
            # row to match is a finding; see the stage header.
)
# 16 (conjoint) and 18 (rankings) run with 05/06/07, before 02: conj_metadata.csv
# and rank_metadata.csv are 02's liveness oracles for conj_biblio and
# rank_biblio, exactly as comps_metadata.csv is for comps.
# 17 runs last: it reads every other stage's output and judges the live corpus
# against it, so it has to see the run's final CSVs.
# 19 (tier-0 item statistics, #1710) runs straight after 01: it reads
# metadata.csv for the table list and joins four summary columns back onto it,
# and 01 rebuilds that file from base.cols alone, so anything 19 adds has to go
# on after 01 has run and before the stages that read metadata.csv downstream.
# 20 (k=1 respondent uniqueness, #3273) is next for the same reason: it reads
# metadata.csv's `variables` for each table's quasi-identifiers and joins two
# columns back on, so it too has to be after 01. Its order relative to 19 is
# only tidiness -- both stages rewrite metadata.csv preserving every column they
# did not author, so neither can drop the other's.
# 22 (covariance matrices) runs with 16 and 18, before 02: cov_metadata.csv is
# 02's liveness oracle for cov_biblio.
# 23 (covariate labels, #1775) runs after 01/19/20 for the same reason: it reads
# metadata.csv to see which pending tables went live this run, and moves their
# labels out of covariate_labels/pending.csv. It must run in the same pipeline
# run that makes them live, or the gap ratchet fails main on the merge (#3953).
DEFAULT_ORDER=(01 19 20 23 05 06 07 16 18 22 02 03 08 10 21 11 12 13 14 15 17)

# Join key for the diff, per output file. Everything is keyed on `table` except
# the two collections outputs (issue #1633): the registry is one row per
# collection, and collection_members is LONG -- `table` repeats there, so it
# needs a composite key or the differ de-duplicates it into a meaningless diff.
declare -A DIFF_KEY=(
  [collections.csv]="collection"
  [collection_members.csv]="table,collection"
  [recipe_collection_members.csv]="table,collection"
  [collection_arrears.csv]="collection,table"
  [column_docs.csv]="table,column"
  [codebook_links.csv]="table,url"
  [codebook_links_checked.csv]="table,data_url"
  [conj_outcomes.csv]="table,outcome"
  [cov_metadata.csv]="table,group"
  [coverage_matrix.csv]="table,source"
  [item_classical.csv]="table,item"   # unused while 19 has no diffed output;
                                      # kept so a future committed store sorts right
)

stages=()
RESUME=0
for a in "$@"; do
  case "$a" in
    --no-09) SKIP_09=1 ;;
    --resume) RESUME=1 ;;
    *) stages+=("$a") ;;
  esac
done
PROGRESS_FILE="$METADATA_DIR/pipeline_progress.txt"
declare -A DONE_STAGE=()
if [[ "$RESUME" == "1" ]]; then
  if [[ -f "$PROGRESS_FILE" ]]; then
    done_list=""
    while read -r done_stage; do
      [[ -z "$done_stage" ]] && continue
      DONE_STAGE[$done_stage]=1
      done_list="$done_list $done_stage"
    done < "$PROGRESS_FILE"
    echo "== Resuming: stage(s) already complete and skipped:${done_list:- none} =="
  else
    echo "warn: --resume given but $PROGRESS_FILE does not exist; running everything" >&2
  fi
else
  rm -f "$PROGRESS_FILE"
fi
if [[ ${#stages[@]} -eq 0 ]]; then stages=("${DEFAULT_ORDER[@]}"); fi
if [[ "${SKIP_09:-0}" == "1" ]]; then
  # Drop the element, do not blank it. `${stages[@]/09}` substitutes the text
  # and leaves an EMPTY element behind, and an empty key is a fatal error when
  # it reaches an associative array: "STAGE_OUTPUTS: bad array subscript",
  # which under `set -e` kills the run before a single stage has executed. The
  # run loop below guards for an empty stage; the snapshot loop above it did
  # not, so --no-09 failed every time it was used. First hit 2026-09-04, the
  # first time anything passed this flag.
  kept=()
  for s in "${stages[@]}"; do
    [[ "$s" == "09" ]] && continue
    kept+=("$s")
  done
  stages=("${kept[@]}")
fi

echo "== Snapshotting current CSVs before running anything =="
for stage in "${stages[@]}"; do
  [[ -z "$stage" ]] && continue   # parity with the run loop below
  for f in ${STAGE_OUTPUTS[$stage]:-}; do
    [[ -z "$f" ]] && continue
    if [[ "$RESUME" == "1" && -z "${DONE_STAGE[$stage]:-}" ]]; then
      # The restored tree may hold this stage's half-written output from the
      # run that died. Its diff baseline must be the committed copy, not that.
      # Untracked outputs have no committed copy; the checkout is a no-op there.
      git -C "$REPO_ROOT" checkout --quiet -- "metadata/$f" 2>/dev/null || true
    fi
    if [[ -f "$METADATA_DIR/$f" ]]; then
      cp "$METADATA_DIR/$f" "$SNAPSHOT_DIR/$f"
    fi
  done
done

cd "$METADATA_DIR"
ADVISORY_HIT=()
for stage in "${stages[@]}"; do
  [[ -z "$stage" ]] && continue
  script="${STAGE_SCRIPT[$stage]:-}"
  if [[ -z "$script" ]]; then
    echo "warn: unknown stage '$stage', skipping" >&2
    continue
  fi
  if [[ -n "${DONE_STAGE[$stage]:-}" ]]; then
    echo ""
    echo "== Stage $stage: already complete in the resumed run, skipped =="
    continue
  fi
  echo ""
  runner=Rscript
  [[ "$script" == *.py ]] && runner=python3
  echo "== Stage $stage: $runner $script =="
  if [[ -n "${ADVISORY_STAGE[$stage]:-}" ]]; then
    # Markers, not just an exit code: the workflow lifts what is between them
    # into the pull request body, so the named tables travel with the review
    # rather than being buried in a 40kB log tail.
    echo "--- ADVISORY $stage BEGIN ---"
    set +e
    "$runner" "$script" ${STAGE_ARGS[$stage]:-}
    stage_rc=$?
    set -e
    echo "--- ADVISORY $stage END ---"
    if [[ $stage_rc -ne 0 ]]; then
      echo "advisory: stage $stage exited $stage_rc -- a finding, not a failed run."
      ADVISORY_HIT+=("$stage")
    fi
  else
    "$runner" "$script" ${STAGE_ARGS[$stage]:-}
  fi
  # Recorded only after the script returned: a stage that dies leaves no line,
  # so --resume reruns it.
  echo "$stage" >> "$PROGRESS_FILE"

  # Diff THIS stage's outputs immediately, not batched at the end -- if a
  # later stage fails, set -e aborts the script, and a batched-at-the-end
  # diff loop would mean every already-succeeded stage's output got
  # overwritten on disk with no diff ever printed. That defeats the whole
  # point of this script (silent overwrite is exactly what it exists to
  # prevent) -- confirmed happening in practice 2026-07-28: stage 05 failed
  # and stages 02/03's real changes to biblio.csv/tags.csv were never
  # diffed or reported.
  # Canonicalise before diffing. diff_csv.py joins on the key and never cared
  # about row order, but git does: the outputs are committed now, and the
  # stages emit rows in whatever order Redivis and the Sheets returned them.
  # Without this a run that changes nothing still rewrites most of a file --
  # the first full workflow run produced a 30,668-line diff on biblio.csv in
  # which not one existing row had a changed field.
  for f in ${STAGE_OUTPUTS[$stage]:-}; do
    [[ -z "$f" ]] && continue
    python3 "$SCRIPT_DIR/canonicalize_csv.py" "$METADATA_DIR/$f" \
      --key "${DIFF_KEY[$f]:-table}"
  done

  echo ""
  echo "-- Stage $stage diff --"
  for f in ${STAGE_OUTPUTS[$stage]:-}; do
    [[ -z "$f" ]] && continue
    python3 "$SCRIPT_DIR/diff_csv.py" "$SNAPSHOT_DIR/$f" "$METADATA_DIR/$f" \
      --key "${DIFF_KEY[$f]:-table}"
  done
  if [[ "$stage" == "12" ]]; then
    echo "straggler_watch.tsv rewritten -- table, first_seen, last_seen, cycles."
    echo "A row here is a table live on Redivis with no metadata.csv row. That is"
    echo "NORMAL while 01's refresh throttle works through the backlog; what is not"
    echo "normal is the same table still there several runs later, which is the only"
    echo "thing this stage reports."
  fi
  if [[ "$stage" == "11" ]]; then
    echo "status.json rewritten and one row appended to status_history.tsv --"
    echo "neither is a keyed CSV, so read them directly. The number to check is"
    echo "\`n_tables\`: it must equal the row count of the metadata.csv committed"
    echo "in the same change, which is the whole reason this stage runs here."
  fi
done

echo ""
if [[ ${#ADVISORY_HIT[@]} -gt 0 ]]; then
  echo "Advisory stage(s) reported a finding: ${ADVISORY_HIT[*]} -- see above."
  echo ""
fi
echo "Done. Nothing here uploads to Redivis or touches irw_site -- review the"
echo ".diff.csv files above, then merge into Redivis / commit by hand."
