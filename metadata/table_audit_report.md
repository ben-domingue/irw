# IRW table-name consistency audit -- 2026-11-30

Ground truth: `irw::irw_list_tables(source = c("core","comp","nom","sim"))`. 
Dictionary sheets plus automated_finding/dictionary_auto*.csv included (Public rows only).

## A. Incomplete coverage (missing >=2 sources, tag-only rows dropped -- matches metadata/04_tables.R's `zz`)

Full list, aligned columns: `table_audit_report_incomplete.txt`. Same data as CSV: `table_audit_report_incomplete.csv` (283 rows). Nothing here is auto-fixed -- triage by hand.

| table | category | redivis | dictionary_sheet | biblio_csv | metadata_csv | tags_csv |
|---|---|---|---|---|---|---|
| cricket | comp |  | 1 |  |  |  |
| debate | comp |  | 1 |  |  |  |
| epl_matches_2021-2022 | comp |  | 1 |  |  |  |
| league_of_legends | comp |  | 1 |  |  |  |
| mlb_baseball | comp |  | 1 |  |  |  |
| nhl_hockey | comp |  | 1 |  |  |  |
| 2024_online_addiction_bsmas | core |  |  | 1 |  |  |
| 2024_online_addiction_igds | core |  |  | 1 |  |  |
| 2024_online_addiction_sabas | core |  |  | 1 |  |  |
| agusta_2023_intrinsic_motivation | core |  | 1 |  |  |  |
| ahmad_2026_ai_recommendation_quality | core |  | 1 |  |  |  |
| ahmad_2026_carbon_literacy | core |  | 1 |  |  |  |
| ahmad_2026_carbon_neutral_purchase_int | core |  | 1 |  |  |  |
| ahmad_2026_ec | core |  | 1 |  |  |  |
| ahmad_2026_green_trust | core |  | 1 |  |  |  |
| aji_2020_government_support | core |  | 1 |  |  |  |
| aji_2020_intention | core |  | 1 |  |  |  |
| aji_2020_perceived_risk | core |  | 1 |  |  |  |
| aji_2020_perceived_usefulness | core |  | 1 |  |  |  |
| alomari_2025_student_questionnaire | core |  |  | 1 |  |  |
| altahla_2024_whoqol_bref | core |  |  | 1 |  |  |
| amanah_2026_brand_trust | core |  | 1 |  |  |  |
| amanah_2026_influencer_credibility | core |  | 1 |  |  |  |
| amanah_2026_online_purchase_behavior | core |  | 1 |  |  |  |
| amanah_2026_social_media_marketing | core |  | 1 |  |  |  |
| amin_2026_brand_awareness | core |  | 1 |  |  |  |
| amin_2026_brand_trust | core |  | 1 |  |  |  |
| amin_2026_content_marketing | core |  | 1 |  |  |  |
| amin_2026_customer_engagement | core |  | 1 |  |  |  |
| amin_2026_email_marketing | core |  | 1 |  |  |  |
_...and 253 more, see the .txt or .csv._

## B. Urgent -- live in Redivis, not in any local CSV yet

_None._

## C. Near-duplicate / inconsistent names -- not implemented yet

_Deferred (Ben, 2026-07-27): hold off until bucket A has real examples to look at
together before designing this detector. See script header for what was tried
and discarded._
