# Coverage audit -- 2026-12-16

Denominator: **14089 live tables** (14051 after excluding 38 withdrawn). Definitions in the header of `metadata/17_coverage.R`; per-table rows in `coverage_matrix.csv`. Report-only: nothing here is fixed automatically.

## Per dimension (active tables)

| dimension | applicable | covered | missing | pct |
|---|---|---|---|---|
| metadata_row | 14051 | 14051 | 0 | 100 |
| biblio_row | 14051 | 14048 | 3 | 100 |
| citation | 14051 | 14048 | 3 | 100 |
| licence | 14051 | 14048 | 3 | 100 |
| page | 14051 | 14048 | 3 | 100 |
| tag_row | 11471 | 11356 | 115 | 99 |
| script | 14051 | 13844 | 207 | 98.5 |
| codebook_link | 8571 | 6884 | 1687 | 80.3 |
| column_docs | 11275 | 8925 | 2350 | 79.2 |
| data_note (info) | 14035 | 2142 | 11893 | 15.3 |
| has_construct_name | 11471 | 11356 | 115 | 99 |
| itemtext_shipped | 14051 | 2923 | 11128 | 20.8 |

## Item-text status

Issues against the public item-text page are the daily `itemtext-issues.yml` check, not this report.

column_docs is all-or-nothing per table; the mean share of a table's columns documented is 91.3%.

| itemtext_status | n |
|---|---|
| unassessed | 9972 |
| shipped | 2923 |
| withdrawn | 421 |
| excluded | 402 |
| blocked | 312 |
| failed | 13 |
| done_not_shipped | 8 |

## Per source

| source | live | no_metadata | no_licence | no_page | untagged | no_script |
|---|---|---|---|---|---|---|
| comp | 127 | 0 | 0 | 0 | 0 | 6 |
| conj | 1322 | 0 | 0 | 0 | 0 | 0 |
| core | 11275 | 0 | 3 | 3 | 59 | 169 |
| nom | 196 | 0 | 0 | 0 | 56 | 32 |
| rank | 1115 | 0 | 0 | 0 | 0 | 0 |
| sim | 16 | 0 | 0 | 0 | 0 | 0 |

## Core, per shard

| dataset | live | no_page | untagged | text_shipped |
|---|---|---|---|---|
| item_response_warehouse | 968 | 0 | 0 | 492 |
| item_response_warehouse_10 | 1000 | 0 | 0 | 70 |
| item_response_warehouse_11 | 1000 | 0 | 0 | 124 |
| item_response_warehouse_12 | 499 | 3 | 3 | 75 |
| item_response_warehouse_2 | 969 | 0 | 0 | 323 |
| item_response_warehouse_3 | 954 | 0 | 0 | 464 |
| item_response_warehouse_4 | 976 | 0 | 0 | 456 |
| item_response_warehouse_5 | 962 | 0 | 0 | 275 |
| item_response_warehouse_6 | 977 | 0 | 56 | 285 |
| item_response_warehouse_7 | 980 | 0 | 0 | 155 |
| item_response_warehouse_8 | 995 | 0 | 0 | 183 |
| item_response_warehouse_9 | 995 | 0 | 0 | 21 |

## Worst 20 tables (by n_gaps)

Excludes the 0 live tables with no metadata row yet (stage 01's rolling throttle; stage 12 names any that persist). Listed in the matrix with `metadata_row = FALSE`.

| table | source | n_gaps | missing |
|---|---|---|---|
| himmelstein_2025_bin_probability | core | 13 | biblio_row citation licence page tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language script codebook_link column_docs |
| himmelstein_2025_binary_probability | core | 13 | biblio_row citation licence page tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language script codebook_link column_docs |
| himmelstein_2025_quantile_forecasts | core | 13 | biblio_row citation licence page tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language script codebook_link column_docs |
| encceja_2018_ef_ci | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| encceja_2018_ef_hg | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| encceja_2018_ef_lp | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| encceja_2018_ef_ma | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| encceja_2018_em_ch | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| encceja_2018_em_cn | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| encceja_2018_em_lc | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| encceja_2018_em_mt | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| encceja_2019_ef_ci | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| encceja_2019_ef_hg | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| encceja_2019_ef_lp | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| encceja_2019_ef_ma | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| encceja_2019_em_ch | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| encceja_2019_em_cn | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| encceja_2019_em_lc | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| encceja_2019_em_mt | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |
| encceja_2020_ef_ci | core | 7 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language column_docs |

