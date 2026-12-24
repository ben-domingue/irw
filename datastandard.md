# IRW Data Standard: Agent Processing Guide

This document tells an agent exactly what to produce when converting a raw dataset into IRW format. Read it before writing a single line of code.

*The format itself is defined by the numbered clauses of the public
[IRW Data Standard](https://itemresponsewarehouse.org/standard.html) (v1.0), and
`irw-validate` reports each finding against them. This guide adds IRW's intake
policy — licence, sample floor, naming, one file per scale — and the working
practice for getting a source into that format. Where the two disagree, the
public standard governs the format; raise the disagreement rather than following
either silently.*

---

## Before you start

**Verify the license first**, as stated on the source page. Ruled 2026-10-01
(superseding the 2026-09-04 "NC: ask first" rule):

- **CC0, CC BY, CC BY-SA**: proceed.
- **Non-commercial (CC BY-NC, BY-NC-SA, "non-commercial use")**: proceed. The
  restriction propagates rather than disappears: `Derived_License` records the
  NC licence, so anyone contemplating commercial reuse can identify and exclude
  the table.
- **GPL** (common for data shipped in R packages): proceed; `Derived_License`
  carries the GPL through.
- **No license at all**, an unresolvable UUID, or a "contact author" notice:
  **stop**, and email the owner for written permission (template in
  `processing_notes/Licensing.txt`). Process only once permission arrives; it is
  recorded as `Permission via Email`. Without it, link to the data rather than
  reshare it.
- **ND (no derivatives)**: **stop**. Reshaping a source into IRW's long format is
  a modification, which ND forbids. This is a hard stop with no judgment call,
  unless ben-domingue has ruled on that specific source.
- **Scraped or relabelled third-party data** (results scraped from a sports
  site or an API, broadcast video, a Kaggle re-upload of someone else's data):
  **do not host**, even under a permissive licence. The re-uploader's licence
  does not clear data they did not own; the originator's terms govern.
- **Harvard Dataverse sources**: download under Harvard Dataverse's API and
  General Terms of Use (linked in `data/README.md`), answer any dataset
  guestbook truthfully (e.g. "reformat and redistribute in the IRW under the
  dataset's licence, with citation"), and put the dataset's Dataverse citation
  (author, year, title, "[Data set]. Harvard Dataverse", DOI) in `Reference`,
  alongside the paper if one exists, per the
  [Dataverse Community Norms](https://dataverse.org/best-practices/dataverse-community-norms/).
- **A README that says the data cannot be shared**: check which file it means
  before holding. "The raw data cannot be shared due to data protection laws"
  governs a raw file that is then not in the deposit; the prepared analysis
  file the authors did deposit is covered by the deposit's licence and can be
  ingested (Ben, 2026-10-21, irw#3141).

Anything that fits none of these goes to ben-domingue. Do not process it on your
own judgment, and do not skip it silently either: say what it is and ask.

**Check for duplicates.** Search the IRW dictionary before processing to make sure the dataset is not already in the warehouse.

**Check the sample size.** The floor is 100 unique `id` values, flat — a table with fewer respondents is skipped outright, with no judgment call in between. Count unique `id`s before writing a script, not after.

The one exception is **non-human (animal) data**, which the floor does not apply to (#2220). Animal studies are small by nature, often a few subjects with many trials each, so for them the floor would measure the wrong thing. Judge them by the complexity step below instead, and check that `resp` means what a modeller will assume: in a spontaneous-alternation maze, for example, it records which arm was chosen, not whether that was correct. Tag the `sample` as Animal.

**Intensive longitudinal (ESM / EMA) tables get a lower floor: 30 unique `id`s, and a median of at least 20 responses per person per item, in the table as shipped** (ruled on #3421). Both conditions have to hold. The median is one number for the table, taken over its whole person × item grid and counting zero where a person skipped an item, so a thin item can stay in a table that clears 20 overall. With many prompts per person the per-person part of a model is well estimated, and what limits these data is the number of people as level-2 units; 30 is the usual lower bound for that in the multilevel literature. The 20-responses condition makes the exception about the design, not the source. It also keeps out thin tables inside a qualifying study, such as an end-of-day item asked once a day for 5 days. Count people from the data file, not from a catalogue's participant count. A table with 100 or more people clears the ordinary floor and needs neither condition. Everything else keeps the 100 floor, including panels with a handful of waves. `automated_finding/openesm_ingest.py` flags a record under 30 people as a stop, flags each table under the median as a per-table stop, and its generated scripts check both thresholds again on the tables they write. `irw-validate` reports a table under 100 people that has a `wave`, `timepoint` or `date` column and clears both thresholds as `sample_floor` info rather than a warning.

**Psychophysics and chronometric rotation tasks have their own floor: 50 people** (Ben, 2026-11-23 and 2026-11-25, #3686). The lower floor follows the design, not the topic: it applies when the stimulus is varied along a physical dimension the experimenter controls (contrast, orientation, rotation angle, size, numerosity, duration, illusion strength) and the item is defined by those parameter values, as in discrimination, detection and estimation tasks and chronometric mental rotation (angle x same/mirror). Such tables are judged at 50 unique `id` values instead of 100; the people are few by design and each contributes many trials. A fixed-item test of a perceptual or spatial ability (a paper-and-pencil mental rotation test whose angles are not recorded, a sensory identification test) keeps the ordinary floor of 100, whatever collection it joins. Membership of the `psychophysics` and `mental_rotation` collections is decided separately from this floor. The 3-item floor below still applies. `irw-validate`'s `sample_floor` check still warns below 100, because it cannot tell these tables from any other; the warning is expected for them.

**Lexical decision and related word-recognition tasks also have a 50-person floor** (Ben, 2026-11-27). This covers visual and auditory lexical decision, word naming, and primed or semantic decision tasks in which each trial presents one word or nonword: the people are few by design and each responds to thousands of strings, as in the British Lexicon Project (78 people, about 28,700 trials each). These tables are person-first (`id` = participant, `item` = the string shown). Taking the word as `id` applies to stimulus-norming studies only (see `rater` below), never to these tasks. As for psychophysics, the 3-item floor still applies and `irw-validate`'s `sample_floor` warning below 100 is expected.

**Count tables also have a 50-person floor, for now** (Ben, 2026-12-23, #4079). This covers tables built for the `count` collection: timed production and cancellation tasks scored as a count per item (verbal fluency, Alternate Uses fluency, a cancellation test scored by line), where the studies are often small and each person contributes many count items. Ben lowered the floor "for this initiative for now" without naming a number; 50 is taken from the two exceptions above and is his to change. The 3-item floor still applies, and `irw-validate`'s `sample_floor` warning below 100 is expected for these tables.

**Check the item count too: the floor is 3 distinct items.** Ruled 2026-10-19 by
ben-domingue ("i can live with 3 items. 2 gets extreme"), settling six deferrals
at once. A 3-item scale is thin but shippable; **2 items is not**, and 1 never
was. The count is of distinct `item` values in the table as shipped, so a
2-item block does not become shippable by being merged with an unrelated one.
Note the leads filter's `8 <= items <= 700` band is a RANKING heuristic for
choosing what to work next, not this floor — do not read it as an intake rule.

**Assess complexity.** A dataset that clears the floor but is small, opaquely labeled, and in a non-standard format may not be worth the time. Large, well-structured datasets are higher priority.

---

## The required output schema

Every IRW file is a CSV in long format with one row per person-item observation.

| Column | Required | Rules |
|--------|----------|-------|
| `id` | yes | Identifier for the focal unit being measured — typically a person, but sometimes another entity (e.g., a word in a lexical task). Integer or string. Must be unique per focal unit (not per row). |
| `item` | yes | Item identifier. String. Use original column names when they are meaningful; use `item_1`, `item_2`, … when they are not. Item names should be chosen to allow straightforward downstream matching with item text — prefer names that correspond directly to identifiers used in the source instrument or codebook (e.g., `BDI_1`, `PHQ_3`) over generic positional labels whenever such identifiers exist. |
| `resp` | yes | Response value. Must be numeric. Higher values represent a consistent directional change **within** each item, but direction may vary **across** items — do not recode reverse-scored items unless you have specific reason to. Remove imputed values. Continuous responses are acceptable (e.g. a 0–100 slider, "how well does this describe you?") — keep `resp` as a float and don't coerce to integer. Don't confuse this with an *aggregate* score summed/averaged across items; that's a composite, not a response, and doesn't belong in `resp` (see "Subscale aggregate columns" below). |
| `resp_raw` | no | The response as originally recorded, where `resp` holds a scored or recoded version of it — the letter a candidate marked (`A`–`E`), an option label, a categorical string. Use it only when `resp` genuinely loses information; don't mirror a numeric `resp` into it. **Spell it `resp_raw`, not `raw_resp`.** Both spellings are live in the corpus and this is the one to emit — see "The raw response and the nominal family" below for why the spelling is load-bearing rather than cosmetic. |
| `resp_miss` | no | Why a response is missing in the source, from a closed vocabulary. Optional, and only in tables that opt in. See "Recording why a response is missing" below. |
| `exposure_sec` | no | Count responses only: the time allowed for the item, in seconds. See "Count responses and exposure" below. |
| `exposure_n` | no | Count responses only: the number of opportunities the count is out of; `resp` cannot exceed it. See "Count responses and exposure" below. |
| `cov_*` | no | Covariates that are invariant to the focal unit (e.g., a person's gender or age). Always prefix with `cov_`. |
| `itemcov_*` | no | Covariates invariant to measurement probes (item-level attributes). Always prefix with `itemcov_`. |
| `wave` | no | Longitudinal wave indicator. Larger values indicate later collection. Use when the same focal unit appears at multiple time points. |
| `treat` | no | Treatment group assignment in experimental studies. `1` = treatment, `0` = control. |
| `cluster_id` | no | The group a focal unit is nested in — classroom, teacher, school. In a cluster-randomised design it is the unit of random assignment, so `treat` is constant within it. An identifier only: its values mean nothing beyond grouping. Never `cov_`-prefixed. |
| `block_id` | no | The level above `cluster_id` — in a randomised design, the block or stratum within which assignment was made (`treat` varies within a block, and clusters nest in blocks). An identifier only. Never `cov_`-prefixed. |
| `std_baseline`, `std_baseline_*` | no | A standardised pre-treatment score, usually the trial's baseline measure. Name the source measure in the script header. A second baseline takes a suffix: `std_baseline_math`. |
| `rt` | no | Response time. **Seconds only** — convert from milliseconds if needed. |
| `date` | no | Calendar time in seconds — either seconds elapsed since data collection start (relative) or Unix time (absolute). Do not use other time units. |
| `qmatrix1`…`qmatrixN` | no | Item classifications for cognitive diagnostic modeling (Q-matrix). One column per attribute. |
| `rater` | no | Observer identifier in scenarios where items are rated by an external observer rather than self-reported. In a stimulus-norming study (people rating words, sentences, images, sounds on judgement dimensions) the stimulus is `id`, the dimension is `item` (a single value when the study rated one dimension), the participant is `rater`, and one table holds the study; the rater is never placed on `item`. |
| `item_family` | no | Groups items that may violate local independence — testlets, clones, or clusters of similar items. |
| `trial_*` | no | Trial-level details in repeated-trial designs: the trial index (`trial_number`), block, list, and so on. `item` still identifies the probe — it is always authoritative, never a placeholder with the probe moved into `trial_` columns. A `trial_` index is what tells repeated responses by one `id` to one `item` apart. |

Column order in the output file: `id`, `item`, `resp`, `resp_raw` if present, then optional response-level columns (`wave`, `treat`, `rt`, `date`), then design columns (`cluster_id`, `block_id`, `std_baseline*`), then `cov_*` and `itemcov_*` columns, then `qmatrix*`, `rater`, and `item_family` if present.

**Common mistake:** When melting with `id_vars=["id"] + cov_cols`, pandas places covariates immediately after `id` in the output — before `item` and `resp`. Always reorder explicitly after melting:
```python
out_cols = ["id", "item", "resp"] + [c for c in long.columns if c in ("wave","treat","rt","date")] + cov_cols
long = long[out_cols]
```

---

## One file per scale

Each measurement instrument (or subscale treated as a distinct construct) becomes a **separate CSV file**. If a raw file contains a depression scale and an anxiety scale, produce two output files. Do not mix items from different scales in the same file.

---

## File naming

Output files follow the pattern `authorname_year_construct.csv`, all lowercase, underscores for spaces. Examples:

```
che_2026_social_support.csv
ren_2019_ypic.csv
senosy_2025_anxiety_state.csv
```

Use the first author's last name, publication year, and a short construct label. For multi-scale papers, append the scale name or abbreviation.

**Table names must be 40 characters or fewer** (excluding `.csv`). If the natural name exceeds 40 characters, shorten the construct label — use standard abbreviations (e.g., `pos` for Perceived Organizational Support, `gad7` for GAD-7) or truncate. Never shorten the author name or year.

*Exception, ruled 2026-09-03: names already published over the cap are
grandfathered.* 130 live tables predate this rule, the longest at 65
characters. The cap governs a table **entering** the corpus; a table already in
it under a longer name may be re-uploaded to repair something else, and
`red_up` demotes the error to a warning in that case only. Renaming one is a
separate decision, because the name is joined on by the metadata, tags and
biblio tables and may be held by anyone who has used the corpus.

---

## Output location

Finalized output files go to:
```
automated_finding/irw_output/
```
(There is no `queue/` or `cleaned/` subdirectory — that intermediate stage was eliminated. Everything in `irw_output/` is upload-ready.)

---

## Step-by-step processing

### 1. Load the raw data

Accept any tabular format — the list below is illustrative, not exhaustive. Detect the format from the file extension and use the appropriate reader:

| Format | Extension(s) | Reader |
|--------|-------------|--------|
| CSV / TSV | `.csv`, `.tsv` | `pd.read_csv` |
| Excel | `.xlsx`, `.xls` | `pd.read_excel` |
| SPSS | `.sav`, `.zsav` | `pd.read_spss` or `pyreadstat.read_sav` |
| Stata | `.dta` | `pd.read_stata` |
| SAS | `.sas7bdat`, `.xpt` | `pd.read_sas` |
| R data | `.RData`, `.rds`, `.rda` | `pyreadr.read_r` |

For SPSS files, value labels embedded in the file (e.g., `1 = "Strongly disagree"`) are often useful for identifying covariate values — inspect them with `pyreadstat` metadata when available. Use numeric codes as the `resp` values; do not replace codes with label strings.

For Excel files with multiple sheets, inspect the sheet names and load the one containing response data (usually the first, or a sheet named "Data").

If the first row appears to be a label row rather than column headers (e.g., if cell A1 cannot be coerced to a number and looks like question text), skip it and use the second row as the header.

### 2. Identify and set the person ID column

Look for a column named `ID`, `id`, `SubjectID`, `participant`, `Participants ID`, `no`, or similar. Rename it to `id`. Coerce to numeric where possible; drop rows where `id` is NaN.

Before trusting this column as unique, verify it: `df["id"].nunique() == len(df)`. A same-named column that looks like an identifier (e.g. a source `randomid`) can still have far fewer unique values than rows. This matters most when the id is later used to merge item-slices with a covariate-slice — merging on a non-unique key produces a silent cartesian product (rows multiply, no error), not a crash, so it's easy to ship without noticing. If the check fails, use the row index instead (see below), not the non-unique column.

If no person ID column exists, create one from the row index:
```python
df = df.reset_index(drop=True)
df.insert(0, "id", df.index + 1)
```

If existing IDs are non-numeric strings (e.g., `"1b"`, `"2b"`), use the row index instead.

### 3. Identify covariates

Columns that describe the person (age, gender, education, region, group, etc.) are covariates. Rename them with the `cov_` prefix and lowercase:
```python
cov_rename = {"Age": "cov_age", "Gender": "cov_gender", "Education": "cov_education"}
df = df.rename(columns=cov_rename)
```

Keep covariate columns aside; they will be carried through `melt` as `id_vars`.

When a covariate ships as the source's numeric codes, their meaning (1 = hombre)
reaches the table page's Codebook through `metadata/covariate_labels/`, which
re-runs scripts that read SPSS or Stata files to harvest the source's value
labels. A script that reads such a file and writes `cov_*` columns should be
harvested before its PR merges; the `contract` CI job warns when it has not been
(`metadata/check_label_harvest.py`). Renaming a source column straight into a
standard name (`cluster_id = teacher_name`) is what lets the Codebook say where
a column came from; a column built indirectly shows no source. See `ARCHITECTURE.md` §4, "The table-page Codebook".

**Never publish a covariate at finer granularity than its source.**

A covariate is a copy, not a derivation. Rename the source's column and carry its
values through; do not compute a finer value than the deposit published. Deriving
an exact age from a date of birth the deposit gave only as a year, keeping a
per-person timestamp the source reported as a wave, or splitting a region into a
postcode are all ways a table can disclose more than the data it came from -- and
IRW, unlike the depositor, made that choice. Coarsening below the source is always
permitted and sometimes right; going finer is not.

Where the source itself publishes a direct identifier, exclude the column rather
than reformat it. `data/developmental_delay_anunciacao_2026.py` is the worked
example: the deposit carries initials, postcode and two dates of birth, and the
script keeps only age in whole months.

This bounds what IRW is responsible for. The corpus republishes demographics its
sources already published, under their licences, and does not de-identify beyond
what the source did. Where IRW's own processing would add exposure, it coarsens --
`friedman_2018_risks_*` publish a three-digit ZIP prefix rather than the deposit's
full five-digit code (#3219). Demographic breadth on its own is not a reason to
thin a table: measured across the 2,942 core tables carrying three or more
quasi-identifiers, the median table leaves 18.9% of its respondents unique on
them, and that is overwhelmingly a small-sample artefact -- 41.2% under 100
respondents against 0.3% above 10,000 (#3232).

That quantity is published rather than asserted: every core table carries
`k1_prop` and `n_quasi_identifiers` in `metadata.csv`, recomputed on every
pipeline run from the quasi-identifiers the table actually publishes, with the
per-table detail in `metadata/k1_by_table.csv` (`metadata/20_k1.py`, #3273). It
is a necessary condition for re-identification and not re-identification, and it
gates nothing -- the rule above is the rule. It is there so that a reader of
this paragraph, and a user choosing a table, can check the claim on the table in
front of them instead of taking the corpus median on trust.

### 4. Identify item columns

Item columns are the ones that contain actual responses to questionnaire items. Exclude:
- The `id` column
- All `cov_*` columns
- Aggregate/subscale sum columns (e.g., columns whose names end in `_total`, `_sum`, or contain `_TT`, `_FAMIL`, `_FRIEN`; or columns with suspiciously large values inconsistent with the item scale)
- Open-text columns (free-response strings)
- Timestamps, metadata columns

When a file contains multiple scales, identify each by column prefix or naming convention (e.g., `SS01`–`SS08` for Social Support, `EI01`–`EI16` for Emotional Intelligence). Use regex patterns or prefix matching to separate them.

### 5. Pivot to long format

```python
long = df.melt(
    id_vars=["id"] + cov_cols,
    value_vars=item_cols,
    var_name="item",
    value_name="resp"
)
```

### 6. Clean responses

```python
long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
long = long.dropna(subset=["resp"]).reset_index(drop=True)
```

**Filter sentinel/missing-value codes.** Many datasets use sentinel values (999, 99, 9) to indicate missingness. If you know the valid response range (e.g., 1–4), filter:
```python
long = long[(long["resp"] >= 1) & (long["resp"] <= valid_max)]
```

**A sentinel can hide inside the valid range, and `dropna()` will not catch it.** Check the codebook (variable-description file, OSF wiki, or paper) for every response scale before trusting raw codes as `resp`. A source column can be pure `int64` with zero `NaN`s and still be wrong: a category like "don't know" / "not applicable" / "refused" is a non-response, not a step on the ordinal scale, even though it's stored as an in-range integer — e.g. a 3-item financial-literacy quiz coded `0=incorrect, 1=correct, 2=don't know`; `2` is not "more correct" than `1`. Identify these values from the codebook and filter out those specific item-responses (don't recode them to 0 and don't drop the person entirely) before the file is considered ordinal and upload-ready.

**Exception: omitted vs. not reached in achievement tests (IEA and similar).** When the source documents *separate* codes for an item the respondent saw and skipped ("omitted") and an item they never reached (e.g. TIMSS/PIRLS 9/99 omitted, 6/96 not reached), keep the distinction: score **omitted as `resp = 0`** and keep the source's code in `resp_raw`; **drop not-reached rows** (the item was never administered to that person). This is how the IEA scores items for calibration. Apply it only where the source documents both codes; a generic missing code, or a source that pools the two, follows the default above (filter it out). Decided in irw#2513 (2026-09-28); see C4 in the site standard. A table that carries `resp_miss` keeps its not-reached rows instead, with `resp` empty and `resp_miss = not_reached` (see "Recording why a response is missing" below).

**Parse text-coded responses.** Some datasets store responses as strings like `"3 - Sometimes"` or `"Strongly agree (5)"`. Extract the leading integer:
```python
long["resp"] = long["resp"].str.extract(r"(\d+)").astype(float)
```

### 7. Enforce column order and save

```python
out_cols = ["id", "item", "resp"] + cov_cols  # add wave/treat/rt/date if present
long = long[out_cols]
long.to_csv(path, index=False)
```

**CSV only — do not also write a `.RData` file.** This applies to every
script in `data/` (ruled 2026-10-03; it used to apply only to the
`automated_finding` pipeline): Redivis upload only ever consumes the `.csv`,
so a parallel `save()` or `pyreadr.write_rdata(...)` call is dead weight —
skip it entirely rather than wrapping it in a try/except. Existing scripts
that also write `.RData` need not be edited.

Print a summary line for each file:
```python
print(f"{out_name}: rows={len(long)} ids={long['id'].nunique()} "
      f"items={long['item'].nunique()} resp={long['resp'].min():.0f}-{long['resp'].max():.0f}")
```

---

## Script structure

Write a standalone Python script named after the output dataset(s). Include a comment block at the top with the source URL and DOI. Define `OUT_DIR` relative to the script's location so the script works from any working directory:

```python
#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/XXXXXXX
# DOI: 10.XXXX/...

import os
import pandas as pd

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "automated_finding", "irw_output")

def convert():
    # ... processing logic ...
    pass

if __name__ == "__main__":
    convert()
```

Use `{"User-Agent": "IRW-Finder/1.0 (ben.domingue@gmail.com)"}` as the request header when fetching from remote APIs.

---

## Common edge cases and how to handle them

### Multiple scales in one file
Define a `SCALES` dict mapping output name → item column list (or regex pattern). Loop over it, melt, and write one file per entry. See `che_2026_social_support.py` for a pattern using `re.compile` prefix matching, and `ren_2019_psychopathy_children.py` for a `(prefix, valid_max, out_name)` tuple approach.

### The same instrument administered to multiple sub-studies/samples in one paper
Some papers report several independently-recruited samples (Study 1, Study 2, Study 3, ...) in separate supplementary files, and reuse the same instrument across two or more of them. Default to one file per study, but merge into a single combined file when both of the following hold:
- **Confirmed identical administration.** Check the paper's Methods text explicitly — don't infer this from matching item counts or column-name patterns alone. Column names can coincidentally match (or superficially differ, e.g. `GCBS1` vs `GCBS01`) without the underlying items being the same, and two studies can also use genuinely different versions of a same-named instrument. Look for language like "identical to those used in Study N" or "the same 15-item version ... employed in Study 2 (the two additional items ... were not included)" — the latter also tells you exactly which items correspond when counts differ (e.g. Study 2's items 1-15 out of 17 map onto Study 3's 15). If the text doesn't confirm it, or item counts/scale ranges differ with no explanation, keep the studies as separate files rather than guessing at a correspondence.
- **`id` values can be made distinct across the merged samples.** Studies are independently recruited, so their `id` columns almost always overlap numerically even though they don't refer to the same people. Offset each study's `id` by a per-study constant safely larger than any study's max `id` (e.g. `id + 100000 * study_number`) before concatenating — never concatenate raw `id`s from different samples without doing this, since it silently creates false id collisions across unrelated respondents.

When a source item exists in one study but not the other (e.g. two bonus items only asked in the larger sample), don't discard it — write it as its own small file rather than folding it into the merged one, since it wasn't measured in the other sample(s).

### No meaningful item labels
When source column names are opaque (`V1`, `Q3`, column indices), assign generic labels:
```python
item_names = [f"item_{i:02d}" for i in range(1, n_items + 1)]
```
Map source columns to these names before melting. When generic labels are necessary, preserve the mapping from original column name to assigned label in a comment or a separate lookup so that item text can be matched later if it becomes available.

### Non-Latin item text in column names
If column names are in a non-English language, create a mapping to `item_1`, `item_2`, … and optionally attach `item_text` and `item_text_translated` columns in the output for documentation purposes (see `bakumenko_2023_adyghe_values.py`).

### Subscale aggregate columns
Aggregate columns often share a prefix with item columns but have a suffix like `_total`, `_TT`, `_FAMIL`, `_001`, `_002`. Exclude them explicitly by checking for these suffixes before building the item column list.

### Counts and measured quantities
Ruled by ben-domingue on #1700 (2026-10-01). **A self-reported count is a response**: how many drinks, binge episodes, close friends, times played sport. Keep it as an item, with a data note when it sits beside ratings. **A measure of time, length or mass is not a response**, even when self-reported: minutes per day, hh:mm durations, amounts consumed. Take those columns out of the items and keep the rest of the table; a person-level one that is useful (hours of work missed, say) may ship as a `cov_*` column. When this changes a live table, add `metadata/data_notes.csv` and `metadata/table_changes.csv` rows. The `continuous_response` collection (`collections/registry.csv`) holds tables that are mainly (at least half their items) judgements on a continuum, bounded or not; scored or graded values (partial credit, essay marks) are not members, and neither are counts or measured quantities.

### Verifying a continuous-looking column is actually a raw response
Not every column with plausible, in-range-looking values is a raw single-observation response — some are already a mean/contrast/index computed across several trials or items, which is a composite (see "Subscale aggregate columns" above), not a `resp`. This is easy to miss when the composite happens to fall in a plausible range, or when its non-integer look is (wrongly) taken as evidence it's a legitimate continuous rating rather than checked. Before accepting a continuous or oddly-fractional column as `resp`:
- Check the paper's Methods/description of the instrument for what a single raw observation actually is (e.g. "subjects rated each image on a 5-point scale") and how many raw trials/items feed into the value you're looking at.
- Values that fall outside the raw scale's stated bounds (e.g. negative values from a 1–5 scale) are a strong signal the column is already transformed — don't rationalize an out-of-range value as "continuous data, so it's fine."
- A genuine per-observation ratio (e.g. proportion of K repeated trials rated a certain way) should reduce to a small set of exact fractions with a consistent denominator (`k/K` for fixed `K`) — check this arithmetically before trusting it; an inconsistent, non-repeating set of fractions across rows points to a computed index instead.
- A prior instance in this pipeline (`stenson_2021_sleep_emotion`, PLOS ONE batch 6, 2026-07-28) shipped a mean/contrast score across ~15 trials as if it were a raw per-trial rating; it was caught after the fact and retracted. Do this check before saving the file, not after.

### Checking for imputed values
`resp` must have imputed values removed — but a non-integer value on an otherwise-integer scale (see "Data entry errors at known values" below) only catches *some* imputation methods (mean/regression imputation). Mode imputation, last-observation-carried-forward, and hot-deck imputation all produce values indistinguishable from genuine responses by inspecting `resp` alone, so the numeric check is not sufficient on its own:
- When the source paper's text is available (e.g. already fetched for a PLOS article's Data Availability/Methods sections), search it for imputation-related language before finalizing the file: "imput" (catches "imputed"/"imputation"), "missing data", "MICE", "multiple imputation", "expectation-maximization", "mean substitution", "last observation carried forward"/"LOCF", "hot-deck". Finding "listwise deletion" or "complete case" is a good sign — it means missing data were dropped, not filled in.
- If the paper describes imputing missing values for the *analysis* sample, don't assume the shared raw file predates that step — check whether the file/codebook distinguishes a raw vs. an imputed/analysis version, or flag the dataset for human review if it's ambiguous which one was shared.
- This is a text-search check, not a purely numeric one — apply it regardless of whether `resp` looks like clean integers, since imputation can produce values that are individually indistinguishable from real ones.

### Response time data
Convert to seconds if the source is in milliseconds:
```python
rt = rt_ms / 1000
```
Include as an `rt` column in the output. Do not include it in the `item`/`resp` melt — it is a response-level attribute alongside `resp`.

### Longitudinal / repeated-measures data
When the same focal unit appears at multiple time points, include a `wave` column (integer, with larger values indicating later collection). This is always its own column named `wave` — **never** a `cov_`-prefixed one (e.g. not `cov_wave`), even though it looks like a covariate. If calendar timestamps are available, store them as `date` in seconds — either relative (seconds since data collection began) or Unix absolute time; do not use milliseconds, minutes, or other units. Duplicate `id`+`item` pairs are valid when a `wave` column is present.

### Experimental / RCT treatment data
Include a `treat` column with values `1` (treatment) and `0` (control). This applies to any experimental design, not only RCTs. Do **not** encode this as a `cov_group` covariate — it belongs in `treat` so downstream tools can identify it. Map whatever coding the source uses (e.g., 1/2) to the standard 0/1 encoding:
```python
df["treat"] = (df["original_group_col"] == treatment_value).astype(int)
df = df.drop(columns=["original_group_col"])
```

When the design nests people in groups, carry the grouping as `cluster_id` (the group people sit in; the unit randomised in a cluster-randomised trial) and `block_id` (the stratum or block clusters were randomised within), and a standardised pre-treatment score as `std_baseline`. These are design columns, not covariates — don't prefix them with `cov_`. Say in the script header what each one is in this study (e.g. `cluster_id` = teacher, `block_id` = school), because that is the only place a user can find it.

### Missing person ID — use row index
```python
df = df.reset_index(drop=True)
df.insert(0, "id", df.index + 1)
```

### Text IDs that cannot be made numeric
If IDs are strings like `"sub-01"` that identify distinct people, keep them as strings. Do not force numeric conversion if it would destroy the identifier.

### PII columns

**Tiering, ruled 2026-10-20 (ben-domingue).** A real name or an email address
in a source file disqualifies the whole candidate — don't scrub and ship. A
postal code, ZIP, or similar geographic/administrative code does not: drop the
column and ship the rest of the table. The processing pipelines carry the
worked examples; see `automated_finding/.claude/skills/irw-automated-finding/SKILL.md`.

Some raw files include real names, email addresses, IP addresses, GPS coordinates, dates of birth, or national ID-card numbers (not to be confused with an anonymous study-assigned participant ID). Drop these columns entirely — do not carry them into `cov_*`, do not use them as `id`, and never print/materialize their values while inspecting the file (check `.notna().sum()` counts instead of viewing actual values). If a source ID-card or similar column is the only candidate for `id`, treat it the same as any other unusable ID (see "Missing person ID" above) — use row index instead, not the PII column.

### Data entry errors at known values
If a single out-of-range value is clearly a data entry error (e.g., a single `0` in a scale scored 1–7), set it to NaN and drop:
```python
long.loc[long["resp"] == 0, "resp"] = float("nan")
long = long.dropna(subset=["resp"]).reset_index(drop=True)
```

**How to tell a data-entry error from a real scale point you didn't expect:** check the value's distribution *across every item in the scale*, not just its presence in the overall range. A genuine response category recurs proportionally across most or all items (e.g. a 6th point on a 1–6 scale showing up a dozen-ish times on every item). A data-entry error is typically isolated — it appears on only one item, or only a handful of times total against hundreds of legitimate responses, or both. Concretely:
```python
for item in item_cols:
    print(item, long.loc[long["item"] == item, "resp"].value_counts().sort_index())
```
If a value shows up on essentially one item and nowhere else in the scale, it's an error — drop it, don't keep it as if it were a valid response. This applies even when a value would be perfectly plausible as a real anchor (e.g. `0` on a scale otherwise coded 1–5, or a scale's own nominal top category) — plausibility alone isn't confirmation; cross-item consistency is. Do this check per scale before finalizing `resp`, not just once on the merged min/max.

### Excel files with header rows above the column names
Some spreadsheets have banner rows or merged cells above the actual column headers. Use `header=None` when reading, then slice:
```python
raw = pd.read_excel(src, header=None)
data = raw.iloc[2:].reset_index(drop=True)  # skip rows 0 and 1
```

### Item-level covariates (`itemcov_*`)
When the source data includes attributes of the items themselves (e.g., item difficulty category, domain, modality) rather than attributes of the person, prefix those columns with `itemcov_` rather than `cov_`. They should still be consistent within each item across all rows for that item.

### The raw response (`resp_raw`) and the nominal family

`resp_raw` is not a private convenience column. It is the warehouse-side name for
exactly the content the **nominal family** publishes as `text`, and the scripts in
`data/nominal/` are a rename and nothing more:

```r
df$text <- df$resp_raw
df$resp_raw <- NULL
```

The nominal family (Redivis dataset `irw_nominal`) is where the *unscored* response is
the object of interest rather than a footnote to it — which option was chosen, not
whether it was right. `resp` is retained alongside `text` as the score, so a nominal
table is the same observation seen from the other side.

That is why the spelling matters mechanically and not just for tidiness. Each nominal
wrapper hardcodes one spelling, so a warehouse table that emits the other is simply
unreadable by it until someone edits the wrapper. Today the split runs straight through
`data/nominal/`: `enem.R`, `borges_brazil.R` and `himmelstein.R` read `resp_raw`, while
`much_tte_2025.R` and `wilmer.R` read `raw_resp`. Emitting `resp_raw` means a table can
be lifted into the nominal family without a bespoke wrapper.

Two consequences for a converter:

- **If the raw response is worth keeping at all, name it `resp_raw`.** A table that gets
  this right is nominal-ready; one that spells it `raw_resp` is not.
- **Don't put the raw response in `resp`.** `resp` must stay numeric (see above). A
  lettered or labelled response belongs in `resp_raw` with the score in `resp`, not
  forced into `resp` as a factor level.

Known exceptions, being converted rather than blessed: seven published tables carry
`raw_resp` — `fullscaleiq_memory`, `fullscaleiq_mentalrotation`, `fullscaleiq_vocab`,
`much_tte_2025_concentrationtask`, `much_tte_2025_matrixreasoning`,
`wilmer-mrmet-normative-data-set-2022`, `wilmer-rmet-normative-data-set-2022`. Downstream
readers that must cope with both (e.g. the item-text validator) accept either spelling;
that tolerance is there for these seven, not as licence to add an eighth.

### Recording why a response is missing (`resp_miss`)

By default a missing response leaves no trace: sentinel codes are filtered out and the row is dropped or left with an empty `resp`. That is right for most users, but it erases what people who study missingness need. A table can opt in to keeping it. Keep the row with `resp` empty (a true null, never the string `NA`), and add a `resp_miss` column that says why the response is missing. Opt in only when the source documents *distinct* missing codes. A source with one generic missing code teaches nothing, so it keeps the default. Started as a pilot on `timss_tam` and `spain_2013_services_functioning` (2026-12-14). Tables that opt in form the `missingness` collection.

`resp_miss` takes exactly these values:

| Value | Meaning |
|---|---|
| `omitted` | Achievement test: the item was presented and the student skipped it (IEA codes 9/99). |
| `not_reached` | Achievement test: the student never got to the item, usually at the end of a timed block (IEA 6/96). |
| `dont_know` | Survey: the respondent was asked and said they don't know (CIS N.S., "no sabe"). |
| `no_answer` | Survey: the respondent was asked and declined or gave no answer (CIS N.C., "no contesta"; refusals). |
| `not_applicable` | Asked of nobody in this person's situation: routed past by a filter question (CIS 0 "No procede"). Also a volunteered "I have never done this", where the source recodes it to missing. |
| `missing` | Missing in the source with no reason given, in a table whose other missing rows do have one. Also a volunteered answer that the source recodes to missing (see below). |

The rules:

- `resp_miss` is empty on every row with an observed response, with one exception. Under the IEA rule above, an omitted item is scored `resp = 0`, so `resp_miss = omitted` sits on a scored row. `resp_raw` keeps the source code there too. Every other value goes with an empty `resp`.
- A row that is absent still means the item was never part of this person's form (booklet and matrix designs). `resp_miss` describes only rows that are present. Don't add rows for items a design never gave someone.
- Map each source code to a value from its codebook, per item. Never infer the reason from where an item sits.
- **Volunteered answers that the source recodes to missing** (ruled 2026-12-22, irw#3564). Some CIS processing files set to missing an answer the interviewer did not read out, labelled "(NO LEER)": "Depende", a volunteered middle of the scale, "I have never done this". They stay missing, as the source has them. In a table that opts in, each is a row with `resp` empty: `not_applicable` for a "never done this" answer, `missing` for the others. Map each label by name after reading it (`tools/repairs/spain_cis_resp_miss.py` lists them), never by pattern. This does not touch a volunteered answer that the source keeps as a response (the code-3 rule in `data/README.md`).
- Need a value this list doesn't have? Raise it with the maintainer rather than inventing one. `irw-validate` fails a table that has any other value.
- A user who drops rows with empty `resp` gets the same table the default rules give, so opting in changes nothing for anyone who doesn't use the column.

### Count responses and exposure (`exposure_sec`, `exposure_n`)

Some items are scored as a count of things the person produced, read or did: words named in a fluency task, ideas given for an Alternate Uses object, words recalled from a list, errors made reading a passage. These are responses ("Counts and measured quantities" above) and fit the core schema as they are: `resp` is the count, a non-negative integer. This is the data that Rasch Poisson, Conway-Maxwell-Poisson and quasi-Poisson item response models are written for (irw#4079).

A count means little without its exposure: how long the person had, or how many opportunities there were. Eighteen animals named in 60 seconds and in 120 seconds are different performances, and five errors in a 50-word passage are worse than five in 200 words. Count models use the exposure as an offset, and anyone pooling count tables needs it to compare items across studies. Two optional columns carry it:

| Column | Meaning | Example |
|---|---|---|
| `exposure_sec` | Time allowed for the item, in seconds. | `60` for a one-minute fluency task. |
| `exposure_n` | Number of opportunities the count is out of. `resp` cannot exceed it. | `15` for one trial of a 15-word recall list; the passage length for a count of reading errors. |

The rules:

- A table carries whichever applies, or both (words read correctly from a 200-word passage in 60 seconds). A table with `exposure_n` is a bounded count; one with only `exposure_sec` is unbounded.
- The value belongs to the row, so it can differ by item or by person within a table. Write it on every row it applies to, even when it is the same for the whole table: a constant is what lets two tables be compared.
- Take the value from the source or its paper, and say which in the script header. Leave the cell empty where neither states it. Never fill in a time limit because it is the usual one for the instrument.
- Both are positive numbers, and in a table that carries either one `resp` is a non-negative integer. `irw-validate` fails a table that breaks these, or in which a `resp` exceeds its `exposure_n`.
- These columns are for counts. Don't add them to accuracy, rating or response-time tables: `rt` is the time a person took, `exposure_sec` the time they were given.

Tables that carry either column will form the `count` collection.

### Conjoint experiments go to their own family

A conjoint experiment (respondents choose between or rate profiles whose attributes are
randomly assigned: hypothetical candidates, immigrants, vaccines, policies) is **not**
converted to this schema. Every profile is a fresh random bundle, so there is no fixed
probe to call `item`; forcing one in produces tables that pass this validator and mean
nothing. These go to the conjoint family (`irw_conjoint`) in their own layout, one row
per respondent × task × profile with `choice`/`rating` and `attr_*` columns, described
in `data/conjoint/README.md` and checked with `python3 -m irw_validate.conjoint`.
Scripts live in `data/conjoint/`.

### Q-matrix / cognitive diagnostic data
If the dataset includes item-by-attribute classifications for cognitive diagnostic modeling, encode them as separate columns named `qmatrix1`, `qmatrix2`, … (one column per attribute). These are item-level columns, not response-level.

### Rater data
When items are scored by an external observer (rather than self-reported), include a `rater` column identifying the observer. This is distinct from `id` (the focal unit being measured). Stimulus-norming studies follow the same shape: `id` = the stimulus being characterised, `item` = the judgement dimension (a single value when the study rated only one), `rater` = the participant, one table per study even when the dimensions use different scales (irw#1443, irw#2983). The rater is never placed on `item`.

### Item families (local independence violations)
If items are organized into testlets, clones, or clusters that may violate local independence, include an `item_family` column grouping them. Use a consistent label (string or integer) for items within the same family.

### Process data and trials
Some experimental datasets capture fine-grained behavioral traces (e.g., clickstreams, response sequences within a single item, eye-tracking events). The standard row structure — one row per person-item observation — does not accommodate these directly. Flag such datasets for human review rather than attempting to force them into the standard schema.

### Detecting the right file when multiple files exist on a landing page
For Figshare, Dataverse, OSF, and Zenodo, iterate over the file list returned by the repository API and select the file matching any supported tabular format (`.csv`, `.xlsx`, `.sav`, `.dta`, `.sas7bdat`, `.RData`, etc.). Prefer the main data file over codebooks, README files, or supplement tables. When multiple data files exist, flag this for human review rather than guessing.

---

## What to verify before saving

1. **`id` column** — unique per person (no NaN, no accidental item-level IDs). Confirm with `nunique() == len(df)` on the pre-merge frame, not just an eyeball check — a non-unique id used in a merge/join silently multiplies rows instead of erroring.
2. **No PII** — no real names, emails, IP/GPS, birthdates, or national ID numbers in `id` or any `cov_*` column.
3. **`item` column** — no covariate columns accidentally melted in as items (check for names like `Age`, `Gender`, `Sex`, `Education`).
4. **`resp` range** — matches the documented scale (e.g., 1–4 for a Likert scale). Unexpected values (0s, 99s, 999s) indicate unfiltered sentinels. Check the per-item distribution (`value_counts()` grouped by item), not just the merged min/max — a value isolated to one item, or appearing only a handful of times against hundreds of legitimate responses, is a data-entry error even if it would otherwise be a plausible scale point (see "Data entry errors at known values" above). **A distribution-shape check alone is not sufficient** — a missingness/non-response code can be common and smoothly distributed (e.g. a "don't know"/"not applicable" category baked into every item at a similar rate) and will pass a rarity/isolation check while still not being a real response. Positively confirm the meaning of 0, the scale's stated minimum, and any other frequently-recurring value against the paper's own description of the scale — quote or cite the specific text — before shipping it as `resp`. Silence in the paper is not confirmation: if the paper doesn't say what a recurring value means and it isn't self-evidently an ordinary scale point (e.g. plain `1`–`5` with no unlabeled extra category), treat it as unconfirmed and flag for human review rather than shipping it. See "Filter sentinel/missing-value codes" (Step 6) for the canonical in-range-sentinel example.
5. **`resp` is numeric** — no string values remaining.
6. **One scale per file** — if item names suggest two instruments, split the file.
7. **`resp` direction within items** — within each item, higher values must represent a consistent directional change (the scale cannot reverse mid-item). However, direction is allowed to vary across items, so reverse-scored items do not need to be recoded. What matters is that imputed values are removed and no sentinel codes remain.
8. **No aggregate/subscale totals in the item list** — check that `n_items` in your summary line is plausible for the instrument.
9. **`rt` in seconds** — if response times are included, verify the scale (values in the thousands likely indicate milliseconds).
10. **No imputed values** — a non-integer value on an otherwise-integer/stated-discrete scale is a real signal and must be acted on, not just noted: if the paper describes an integer/discrete response scale and any `resp` values fall between the documented steps, either explain the discrepancy from the paper's text (e.g. a documented half-point rating option) or drop those specific values — don't ship them because they're rare or because "the paper doesn't mention imputation." Absence of imputation language in the paper is not proof the raw file is imputation-free (see "Checking for imputed values" above) — it only rules out *disclosed* imputation. When the source paper's text is available, search it for imputation language ("imput", "missing data", "MICE", "multiple imputation", "mean substitution", "LOCF", "hot-deck") before finalizing, but treat this as one check among several, not a clearance. Do this regardless of whether `resp` already looks clean, since some imputation methods produce values indistinguishable from real ones.
11. **Run the validator** — `irw-validate path/to/table.csv` (install with `pip install irw-validate`; `python3 -m irw_validate.cli` from a checkout). Exit code `1` means something blocks upload; `red_up` runs the same `upload` profile on every Redivis upload, so a table that fails here will be refused there. Its warnings are heuristics — read them, but a documented reason can justify one.

---

## Summary of the pipeline

```
raw file → load → identify id / covariates / items
         → (split by scale) → melt to long
         → clean resp (numeric, drop NaN, filter sentinels)
         → enforce column order
         → save to automated_finding/irw_output/<name>.csv
         → print summary line
```
