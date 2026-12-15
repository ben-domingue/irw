# Conjoint experiments (`irw_conjoint`, `irw_conjoint_2`, …)

Processing scripts for the tables in the conjoint data family (`source = "conj"`): the Redivis datasets listed in `IRW_CONJ_DATASETS` (`metadata/redivis_config.R`), `datapages.irw_conjoint` first. Redivis caps a dataset at 1000 tables, so the family is a **shard list** on the item-text pattern (`ARCHITECTURE.md` §2): both client packages read every shard and resolve a name newest-first, and a user never names a shard. Users fetch tables with `irw_fetch(name, source = "conj")` in R or `irw.fetch(name, source="conj")` in Python, and `irw_conj_long()` / `irw.conj_long()` give the core id/item/resp view. Upload from a staging folder that holds only the files to upload:

```
red_up . --dataset irw_conjoint
```

NEW conjoint tables go to the newest shard, `irw_conjoint_2` (`CONJ_DEFAULT = None` in `red_up/targets.py`, Ben 2026-10-09); `irw_conjoint` stays at its 806 tables, and its remaining room is for in-place repairs. `red_up` refuses an upload that would take any shard past 1000 tables. A table that already exists in another shard is updated **there**: `red_up` lists every shard first and offers "update where it lives" as the default, because a second copy in a different shard would shadow the first rather than replace it. `16_conjoint.R` and `irw_list_tables(source = "conj")` flag any name that does end up in two shards. Never move a table between shards. To register a new shard, follow "Adding a conjoint shard" in `Rpkg/inst/developer/warehouses.md`: the dataset needs a **published release** before any config names it, and the entry lands in Rpkg, Python-pkg, then here.

`red_up` runs the conjoint checks (`irw_validate.conjoint`) for this target instead of the core validator. To check files before staging them:

```
python3 -m irw_validate.conjoint *.csv
```

## Scope

A table belongs here when respondents evaluate profiles whose attributes were randomized: at least two attributes, each with varying levels. That includes paired and single-profile conjoints, and factorial surveys or vignette experiments that randomize the attributes of a text vignette (`presentation = text` in the design record). A fixed set of vignettes shown identically to everyone, such as anchoring vignettes, is a set of ordinary items and belongs in the core warehouse.

