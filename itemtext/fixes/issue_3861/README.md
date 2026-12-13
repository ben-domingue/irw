# irw#3861: corrections to four live item text tables

Uploaded to the `irw_text` draft on 2026-12-13, replacing the v45.0 copies. The CSVs are not kept here; `build_3861.R` rebuilds them from v45.0.

| table | change |
|---|---|
| `eammi_grahe_2018_npi` | `instructions` blanked. It was an IRW description, and it said resp=1 was always the narcissistic statement, which is wrong for NPI2, NPI5, NPI8, NPI9 and NPI11. `instrument` now names the NPI-13. |
| `gilbert_meta_10` | Labels for resp 1 and 3 swapped on 16 items (all but 2, 3, 6 and 12). The instrument name moved from `instructions` to `instrument`. |
| `gilbert_meta_82` | Stray column `WJ_SS__1__toothbrush` dropped. |
| `fisher_temperment` | Stray column `___6` dropped. |

All four stored blanks as the text "NA"; they are now null. No other cell changed, which `build_3861.R` asserts.

**Evidence for `gilbert_meta_10`.** The processing script (`data/gilbert_hte/il_hte_10_11_12.R`) notes that the deposit's MMRP items are already reverse coded. All 190 item pairs correlate positively. `content_literacy_intervention_g1` holds the same responses, and its labels, checked when it was extracted (batch_016), agree with the corrected ones on all 60 rows. For items 9, 11, 13, 14 and 16 the deposit's own value labels already show 3 as positive; for the other 11 the deposit's labels were not updated after the recode.

**Left blank.** `psychtools_bfi`, `psychtools_msq`, `mpsycho_wilpat`, `gilbert_meta_58`, `gilbert_meta_81` and `gilbert_meta_82` have no `instructions`, and the source documents checked do not quote what respondents were told. The standard wants literal text there, so nothing was written in its place.

`verify_3861.R` checks the NPI options against the codebook and the responses, and the MMRP labels against the sibling table. VERDICT: PASS on 2026-12-13.

## `subscale` column (ruled 2026-12-13)

`add_subscale.R` adds the optional `subscale` column (defined in `itemtext_standard.md`) to `psychtools_bfi` (5 subscales, 25 items) and `mft_validationandreplication` (6 subscales, 36 items). Uploaded to the same `irw_text` draft. Nothing else changed except that blanks stored as the text "NA" are now null.
