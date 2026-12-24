# IRW table-name consistency audit -- 2026-12-24

Ground truth: `irw::irw_list_tables(source = c("core","comp","nom","sim"))`. 
Dictionary sheets plus automated_finding/dictionary_auto*.csv included (Public rows only).

## A. Incomplete coverage (missing >=2 sources, tag-only rows dropped -- matches metadata/04_tables.R's `zz`)

Full list, aligned columns: `table_audit_report_incomplete.txt`. Same data as CSV: `table_audit_report_incomplete.csv` (256 rows). Nothing here is auto-fixed -- triage by hand.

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
| alomari_2025_student_questionnaire | core |  |  | 1 |  |  |
| altahla_2024_whoqol_bref | core |  |  | 1 |  |  |
| amin_2026_brand_awareness | core |  | 1 |  |  |  |
| amin_2026_brand_trust | core |  | 1 |  |  |  |
| amin_2026_content_marketing | core |  | 1 |  |  |  |
| amin_2026_customer_engagement | core |  | 1 |  |  |  |
| amin_2026_email_marketing | core |  | 1 |  |  |  |
| amin_2026_influencer_marketing | core |  | 1 |  |  |  |
| amin_2026_purchase_intention | core |  | 1 |  |  |  |
| amin_2026_search_engine_optimization | core |  | 1 |  |  |  |
| amin_2026_social_media_advertising | core |  | 1 |  |  |  |
| arrogante_sanchez_2022_fluency_segments | core | 1 |  |  |  |  |
| cao_2026_digital_health_literacy | core |  | 1 |  |  |  |
| delaplaza_2026_fluency_segments | core | 1 |  |  |  |  |
| diazguerra_2024_uef1 | core |  | 1 |  |  |  |
| dvivdtws_ppmial_marcatto_2023_cwb | core |  |  | 1 |  |  |
| garcia_perez_2025_fluency_segments | core | 1 |  |  |  |  |
| hachenberger_2025_gonogo | core |  |  | 1 |  |  |
| hachenberger_2025_stroop_bin | core |  |  | 1 |  |  |
| hachenberger_2025_webexec | core |  |  | 1 |  |  |
_...and 226 more, see the .txt or .csv._

## B. Urgent -- live in Redivis, not in any local CSV yet

| table | category |
|---|---|
| arrogante_sanchez_2022_fluency_segments | core |
| delaplaza_2026_fluency_segments | core |
| garcia_perez_2025_fluency_segments | core |
| martin_rey_2023_fluency_segments | core |
| ternero_leon_2026_fluency_segments | core |
| valcarcel_2024_fluency_segments | core |

_These probably just need the generate-CSVs workflow re-run (01/05/06/07 pick up new Redivis tables automatically)._

## C. Near-duplicate / inconsistent names -- not implemented yet

_Deferred (Ben, 2026-07-27): hold off until bucket A has real examples to look at
together before designing this detector. See script header for what was tried
and discarded._
