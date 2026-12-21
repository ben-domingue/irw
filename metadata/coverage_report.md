# Coverage audit -- 2026-12-21

Denominator: **15030 live tables** (14992 after excluding 38 withdrawn). Definitions in the header of `metadata/17_coverage.R`; per-table rows in `coverage_matrix.csv`. Report-only: nothing here is fixed automatically.

## Per dimension (active tables)

| dimension | applicable | covered | missing | pct |
|---|---|---|---|---|
| metadata_row | 14992 | 14992 | 0 | 100 |
| biblio_row | 14992 | 14992 | 0 | 100 |
| citation | 14992 | 14992 | 0 | 100 |
| licence | 14992 | 14992 | 0 | 100 |
| page | 14992 | 14992 | 0 | 100 |
| tag_row | 12411 | 11677 | 734 | 94.1 |
| script | 14992 | 14788 | 204 | 98.6 |
| codebook_link | 9504 | 7820 | 1684 | 82.3 |
| column_docs | 11940 | 9168 | 2772 | 76.8 |
| data_note (info) | 14976 | 2148 | 12828 | 14.3 |
| has_construct_name | 12411 | 11677 | 734 | 94.1 |
| itemtext_shipped | 14992 | 2938 | 12054 | 19.6 |

## Item-text status

Issues against the public item-text page are the daily `itemtext-issues.yml` check, not this report.

column_docs is all-or-nothing per table; the mean share of a table's columns documented is 90.6%.

| itemtext_status | n |
|---|---|
| unassessed | 10898 |
| shipped | 2938 |
| withdrawn | 421 |
| excluded | 402 |
| blocked | 312 |
| failed | 13 |
| done_not_shipped | 8 |

## Per source

| source | live | no_metadata | no_licence | no_page | untagged | no_script |
|---|---|---|---|---|---|---|
| comp | 127 | 0 | 0 | 0 | 0 | 6 |
| conj | 1323 | 0 | 0 | 0 | 0 | 0 |
| core | 11940 | 0 | 0 | 0 | 403 | 166 |
| nom | 471 | 0 | 0 | 0 | 331 | 32 |
| rank | 1115 | 0 | 0 | 0 | 0 | 0 |
| sim | 16 | 0 | 0 | 0 | 0 | 0 |

## Core, per shard

| dataset | live | no_page | untagged | text_shipped |
|---|---|---|---|---|
| item_response_warehouse | 968 | 0 | 0 | 492 |
| item_response_warehouse_10 | 1000 | 0 | 0 | 70 |
| item_response_warehouse_11 | 1000 | 0 | 0 | 124 |
| item_response_warehouse_12 | 966 | 0 | 147 | 89 |
| item_response_warehouse_13 | 200 | 0 | 200 | 1 |
| item_response_warehouse_2 | 969 | 0 | 0 | 323 |
| item_response_warehouse_3 | 954 | 0 | 0 | 464 |
| item_response_warehouse_4 | 976 | 0 | 0 | 456 |
| item_response_warehouse_5 | 962 | 0 | 0 | 275 |
| item_response_warehouse_6 | 977 | 0 | 56 | 285 |
| item_response_warehouse_7 | 980 | 0 | 0 | 155 |
| item_response_warehouse_8 | 995 | 0 | 0 | 183 |
| item_response_warehouse_9 | 993 | 0 | 0 | 21 |

## Worst 20 tables (by n_gaps)

Excludes the 0 live tables with no metadata row yet (stage 01's rolling throttle; stage 12 names any that persist). Listed in the matrix with `metadata_row = FALSE`.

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

