# Coverage audit -- 2026-12-24

Denominator: **15287 live tables** (15249 after excluding 38 withdrawn). Definitions in the header of `metadata/17_coverage.R`; per-table rows in `coverage_matrix.csv`. Report-only: nothing here is fixed automatically.

**Headline:** script 98.6%, column docs 76.1%, codebook link 82.6%, item text 24.3% of core tables, 793 tables with >= 3 gaps.

## Per dimension (active tables)

| dimension | applicable | covered | missing | pct |
|---|---|---|---|---|
| metadata_row | 15249 | 15243 | 6 | 100 |
| biblio_row | 15249 | 15243 | 6 | 100 |
| citation | 15249 | 15243 | 6 | 100 |
| licence | 15249 | 15243 | 6 | 100 |
| page | 15249 | 15243 | 6 | 100 |
| tag_row | 12566 | 11811 | 755 | 94 |
| script | 15249 | 15039 | 210 | 98.6 |
| codebook_link | 9607 | 7933 | 1674 | 82.6 |
| column_docs | 12075 | 9188 | 2887 | 76.1 |
| data_note (info) | 15233 | 2201 | 13032 | 14.4 |
| has_construct_name | 12566 | 11811 | 755 | 94 |
| itemtext_shipped | 12081 | 2935 | 9146 | 24.3 |

## Item-text status

Issues against the public item-text page are the daily `itemtext-issues.yml` check, not this report.

column_docs is all-or-nothing per table; the mean share of a table's columns documented is 90.3%.

Item text is counted over core tables only; the other families are `not_applicable`.

| itemtext_status | n |
|---|---|
| unassessed | 8002 |
| not_applicable | 3168 |
| shipped | 2935 |
| withdrawn | 424 |
| excluded | 396 |
| blocked | 303 |
| failed | 13 |
| done_not_shipped | 8 |

## Per source

| source | live | no_metadata | no_licence | no_page | untagged | no_script |
|---|---|---|---|---|---|---|
| comp | 169 | 0 | 0 | 0 | 0 | 6 |
| conj | 1379 | 0 | 0 | 0 | 0 | 0 |
| core | 12081 | 6 | 6 | 6 | 424 | 172 |
| nom | 485 | 0 | 0 | 0 | 331 | 32 |
| rank | 1119 | 0 | 0 | 0 | 0 | 0 |
| sim | 16 | 0 | 0 | 0 | 0 | 0 |

## Core, per shard

| dataset | live | no_page | untagged | text_shipped |
|---|---|---|---|---|
| (no metadata row) | 6 | 6 | 6 | 0 |
| item_response_warehouse | 938 | 0 | 0 | 490 |
| item_response_warehouse_10 | 1000 | 0 | 0 | 70 |
| item_response_warehouse_11 | 1000 | 0 | 0 | 124 |
| item_response_warehouse_12 | 966 | 0 | 147 | 89 |
| item_response_warehouse_13 | 365 | 0 | 215 | 1 |
| item_response_warehouse_2 | 969 | 0 | 0 | 323 |
| item_response_warehouse_3 | 954 | 0 | 0 | 464 |
| item_response_warehouse_4 | 976 | 0 | 0 | 456 |
| item_response_warehouse_5 | 962 | 0 | 0 | 275 |
| item_response_warehouse_6 | 977 | 0 | 56 | 285 |
| item_response_warehouse_7 | 980 | 0 | 0 | 154 |
| item_response_warehouse_8 | 995 | 0 | 0 | 183 |
| item_response_warehouse_9 | 993 | 0 | 0 | 21 |

## Worst 20 tables (by n_gaps)

Excludes the 6 live tables with no metadata row yet (stage 01's rolling throttle; stage 12 names any that persist). Listed in the matrix with `metadata_row = FALSE`.

| table | source | n_gaps | missing |
|---|---|---|---|
| barreraosorio_2022_pprs_language | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| barreraosorio_2022_pprs_math | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| canada_2022_ccs_assist | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| canada_2023_csus_assist_cannabis | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| canada_2024_ccs_assist | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| canada_2024_ccs_sds | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| canada_2025_csus_assist_alcohol | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| canada_2025_csus_assist_cannabis | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| canada_2025_csus_assist_dissociatives | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| canada_2025_csus_assist_inhalants | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| canada_2025_csus_assist_opioids | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| canada_2025_csus_assist_psychedelics | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| canada_2025_csus_assist_sedatives | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| canada_2025_csus_assist_stimulants | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| dimaro_2024_angola_math | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| dimaro_2024_angola_portuguese | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| enamed_2025 | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| encceja_2013_ef_ci | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| encceja_2013_ef_hg | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| encceja_2013_ef_lp | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |

