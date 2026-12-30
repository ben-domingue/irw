# irw#4232: answer labels that did not match the numbers (42 tables)

Same defect as `gilbert_meta_10` in irw#3861: the label printed for a code is not what the code means in the data. A reader, or a model scored against the table, takes those answers backwards. `resp` is not touched anywhere.

40 tables are corrected in the item text (284 items, 1,541,130 answers). Two get a data note only, because their labels are right for part of the rows. Two more tables look wrong but no source settles them; they are not corrected here (see "Taken out").

| what was wrong | tables |
|---|---|
| Values were reversed before they reached the table, labels were not | 26 |
| A label sits on the wrong code, mostly because the values were recoded and the labels kept the old codes | 6 |
| Labels in the wrong order | 4 |
| Label says more than the code (0 = "disagree" where 0 is any answer but "strongly agree") | 3 |
| Wording on the wrong items (`ecps_sahm_2024_vaccine`, `eeedprm_bulut_2021`) | 2 |
| Labels of another form (`gilbert_meta_42`: the PHQ-9 options on a question asked in days) | 1 |

Each table is counted once. `eeedprm_bulut_2021` and `gilbert_meta_53` also have reversed values.

## Files

- `fixes.csv`: one row per table with the draft it belongs to, the items, the problem, where it started, what settles it, and the source. `where_it_started` is `deposit` (the deposit's own file has the wrong label), `item text` (the deposit stores reversed values and our item text has the labels of the printed form) or `archive` (our import script, or our reading of the source).
- `build_4232.py OUT_DIR`: reads the published copies over the public API (versions pinned, no token, standard library only) and writes the 40 corrected `<table>__items.csv` for upload. `changes.csv` lists every changed cell and every row added or dropped. The script stops if any other cell changes or a label gets lost.
- `verify_4232.py OUT_DIR`: compares the result with the published answers (`verify_output.txt`). **VERDICT: PASS** on 2026-12-31. Every code people used has a row, and no answer to a corrected item lies outside its labels. In 28 scales the items can be compared with each other: the average correlation, read with the labels, goes from .07 to .32 (median). It rises in 25 and cannot change in the other three, where every item was turned.
- `keys.csv`: which way each item of those 28 scales points when its wording is read together with its label.
- `recoded_items.csv`: the 62 items of the ten tables under "One decision", with the number of answers and what each stored code would become.

The corrected CSVs are not kept here.

## How the tables were found

A language model (claude-haiku-5-5, on some tables also claude-sonnet-5-6) read each item with its answer labels and said which way a high code points. That was compared with how the answers to the item go with the rest of the table, for 2,577 tables that have wording and answers. This is only the pointer. A table is listed here because its source settled it.

The counts are those of 29 December:

- 136 flagged tables were opened in their sources. 34 were judged wrong, 5 stayed unclear, and the rest are fine or cannot be decided.
- 37 ordinary tables went through the same check, mixed in without saying which was which. None is wrong.
- Import scripts that reverse something, sister tables of the same script, and answers outside the labels gave 9 more.
- The strict form of the flag marks 89 tables (3.5%). 79 of them were opened and 25 were judged wrong.

On 31 December two of these 43 tables moved to "Taken out" and `gilbert_meta_22` came in.

## How each table was settled

| what settles it | tables |
|---|---|
| The raw file joined to the stored file, or the labels or answer counts in the authors' own files | 17 |
| A total or scale score in the deposit equals the plain mean or sum of the stored items, and does not if the items are turned | 13 |
| The paper's own means, alphas or percentages come out of the stored values, or its appendix defines the code | 9 |
| Our import script recodes the item (the three `mexico_2023_quality` tables) | 3 |

## The `gilbert_meta` tables against their raw files (31 December)

| table | answers joined | result |
|---|---|---|
| `22` | 90,051 of 90,051 | new: ten items are 3 - raw and their labels are right; six are stored as given and their labels are the wrong way round |
| `24` | 14,294 of 14,294 | `fast_food` and `candy` are 1 - raw |
| `33` | 48,773 of 48,773 | 6 - raw on exactly the five items |
| `37` | 17,619 of 17,619 | stored as given; the raw variable labels say what 1 means |
| `42` | 29,040 of 29,040 | 7 - days on `phq_1` to `phq_9`, `stress_b` and `stress_c`; `stress_a_index` is the number of days. `locus_of_control_a` and `_c` are 7 - days too and have no item text |
| `53` | 52,640 of 52,640 | 1 = Agree on seven items, 0 = Agree on the other seven |
| `60` | 53,190 of 53,190 | 1 - raw on RR7 to RR10 |
| `84` | 6,326 of 6,326 | stored as given; raw labels 1 = Strongly agree to 5 = Strongly disagree |
| `86` | 26,005 of 26,005 | 7 - raw on the 13 items; another 1,205 rows of the table have no answer |
| `98` | 90,204 of 90,204 | stored as in the raw file, which has no labels on `gq1` to `gq6`; the published sums settle it |
| `105`, `106` | 17,673 and 11,048, all | stored as given; every raw label reads "Strongly agree ..." |
| `58` | counts only | the codebook's counts of Yes are our counts of 0. The data were not opened: the study asks that they stay off personal computers |

No label changed as a result, except that `gilbert_meta_22` was added.

## Taken out

- `amarilla_2020_sf12` (`RMH3`, `SF2`). The authors' own sources disagree. The value labels in their raw file give the direction we publish now (1 = None of the time) at all four waves. Their later paper (IJERPH 2020, 17:9327, Table 2) scores `SF2` the other way: 25 * (SF2 - 1) gives its 12-month social functioning exactly (70.0 and 80.8). The answers agree with the paper: `RMH3` (calm) rises with the depression score and `SF2` falls with it. Only the authors, or a filled form, can settle it.
- `mpsycho_lakes` (15 items). No source names the adjective pair of each column. In the order of the printed form the direction fits on 16 of 16 columns, in the present order on 8 of 16, so the present text is very likely wrong. That rests on the answers and the form, not on a source.

## One decision

In ten tables the reversal or recode is in our own import script. The labels here follow the values, so nothing moves in `resp`. Storing the answers as given would change 62 items and 1,186,362 of 1,601,129 answers, and the printed labels would be right again.

| table | items that would change | answers | what else depends on the present values |
|---|---|---|---|
| `gilbert_meta_24` | `fast_food`, `candy`; `breakfast1_fruit` and `breakfast2_fruit` get back "always" | 2,584 of 14,294 | |
| `gilbert_meta_33` | `i_blf_lng`, `i_blf_clt`, `i_blf_qiet`, `i_blf_trst`, `o3b1_blf6` | 10,436 of 48,773 | column `r` marks these five |
| `gilbert_meta_42` | `phq_1` to `phq_9`, `stress_b`, `stress_c`, `locus_of_control_a`, `_c` | 18,876 of 29,040 | the treatment contrast of the mean score changes sign (+.39 to -.14 SD) |
| `gilbert_meta_53` | `q515a`, `b`, `h`, `j`, `k`, `l`, `m` | 26,320 of 52,640 | published IL-HTE results. "Can't say" (4,491 answers) is stored with Disagree on all 14 items |
| `gilbert_meta_58` | `scid11now`, `scid12now` | 9,303 of 69,429 | published IL-HTE results. No and Sub-threshold share a code on all 13 items |
| `gilbert_meta_60` | `RR7` to `RR10` | 23,634 of 53,190 | published IL-HTE results |
| `gilbert_meta_86` | all but `norm_violence` and `efficacy_complex` | 22,538 of 26,005 | |
| `mexico_2023_quality_water` | `p4_1_1` to `p4_1_7` | 534,047 of 612,463 | 21 more tables of the same script store 0 = Yes, 1 = No |
| `mexico_2023_quality_drainage` | `p4_2_1` to `p4_2_4` | 306,353 of 384,343 | same |
| `mexico_2023_quality_lightning` | `p4_3_1` to `p4_3_3` | 232,271 of 310,952 | same |

In the `gilbert_meta` tables the stored codes would be turned round; in the `mexico` tables 0 and 1 would become 1 and 2. Sister tables from the same scripts hold other items and would not change. None of the ten has a data note today. In all of them the item means and the summary columns of `metadata.csv` built from them would move.

What we would do: keep `resp`, correct the labels, and add one data note per table that says what the script did.

- The labels are right as soon as they are uploaded, and nobody's results change without a warning.
- `gilbert_meta_45` already works this way: the script reverses eight items, the labels follow, and the issues page says so.
- Three of 24 `mexico` tables would otherwise differ from the rest.

What speaks against it: `datastandard.md` says not to recode reverse-scored items without a specific reason, and `gerber_2022_eas_temperament` and `psychtools_epi` were settled by changing `resp`. If the answers should be stored as given, it should be all of them in one release. That would also take in `gilbert_meta_22`, `44`, `45` and `94`, whose scripts reverse items too, and the 21 other `mexico` tables.

## What was not checked

- The participant data of `gilbert_meta_58`.
- 12 of the 40 tables have no scale for the correlation test. They rest on the source named in `fixes.csv`.
- The model read tables with at least 100 people, 3 to 160 items with labels, and up to 600,000 rows. Another 308 published item texts have answer labels, and nobody has checked their direction. For 223 of them the answers were only compared with the range of the labels: one, `dejesus_2017_lequesne`, has 10 answers above its last label. 71 were too large to read over the API (48 are ENEM), and 14 are not in the table list. `mexico_2023_quality_water` came from this group, through its sister tables.
- In `assessment_time_fournier_2025_pmpuq` and `os_tbmwtfs_schubert_2023_ipip` the `instructions` quote the key of the printed form. It stays as a quote, but it does not apply to the 8 and 24 reversed items.

## Found on the way, not changed here

- `gilbert_meta_94`: the script stores 1 - x for `hasstock_clean`, `hasIRA_clean`, `hasaccount_clean`, `budget_clean` and `rfulltime`, and the item text has no labels. The table reads as 97% owning stocks in a study of poverty.
- `gilbert_meta_42`: the issues page says that no wording is available for the eight `life_satisfaction` and `locus_of_control` items. The raw file has it in its variable labels (cut at 80 characters), with the six answers of `life_satisfaction`.
- `gilbert_meta_53`: the deposit's codebook starts `q515i` with "It is not safe" and `q515j` with "It is not okay"; our item text has the two the other way round. The codebook cuts both lines short, so the full questionnaire is needed.
- `gilbert_meta_86`: people without a treatment code are stored as `treat` = 0. The paper has 194 controls with answers at wave 2; the table has 313 people with `treat` = 0 at wave 1.

## Sentences elsewhere that said the opposite

Corrected in the same pull request: the notes of `yuan_2024_trust` and `yuan_2024_ucla` in `automated_finding/dictionary_auto.csv`, `blanc_2024_sos` in `metadata/data_notes.csv`, the provenance of `ecps_sahm_2024_vaccine` (batch_022), `lys_2020_rape_3_kpnts` (batch_202) and `much_tte_2025_effort` (batch_300), two records in `itemtext/mapping_verification.csv`, and the headers of `data/blanc_2024_sexuality.py` and `data/fatima_2025_mslq.py`. `metadata/data_notes.csv` also has new notes for `psychotools_gratitude_gart` and `peters_2025_att_instr_strength`.