Discrete choice experiments are in scope regardless of discipline (health, transport, agricultural and food economics, environmental valuation, energy, tourism; issue #2978, 2026-10-14). Each choice set is a task and each alternative a profile, with levels stored as the displayed text including units and currency. A fixed "none", "neither" or status-quo alternative that shows no attributes is not a profile: it is recorded as `opt_out = yes` in `design_outcomes.csv`. A status-quo alternative shown with its own levels is a profile. Labelled alternatives ("Car", "Bus", "Train") carry the label in an `attr_*` column. Fixed or blocked designs are fine and are described in `restrictions_note`. Ranks of cards are stored in `rating` with the outcome wording stating that it is a rank and its direction. Utilities-only exports, contingent valuation, best-worst scaling and constant-sum allocation are out of scope; the `domain` tag, not the shard, is how users subset by field.

## Layout

One row per respondent × task × profile. A conjoint experiment has three levels of record, and each fact belongs to one of them:

| level | key | columns |
|---|---|---|
| respondent | `id` | `cov_*` |
| task | `id`, `task` | `trial_*` |
| profile | `id`, `task`, `profile` | `attr_*`, `attrpos_*`, `choice*`, `rating*` |

Respondent and task facts are repeated on every profile row, so `cov_*` is constant within `id` and `trial_*` within `id` × `task`; `irw_validate.conjoint` checks both (J9, #3681). A fact randomized or recorded per task is always a `trial_*` column, never a set of respondent columns (`cov_x_1`, `cov_x_2`, ...), and a detail that differs between the profiles of a task is an `attr_*` column. `irw_conj_respondents()`, `irw_conj_tasks()` and `irw_conj_profiles()` (Python: `irw.conj_respondents()`, ...) return the three levels as separate tables.

| column | |
|---|---|
| `id` | respondent; never a platform worker ID |
| `task` | task index within respondent, in the order shown |
| `profile` | position within the task (1 = left or first) |
| `choice` | 1 if this profile was chosen, 0 if not, NA on every profile of a task that was not answered. With an opt-out, every profile can be 0. |
| `rating` | a numeric judgement of this profile, stored as in the source, without rescaling or reversal. What it measures, its range and its direction are in `design_outcomes.csv`. |
| `choice_<name>`, `rating_<name>` | further outcomes asked about the same tasks (e.g. "which would you vote for" and "which would reduce corruption most"); same coding as `choice`/`rating` |
| `attr_<name>` | the level **as displayed**, as text (never a numeric code). An attribute the design left off this profile is the exact text `(not shown)`; never blank (below) |
| `attrpos_<name>` | row position of the attribute, when attribute order was randomized |
| `cov_<name>` | respondent covariates; a survey weight is `cov_survey_weight` |
| `trial_<name>` | other task-level details, such as experiment arm. `trial_repeat_of` is reserved: on the rows of a task that repeats an earlier one (often task 1 shown again at the end, perhaps with the profiles swapped), the number of the task it repeats; NA elsewhere. The script header says whether the profiles were swapped. |
| `trial_optout` | reserved, for a design with an opt-out: 1 = the respondent took the opt-out, 0 = chose a profile, NA = did not answer. It describes `choice`; the flag for `choice_<name>` is `trial_optout_<name>`. |
| `trial_answered` | reserved, optional: 1 = any outcome of the task was answered, 0 = none was |

Choice or rating:
- `choice` (or `choice_<name>`) is a pick among the profiles of a task: 0/1, at most one 1 per task. A single-profile accept/reject (or vote/don't vote) question is also a `choice`, with `opt_out = yes`, since rejecting is the outside option.
- Everything else asked about a profile is a `rating`, including 0/1 judgements that do not pick among profiles (for example, "is this candidate a Democrat?" asked of each profile). The question wording in `design_outcomes.csv` says what it means.

Respondent covariates. Most `cov_` columns keep the name and coding of the source. These names are reserved and mean the same in every table:

| column | values |
|---|---|
| `cov_gender` | `female`, `male` or `other` (non-binary, self-described); NA when missing or refused |
| `cov_age` | age in years at the survey, as the deposit records it (including an age the authors computed from year of birth; the header says so) |
| `cov_birth_year` | year of birth, as recorded (age is not computed from it) |
| `cov_age_group` | an age band, as the text of the band ("18-29") |
| `cov_education` | the main education question, as the text of the answer option in the source's own categories and language |
| `cov_party_id` | party identification (the party a respondent identifies with or feels closest to), as answer text. A US 7-point scale is `cov_party_id7`, as text. Vote choice is not party identification. |
| `cov_attention_pass`, `cov_attention_pass_<k>` | 1 = passed an attention check, 0 = failed, NA = not asked |
| `cov_duration_sec` | survey or module duration in seconds; the header says which |
| `cov_survey_weight` | the per-respondent survey weight |

In the text covariates, a refusal ("prefer not to say", "no answer") is NA, while "don't know" stays as answer text. Codes are mapped to text only from the deposit's own codebook, value labels or recode code, and the script header names the source of each mapping. When no source maps a covariate's codes, the column keeps the codes and takes a `_code` suffix (`cov_gender_code`), so a reserved name never holds codes. `irw_validate.conjoint` checks the reserved codings (J8).

Other rules:
- One experiment per table: one attribute set, one population, one fielding. **A population is one fielding**: one instrument fielded to one sample frame at one time, which may span countries. A multi-country fielding is one table when every country saw the same design and the same level text (translation aside); it is split into one table per country, named `<table>_<iso2>` (lowercase ISO 3166 alpha-2), when the attribute levels or the design differ by country (localized parties, currencies or place names; an attribute or level set that only some countries saw). A pooled table always carries `cov_country`. When the profiles are political actors (candidates, parties, leaders), the processing note says that effects may differ by country. A country table from a split may have fewer than 100 respondents; its note says so (Ben, 2026-11-15, #3536).
- Drop derived variables (dummy codings, "co-partisan" flags). The authors' own coding of a displayed stimulus is not derived: the gender or ethnicity they assign to a photo, or the party they assign to a name, is kept as an `attr_` column next to the stimulus, since it cannot be recovered from the stimulus id (#3536).
- **Every task that was shown is kept** (#3681). An unanswered task keeps all its profile rows, with their attributes, and `choice` and `rating` are NA. A respondent who was shown tasks and answered none is kept the same way. This is how break-off and non-response are stored. In an answered task, a profile with no answer of its own also keeps its row (#3536). What cannot be kept is a task whose attribute levels the source did not save, or a respondent who left before the first task; the script header says how many were lost that way. Attribute levels in the source do not show that a task was seen, because survey software can draw them in advance. First check that every respondent was meant to get every task: in `nunes_2015` some were given one card out of five, and their other cards are not missing answers. An unanswered task counts as shown when the respondent answered a later task, when the source shows they got past the conjoint (a later question answered, the survey finished), or when the source marks it as put and left blank. Otherwise leave it out and give the count in the script header. When a rebuild adds respondents, existing ids keep their values and the new respondents are numbered after them. Tables built before 2026-12-13 dropped unanswered tasks, and change only when they are rebuilt.
- **An opt-out is stated, not implied.** A design with an opt-out and two or more profiles per task carries `trial_optout`. In a single-profile accept/reject design the flag is optional, since it is always `1 - choice`. "Opt-out" means any offered answer that picks no profile: neither, the status quo, no preference, don't know. After a build script, run `python3 data/conjoint/add_optout.py <table>.csv`, which adds the flag from `choice` and `design_outcomes.csv`; the tables it leaves alone, and why, are listed in the script. When the source cannot tell an opt-out from a skipped task, or scores another answer ("both") as 0 on every profile, say so in the header and the processing note and leave the flag out.
- A choice column is answered on every profile of a task or on none of them.
- Where `design_outcomes.csv` says `opt_out` is `no`, every answered task has exactly one chosen profile.
- **`(not shown)`** is the one reserved `attr_` value: the design left this attribute off this profile (hidden attributes, arms that show a subset, clauses omitted by design). It is the same string in every table and language, so one equality test finds it across tables. Text respondents actually saw stays as displayed, even when it reads like an absence ("No information", "None"). A blank `attr_` cell would mean only that the level is missing in the source (not saved, unknown); such tasks are dropped or the table is held, so a blank cell is an error (J4). **Users:** software that reads `(not shown)` as missing, or drops a level with no attribute text, silently removes the whole manipulation wherever an attribute has one displayed level against `(not shown)`. Treat it as an ordinary level.
- **Coded attributes.** An attribute whose displayed text no source gives keeps the deposit's codes, as deposited, in `attr_<name>_code`, as covariates do (`cov_gender_code`). The codes say which profiles share a level, which is all that position, task-order, fatigue, heterogeneity, consistency and response-time analyses need, and they support within-table effects up to the level's name. They do not say what a level was, so they are not comparable across tables and never enter the attribute crosswalk. The other attributes of the table keep their text. The script header and the processing note name the coded attributes and what each code is known to mean, if anything (#3474). `conj_metadata.csv` reports `levels_labelled`: `full` (no coded attribute), `partial` or `none` (every attribute coded), so users can filter coded tables out.

## Intake rules

- **Licence.** CC0, CC BY, CC BY-SA or CC BY-NC (non-commercial is accepted, as elsewhere in IRW; a no-derivatives licence is not), confirmed from the Dataverse API, with no restricted files. The table's licence fields carry the deposit's licence. For a compilation that re-hosts other studies, the original study's licence governs.
- **At least 100 respondents** who answered at least one task, per table.
- **Keep every respondent who was shown a task.** The authors' sample exclusions (duration or speeder cuts, attention-check drops, "drop independents and inconsistent partisans") are not applied: the table keeps the covariates the rule uses, and the processing note says "The authors' analysis sample excludes ...; reproduce it with ...". An analysis sample is the user's choice, and dropping cannot be undone (Ben, 2026-11-10; this overrides earlier builds that kept only the authors' valid cases).
- **Strip identifying columns:** MTurk, Prolific or panel worker IDs, IP addresses, GPS coordinates, and free-text personal information. Re-key respondent IDs to integers when the source ID is a platform ID.
- **Levels as text where any source gives it.** Attribute levels are the text respondents saw, taken from the deposit, its codebook or value labels, the authors' code, or the article and its appendix. When no source gives the text but the deposit's codes stand one-to-one for the levels shown, the table is built with the codes (below, "Coded attributes"). Hold the deposit when the codes do not stand one-to-one for what was shown: the authors' recodes or coarsened levels (age bands, Low/Medium/High in place of the displayed values), dummies whose direction or reference level is unknown, or sources that disagree on what a code means. Hold it too when the level wording is licensed (for example, EQ-5D health states), even though codes carry no wording (Ben, 2026-11-10, #3474).
- **Table names** follow `author_year_topic`: lowercase, at most 40 characters. `red_up` refuses a name already used in another IRW source.

## Records kept for every table

- **The script** here. Its header gives the citation, the deposit DOI and licence, the files read, the outcome wording, opt-out, randomization restrictions, what was dropped, and any count discrepancy with the paper.
- **A dictionary row,** staged with `automated_finding/stage_dict_row.py --source conj`, which writes to `dictionary_auto_conj.csv`. To change a staged row, restage it with `--replace`. `--force` adds a second row.
- **A processing note** in `metadata/data_notes.csv`. When at least a quarter of respondents have fewer tasks than most, the note says so and why, if a source says (design blocks, dropout, skipped tasks); otherwise that the reason is unknown.
- **A row in `candidates.csv`,** the ledger of every deposit considered. Its status is `todo`, `built`, `uploaded`, or `held: <reason>`.
- **A design record:** one row in `design_tables.csv` and one row per outcome column in `design_outcomes.csv` (below). `metadata/tests/test_conj_design.py` fails if a built or uploaded table has none. `red_up` refuses to upload a conjoint table with no `design_tables.csv` row, with an outcome column that has no `design_outcomes.csv` row, or with no `tags.csv` row. It warns when a gender attribute has no rows in `crosswalk.csv`.
- **The source version:** `source_versions.py` records, for each deposit, the version current on the date it was read (`automated_finding/codebook_at_ingest.csv`) and whether a later version has been released since, in `source_versions.csv` (below).
- **Topic tags:** one row in `tags.csv` (below): what the study is about and what a profile represents. `metadata/tests/test_conj_design.py` fails if a design table has none, and `red_up` refuses to upload a table without one.

## Design records

The tables share one layout but not one meaning: `choice` is "vote for" in one table and "admit" in another, and ratings run 1–7, 0–10 or 0–100. These two files make what the header says machine-readable, so that tables can be pooled. `metadata/16_conjoint.R` joins `design_tables.csv` into `conj_metadata.csv` and publishes `design_outcomes.csv` as `conj_outcomes.csv`, both without the `evidence` column. When no source states a fact, the value is `unknown`. Never guess one.

`design_tables.csv`, one row per table:

| column | |
|---|---|
| `country` | where it was fielded: ISO 3166 alpha-2, `;`-joined if the table pools countries |
| `display_language` | the language respondents saw: ISO 639-1, or ISO 639-3 for a language without a two-letter code (Lusoga is `xog`), `;`-joined |
| `label_language` | the language of the `attr_` text as stored. This can differ from `display_language` when only an English instrument survives. |
| `restrictions` | rules about **combinations** of levels: prohibited pairs, conditional levels, levels drawn without repetition. `none` when a source says attributes were randomized independently; `yes` when a source states such a rule; `observed` when no source documents one but the table shows combinations that never occur; otherwise `unknown`. `observed` also covers wording nested in another attribute: the designed factors are crossed, but one attribute's text names another's level (a fee "of the transfer amount", a pronoun that follows the candidate's gender), so those texts never co-occur; the note says which. With `yes` or `observed`, an AMCE has to be estimated within the allowed combinations (for example, by conditioning on the restricting attribute); a plain difference in means across levels can mislead. |
| `level_weights` | the probabilities of the levels within an attribute: `uniform` when a source says levels were equally likely; `nonuniform` when a source gives unequal probabilities; `observed` when no source does but the table's level shares are clearly unequal; otherwise `unknown`. Unequal but independent weights leave the AMCE identified (Hainmueller, Hopkins & Yamamoto 2014), but they change what it averages over, and marginal means depend on them. |
| `restrictions_note` | the rule or the probabilities; required when `restrictions` is `yes` or `observed` or `level_weights` is `nonuniform`, and may also explain another value |
| `attr_order` | the order attributes were listed in: `fixed`, randomized once per `respondent`, randomized per `task`, or `unknown`. With `respondent` or `task`, the table has `attrpos_` columns when the deposit recorded the order. |
| `survey_weight` | `kept` (the table has `cov_survey_weight`), `none` (the deposit documents no weight), `not_kept` (the deposit has a weight the table lacks; the evidence says why), or `unknown` |
| `presentation` | `grid` (profiles shown as an attribute table), `text` (a vignette or prose), `image` (a picture, photo or mock-up such as a social-media profile), or `unknown` |
| `task_source`, `profile_source` | `recorded` (the deposit has the column), `inferred` (rebuilt from row order), or `unknown`. Position and task-order analyses should drop `inferred`. |
| `repeat_source` | for a table with a repeated task (`trial_repeat_of`): where the repeat's levels and positions come from. `recorded` (the deposit holds the repeat's own level cells; the script checked them against the original), `copied` (the deposit holds only the repeat's answers, so its levels are the original task's, arranged as the questionnaire or the authors' code says), `inferred_from_answers` (the arrangement, for example whether the profiles were swapped, was decided from how the answers compare with the original's, so a consistency measure on that table is circular), or `unknown`; `none` when no task is marked as a repeat. |
| `evidence` | where each value came from: header lines, codebook pages |

`metadata/16_conjoint.R` recomputes a table only when its Redivis listing (`updatedAt`, `numRows`, `hash`) differs from `metadata/conj_refresh_stamps.csv`, or when it falls in a small rolling slice; other rows are carried forward from `conj_metadata.csv` (#2970). It also checks each table against its record: it computes the level shares and the pairs of levels that never occur together, and warns when `restrictions` is `none` but pairs are missing, or `level_weights` is `uniform` but shares are clearly unequal.

`design_outcomes.csv`, one row per table × outcome column:

| column | |
|---|---|
| `outcome`, `type` | the column name, and `choice` or `rating` |
| `question` | the wording, verbatim. If the source gives only a translation or a paraphrase, it ends with "(translated)" or "(paraphrase)". |
| `opt_out` | choice rows only: `yes` if respondents could choose neither profile, otherwise `no` |
| `scale_min`, `scale_max`, `low_anchor`, `high_anchor` | rating rows only: the stored range and the labels of its two ends |
| `rescaled_from` | rating rows only: when the deposit holds the authors' transformation of the answers (a 0-10 item divided by 10, a 1-7 item mapped to 0-1), the scale respondents answered on and the mapping, e.g. `0-10, divided by 10`; blank when the stored values are the answers. The stored range is still `scale_min`/`scale_max`. |
| `linked_to` | the other outcome(s) of the same table that this one is not independent of, `;`-joined; blank otherwise. Set when the deposit shows the two were linked (for example, the chosen profile is never rated below the other, so one was derived from the other or checked against it) but does not say which came first, so no direction is recorded. Recorded on both rows. Analyses that pool outcomes should not count a linked pair as two answers (irw#3547). |

## Attribute crosswalk

Attribute columns keep the text respondents saw, so the same idea arrives under different names and in different languages: `attr_gender` = Female/Male, `attr_sex` = Femmina/Maschio, `attr_gender` = Mujer/Hombre. `crosswalk.csv` maps those levels to one shared coding, one concept at a time, so that an effect can be compared across tables. It adds nothing to the tables themselves.

| column | |
|---|---|
| `concept` | the shared idea: `profile_gender`, the gender of the person a profile describes; `profile_age`, that person's age |
| `table`, `attribute`, `level` | the stored level text, exactly as in the table |
| `value` | the harmonized value. For `profile_gender` this is `female` or `male`. For `profile_age` it is the age in years; a band ("in den 40ern", "Aged between 30 and 40 years") gets its midpoint, and the `evidence` says so (`band 40-49, midpoint`), as it does for an open band (lower bound) or an approximate age. |
| `signal` | `explicit` when the attribute states the concept; `name` when it is carried by a gendered first name and the authors' own coding says which names are which; `photo` when it is shown only in a photograph and the authors' own coding of the photo says which |
| `evidence` | where the mapping comes from |

Every displayed level of a mapped attribute has a row (`(not shown)` has none, since nothing was shown), and each concept maps to at most one attribute per table. A `name` signal carries other things too: Pedersen's names also mark ethnicity (majority versus Turkish), so a gender contrast there is within the names the authors chose. A gender-named attribute that is not a profile's gender (a committee's composition, a policy stance), or that cannot map because a profile describes two people, goes in `crosswalk_exempt.csv` (`table`, `attribute`, `reason`) instead; the pipeline and `red_up` treat it as covered. A new concept is added with its allowed values in `metadata/tests/test_conj_design.py` (`CONCEPTS`) and a line here.

`profile_age` covers the candidate-choice tables (`domain` includes `candidate_choice` in `tags.csv`) so far: 131 attributes in as many tables, every level checked against the released table on 2026-12-15. Ages in other domains (immigrants, job applicants) can be added the same way.

## Attribute concepts

Most attributes cannot be given one shared coding without a judgment about every level: a party means something only within its country, and race and ethnicity categories differ by country. `attribute_concepts.csv` records instead **which attribute** of a table carries an idea, so that a user can find, say, every candidate table that varies party, and harmonize the levels for their own question. It changes nothing in the tables. Gender is not listed here: it is fully mapped in `crosswalk.csv`. An attribute that is also in `crosswalk.csv` (so far, age) carries the same concept in both files, and the test checks that.

| column | |
|---|---|
| `concept` | `profile_age`, `profile_party` (party, party leaning or membership), `profile_ideology` (left-right or liberal-conservative position), `profile_experience` (political or office experience, incumbency, tenure), `profile_race_ethnicity` (race, ethnicity, caste, migration background), `profile_education`, `profile_occupation` (occupation or non-political career), `profile_religion`, `profile_family` (marital status, children) |
| `table`, `attribute` | the attribute column, exactly as in the table; a concept may have more than one attribute in a table (marital status and children) |
| `evidence` | how the call was made: the attribute name and its level text, or what the level text shows when the name does not |

The concept applies to the person a profile describes, not to an opponent, endorser or appointing official, and an attribute that mixes several traits (a "characteristic" that is sometimes a race and sometimes a class) is left out. Policy positions are not listed: they are too varied to share a concept. Coverage so far: the 268 candidate-choice tables in the released datasets on 2026-12-15 (660 attributes in 231 tables); the five `teele_2018_double_bind_*` tables were not yet released and are to be added.

## Source versions

Authors revise their deposits, so a table may not match a deposit's current files. `source_versions.csv` says which version of each deposit a table was built from, and whether the deposit has changed since. `source_versions.py` writes it from the repositories' public APIs (Dataverse installations, Zenodo, figshare and figshare-based portals, 4TU.ResearchData, Dryad, Mendeley Data, OSF); rerun it to refresh `changed_since_read`. One row per built or uploaded deposit in `candidates.csv`.

| column | |
|---|---|
| `doi`, `tables` | the deposit and the tables built from it, as in `candidates.csv` |
| `repository`, `host` | `dataverse`, `zenodo`, `figshare`, `4tu`, `dryad`, `mendeley`, `osf`, or `other` (not checked), and the server |
| `read_date` | when the deposit was read, from `automated_finding/codebook_at_ingest.csv` (the latest date among its tables) |
| `doi_pins_version` | `yes` when the DOI names one version (Zenodo record, Mendeley `.N`, figshare `.vN`); the version read is then that one |
| `version_read`, `version_read_date` | the version current on `read_date` (or pinned by the DOI) and its release date |
| `latest_version`, `latest_version_date`, `n_versions` | the newest released version when `checked`, and how many there are |
| `changed_since_read` | `yes` if a version was released after `read_date`: compare the table with the new version before relying on it; `no`; or `unknown` (repository not checked, lookup failed, or an OSF project that has no versions and was modified later) |
| `checked`, `note` | when the APIs were queried, and anything unusual (a deaccessioned version, a failed lookup) |

## Topic tags

Users search a conjoint family by subject ("the immigration conjoints") before anything else, and nothing in the design records says what a study is about. `tags.csv` does, one row per table, and `metadata/16_conjoint.R` joins its two tag columns into `conj_metadata.csv` so the packages filter on them like any other field. Tags are living (`tags/decisions/1850_tags_are_living.md`): a row shown to be wrong against the source is corrected by PR. The vocabulary was derived bottom-up from all 921 descriptions on 2026-10-11 and ruled by Ben with multi-select; the reasoning is in `tags/decisions/2919_conjoint_topic_tags.md`.

| column | |
|---|---|
| `domain` | the **setting** of the study, one or more values from the list below, primary first, joined with `;`. A second value only when the study genuinely sits in two (about 9% of rows). |
| `choice_object` | what one profile represents, exactly one value |
| `rater` | who wrote the row (`claude-auto <date>`, or a person) |
| `note` | how the call was made, or the alternative considered |

`domain` records the setting, **not the manipulated attribute**: a candidate conjoint that varies gender is `candidate_choice`, not a gender tag. (Attribute concepts belong to the crosswalk.)

| `domain` | |
|---|---|
| `candidate_choice` | people judged for public office, elected or appointed: candidates, legislators, ministers, judges, nominees, party leaders |
| `immigration_asylum` | immigrant, refugee and naturalisation applicants; migration and border policy; migrants choosing destinations |
| `climate_energy_environment` | climate, energy, transport, agricultural and food policy, land use, conservation |
| `international_economy` | trade agreements, foreign investment, loans and bailouts, foreign aid, supply-chain laws, international organisations |
| `democracy_institutions` | regime and institution design: countries described by democratic features, electoral rules, deliberative processes, legislatures, lobbying and legislative access, political participation |
| `foreign_policy_security` | military intervention, nuclear and cyber threats by states, sanctions, alliances, arms exports, peacekeeping |
| `health_covid` | vaccines, triage and priority setting, COVID restrictions, health services and providers, clinical and veterinary vignettes, insurance |
| `tax_welfare_economy` | tax plans, welfare programmes and recipients, basic income, austerity, deservingness, redistribution |
| `consumer_products` | goods and consumer services: food as a purchase, vehicles, cannabis, appliances, hotels, flights |
| `social_identity_interpersonal` | judgments of ordinary people, families and groups: neighbours, roommates, dating profiles, racial classification, family ideals |
| `labour_hiring` | job applicants, hiring and admissions into ordinary jobs, civil-service posts and faculties; job offers; pay |
| `crime_justice_policing` | policing and police recruits, crime and violence scenarios, sentencing, protests and political violence, security versus liberty |
| `technology_ai_privacy` | AI and algorithmic systems, surveillance, privacy, apps, digital ID, autonomous weapons, criminal cyberattacks |
| `political_communication` | news items, ads, statements, tweets, speeches, frames, leaflets, when the artefact itself is judged |
| `parties_platforms` | parties, manifestos, coalition agreements as the unit of choice |
| `public_administration` | bureaucrats, public services, e-government, accountability demands, performance information |
| `corruption_accountability` | corruption, bribery, scandal, clientelism, pledge-breaking, crisis blame |
| `housing_neighbourhoods` | housing developments, city plans, neighbourhood composition |
| `other` | residual: academia and journals, education, bioethics, copyright contracts, charities, survey methodology |

| `choice_object` | |
|---|---|
| `person` | a described individual, family or group: candidate, applicant, patient, neighbour, official |
| `policy` | a proposal, package, law, agreement, reform, project, scheme or governance arrangement |
| `scenario` | a situation, event or case: crisis, attack, election outcome, clinical case, dispute |
| `product_service` | a good, service, job or office offer, app, technology, contract or deal |
| `place` | a country, city, society, neighbourhood, site or destination |
| `organisation` | a party, firm, agency, committee, journal, charity, legislature, international body |
| `message` | a text or media artefact judged as such: news story, ad, statement, tweet, leaflet, ballot or tally image |

Rules settled on 2026-10-11, at the seams two blind passes disagreed on:

- **Vehicle rule.** A news story, tweet, flyer or audio clip that describes a person, policy or event is the vehicle, not the object: tag the thing described (`person`, `policy`, `scenario`). `message` only when the artefact itself is what the respondent judges or chooses (which news item to read, which ad is more persuasive).
- **Office versus job.** Anyone evaluated for public office, elected or appointed, is `candidate_choice`; hiring into ordinary jobs, civil-service posts, faculties or academies is `labour_hiring`. Police recruits are `crime_justice_policing`.
- **Groups are persons.** A family, a couple or a group in a dispute is `person`.
- **Cyber by actor.** State cyberattacks are `foreign_policy_security`; criminal attacks on firms are `technology_ai_privacy;crime_justice_policing`.
- **Food and farming.** Food as a purchase is `consumer_products`; food, farm and agri-environmental policy is `climate_energy_environment`.
- **Hypothetical countries.** Described by their own institutions, `democracy_institutions`/`place`; as targets of the respondent's own country's action, `foreign_policy_security`/`place`.
- **Migrants as decision-makers.** Migrants choosing a destination are `immigration_asylum`/`place`.

Adding a value: add it to `DOMAINS` or `CHOICE_OBJECTS` in `metadata/tests/test_conj_design.py` and to the table here, in one PR.

## Using the tables

- Attribute levels are text, even when they are numbers (price, age, number of children); parse them for a numeric analysis.
- No baseline level is recorded. AMCEs need one and the user chooses it; marginal means do not (Leeper, Hobolt & Tilley 2020).
- `irw_conj_long()` / `irw.conj_long()` give one row per respondent × profile × outcome (`item` = outcome column, `resp` = its value, `task`/`profile`/`attr_` as `trial_` columns): a view for explanatory IRT models (response ~ attributes + respondent), not a person × item matrix. It does not keep which profiles shared a task or what each outcome means; join `conj_outcomes` for that.
- For a conditional logit with an outside option (`mlogit`, Apollo), add a row with `profile = 0` to each task of an `opt_out = yes` outcome, with `choice = 1` when no profile was chosen.

## Scripts

Each script takes `<raw dir> <output dir>` and reads only the files named in its header. Downloads are untrusted: no code shipped with a deposit is ever run.
