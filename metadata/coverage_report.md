# Coverage audit -- 2026-12-30

Denominator: **18581 live tables** (18543 after excluding 38 withdrawn). Definitions in the header of `metadata/17_coverage.R`; per-table rows in `coverage_matrix.csv`. Report-only: nothing here is fixed automatically.

**Headline:** script 98.9%, column docs 74.9%, codebook link 85.1%, item text 22.6% of core tables, 389 tables with >= 3 gaps.

## Per dimension (active tables)

| dimension | applicable | covered | missing | pct |
|---|---|---|---|---|
| metadata_row | 18543 | 18543 | 0 | 100 |
| biblio_row | 18543 | 18543 | 0 | 100 |
| citation | 18543 | 18543 | 0 | 100 |
| licence | 18543 | 18543 | 0 | 100 |
| page | 18543 | 18543 | 0 | 100 |
| tag_row | 15742 | 15397 | 345 | 97.8 |
| script | 18543 | 18339 | 204 | 98.9 |
| codebook_link | 11240 | 9565 | 1675 | 85.1 |
| column_docs | 15250 | 11417 | 3833 | 74.9 |
| data_note (info) | 18527 | 2202 | 16325 | 11.9 |
| has_construct_name | 15742 | 15397 | 345 | 97.8 |
| itemtext_shipped | 15250 | 3446 | 11804 | 22.6 |

## Item-text status

Issues against the public item-text page are the daily `itemtext-issues.yml` check, not this report.

column_docs is all-or-nothing per table; the mean share of a table's columns documented is 90.1%.

Item text is counted over core tables only; the other families are `not_applicable`.

| itemtext_status | n |
|---|---|
| unassessed | 10660 |
| shipped | 3446 |
| not_applicable | 3293 |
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
| core | 15250 | 0 | 0 | 0 | 14 | 166 |
| nom | 492 | 0 | 0 | 0 | 331 | 32 |
| rank | 1195 | 0 | 0 | 0 | 0 | 0 |
| sim | 16 | 0 | 0 | 0 | 0 | 0 |

## Core, per shard

| dataset | live | no_page | untagged | text_shipped |
|---|---|---|---|---|
| item_response_warehouse | 938 | 0 | 0 | 490 |
| item_response_warehouse_10 | 1000 | 0 | 0 | 70 |
| item_response_warehouse_11 | 1000 | 0 | 0 | 124 |
| item_response_warehouse_12 | 966 | 0 | 0 | 89 |
| item_response_warehouse_13 | 996 | 0 | 6 | 37 |
| item_response_warehouse_14 | 988 | 0 | 0 | 214 |
| item_response_warehouse_15 | 988 | 0 | 0 | 117 |
| item_response_warehouse_16 | 573 | 0 | 8 | 144 |
| item_response_warehouse_2 | 969 | 0 | 0 | 323 |
| item_response_warehouse_3 | 954 | 0 | 0 | 464 |
| item_response_warehouse_4 | 976 | 0 | 0 | 456 |
| item_response_warehouse_5 | 962 | 0 | 0 | 275 |
| item_response_warehouse_6 | 977 | 0 | 0 | 285 |
| item_response_warehouse_7 | 980 | 0 | 0 | 154 |
| item_response_warehouse_8 | 995 | 0 | 0 | 183 |
| item_response_warehouse_9 | 988 | 0 | 0 | 21 |

## Worst 20 tables (by n_gaps)

Excludes the 0 live tables with no metadata row yet (stage 01's rolling throttle; stage 12 names any that persist). Listed in the matrix with `metadata_row = FALSE`.

| table | source | n_gaps | missing |
|---|---|---|---|
| arrogante_sanchez_2022_fluency_segments | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| delaplaza_2026_fluency_segments | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| garcia_perez_2025_fluency_segments | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| gouletpelletier_2025_doubts | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| gouletpelletier_2025_dt_emotions | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| gouletpelletier_2025_dt_fluency | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| gouletpelletier_2025_dt_originality | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| gouletpelletier_2025_dt_strategies | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| gouletpelletier_2025_dt_thoughts | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| gouletpelletier_2025_iri | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| gouletpelletier_2025_mistakes | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| martin_rey_2023_fluency_segments | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| ternero_leon_2026_fluency_segments | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| valcarcel_2024_fluency_segments | core | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| dimaro_2024_angola_math_nom | nom | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| dimaro_2024_angola_portuguese_nom | nom | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| enamed_2025_nom | nom | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| encceja_2013_ef_ci_nom | nom | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| encceja_2013_ef_hg_nom | nom | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |
| encceja_2013_ef_lp_nom | nom | 6 | tag_row tag_age_range tag_sample tag_measurement_tool tag_item_format tag_primary_language |

