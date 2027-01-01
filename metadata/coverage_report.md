# Coverage audit -- 2026-12-31

Denominator: **18784 live tables** (18746 after excluding 38 withdrawn). Definitions in the header of `metadata/17_coverage.R`; per-table rows in `coverage_matrix.csv`. Report-only: nothing here is fixed automatically.

**Headline:** script 98.9%, column docs 74.7%, codebook link 85.2%, item text 22.6% of core tables, 385 tables with >= 3 gaps.

## Per dimension (active tables)

| dimension | applicable | covered | missing | pct |
|---|---|---|---|---|
| metadata_row | 18746 | 18746 | 0 | 100 |
| biblio_row | 18746 | 18746 | 0 | 100 |
| citation | 18746 | 18746 | 0 | 100 |
| licence | 18746 | 18746 | 0 | 100 |
| page | 18746 | 18746 | 0 | 100 |
| tag_row | 15793 | 15452 | 341 | 97.8 |
| script | 18746 | 18542 | 204 | 98.9 |
| codebook_link | 11287 | 9622 | 1665 | 85.2 |
| column_docs | 15301 | 11429 | 3872 | 74.7 |
| data_note (info) | 18730 | 2354 | 16376 | 12.6 |
| has_construct_name | 15793 | 15452 | 341 | 97.8 |
| itemtext_shipped | 15301 | 3463 | 11838 | 22.6 |

## Item-text status

Issues against the public item-text page are the daily `itemtext-issues.yml` check, not this report.

column_docs is all-or-nothing per table; the mean share of a table's columns documented is 90%.

Item text is counted over core tables only; the other families are `not_applicable`.

| itemtext_status | n |
|---|---|
| unassessed | 10693 |
| shipped | 3463 |
| not_applicable | 3445 |
| withdrawn | 425 |
| excluded | 396 |
| blocked | 303 |
| failed | 13 |
| done_not_shipped | 8 |

## Per source

| source | live | no_metadata | no_licence | no_page | untagged | no_script |
|---|---|---|---|---|---|---|
| comp | 210 | 0 | 0 | 0 | 0 | 6 |
| conj | 1380 | 0 | 0 | 0 | 0 | 0 |
| core | 15301 | 0 | 0 | 0 | 10 | 166 |
| nom | 492 | 0 | 0 | 0 | 331 | 32 |
| rank | 1347 | 0 | 0 | 0 | 0 | 0 |
| sim | 16 | 0 | 0 | 0 | 0 | 0 |

## Core, per shard

| dataset | live | no_page | untagged | text_shipped |
|---|---|---|---|---|
| item_response_warehouse | 938 | 0 | 0 | 489 |
| item_response_warehouse_10 | 1000 | 0 | 0 | 70 |
| item_response_warehouse_11 | 1000 | 0 | 0 | 124 |
| item_response_warehouse_12 | 966 | 0 | 0 | 89 |
| item_response_warehouse_13 | 996 | 0 | 6 | 37 |
| item_response_warehouse_14 | 988 | 0 | 0 | 214 |
| item_response_warehouse_15 | 988 | 0 | 0 | 117 |
| item_response_warehouse_16 | 639 | 0 | 4 | 163 |
| item_response_warehouse_2 | 961 | 0 | 0 | 323 |
| item_response_warehouse_3 | 954 | 0 | 0 | 464 |
| item_response_warehouse_4 | 976 | 0 | 0 | 456 |
| item_response_warehouse_5 | 962 | 0 | 0 | 275 |
| item_response_warehouse_6 | 975 | 0 | 0 | 285 |
| item_response_warehouse_7 | 980 | 0 | 0 | 154 |
| item_response_warehouse_8 | 990 | 0 | 0 | 182 |
| item_response_warehouse_9 | 988 | 0 | 0 | 21 |

## Worst 20 tables (by n_gaps)

Excludes the 0 live tables with no metadata row yet (stage 01's rolling throttle; stage 12 names any that persist). Listed in the matrix with `metadata_row = FALSE`.

| table | source | n_gaps | missing |
|---|---|---|---|
| jahn_2026_figumem | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| jendryczko_2020_figumem | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| arrogante_sanchez_2022_fluency_segments | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| delaplaza_2026_fluency_segments | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| double_2025_metacog_monitoring_s2 | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| garcia_perez_2025_fluency_segments | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| martin_rey_2023_fluency_segments | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| mori_2026_pi20 | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| ternero_leon_2026_fluency_segments | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| valcarcel_2024_fluency_segments | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| dimaro_2024_angola_math_nom | nom | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| dimaro_2024_angola_portuguese_nom | nom | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| enamed_2025_nom | nom | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| encceja_2013_ef_ci_nom | nom | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| encceja_2013_ef_hg_nom | nom | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| encceja_2013_ef_lp_nom | nom | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| encceja_2013_ef_ma_nom | nom | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| encceja_2014_ef_ci_nom | nom | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| encceja_2014_ef_hg_nom | nom | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| encceja_2014_ef_lp_nom | nom | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |

