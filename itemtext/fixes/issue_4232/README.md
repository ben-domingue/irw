# irw#4232: answer labels that did not match the numbers (43 tables)

Same defect as `gilbert_meta_10` in irw#3861: the label printed for a code is not what the code means in the data. A reader, or a model scored against the table, takes those answers backwards. `resp` is not touched anywhere.

41 tables are corrected in the item text (295 items, 1,525,572 answers). Two get a data note only, because their labels are right for part of the rows.

| what was wrong | tables |
|---|---|
| Values were reversed before they reached the table, labels were not | 26 |
| A label sits on the wrong code, mostly because the values were recoded and the labels kept the old codes | 6 |
| Labels in the wrong order | 4 |
| Wording on the wrong items (`ecps_sahm_2024_vaccine`, `eeedprm_bulut_2021`, `mpsycho_lakes`) | 3 |
| Label says more than the code (0 = "disagree" where 0 is any answer but "strongly agree") | 3 |
| Labels of another form (`gilbert_meta_42`: the PHQ-9 options on a question asked in days) | 1 |

Each table is counted once. `eeedprm_bulut_2021` and `gilbert_meta_53` also have reversed values.

## Files

- `fixes.csv`: one row per table with the draft it belongs to, the items, the problem, where it started, what settles it, and the source. `where_it_started` is `deposit` (the deposit's own file has the wrong label), `item text` (the deposit stores reversed values and our item text has the labels of the printed form), `archive` (our import script, or our reading of the paper) or `unclear`.
- `build_4232.py OUT_DIR`: reads the published copies over the public API (versions pinned, no token, standard library only) and writes the 41 corrected `<table>__items.csv` for upload. `changes.csv` lists every changed cell and every row added or dropped. The script stops if any other cell changes or a label gets lost.
- `verify_4232.py OUT_DIR`: compares the result with the published answers (`verify_output.txt`). **VERDICT: PASS** on 2026-12-29. Every code people used has a row, and no answer to a corrected item lies outside its labels. In 28 scales the items can be compared with each other: the average correlation, read with the labels, goes from .07 to .33 (median). It rises in 25 and cannot change in the other three, where every item was turned.
- `keys.csv`: which way each item of those 28 scales points when its wording is read together with its label.

The corrected CSVs are not kept here.

## How the tables were found

A language model (claude-haiku-5-5, on some tables also claude-sonnet-5-6) read each item with its answer labels and said which way a high code points. That was compared with how the answers to the item go with the rest of the table, for 2,577 tables that have wording and answers. This is only the pointer. A table is listed here because its source settled it.

- 136 flagged tables were opened in their sources. 34 are wrong, 5 stay unclear, and the rest are fine or cannot be decided.
- 37 ordinary tables went through the same check, mixed in without saying which was which. None is wrong.
- Import scripts that reverse something, sister tables of the same script, and answers outside the labels gave 9 more.
- The strict form of the flag marks 89 tables (3.5%). 79 of them were opened and 25 are wrong.

## How each table was settled

| what settles it | tables |
|---|---|
| A total or scale score in the deposit equals the plain mean or sum of the stored items, and does not if the items are turned | 13 |
| The paper's own means, alphas or percentages come out of the stored values, or its appendix defines the code | 11 |
| Our import script reverses or recodes the item | 9 |
| The raw file joined to the stored file, or the labels in the authors' own data file | 6 |
| The answers and the printed form (no file or total decides) | 4 |

The last group is the softest: `amarilla_2020_sf12`, `gilbert_meta_37`, `mpsycho_lakes`, `mpsycho_youthdep`.

## What was not checked

- Harvard Dataverse refused downloads on 29 December. The `gilbert_meta` tables, except `gilbert_meta_24`, rest on the scripts and the papers, not on the raw files.
- 13 of the 41 tables have no scale for the correlation test. They rest on the source named in `fixes.csv`.
- The model read tables with at least 100 people, 3 to 160 items with labels, and up to 600,000 rows. Another 308 published item texts have answer labels, and nobody has checked their direction. For 223 of them the answers were only compared with the range of the labels: one, `dejesus_2017_lequesne`, has 10 answers above its last label. 71 were too large to read over the API (48 are ENEM), and 14 are not in the table list. `mexico_2023_quality_water` came from this group, through its sister tables.
- In `assessment_time_fournier_2025_pmpuq` and `os_tbmwtfs_schubert_2023_ipip` the `instructions` quote the key of the printed form. It stays as a quote, but it does not apply to the 8 and 24 reversed items.
- `gilbert_meta_22` looks the same (the positively worded savings items), but its deposit could not be opened. It is not in this list.

## One decision

In ten tables the reversal or recode is in our own import script: `gilbert_meta_24`, `33`, `42`, `53`, `58`, `60`, `86`, `mexico_2023_quality_drainage`, `_lightning` and `_water`. The labels here follow the values, so nothing moves in `resp`. Newer imports store the answer as it was given (`undo=` in their `write` function). Doing that in these ten means a new `resp`, and then the printed labels are right again.

## Sentences elsewhere that said the opposite

Corrected in the same pull request: the notes of `yuan_2024_trust` and `yuan_2024_ucla` in `automated_finding/dictionary_auto.csv`, `blanc_2024_sos` in `metadata/data_notes.csv`, the provenance of `ecps_sahm_2024_vaccine` (batch_022), `lys_2020_rape_3_kpnts` (batch_202) and `much_tte_2025_effort` (batch_300), two records in `itemtext/mapping_verification.csv`, and the headers of `data/blanc_2024_sexuality.py` and `data/fatima_2025_mslq.py`. `metadata/data_notes.csv` also has new notes for `psychotools_gratitude_gart` and `peters_2025_att_instr_strength`.
