# LLM respondents: Claude models answering IRW instruments (roadmap item 13, #1715)

**Date:** 2026-09-30 · **Data:** IRW v485 (pinned per table in `suite.csv`) · **Status:** one exemplar table
(`psychotools_conspiracist`, the GCBS), built as a template. Nothing has been uploaded to Redivis: whether AI
respondent tables get their own source is #2166 decision 2, which is on hold. The write-up is `report.html`.

## Question

The idea is to give an IRW instrument to language models, store their answers in IRW long format next to the
human responses to the same items, and put the models on the human scale. The pilot plan for the full 8-table
suite is on #1715 (issuecomment-5804333545). This directory builds one table of that suite end to end.

## Design (as run)

- **Examinees** (`models.csv`): Claude Haiku 4.5, Sonnet 5.5 and Opus 5.5, 40 replicates each, so
  `id = {label}__r{NN}`.
- **Sampling:** the API default (temperature 1.0). Opus 5.5 and Sonnet 5.5 reject sampling parameters, so no
  temperature is sent to any model. Sonnet and Opus run with adaptive thinking at their default effort (pinned
  explicitly: Sonnet `high`, Opus `medium`). Haiku runs without thinking.
- **No refusal fallback.** The API's server-side fallback would substitute another model's answer. Here a
  refusal is data.
- **Arms:** `whole_form` puts every item in one message, in administration order. `item_alone` sends each item
  by itself with the instructions (the sensitivity check).
- **Answers:** structured output (a JSON schema whose values are the verbatim `option_text` plus
  `"decline to answer"`), mapped to `resp` through the item text's `option_text` ↔ `resp` join. A decline,
  refusal, truncation or unparseable answer gives `resp = NA`, with the reason in `data/<table>__refusals.csv`.
- **Columns:** `id, item, resp, cov_model, cov_replicate, cov_temperature, cov_effort, cov_prompt_version,
  cov_arm`. There is no `rt`, because API latency is not response time.
- **Analysis:** a unidimensional GRM (2PL for binary tables) on all humans. Model runs are EAP-scored with the
  human parameters fixed.

## Layout

```
suite.csv  models.csv  prices.csv       config: one row per table / examinee / price
llmresp/forms.py                        item text -> ordered form, prompts, schemas (no API)
llmresp/administer.py                   requests, dry-run pricing, batch submit/collect
llmresp/parse.py                        raw JSONL -> IRW long + NA log + QC (no API)
scripts/01_build.py <table>             rights gate, form, human data, prompt previews, dry run (spends nothing)
scripts/02_administer.py <table> --go   submit (the cost gate) and collect
scripts/03_parse.py <table>             data/<table>__llm.csv, __refusals.csv, __usage.csv, QC
scripts/04_analyse.R <table>            data/<table>__page_data.json
scripts/05_report.py <table>            report.html (prose from data/<table>__findings.json)
raw/<table>/                            requests.jsonl, batch.json, results.jsonl: write-once, never edited
prompts/<table>/                        rendered prompts to read before spending
```

## Adding a table

1. Add a `suite.csv` row. `rights_family` must match a `family` in
   `src/itemtext/instrument_rights_register.csv` whose verdict is `ship`, or 01 stops.
   - `item_order` is `numeric_suffix` or `as_listed`.
   - Use `instructions_override` when the item text's `instructions` is a third-person paraphrase (e.g. `art`).
   - `resp_type`: `likert` or `binary`.
2. Run `01_build.py <table>`. Read `prompts/<table>/`, then check the dry-run price.
3. Run `02_administer.py <table> --go`, then `03_parse.py`, `04_analyse.R` and `05_report.py`.
4. The report template is written for one Likert table. Its captions name the GCBS, so a second table needs
   its own findings file and a caption pass.

**Known limits of the template:**
- The form must have a single `instructions`/`section_prompt`, because multi-section forms stop at 01.
- Item text with a different option set per item is rendered item by item, but 04 assumes one set of categories.
- The prompt is under the minimum cacheable length, so prompt caching isn't used.

## Run log

| Table | Batch | Requests | Estimate | Billed | Notes |
|---|---|---|---|---|---|
| psychotools_conspiracist (prompt v1) | msgbatch_015NmsikRTAcSMMnaVRJXS7A | 1,920 | $10.08 | $2.34 | **Superseded.** `sort_keys` reordered the answer schema to item_1, item_10 … item_2, so whole-form answers were not given in reading order. Kept in `raw/psychotools_conspiracist__v1_keyorder/` and `data/superseded_v1_keyorder/`. |
| psychotools_conspiracist (prompt v2, batch) | msgbatch_01KrT9ZmeXcpDyAzREviarK2 | 1,920 | $10.08 | $2.38 | Sat queued 2 h with 0 processed. I cancelled it, but it ran during "canceling" (1,919 succeeded), so it was billed anyway. Kept as a **replication** in `raw/psychotools_conspiracist__v2_batch_replicate/` and `data/…__llm_batch_replicate.csv`. Its item means correlate 0.995 with the direct run. |
| psychotools_conspiracist (prompt v2, direct) | `--direct`, 8 workers, ~4 min | 1,920 | $20.17 at full price | $4.94 | **The analysed run.** |

Total API spend on this table is about $9.66. The dry-run output guesses were about 4× too high; `OUTPUT_GUESS` has been recalibrated.
**Lesson:** a batch can sit queued for hours, and cancelling one does not stop requests that start during "canceling". If time matters, use `--direct` from the start.

Report: https://claude.ai/artifact/BDFXwJ9q8XRfZvK7u7wvSS (private, published 2026-09-30).

## Corpus-wide cost estimate (2026-09-30)

`cost_estimate/` prices administering every published item-text table (2,313 matched in the shard listings,
IRW item text as of v485):
- `01_sample_tokens.py` renders real whole-form prompts for 132 stratified tables and counts tokens exactly.
- `02_estimate.py` extrapolates by size band. Output tokens per item come from the GCBS run.

Today's design (3 models × 40 runs, whole form) on the 2,288 tables with ≤1,000 rows costs about **$1,500 at batch
prices** ($1,100–2,200 depending on how much Opus thinks), or about $3,000 run directly. Haiku alone × 120 runs
costs about $370. Adding the item-alone arm roughly quadruples the cost. The 25 tables over 1,000 rows (roll calls,
face sets, megastudies, item banks) would cost as much again, and most are not questionnaires, so price them one
by one. See `cost_estimate/estimate.csv`.

## What this branch leaves out

The working copy lives outside the repo, in Ben's `irw/oneoff/llm-respondents/`. This copy (2026-12-17) leaves out
what can be rebuilt or is bulky: `raw/` (API requests and results, about 17 MB, which `02_administer.py` and
`03_parse.py` write), `data/<table>__human.csv` (the human responses, which `01_build.py` pulls from the IRW), and
`data/superseded_v1_keyorder/`. The model answers in IRW long format are kept in `data/<table>__llm.csv`.
