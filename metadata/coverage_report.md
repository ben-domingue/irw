# Coverage audit -- 2026-12-25

Denominator: **15556 live tables** (15518 after excluding 38 withdrawn). Definitions in the header of `metadata/17_coverage.R`; per-table rows in `coverage_matrix.csv`. Report-only: nothing here is fixed automatically.

**Headline:** script 98.7%, column docs 76.2%, codebook link 82.8%, item text 23.9% of core tables, 381 tables with >= 3 gaps.

## Per dimension (active tables)

| dimension | applicable | covered | missing | pct |
|---|---|---|---|---|
| metadata_row | 15518 | 15518 | 0 | 100 |
| biblio_row | 15518 | 15518 | 0 | 100 |
| citation | 15518 | 15518 | 0 | 100 |
| licence | 15518 | 15518 | 0 | 100 |
| page | 15518 | 15518 | 0 | 100 |
| tag_row | 12787 | 12450 | 337 | 97.4 |
| script | 15518 | 15314 | 204 | 98.7 |
| codebook_link | 9716 | 8041 | 1675 | 82.8 |
| column_docs | 12295 | 9363 | 2932 | 76.2 |
| data_note (info) | 15502 | 2202 | 13300 | 14.2 |
| has_construct_name | 12787 | 12450 | 337 | 97.4 |
| itemtext_shipped | 12295 | 2935 | 9360 | 23.9 |

## Item-text status

Issues against the public item-text page are the daily `itemtext-issues.yml` check, not this report.

column_docs is all-or-nothing per table; the mean share of a table's columns documented is 90.4%.

Item text is counted over core tables only; the other families are `not_applicable`.

| itemtext_status | n |
|---|---|
| unassessed | 8216 |
| not_applicable | 3223 |
| shipped | 2935 |
| withdrawn | 424 |
| excluded | 396 |
| blocked | 303 |
| failed | 13 |
| done_not_shipped | 8 |

## Per source

| source | live | no_metadata | no_licence | no_page | untagged | no_script |
|---|---|---|---|---|---|---|
| comp | 210 | 0 | 0 | 0 | 0 | 6 |
| conj | 1380 | 0 | 0 | 0 | 0 | 0 |
| core | 12295 | 0 | 0 | 0 | 6 | 166 |
| nom | 492 | 0 | 0 | 0 | 331 | 32 |
| rank | 1125 | 0 | 0 | 0 | 0 | 0 |
| sim | 16 | 0 | 0 | 0 | 0 | 0 |

## Core, per shard

| dataset | live | no_page | untagged | text_shipped |
|---|---|---|---|---|
| item_response_warehouse | 938 | 0 | 0 | 490 |
| item_response_warehouse_10 | 1000 | 0 | 0 | 70 |
| item_response_warehouse_11 | 1000 | 0 | 0 | 124 |
| item_response_warehouse_12 | 966 | 0 | 0 | 89 |
| item_response_warehouse_13 | 585 | 0 | 6 | 1 |
| item_response_warehouse_2 | 969 | 0 | 0 | 323 |
| item_response_warehouse_3 | 954 | 0 | 0 | 464 |
| item_response_warehouse_4 | 976 | 0 | 0 | 456 |
| item_response_warehouse_5 | 962 | 0 | 0 | 275 |
| item_response_warehouse_6 | 977 | 0 | 0 | 285 |
| item_response_warehouse_7 | 980 | 0 | 0 | 154 |
| item_response_warehouse_8 | 995 | 0 | 0 | 183 |
| item_response_warehouse_9 | 993 | 0 | 0 | 21 |

## Worst 20 tables (by n_gaps)

Excludes the 0 live tables with no metadata row yet (stage 01's rolling throttle; stage 12 names any that persist). Listed in the matrix with `metadata_row = FALSE`.

| table | source | n_gaps | missing |
|---|---|---|---|
| arrogante_sanchez_2022_fluency_segments | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| delaplaza_2026_fluency_segments | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| garcia_perez_2025_fluency_segments | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| martin_rey_2023_fluency_segments | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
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
| encceja_2014_ef_ma_nom | nom | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| encceja_2017_ef_ci_nom | nom | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| encceja_2017_ef_hg_nom | nom | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| encceja_2017_ef_lp_nom | nom | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |

