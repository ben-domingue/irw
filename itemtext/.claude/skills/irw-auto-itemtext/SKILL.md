---
name: irw-auto-itemtext
description: This skill should be used when the user asks to "generate item text for X", "process the itemtext queue", "extract items for this table", or otherwise references transcribing/extracting instrument, section, item, or response-option text for an IRW table from its source paper. Also applies when the user references itemtext/join.R, uploading item text with red_up, the itemtext index workbook, or the itemtext.html public schema.
---

# IRW Item Text Extraction

Transcribes the literal instrument/section/item/response-option text for an IRW table
from its source paper and writes it as a validated `{table}__items.csv`, ready to upload
with `red_up`. The output format is defined in `references/itemtext_standard.md`
(copied verbatim from itemresponsewarehouse.org/itemtext.html) — read it before
extracting anything, don't re-derive the schema from a merged example alone.

## THE PRIME COMMANDMENT — `item` is the join key

**`item` must be common between the response table and the itemtext table.** The entire
purpose of an itemtext table is to be joinable to `irw::irw_fetch(table)` on `item`;
every `item` value must appear in the live data exactly as the live data spells it, and
the two sets must match. Nothing else in this skill outranks that. A beautifully
transcribed instrument whose `item` values don't line up is worthless — it cannot be
linked to a single response.

Consequences to keep in front of you:

- Take `item` values verbatim from Step 2's ground truth. Never invent, normalise,
  re-case, re-order, or "tidy" them, and never carry over the source file's own column
  names when the IRW table renamed them.
- `resp`/`option_text` is the second join axis and the same logic applies: shipping
  `raw_resp` (label strings) when the live table stores integers leaves the text
  unlinkable to any response. `raw_resp` is a genuine last resort for when no scoring key
  exists anywhere — not a default when the paper is merely silent. Read
  `data/<table>.py|R` first (Step 4) and verify with Step 5b route 9.
- This is what `validate_items.R` exists to enforce (Step 5), and why it is a hard gate
  rather than advice. Step 5b then checks the mapping *within* those matching sets.

Work from inside `itemtext/`. **All output — `{table}__items.csv` files,
`audit_confirmed.csv`, and `pending_index_notes.csv` — goes in `itemtext/itemtables/`,
not the `itemtext/` root.**

## The core model — read this before the steps

Everything below is one idea in four parts. The steps implement it; this section is what
they are implementing, consolidated after reviewing all 50 tables of batches 001-005.

### 1. An itemtext table is a JOIN, not a document

Its value is entirely in linking to `irw::irw_fetch(table)`. Two keys carry that link and
they fail independently:

| axis | what must hold | what breaks it |
|---|---|---|
| `item` ↔ `item_text` | every live `item` appears, spelled exactly as the live data spells it | invented/normalised codes; a positional rename nobody checked |
| `resp` ↔ `option_text` | every `resp` level a respondent actually used has a row for that item | option rows for one item only; a level omitted; `raw_resp` when the live table is numeric |

`validate_items.R` enforces both as SETS over the whole table, which is necessary and not
sufficient — an item can lack the levels its own respondents used and still pass, because
another item supplies those values. `audit_batch.R` closes that gap per item.

### 2. Sources rank, and the ranking is not negotiable

Use the highest available, and say which one you used:

1. **The source data file's own labels.** SPSS variable labels, value labels, spreadsheet
   column headers. This ties code to text at the source — no inference at all. **Check both
   levels**: `alsuhibani_2022_npi_s3`'s variable labels are bare column names while its
   *value* labels carry the forced-choice statements.
2. **The study's own paper or supplement**, where it reproduces items against codes.
3. **The published instrument** (canonical wording).
4. **A third-party reproduction** — clinical-assessment sites, handouts. Last resort, and
   see the grid trap in Step 4.

**Separate the two questions the ranking answers.** A source can be authoritative for
*which item a code refers to* without being the best rendering of *what the respondent
read*. Terse internal labels are the common case: `bitew_2020_osss3`'s `.sav` labels items
"others worry for me" — enough to pin the mapping, not the administered wording. The right
move there is to use the label for the MAPPING and the best available text for the WORDS,
and to say in provenance that you did exactly that (`mapping_basis=data_labels`,
`text_source=canonical_instrument` is a perfectly coherent pair). What you must not do is
silently upgrade terse labels into polished canonical wording without recording the swap —
that is how `ali_2021_isi` ended up claiming verbatim transcription it hadn't done.

**Level 1 outranks the rest, but it is not infallible — cross-check it.** Both kinds of
label can be wrong, and batch_007 hit one of each.

*Value labels* can state the wrong direction. `baka2023_bpnsf`'s `.sav` says 1 = "Strongly
agree" … 7 = "Strongly disagree", but its satisfaction items correlate **+0.37** with the
same study's work-engagement mean (whose 0–6 Never..Always coding is unambiguous) while its
frustration items correlate negatively — which is only possible if the scale actually runs
1 = disagree … 7 = agree. The shipped anchors were reversed to match the data, and that
override is documented in provenance. Note the diagnostic needs BOTH halves: the correlation
pattern alone is consistent with either direction depending on which block is satisfaction,
so read the item content to fix which block is which before concluding anything.

*Variable labels* can disagree with the column NAME. When both encode item identity they
must agree, and when they don't, **the name is at least as likely to be the wrong one** —
so decide with the data, not with which looks tidier. In `bakker_2020_rses` seven of ten
RSES columns disagree, and the labels win: `goodqualities303` is labelled "…I am a failure"
and sits at the floor (mean 1.5 of 4), while `nogood302` is labelled "I have a number of
good qualities" and sits at the ceiling (3.3). A positively-worded item cannot floor in a
general sample. Read in column order the labels reproduce a standard circulated RSES
administration order; the names were assigned by someone numbering columns in the
instrument's original order without noticing the form was permuted. **Keying polarity and
item means settle these in minutes** — see routes 6 and 1. When the codes end up meaning
something other than they look like, say so in a `public_note`: this table's ships one
warning that its item codes must not be read as item content. In `bakker_2020_rses`'s
source file (PLOS 10.1371/journal.pone.0227958.s004) they don't: `satisfied301` is labelled
"I feel that I'm a person of worth", `goodqualities303` is labelled "All in all, I am
inclined to feel that I am a failure", and three columns carry no label at all — five of
seven labelled RSES columns contradict their own names, which otherwise follow canonical
order and numbering. An extraction that trusted those labels would ship five items wrong.
A one-minute sanity read of names against labels catches this; see issue #1654.

Two failures today came from skipping level 1 when it existed: `alsuhibani_2022_gcbs` was
built from the paper while the study's `.sav` labelled every item (which is how a wording
error got in), and `altahla_2024_whoqol` shipped a paraphrase while the source headers held
the canonical text. **Before concluding a source doesn't exist, open the data file.**

### 3. How the IRW `item` code was derived decides how much checking you owe

Read `data/<table>.py|R` and classify. This is the single most useful five minutes in the
whole process:

| pattern | example | what you owe |
|---|---|---|
| code IS the source column name | `mc1`, `HamD3Baixa`, `PADS1` | nothing — there is no mapping step |
| number-preserving rename | `LOC1`→`LOC_01`, `BBASAL_3`→`barthel_3` | read the dict; it is mechanical |
| **positional assignment** | `df.columns = ["id"] + ITEMS`, `f"{pfx}{i+1}"` over a column range | **diff shipped `item_text` against the source header at that position** |
| **script-generated integer** | `row_number()` over `unique(...)` of a multi-file `rbind` | **re-run the script over the raw files** — do not try to infer the order |

10 of the 50 audited tables are positional, and every mapping defect found in review was
one of them. A fourth pattern looks unrecoverable and is not: when the code is an
integer the script itself invents (`row_number()` over `unique(case_lbl)` across an rbind of 19 raw
files, in `american_multiracial_face`), **re-run the script rather than reason about it**. The
script is deterministic, the raw files are usually still on the source repository, and the result
is checkable outright — reproducing per-item n for every item and per-item means to ~1e-15 against
`irw_fetch()` proves the mapping rather than supporting it, which no statistical route in Step 5b
can do. Two earlier rounds wrote this table off as "an arbitrary, order-dependent integer
assignment" without attempting the re-run. `data_labels` in provenance does NOT imply inference-free; it describes where
the words came from, not how the code was assigned. It grants no exemption on its own —
Step 5b exempts a *derivation*, not a `mapping_basis`.

### 4. Transcribe literally, and disclose every deviation

The output claims to be what the study administered. Three rules:

- **Don't silently normalise.** `ali_2021_isi` shipped canonical ISI wording while its
  source headers read "NOTICABLE" and "Difficult falling asleep", and the note claimed
  verbatim transcription. Correcting an obvious source typo is defensible; not saying so
  is not.
- **Don't invent structure.** Some instruments have no item stems (see Step 4), some have
  no option labels, some vary option wording by item. Blank is a valid, meaningful value.
- **Notes must survive an audit.** Several provenance notes reviewed today asserted things
  that were false — "transcribed verbatim" when normalised, "not a duplicate upload" when
  it was a strict subset, "the .sav has no item text" when only the variable labels lacked
  it. A wrong note is worse than no note, because it stops the next person looking.
- **Ship the language the study administered, and put English alongside it.** Confirmed
  with the user 2026-09-01. Shipping only an English rendering of a non-English instrument
  discards what respondents actually read, and it had been happening by default. The rule
  now:

  | field | holds |
  |---|---|
  | `item_text`, `option_text`, `instructions`, `section_prompt` | the **administered** wording, verbatim |
  | `item_text_translated`, `option_text_translated`, `instructions_translated`, `section_prompt_translated` | the English translation |
  | `language` | the administered language, named plainly (`German`, `Croatian`, `Spanish`) |

  **Never translate `item` or `resp`.** They are the join keys — `item` is a code and `resp`
  a number, and both must match `irw::irw_fetch(table)` exactly. Only the text fields get a
  translated twin.

  Prefer the study's own translation when the record supplies one (`weber2026_name_knowledge`
  ships `Item_wording_English.xlsx` next to its German questionnaire); say in provenance whose
  translation it is. If you translate it yourself, say that too — it is a deviation like any
  other.

  When the administered original genuinely cannot be recovered and only an English version
  exists, put the English in the base field, leave the `_translated` columns empty, and mark
  `text_source=translated_substitute`. That is now the **fallback**, not the default, and it
  is the case the vocabulary in Step 6c was written for.

  **In the fallback, `language` still names the administered language.** It is a fact about
  the study, not a claim about `item_text`, so a fallback table reads `language=Chinese` with
  an English `item_text`. Populated `language` + empty `_translated` is precisely the signal
  that the base fields are not what respondents read, and it is how a backfill pass finds
  these tables later. Do not blank `language` to avoid the apparent contradiction.

  **Recoverability is scoped to the deposit and the paper's own supplements**, which is what
  makes the test decidable while you are extracting. If the administered wording is in either,
  ship it. If it is not, take the fallback and record in provenance *which files you checked*
  and that they held no text in that script — `xue_2025_*` (S3 File, zero CJK characters) and
  `zhou_2016_*` (the .sav, zero CJK across 109 variable labels and every value label) are the
  worked examples. Do not go hunting off-source for a published original before shipping.

  Leave the `_translated` columns out entirely for a table administered in English — do not
  emit empty columns to no purpose.

  **Schema status: agreed, 2026-09-01.** The four `_translated` columns and `language` are
  part of the published schema at itemresponsewarehouse.org/itemtext.html (mirrored in
  `references/itemtext_standard.md`), so a table carrying them is uploadable without any
  further sign-off. `validate_items.R` checks that required columns are *present* and
  tolerates extras, so the gate is unaffected. The uploader hands the CSV to Redivis, which
  infers fields from the file — the first such upload is what widens the item-text
  dataset to hold them.
  Whether the already-uploaded tables get backfilled is still open (irw#1777) —
  `ALSECYPIAMH_WU_2022_SDQ` and `altahla_2024_whoqol` ship English for non-English
  administrations, and `burkert_2019_whoqol_bref` ships German with no translation. The rule
  above governs every new table regardless.

## Output path: CSV-direct, not Sheets-fill

**Confirmed with the user (2026-07-27): this skill writes `{table}__items.csv` directly
— it does not create or fill the 4-tab per-table Google Sheets that the human workflow
uses.** Two reasons this was chosen over Sheets-fill, in case the decision needs
revisiting later:

1. No tool available to this skill can edit individual tabs of an existing multi-tab
   Google Sheet — only whole-file create/copy/read. The `irw-automated-finding` skill
   hit the identical gap and settled on writing CSVs directly rather than claiming a
   sheet was updated it couldn't actually touch; this skill follows the same precedent.
2. It matches the direction already taken elsewhere in this repo's automation: auto-fill
   and write directly, human spot-checks the output rather than reviewing an
   intermediate editable surface.

This means: **do not** attempt to write into the Sheet1 `instrument`/`sections`/`items`/
`responses` link columns for tables this skill processes, and don't create new per-table
spreadsheets. `join.R` still exists and still works the old way for anyone using the
manual Sheets-fill workflow on a different table — don't modify it.

## Standing exclusion: `enem*`

**Do not extract item text for any `enem*` table with this skill.** ENEM (the Brazilian
national exam) item text is a separate hand-built workstream owned by @mateusmazza, not a
gap in the queue -- see #1848 for the 2023 tables and #1709 for scaling to the other years.
The exclusion exists because the source is INEP's own accessibility booklets and DOSVOX
screen-reader files rather than a source paper, so none of Steps 1-4 apply; it is not a
rights or availability bar.

All 52 are marked `status=excluded` in `extraction_batches/queue_state.csv`. Never flip one
to `pending`, and skip them even when asked to process "the rest of the queue". A table
whose text has actually landed moves to `done` with its batch and timestamp, which is a
different transition. If a user asks specifically for an `enem*` table, say it is excluded
and check with them before doing anything.

(Earlier revisions of this section said Ben was handling ENEM, confirmed 2026-08-18. That
was superseded once the work started under #1848; corrected 2026-09-11.)

## Standing exclusion: commercially published instruments the source cannot share

**If the source study is itself barred from publishing the items, IRW does not publish
them either — and does not open a negotiation with the rights holder.** Settled
2026-08-31 on the Shipley Institute of Living Scale (issue #1692): the FPT repository's
`materials/README.md` states the Shipley tasks "cannot be shared at all, not even
example items" on Western Psychological Services' instruction, and the task js ships a
copyright placeholder in place of the stimuli. When a publisher has already refused the
people who ran the study, that is the answer, not the opening of a request.

Applies whenever *both* hold:

1. the instrument is commercially published (a test publisher sells it), **and**
2. the source study visibly withholds the items on the publisher's instruction — a
   README stating the bar, a placeholder in the task code, a materials folder that ships
   every other task's stimuli but not this one.

Then: mark `status=excluded` in `extraction_batches/queue_state.csv`, log the row in
`itemtables/pending_index_notes.csv` with `status=excluded` and the quoted evidence, and
stop. Do **not** reconstruct the items from a third-party copy, a review article, or
model knowledge of the instrument — the bar is on publishing the items, not on where
they were obtained.

This is *narrower* than "the instrument is copyrighted". A commercial scale reproduced
in full in an open-access paper's appendix is generally still extractable from that
appendix; the item-text disclaimer covers a user's downstream reuse. What it does not
cover is IRW republishing an instrument whose publisher has affirmatively refused it —
or, per the next section, one whose rights holder has reserved a right of any kind — a fee,
permission, non-commercial, no-derivatives or no-redistribution. Such a clause overrides the
appendix, and the TAS-20 is exactly that case: its wording was printed in full by a CC BY 4.0 PeerJ
article, and IRW withdrew it anyway.

Currently excluded under this rule: `himmelstein-shipley_vocabulary-2025`,
`himmelstein-shipley_abstraction-2025`.

## Rights on the wording: does the clause reserve a right, or disclaim fitness?

**Read this section before you reason about rights from anything else in this file.** The
two-trigger test that used to live here — block only on an enforced fee or an explicit
no-redistribution clause, silence is permission — was **superseded on 2026-09-05 by irw#1945**,
and it kept producing wrong answers for three days after that because this file still stated
it. Three consecutive rounds in September 2026 (batches 080, 085, 087) wrote rights paragraphs
applying the retired test; one of them recorded "no fee, no redistribution bar and no
non-commercial clause locatable" for an instrument whose own page carries both. The agents were
reasoning correctly from stale instructions. Do not re-derive the old test from anywhere.

**Start where the old section did, because this part was always right: the deposit licence is
not the instrument licence.** A CC BY 4.0 or CC0 deposit governs the *response data*. It says
nothing about who owns the *item wording*, which for a published scale belongs to its authors or
publisher. Of the 60 tables claimed in irw#1945, nine were named instruments sitting under
permissive deposits.

### The test

**Ask what the clause does. Does it RESERVE A RIGHT, or DISCLAIM FITNESS?**

**Reserves a right → BLOCK.** Any of: a licence fee, permission-required, no-derivatives,
no-redistribution, "contact the author for other uses", or a "non-commercial use" statement
that says nothing about redistribution. (A CC BY-NC / BY-NC-SA licence is different: it
*permits* redistribution, and since 2026-10-15 ships with a notice — see
`itemtext_standard.md`, "The rule, as revised 2026-10-15".) It does not matter
whether IRW's own use would comply. **IRW redistributes**: hosting hands the wording to
downstream users whose use IRW cannot condition, including the use the holder reserved. So
"our own use is non-profit academic research, which the clause allows" is *not* a defence —
that reasoning would have shipped the HEXACO forms, which is the exact case irw#1945 exists to
block.

**Disclaims fitness → DOES NOT BLOCK, but must be quoted.** A statement about what the
instrument is *good for* reserves nothing and creates no counterparty: "this is a research
instrument, not intended for clinical applications" (LOT-R), "it is not known whether it is
suitable for determining whether an individual is lonely" (De Jong Gierveld). **Ruled by Ben on
2026-09-08 (the LOT-R case): not a block, but quote the caution in the note and say why it does
not block.** Judging it and dropping it silently is not enough — the reader needs to see the
clause and the reasoning, per table.

**Silence on a NAMED third-party instrument → HOLD, and keep the wording locally. Ruled
2026-10-15, on counsel's advice of 2026-10-08.** "Silence is permission" was the rule until then;
it is retired. Counsel's reasoning: copyright in a scale is thin and a fair-use position exists,
but the field has an active licensing market and a pattern of enforcement and trolling, so
redistributing a named instrument's wording without a located grant is high-risk relative to
other content. So when the wording is a published, named instrument (PANAS, UCLA Loneliness,
OHQ, RMQ and so on) and you can find neither a restriction nor a positive grant from the
originator, the table does not ship. Record the row as `hold` with the search you ran, and
**move the `__items.csv` to `/home/ben/Dropbox/projects/irw/data/itemtext/`** (Dropbox, not git)
so a later clearance is an upload, not a redo. The 26 live tables that rested on silence were
withdrawn that day (`tools/withdrawals/withdraw_silence_2026_10_15.py`).

**What still ships without a grant:** wording the depositor originated — study-authored items,
a study's own adaptation, a data owner's own questionnaire (the #2381 class ruling, R16). That
is the depositor's wording under the deposit licence, which is counsel's easier case. A bare
copyright notice on a journal article is still a notice about that article, not a term governing
the instrument; it neither blocks nor clears. Do not open a negotiation with a rights holder —
see the Shipley rule above.

**A word list is not wording. Ruled by Ben 2026-10-17 (R-wordlist).** The silence rule governs
reproduced item *wording* — authored sentences whose expression belongs to the originator. It does
not reach an item set that ships only single words or short category labels with no instructions
and no declarative stems. A PANAS table ships about 25 common English words (20 adjectives plus
"very slightly or not at all / a little / moderately / quite a bit / extremely") with
`instructions` NA: individual common words carry no copyright, and a compilation interest in a
selection printed in the literature since 1988 is too thin to hold. No protected expression is
being reused, so no grant is needed and the table ships.

The line is **authored sentences vs. a word list**, and the test is expression, not function. Do
NOT ask "could a reader reconstruct and administer the instrument from this?" — that question was
proposed on 10-17 and rejected, because it asks what copyright does not. HADS, SCS, IMI, ERQ, IUS,
Grit, BFI-2-XS, UPPS-P, BSI, WHODAS and DSES all ship full declarative sentences and stay blocked.
Two edges: where the words ARE the authored work (a test's invented foils, keyed content), judge
the authored element — the Vermeiren ART is the open case, set aside by Ben on 2026-10-17. And
enforcement risk is a separate axis from the analysis: `psychtools_sai` (the STAI-S 20-adjective
checklist, the same shape as PANAS) was withdrawn anyway because Mind Garden enforces actively.
Record such a split as a decision so it does not read as an oversight.

Keep this distinct from the `huang_2016_cesd` ruling that the CES-D is omnipresent. That one is
risk appetite and turns on how widely an instrument is used; this one is a rights fact and does
not.

**The hard case, stated honestly:** the De Jong Gierveld manual puts its fitness cautions in the
*same* list as its NC and ND bullets, all introduced by "They may do so under the following
conditions". A holder mislabelling a caveat as a condition does not convert it into a property
right — but where the drafting genuinely leaves it ambiguous, escalate rather than decide, under
"err on the side of not having things".

### Whose page governs

**The originator's, not the licence of whatever reproduced the wording.** Ruled 2026-09-08:
*"a CC BY journal appendix reproducing a restricted instrument does not launder it."* So:

- Find the instrument's own rights holder and read *their* statement. A permissive deposit does
  not settle it.
- **A translation or adaptation is a derivative of the restricted instrument.** Shipping the
  administered Chinese of a blocked English scale is not a way around the block. Ruled again on
  2026-09-08 for the DJG: a study's own alternative English rendering is the "modified material"
  that an ND clause names.
- **Check upstream.** If the study adapted someone else's scale, the originator may be a level
  further back — `liu_2025_speaking_selfefficacy`'s items are Wang & Sun's, which are themselves
  near-verbatim MSLQ, and the MSLQ is public domain. Ask whose page the wording *originated* on.

### Rulings that settle common cases

Ruled by Ben on irw#2382 (2026-09-25). Triage applies them through `itemtext/reaudit/TRIAGE_BRIEF.md`;
they bind extraction too.

- **Partial coverage** ships only when more than half of the table's items are worded, the rest
  left blank and the count stated in the provenance note. Exactly half is not enough.
- **Short item titles or descriptors** ("Grandiose", a one-word key) are not item text.
- **A respondent-produced target scored against a rubric** (a kanji to write, a sentence to
  transcribe) is the answer key, not item text.
- **PISA:** skip it.
- **A commercially sold test whose publisher states no terms:** hold.
- **An originator who deliberately withholds the wording** ("not distributed", "cannot be
  republished"): block.
- **An instrument inferred rather than named** (from composite columns or the item count) may be
  used, but verify the inference first (do the item p-values fit the canonical items?) and file an
  issue for each such table.
- **CC BY-SA wording ships with a per-table notice**, by the same route as NC wording: a row in
  `itemtext/itemtext_licences.csv` (source, licence link, changes made; IRW's translations are
  released CC BY-SA) and `itemtext/set_licence_notices.py` after upload. Re-run the script after
  any new upload of a listed table: a replaced table keeps its description, a new one starts blank.
- **Check which file the wording came from.** One deposit can carry two licences: the SSVF tables'
  wording comes from FOIA files the repository marks public domain, and only its derived files are
  CC BY-SA, so no notice applied.

**A PsycTESTS record blocks a named instrument.** The record's permissions line (APA's standard
boilerplate: reproduction for non-commercial research and education only, other uses need
permission) is a reservation, so an instrument with a record does not ship without a grant. Ruled a
hold on 2026-09-23 and a block on 2026-10-15, after counsel's advice. Agents cannot read PsycNET, so
look for a record through Crossref before recommending a ship:
`https://api.crossref.org/works?query.bibliographic=<instrument name>&filter=prefix:10.1037,type:dataset&rows=5`.
Records are DOIs of the form `10.1037/tNNNNN-000`. Pause about 3 s between calls or Crossref returns
429, and treat a miss as no evidence either way. An express grant or a CC BY first publication
outranks the block, and a record for a later translation only does not block the original. Record
the lookup in the provenance note either way.

### Mechanics

**A rights block with no quote in it is not a rights block.** Put the quoted sentence, its URL,
and ideally a hash of the page you fetched into `notes.csv` and `provenance.csv`. The hash is
what lets a later reader confirm the ruling without re-fetching, and what makes it auditable
when the holder's page changes.

These end in `blocked`, not `excluded`, because a licence can change and a fee can be paid; the
Shipley exclusion is permanent. There is no `wording_rights` column — retired 2026-09-06
(irw#1955), because a stated restriction now blocks rather than being flagged.

**Check the register before deciding: `itemtext/instrument_rights_register.csv`.** One row per
instrument — `instrument, family, verdict, rule, clause, source_url, source_sha256, fetched,
match_item_text, match_item_code, notes`. `verdict` is `block` / `hold` / `ship` /
`ship_with_note` / `escalate`; `ship_with_note` is the LOT-R shape, where the table ships but the
provenance note must quote the caution and say why it does not block. An instrument already
carrying a verdict is settled and needs no new escalation — record that you applied it, do not
re-derive it.

**`hold` vs `block`** (vocabulary added 2026-10-17 on Ben's ruling, after the 10-15 silence rule
produced a class of rows with nowhere to live). Both mean the wording does not ship; they differ in
what is known, not in what happens:

- `block` — a restriction was **located**: a clause to quote, or a settled family rule. Auditable,
  and `sweep_instrument_rights.py` warns about any block row with no transcribed `clause`.
- `hold` — the search for a grant came up **empty**: a named third-party instrument, silence on
  every route checked. Nothing to quote, so a hold carries no `clause` and the sweep's
  clause warning does not apply to it. The row's job is to say what was searched and what would
  resolve it, so the next round applies the hold instead of re-deriving it.

Both are swept for corpus wording (`NONSHIPPING` in `sweep_instrument_rights.py`). A hold becomes a
`block` when a restriction turns up, and becomes a `ship` only through Ben. Before 2026-10-17 holds
were written as `block` rows whose `rule` text began "hold:", or kept outside the register
altogether in `pending_index_notes.csv` and the round's decisions CSV, where no sweep could see
them — that is the failure this vocabulary fixes.

**A round may write a `block` or a `hold` row. A round may NEVER write `ship` or `ship_with_note`.**
Ruled by Ben 2026-09-10, after batch_146 and batch_147 split on this in the same session:
batch_146 found a `ship`-shaped picture for the PTCI and the SD3 and deliberately declined to
write the rows; batch_147 wrote four, two of which (`SCCS`, the Qiu/Zheng/Wang `PANAS`) rest by
their own notes on **silence rather than a positive grant**. Both rounds were reasoning honestly;
the prompt simply did not say.

The asymmetry is the point. A `block` is conservative, costs only a table that can be unblocked
later, and the retry is cheap because the round banks its findings in `pending_index_notes.csv`.
A `ship` row is the artifact *later rounds trust without re-deriving* — that is exactly what made
batch_144 cheap — so a wrong `ship` propagates silently into published wording IRW has no grant
for. Escalate every `ship`-shaped case to the human instead: put the quotes, the page sha256s and
the reasoning in the provenance notes and the round summary, and leave the row unwritten.

The four rows batch_147 wrote **stand** (Ben, 2026-09-10) — this rule is not retroactive.

**The register's `match_*` columns find candidates. They do not decide anything.** Two failure
modes, both of which produced wrong numbers in one afternoon:

- **A name match is a lead, never a verdict.** Three sweeps in one session each turned up a false
  positive: `alkouri_2025_icu_stressors` is named "Perceived Stress Scale" but is Sheu et al.
  (1997); two `sun_2025_morality_*_meaning` tables matched "meaning in life" but are PERMA-Profiler
  items; `jutte_2024_loneliness` matched a De Jong Gierveld sweep but is the revised UCLA scale.
- **A substring miss is NOT an all-clear.** Administrations reword. A PSS sweep scored three tables
  at 9 of 10 because their item 9 reads "things *that happened* that were outside of your control",
  and scored `kfcovid_pss_li2020` at 1 of 4 because its items are *negated* rewordings ("felt you
  **lack** confidence", "things were **not** going your way") with an embedded newline. **All of
  them were complete reproductions.** A count from pattern matching is a **lower bound**; deciding
  "fragment or whole instrument" requires reading the items.

**A block may not achieve anything.** If the processing script used source column headers as
item codes, the instrument's wording is already in the *response* table, where withholding
item text does not reach it (irw#2101, irw#2123). Block anyway, and say so in the note.

Everything shipped before 2026-09-04 predates all of these rulings and has never been checked
against them; that re-audit is irw#1954, still owed.

## Before doing anything

0. **Check the `irw` package version — these scripts require `irw >= 1.0.1`.**

   ```bash
   Rscript -e 'v <- packageVersion("irw"); cat(as.character(v), if (v < "1.0.1") "-- TOO OLD, upgrade\n" else "-- ok\n")'
   ```

   Upgrade with `Rscript -e 'remotes::install_github("itemresponsewarehouse/Rpkg")'`.

   Two hard dependencies on 1.0.1, and both fail confusingly on 1.0.0:
   - `irw_fetch()` in 1.0.0 knows only warehouse shards 1–2 (1965 of 4052 tables). Any
     table in shards 3–6 reports "does not exist in the IRW database" — a table that is
     in fact live. The gates then have nothing to compare against.
   - `audit_batch.R` calls `irw::irw_table_sets()`, added in 1.0.1 (Rpkg#121). On 1.0.0 it
     dies with `'irw_table_sets' is not an exported object`, for every table.

   `get_resp()` in `scripts/fetch_resp.R` now aborts on an empty live fetch and names this
   as the likely cause, so you should not have to diagnose it from scratch — but check the
   version first anyway, because `audit_batch.R` fails before any guard can help.
   See ben-domingue/irw#1736.

1. Read `references/itemtext_standard.md` for the schema and the per-tab column layout.
2. Check whether a `{table}__items.csv` already exists locally in `itemtext/itemtables/`
   for the table in question — if so, don't reprocess without being told to redo it.
3. Note: there's no standing local cache directory yet. If you fetch a paywalled or
   rate-limited source PDF, save it under `itemtext/.cache/<table>/` (already gitignored)
   so a retry doesn't re-fetch it. Create the directory if it doesn't exist.

## Step 1 — Find a candidate table

If the user names a specific table, skip to Step 2.

For "process the queue", run:

```bash
Rscript .claude/skills/irw-auto-itemtext/scripts/list_candidates.R
```

This diffs `irw::irw_list_itemtext_tables()` (done) against `irw::irw_list_tables()`
(all), then removes anything already claimed or excluded via the index workbook's
`queue`, `tables_excluded`, `xz_todo`, `nj_todo` tabs, or already has populated links in
Sheet1 itself. On 2026-07-27 this returned 1233 open candidates out of 2233 total tables
(421 already done, 580 claimed/excluded) — expect similar order-of-magnitude numbers.
The four cross-check tabs have inconsistent internal schemas (some have headers, some
don't; column names differ) — the script does a raw substring match across each tab's
lines rather than assuming a shared structure, which is deliberate, not a shortcut to
fix later.

A "PRESENT -- inspect before proceeding" hit on any of those tabs doesn't necessarily
mean skip outright — e.g. `xz_todo`/`nj_todo` may just mean someone flagged it for
later, not that it's actively claimed. Use judgment; when genuinely unsure whether a
table is claimed, ask rather than duplicate someone's in-flight work.

## Step 2 — Get the ground truth and source-paper leads

```bash
Rscript .claude/skills/irw-auto-itemtext/scripts/table_context.R <table>
```

Prints, in one shot:
- The exact `item` and `resp` value sets from `irw::irw_fetch(table)` — this is the
  target the extraction must hit, not a nice-to-have. Every `item` and `resp` value you
  write must come from this set; never invent one.
- The dictionary row (Description, URL for data, Reference, DOI for paper) — same
  source used for dataset processing scripts.
- This table's current status in the index workbook (existing NOTES, whether Sheet1
  links are already populated, and presence on the four cross-check tabs). If links are
  already populated, the script prints a STOP — respect it.

## Step 3 — Get the source paper/instrument

Use the DOI/URL from Step 2 to find the paper. **Item-level text often lives in a
supplementary/appendix file rather than the main paper body** — check for supplementary
material links (journal site, OSF/Dryad/Figshare companion records, a "Supporting
Information" section) before concluding the text isn't available. If the paper is
paywalled, try an open-access route (PMC, author's institutional repository, the
dataset's own repository page) before giving up.

Cache anything fetched (PDF or scraped page text) under `itemtext/.cache/<table>/` so a
retry on a rate-limited or slow source doesn't refetch it.

**If the dictionary URL points at a CRAN package** (MPsychoR, psychTools, psychotools,
PCMRS, etc.), check the package's own `Rd_db()` documentation before searching for a
paper — it's faster and more authoritative than reconstructing item wording from a paper
citation:
```r
library(tools)
db <- Rd_db("MPsychoR")
Rd2txt(db[["Dataset.Rd"]])
```
This has recovered full verbatim item wording directly for several tables across this
skill's use.

**If a source codebook is an old binary `.doc` file (not `.docx`)**, Python's
`zipfile`-based `.docx` parser can't read it — convert it first:
```bash
soffice --headless --convert-to txt file.doc
```
LibreOffice is available in this environment; this has recovered otherwise-inaccessible
codebook text (e.g. old Florida Twin Project codebooks) that would otherwise look like a
dead end.

**A journal table can be an image, and image tables are invisible to every text route.**
Do not conclude "the paper doesn't reproduce the items" until you have looked at the
article's *table images*. In `anh_2026_finbehavior` the PLOS paper's Table 3 prints
verbatim wording for all 45 items of six constructs, keyed to the S1 CSV's own variable
codes — and none of it is reachable by text: `grep "shop around"` over the scraped
article text returns 0 hits, and the table's HTML endpoint
(`.../article/table?id=...t003`) returns 404. Only the PNG has it. This is exactly how
five sibling tables (`anh_2026_finsocialization`, `_ai_adoption`, `_finwellbeing`,
`_finliteracy`, `_digitaltrust`) were wrongly classified UNAVAILABLE/BLOCKED with the
reasoning "the paper only names the source scale without reproducing wording" — a
sentence that is true of the text and false of the paper. So:

- On PLOS/PMC-family sources, fetch the table assets before giving up. PLOS serves them
  as `https://journals.plos.org/plosone/article/figure/image?size=large&id=<DOI>.t003`
  (`.t001`, `.t002`, … for the others) — verified 2026-08-18; it 302s to a signed
  storage.googleapis.com URL, so follow redirects (`curl -L`). PMC serves `/bin/*.jpg`
  under the article. Cache under `itemtext/.cache/<table>/` and read the image directly.
- A measurement/psychometrics paper that reports loadings, alpha, AVE or CR per item
  almost always prints the item wording in that same measurement-model table. If you
  found a "Measurement model assessment" table, look at it.
- OCR from an image is a level-1 source but a fallible transcription. Say so in the note
  so a human knows to spot-check, and check the punctuation and casing character by
  character rather than normalising to what the sentence "should" say.
- The same trap applies in reverse to the availability audit: a verdict of "text not
  published" that was reached without opening the tables is not final.

### Step 3b — Verify the table name/description actually matches what you found

Before extracting, check that the instrument you're about to transcribe is the one the
table is actually built from — don't assume the table name or dictionary Description
names the right instrument just because it's the obvious reading of the source paper.
A paper commonly administers several instruments (a named scale plus demographic/
comorbidity checklists, or several scales in the same battery), and the table name can
end up describing the wrong one. Cross-check the live `item`/`resp` values from Step 2
against what you're about to transcribe: does the item count, response range, and item
content actually match the named instrument, or does it look like a different measure
from the same study? Real examples hit in testing: a table named for a kinesiophobia
scale (TSK-17) whose live items were actually a baseline comorbidity checklist from the
same paper's Table I; a table named for the Insomnia Severity Index whose live items
were actually that study's PHQ-9; a table named for the FAD-Plus whose live items were
actually the Rosenberg Self-Esteem Scale administered alongside it. In each case the
live data matched a *different* instrument in the same source than the one implied by
the table name. A subtler variant: a table named for the Reading the Mind in the Eyes
Test (RMET) whose live items were actually the Imposing Memory Task, a distinct
secondary Theory-of-Mind measure from the same paper — here both instruments were
independently plausible names for the paper's ToM battery, so the mismatch only showed
up by checking the live item content (story-vignette text, not eye-photo trials) against
what RMET items actually look like, not by the name alone looking obviously wrong.

If you find a mismatch: extract against what the live data actually is (not what the
name implies), set the `instrument` field to the correct instrument name, and log it via
Step 6b so the table name/dictionary Description can be corrected — don't force-fit the
extraction to match the table's name.

## Step 4 — Extract and structure

Build the 4-tab structure (see `references/itemtext_standard.md` for exact columns),
in memory or as a scratch CSV — you don't have to actually create Sheets tabs, just
produce data shaped like them before merging:

- **instrument/instructions** — full instrument name + literal instructions text that
  applies to the entire table regardless of `section_id`.
- **subscale** — optional; the source's own assignment of each item to a subscale, written as a full
  name. Never inferred from wording. See "Subscales" in `references/itemtext_standard.md`.
- **section_id/section_prompt** — only for testlets/shared-passage items, and scoped to
  just the items sharing that `section_id` (e.g. a passage or context given before a
  testlet). If the instrument has no such grouping, still emit one `section_id` per item
  (e.g. `<table>_1`) with a blank `section_prompt`, rather than omitting the column — the
  merge step needs a join key. Never record the same span of source text in both
  `instructions` and `section_prompt` — decide which one it belongs to (whole-table
  framing goes in `instructions`; testlet/passage-specific text goes in `section_prompt`
  only, even if it reads like instructional language) and record it once. See
  `references/itemtext_standard.md` for the full rule. **When a table has more than one
  `section_id`, check whether the framing text actually differs by section before
  defaulting to `instructions`** — e.g. a self-report and parent-report block of the same
  instrument often share near-identical wording that differs only in a few words ("how
  you feel" vs. "how your child feels"). If the wording varies at all across sections,
  that's decisive: it's section-specific and belongs in `section_prompt` for each section,
  never in `instructions`, even if it reads like generic whole-table framing at a glance.
  Only text that is truly identical across every section (or a genuinely single-section
  table with no other candidate text) should go in `instructions`.
- **Some instruments have no item stems at all — do not invent them.** In a
  four-statement-group instrument (SHAI/HAI-18, BDI, and forced-choice scales like the
  NPI-13), an "item" *is* a set of complete alternative statements you choose between;
  there is no question stem. The correct shape is `item_text` **blank** for every row with
  all the words in `option_text` (`aguirre_camacho_2021_shai`,
  `alsuhibani_2022_npi_s3`). `audit_batch.R` will report `100% of rows have blank
  item_text` — that WARN is the expected, correct result here, not something to fix.
  Clinician-rated scales are the neighbouring case and *do* have stems: the domain name is
  the stem and the severity anchors are the options (`alves_2017_hamd17`:
  "Anxiety - Psychic" / "No difficulty", "Tension and irritability", …).

  **The trap:** clinical-assessment websites re-render these instruments as a tidy grid
  with an invented stem per row and the four statements squeezed into short column
  headers. That grid is a *paraphrase*, and transcribing it silently loses wording — a
  first pass at `aguirre_camacho_2021_shai` built from one produced stems that don't exist
  in the instrument, dropped "(of my age)" from item 2, and flattened item 12's "I usually
  think that I am seriously ill" to "Usually". It passed `validate_items.R` and
  `audit_batch.R` cleanly, and was only caught by a human spot-check. **If a source
  presents an instrument as a grid of stems × short anchors, find the instrument's own
  prose form before transcribing.**
- **The converse: do not ship `option_text` alone when the stems exist and are merely one
  hop away.** The blank-`item_text` shape above is correct only where no stem exists. When
  the source's value labels give you anchors but the wording is sitting in the paper's
  instrument appendix, the anchors alone are not worth shipping, and #1770 settled this as
  policy rather than a per-table call. `estevez_2021_*` (8 tables, 82 items, all labelled)
  is the worked example: 77 items get `TOTALMENTE FALSO … TOTALMENTE CIERTO`, a generic
  agreement scale an analyst already infers from `resp ∈ 1..5`; `Tiemp.deb` gets real bin
  edges (`MENOS DE 30 MINUTOS` …) but *not its referent*, because "time spent on what"
  lives in the table name and the deposit description, not in any row you would ship. One
  item of 82 gains something, none gain their question, and all 8 tables would then count
  as "has item text" in the corpus figures. **Build and gate the rows anyway, park them
  under `itemtext/fixes/`, and say in the script header that they exist** — they are the
  right half of a complete instrument, and the later pass that lifts the stems merges them
  with `item_text` filled instead of starting over. The test is not "did the file give me
  any text" but **"does a row we ship carry the item's referent"**: if the answer is no and
  the referent is recoverable elsewhere, hold.
- **When one item code covers several concrete wordings (counterbalanced or randomised
  designs), name the condition and give an example, and say you did.** The schema assumes one
  text per item; some studies break that by design. In `buczel_2022_inoculation_belief` each
  participant saw one of six counterbalanced scenarios, so an item's literal sentence differs
  across respondents. `item_text` there names what the item measures and quotes one scenario as
  an example, disclosed in a `public_note`. Do NOT pick one participant's wording and present it
  as if it were the item. The same applies to piped text (`${Q2}`-style tokens): substitute the
  study's own published placeholder, e.g. `[NAME]`, rather than a value from the data.
- **item/item_text/correct_response** — `item` values must be exactly the ones from
  Step 2's ground truth, not invented. `correct_response` blank when there's no scoring
  key; semicolon-separated when multiple answers are correct (e.g. `A;C`). **When the
  ground-truth `item` values are bare integers** (e.g. `1`, `2`, `3` rather than named
  codes like `q1_anx`), you have to reconstruct which paper item each integer refers to
  — usually by position/order in the instrument. Confirming that `resp`'s type and range
  look plausible for that item (e.g. "a 1–5 Likert item exists") is not sufficient
  validation on its own, since many items in the same instrument share the same response
  range and would pass that check regardless of which one you picked. Before assigning
  `item_text` to a specific bare-integer `item`, cross-check the paper's stated item
  count and presentation order, and any distinguishing wording/position cues (item
  numbering in a table/appendix, subscale grouping, reverse-scored markers) — don't rely
  on range-matching alone. If the mapping is genuinely ambiguous, say so and log it per
  Step 6b rather than guessing.
- **resp/option_text** — `resp` values must be exactly the ones from Step 2's ground
  truth. Map extracted option text onto that existing numeric/ordinal coding — for a
  standard Likert-style instrument this is usually the ascending order the paper
  presents options in, but check against the instrument's known scoring convention
  rather than assuming. When the scoring key can't be recovered (the source only gives
  a categorical/lettered code with no way to tie it to the existing numeric `resp`), put
  the raw option in a `raw_resp` column instead of forcing it into `resp` — see
  `gilbert_meta_11` for a real example of this pattern.

  **Before falling back to `raw_resp`, read the IRW processing script** —
  `data/<table>.py` or `data/<table>.R`. The paper is the authority on what participants
  saw, but the processing script is the authority on **what the integers in the IRW table
  mean**, and it very often contains the literal label→number mapping the paper omits.
  `alasmari_2025_ai_trust_confidence` shipped with `raw_resp` on the grounds that the paper
  never states its 1–4 coding direction, while `data/alasmari_2025_ai_trust_confidence.py`
  defines `RESP_MAP = {not confident: 1, neutral: 2, somewhat confident: 3, very confident:
  4}` outright — and its sibling table from the same paper had already used its own script's
  mapping correctly. Check the script whenever `resp` is numeric but the source only
  discloses labels; `raw_resp` is for when neither source can tie them together.

  **Never add filler score rows to pass the gate.** If the options are printed but neither
  a key nor option codes can be recovered, keep the option rows, leave `resp` and `raw_resp`
  out, and state the gap in the table's `public_note`. The gate then reports a WARN instead
  of a FAIL (Step 5). Try the key first, then `raw_resp`; the documented gap is the last
  resort.

**Match the source's terseness.** Transcribe `instructions`, `section_prompt`,
`item_text`, and `option_text` at the same level of brevity as the source material. If
the paper's instructions are one short sentence, keep it one short sentence — don't
expand it into an explanatory paraphrase. If item stems are terse phrases (e.g. "Felt
nervous"), keep them terse; don't pad them into full explanatory sentences or add
clarifying boilerplate that isn't in the original text. The goal is a literal transcript,
not a rewrite for clarity.

Merge the four pieces (`items` as the base, then `sections`, `instrument`, `responses`,
each via `merge(..., all.x=TRUE)` on shared key columns) into one data frame — this is
what becomes `{table}__items.csv`.

## Step 5 — Validate before writing anything final

**On a published table, run it with `--table-sets`.** Added 2026-09-03. Without it the gate
calls `irw_fetch()`, which EXPORTS THE WHOLE TABLE to compute `unique(item)` and `unique(resp)`
-- a few dozen values. The corpus is 181.8GB against a 200GB/30-day cap, and one round exhausted
it outright on 2026-08-18, so "never `irw_fetch()` merely to satisfy a gate" is a standing rule.
Until this flag existed that rule was unsatisfiable for a live table (`--resp-csv` only helps one
that is not published yet), and in batch_016 five agents resolved the conflict five different
ways -- two skipped the hard gate, two exported, one hand-built a surrogate CSV. Use the flag:
this step only compares sets, so nothing is lost.

```bash
Rscript .claude/skills/irw-auto-itemtext/scripts/validate_items.R <table> <items_csv> --table-sets
```

`--table-sets` and `--resp-csv` are mutually exclusive and the script errors if both are given.
Neither route carries per-item counts; `audit_batch.R` is what checks those.


```bash
Rscript .claude/skills/irw-auto-itemtext/scripts/validate_items.R <table> <candidate_items.csv>
```

For a table in this pipeline, always run it exactly as above — against live
data. `--resp-csv <path>` (and `audit_batch.R`'s `--resp-dir <dir>`) exist for
the `irw-automated-finding` pipeline only, which generates item text at
processing time from a response CSV staged in `automated_finding/irw_output/`
that is not published yet; see that skill's Step 3.5. Don't reach for the flag
here to work around a fetch failure — a local CSV that has drifted from the
live table would make this gate lie.

This is the non-negotiable gate — same logic as `join.R`, but reports the actual
mismatched values instead of just TRUE/FALSE. It checks:
- Required columns present.
- `unique(item)` matches `irw::irw_fetch(table)$item` exactly.
- `unique(resp)` matches `irw::irw_fetch(table)$resp` exactly (skipped, by design, when
  the table uses `raw_resp` instead because no scoring key was recoverable).
- Option rows that carry `option_text` but no `resp` and no `raw_resp`: a **WARN** when the
  table's `public_note` (in the batch's `provenance.csv`, or the file given with
  `--provenance`) says so, a **FAIL** otherwise (ruled 2026-12-22, irw#3564). The note must
  name the gap; a note about something else does not count. `audit_batch.R` applies the
  same rule.

**Also check row count per item** (`table(gt$item)` on the live data) even when the item
*set* matches exactly — a matching set doesn't rule out one item code silently standing
in for two different questions. This caught a real case where one item had 4x the row
count of every other item because it was quietly conflating two distinct questions under
one code; content review alone didn't surface it, the row-count anomaly did.

**Do not force a match.** If the paper discloses a different item count than the live
data (e.g. `fivpei_perrig_2023_attdiff`: 28 items per the paper vs. 21 in the data, noted
in the index sheet), or text can't be fully recovered for every item, emit whatever
partial/defensible structure you have and record the discrepancy per Step 6b — don't
pad, guess, or drop items silently to make the counts line up.

Only once this passes (or the discrepancy is deliberately accepted and logged) does the
CSV get written as `itemtext/itemtables/<table>__items.csv`.

### Step 5b — Verify the item↔text and option↔resp mappings against the data (REQUIRED)

Everything in Step 5 checks *sets*. If `item_text` for items 3 and 5 were swapped, the
item set, the resp set, the row counts and the whole audit still pass — and the table
ships a plausible, confidently-wrong mapping that no downstream check will ever catch.
So mapping is verified separately, against numbers, and the outcome is recorded.

The two mapping axes are defined in the core model above; routes 1–8 below verify
`item_text`↔`item`, route 9 verifies `option_text`↔`resp`, and route 6's reverse-keying
signal touches both. Verify whichever axis carried inference — usually the first, but any
table built from a categorical source whose IRW `resp` is numeric has made a decision on
the second too. **Start by classifying the code derivation (core model §3): if it is
positional, the header diff settles the table faster than any statistical route.**

```bash
Rscript .claude/skills/irw-auto-itemtext/scripts/item_stats.R <table>
```

That prints per-item n, mean, SD and floor/ceiling % from the live data, in the shape
papers publish them. Then look for something in the source to match it against, in
descending order of strength:

1. **Per-item descriptive statistics.** Most validation papers have a table of per-item
   M (SD), floor/ceiling %, item-total correlations or factor loadings. Match it in order.
   Means usually identify each item outright; when two items' means are within ~0.02
   (which happens — `item_stats.R` flags it), **floor/ceiling % is what breaks the tie**.
   Do not declare a match on means alone in that case. Worked example:
   `aguirre_camacho_2021_champion`, where the paper's Table 4 pinned all 8 items and
   separated the near-tied 3-vs-5 and 6-vs-7 pairs.
2. **Per-item response ranges**, whenever an instrument's items do *not* all share one
   scale. The pattern of which items take which range is a structural signature, and it
   needs no published statistics at all. Worked example: `alves_2017_hamd17` — HDRS-17
   assigns 0–4 to items 1,2,3,7–11,15 and 0–2 to the rest, and the live data matched all
   17. Also how the two `abdullah_2024_bsq_*` tables were corroborated.
3. **Published totals and subscale totals.** If the paper reports a total or subscale
   mean/SD/range, compute it from the live items and compare. This settles TWO things at once
   and is often the fastest decisive check: whether your subscale assignment is right, and
   **whether the items are stored raw or already reverse-scored** — because a scale summed in
   the wrong direction misses the published mean by a wide, obvious margin. Worked example:
   `buzgova_2023_lsita`'s raw column sum gives 36.30 / SD 8.68 / range 12-62 against a
   published 36.34 / 8.66 / 12-62, so the four canonical reverse items must already be
   reversed in the table. `buzgova_2023_gds` was settled the same way against the GDS-15's
   published 0-4 "normal" band (mean 3.44, 72.9% inside it; the flipped reading would put the
   average community-dwelling respondent in the severe range). Sum the live
   items you assigned to each subscale and compare. This pins subscale *membership* and
   the numbering at subscale boundaries, but not order within a subscale — record it as
   partial. Worked example: `aguirre_camacho_2021_shai`.
4. **A parameter the item text itself implies.** If each item's text states quantities
   that imply a difficulty/rate/dose, compute it and check the responses track it. This
   is the strongest route when it applies. Worked example: `allen_2025_delaydiscount`,
   where each Kirby MCQ item implies `k=(LDR-SIR)/(SIR*delay)`; the proportion choosing
   the delayed reward correlated with k at Spearman +0.96 across 27 items.
5. **Subscale block structure**, via
   `Rscript .claude/skills/irw-auto-itemtext/scripts/mapping_structure.R <table> <group1> <group2> …`.
   Most multi-subscale instruments have a published, fixed item-number→subscale
   assignment, which is a testable prediction about the data: same-subscale items should
   intercorrelate most. Worked examples: `alexander_2017_dsi` (21/23 — good enough to
   verify a `reconstructed` mapping), `algner2022_mimi16` (15/16). **Know when this test
   is underpowered**: it cannot separate facets that are nearly collinear, and a low
   score then is NOT evidence of a bad mapping — `alsuhibani_2022_gcbs` scored 8/15 only
   because the GCBS is dominated by a general factor (rival-facet r = 0.45–0.64), and
   `algner2022_uwes` scored 6/9 because UWES dedication and absorption overlap. Say which
   it is rather than reporting the fraction bare.
6. **Keying polarity.** On a scale with reverse-worded items whose data are still raw, the
   sign pattern in the correlation matrix reveals each item's polarity class. Worked
   example: `algner2022_cse`, where CSE1 correlated +0.31…+0.45 with every odd item and
   −0.06…−0.36 with every even one, exactly the canonical CSES odd-positive/even-negative
   keying. Verifies polarity per item, not order within a polarity class. Same idea pins
   the reverse-keyed triple {3,4,26} in `altahla_2024_whoqol`.
   **Reverse-coding status is a property of the TABLE, not of the instrument — check it every
   time.** The corpus already holds the same instrument stored both ways: WHOQOL-BREF's canonical
   reverse triple (items 3 pain, 4 medical treatment, 26 negative feelings) is stored RAW in
   `altahla_2024_whoqol` (item 4 has the table's only negative item-total) and stored ALREADY
   REVERSED in `burkert_2019_whoqol_bref`, where LQ3/LQ4/LQ26 correlate +0.39/+0.34/+0.53 with the
   other 23 items and 66% of respondents sit at LQ4=5 — impossible for "extremely dependent on
   medical treatment" in a general-population sample. In the second case the stored direction also
   contradicts the file's own value labels, so the shipped anchors were reversed to match the data.
   Never carry a reverse-key assumption from the instrument, a sibling table, or a previous study.

7. **A marker item.** Some instruments have one item whose distribution is unmistakable —
   EPDS item 10 (self-harm) must be the least endorsed in any community sample
   (`almuqbil_2022_epds`: 0.44 with 73.9% at zero, against 0.80–1.77 for the rest). Pins
   that one item.
8. **Semantic coherence of the response distribution**, when the resp scale is
   diagnostic of content (frequencies, counts, difficulty). Rules out a random
   permutation; doesn't prove adjacent items aren't swapped. Worked example:
   `ahmed_2019_food_consumption`, where days-per-week consumption ordered maize 5.01 >
   … > milk 1.20 exactly as food groups should.
9. **Response-frequency matching**, for the *other* mapping axis — `option_text`↔`resp`
   rather than `item_text`↔`item`. Whenever the source data file stores **labels** while
   the IRW table stores **integers**, count each label per item in the source and each
   integer per item in the live table: a correct mapping matches cell for cell, and a
   flipped direction or any permuted level breaks it immediately. This is decisive, not
   circumstantial. Worked example: `alasmari_2025_ai_trust_confidence`, whose raw S1
   `.xlsx` holds "not confident"/"neutral"/… and whose live table holds 1–4 — all 16
   item × level counts matched exactly (e.g. 25/83/156/71 raw vs 25/83/156/71 live),
   confirming `neutral = 2` sits between "not confident" and "somewhat confident" rather
   than at an end.

   **Use this to check the processing script rather than trust it.** `data/<table>.py|R`
   tells you what the mapping is *meant* to be; only the counts show what actually
   produced the live data. Reach for it any time a table was built from a categorical
   source, and especially before converting a `raw_resp` table to `resp`.

**Check for two exemptions first — both are stronger than any statistic and cost nothing:**

- **Self-describing item codes.** If the code names its own content (`TLXEffort`,
  `increase_cancer_risk`, `afraid`, or a Stroop stimulus word like `ALCOHOL`), a
  permutation is impossible without being self-evident. 7 of the 50 audited tables were
  exempt on this ground alone.
- **Explicit code labels in the paper.** If the paper's item table prefixes each item with
  the very code the data uses (`alomari_2025_student_questionnaire`: "Q1: I believe that
  this teaching model…" against columns `Q1`..`Q15`), the tie is a label match, not an
  order inference.

**Prefer the source labels over every statistical route, and check them at both levels.**
A `.sav`/`.xlsx` that labels its columns ties code to text at the source, which is stronger
than any inference this step can test. Three things make that tie verifiable rather than
assumed, and all three are cheap:

- **Check variable labels AND value labels.** `alsuhibani_2022_npi_s3`'s variable labels are
  bare column names, while its *value* labels carry the paired forced-choice statements. "The
  file has no item text" is a claim about the level you looked at.
- **Read how the processing script derives the IRW code**, because that is where the tie can
  break. Three patterns, in ascending risk: the code IS the source column name (nothing to get
  wrong); a number-preserving rename (`LOC1` -> `LOC_01`, `BBASAL_3` -> `barthel_3`, mechanical,
  just read the dict); or **positional assignment** (`df.columns = ["id"] + ITEMS + ...`, or
  `f"{prefix}{i+1}"` over a column-index range), where the code keeps no trace of the source
  name and a shifted range is undetectable from the output alone. 10 of the 50 audited tables
  are positional, and every mapping defect found in the batch_003/005 review was one of them.
  For positional codes, diff the shipped `item_text` against the source header at that position
  — mechanical, and it settles the table outright.
- **Watch for truncation and artifacts.** Label fields have hard caps and long items hit them:
  **SPSS truncates variable labels at 255 characters** (9 labels in
  `amarilla_2020_hip_fracture`'s file sit at the cap, e.g. `RMH3_BASAL` ends mid-phrase at
  "...felt calm & peaceful? (prior"), and **Stata truncates at 80** — which bites much sooner.
  When a `.dta` label is truncated, the study's own **do-file** usually carries the full text in
  its `label variable` statements, and that is still a level-1 source; `audretsch_2021_
  entrepreneurial_ecosystems` was recovered that way from its S3 File. So for long items the
  label may be a *prefix*, and anything shipped beyond it came from somewhere you must name. Labels also carry wave suffixes ("prior hip fracture"),
  leading numbering ("1. "), A-/B- markers, and spreadsheet concatenation artifacts — strip
  those deliberately, and say so in provenance.

And before reaching for statistics at all, **re-check whether the source data file has
variable labels** — the sweep found `alsuhibani_2022_gcbs` had been extracted from the
paper as `paper_explicit` when the study's own `.sav` files labelled every GCBS item, which
both settled the mapping and caught a wording error ('rumors' where the study wrote
'rumours').

Two traps:

- **Match the right subset.** A paper's per-item table almost always describes one wave
  (usually baseline) or one subsample, while the IRW table may pool several.
  `item_stats.R` splits by wave for this reason. Pooled-vs-single-wave comparison
  produces spurious near-misses — `champion` reads 3.60 pooled vs 3.62 at wave 0.
- **Expect small residuals** where the paper analyzed an imputed file and the IRW script
  dropped imputed cells, or vice versa. Order and relative spacing are the signal, not
  the third decimal.

**The exemption is earned by the code derivation, not by `mapping_basis`.** Writing
`data_labels` in provenance does not exempt anything: it says where the *words* came from,
not how the *code* was assigned, and those fail independently (core model §3). Ask which of
the three derivation patterns the processing script uses, and exempt only the first two:

| the script does | exempt? | what to record |
|---|---|---|
| `item` IS the source column name | yes | name the label level you read — variable labels, value labels, header row *n* |
| number-preserving rename (`LOC1` → `LOC_01`) | yes | name the label, and the rename |
| **positional assignment** (`enumerate`, `range(a,b)`, `df.columns[i:j]`, `row_number()`, `f"item_{i+1}"`) | **no** | diff the shipped `item_text` against the source header at each position, and record the count |

For the third, the code keeps no trace of the source name and a shifted range is
undetectable from the output alone, so there is nothing at the source to be authoritative
— `cfi_7` and `item_5` appear in no source file. The header diff is mechanical and settles
the table outright; run it rather than asserting an exemption the source cannot grant.
This is core model §3 restated at the point of decision — the two used to disagree, and
Step 5b was the one that was wrong.

**Every other `mapping_basis` requires a route from the list above.** Record the outcome as a row in
`itemtext/mapping_verification.csv` (`table,batch,mapping_basis,uploaded,route,status,evidence`)
with `status` one of `VERIFIED` / `PARTIAL` / `NO_ROUTE` / `NOT_NEEDED`, and `evidence`
stating the actual numbers compared.

**`evidence` names what you read; it never restates the rule.** "The source file's own
variable labels tie code to text, so the mapping is authoritative at the source" is the
exemption's definition, not evidence for it, and a row carrying only that has recorded
nothing. Say which file, which level, and how many items reconciled — "header row 1 of the
Qualtrics export, 20/20 verbatim"; "the .sav's variable labels, 19/19"; "row 2 of the
workbook reads `Schutte_1`.., copied to lowercase". If the batch's `provenance.csv` note
already says this, quote it rather than writing something weaker: provenance is the fuller
record, and the ledger should not disagree with it.

**Check `queue_state.csv` before writing any row.** A `blocked` or `failed` table has no
live item text, so it cannot carry a verification outcome of any kind; rows have been
written exempting text that never shipped.

**`VERIFIED` has a strict meaning: the route distinguishes every item from every other
item.** If it pins a polarity class, a subscale, a block, a direction, or some of the
positions, that is `PARTIAL` — however strong the evidence is for the part it does pin.
`bang_2023_self_esteem` shipped as VERIFIED while its own evidence string said the routes
pin polarity class and one item's position but *not* the order within each polarity class;
the status field is self-reported and it inflates. Say in the evidence what the route does
NOT establish, then pick the status to match that sentence. `lint_verification.R` flags
rows whose evidence hedges while the status claims VERIFIED.

**Write the check as a script, not only as prose — `verify_<table>.R`, in the batch
directory, for every table that is not `data_labels`.** An `evidence` string cannot be
re-run: checking it means rebuilding the analysis from the source, which is what made
triaging batches 006-010 slow. Copy `references/verify_template.R`; the contract is that
the script fetches its own data, prints the numbers it compares, and ends with exactly
`VERDICT: PASS` or `VERDICT: FAIL`. Verify the mapping, not the plumbing: a script that
re-checks item counts is worse than none, because `validate_items.R` already did that and
the result *looks* like evidence. `verify_batch.R <batch_dir>` runs them all. **`NO_ROUTE` is a legitimate outcome** — a source
with no per-item statistics, no range structure and no subscale totals cannot be checked,
and saying so is required rather than letting "couldn't check" read as "checked". A
`NO_ROUTE` table on an inferred `mapping_basis` should carry a `public_note` and is a
candidate for holding back from upload (see `abdullah_2024_hpbbloat_stress`).

## Step 6 — Write the output

```r
write.csv(items, file = "itemtables/<table>__items.csv", row.names = FALSE)
```

Written into `itemtext/itemtables/` (not the `itemtext/` root) — this is where the
upload step expects to find files (`red_up itemtables`). Don't upload automatically;
that's a separate, explicit step (see "Uploading", below) since it pushes to the shared
item-text dataset on Redivis (`datapages/irw_text:next` today; see the note on shards
under "Uploading").

### Step 6b — Logging discrepancies (no Sheets-write tool available)

There is no tool that can write into the index workbook's NOTES column directly — same
gap as Step 1's cross-check tabs, just on the write side. When validation surfaces a
real discrepancy (item-count mismatch, partial coverage, source inaccessible), append a
row to `itemtext/itemtables/pending_index_notes.csv` (columns: `table,note,status`;
create the file with a header if it doesn't exist yet). `status` is one of `pending`
(extractable, just not done yet), `blocked` (needs something IRW doesn't have — author
contact, a paywalled book chapter, a source that never published the items), `excluded`
(a decision, never to be re-queued — see the two standing-exclusion sections above),
`note_only` (item text is written; the row is a caveat about the table, not a gap), or
`resolved` (was a gap, since filled). Only `excluded` is permanent; keep it in sync with
`extraction_batches/queue_state.csv` and tell the user what to paste into Sheet1's
NOTES column — don't claim the index sheet was updated. This is a standing, cumulative
file like `automated_finding/license_blocked_candidates.csv` — append to it across
batches, don't delete it once a batch is written up; only remove a row once the user
confirms they've pasted it into the actual sheet.

### Step 6c — Record how the item text was matched to the item codes

**Every extraction must record its provenance**, because neither `validate_items.R`
nor `audit_batch.R` can tell a verified mapping from a guessed one — both only check
that the *set* of item/resp values matches. A table whose item text came verbatim from
the source data file's own variable labels and a table whose text was aligned by
assuming the paper lists items in code order look identical to both scripts. Without a
structured record, that difference survives only as prose in `notes.csv`, if at all.

Append a row to `itemtables/batch_<NNN>/provenance.csv` (columns:
`table,mapping_basis,text_source,source_ref,note,public_note,uploaded`; create with a
header if it doesn't exist) for **every** table, not just problematic ones. `uploaded`
is the date the table was pushed to Redivis, or `unrecorded` when that date is not
recoverable. It is the record of *when*; **whether** a table is live is not stored here
at all — it is read from `live_tables.csv` (see the wrap-up step below and #1828).

`mapping_basis` — how each `item` code was tied to its `item_text`:
- `data_labels` — the source data file's own variable labels / column headers tie code
  to text. No inference. This is the strongest case and worth actively seeking: `.sav`,
  `.xlsx` and Google Forms exports frequently carry it (see `agogue_2020`, and most of
  the `alsuhibani_2022_*` / `amarilla_2020_*` / `ali_2021_*` tables).
- `paper_explicit` — the paper reproduces items alongside numbering/codes that match
  the live data's codes.
- `paper_order` — the paper lists the items but ties them to nothing; alignment is
  *inferred* from presentation order. Defensible, but say so.
- `reconstructed` — codes carry no ordering information (bare integers, or a renumbered
  final form); the mapping was rebuilt from other evidence.
- `unknown` — not established. Use this honestly rather than guessing; it marks the
  table for re-checking.

`mapping_basis` records *how* the mapping was arrived at; Step 5b records whether it was
then **checked against the data**. They are independent, and the pair is what tells you
how much to trust a table: `paper_explicit` + `NO_ROUTE` can still be a numeric
correspondence nobody verified (this was true of `aguirre_camacho_2021_champion` until its
Table 4 was matched), while `paper_order` + `VERIFIED` is solid. Anything other than
`data_labels` must have a `mapping_verification.csv` row before it is promoted to `clean/`.

`text_source` — where the words themselves came from:
- `study_materials` — this study's own paper, supplement, questionnaire, or data file.
- `canonical_instrument` — the published original instrument, not this study's materials.
- `translated_substitute` — a different language version than the one administered. Since
  2026-09-01 this is the FALLBACK only, for when the administered original cannot be
  recovered at all; the default is to ship the administered wording with English in the
  `_translated` columns (core model section 4).
- `unknown`.

`translation_source` — where the English came from. **The allowed values are in
`itemtext/provenance_vocab.csv`, not here**; `Rscript itemtext/check_provenance.R`
validates every provenance file against it and exits non-zero on an unknown value.

It is **required on every `text_source=translated_substitute` row** (enforced 2026-09-06,
irw#1970) — a blank there fails the check, and so does a provenance file that lacks the
column while carrying such a row. The reason is the whole point of the field: normally it
describes the `_translated` columns, but under the fallback the English sits in the BASE
fields, so it is the only thing separating a table whose English is the study's own
rendering (nothing owed) from one this project wrote (a line on the public issues page is
owed, under the 2026-09-02 ruling). Answer it from what you actually did: the instrument
publisher's English is `official_instrument_english`, a rendering out of this study's
paper, deposit or variable labels is `study_supplied`, another paper's printed English for
the same instrument is `third_party_english`, item text and option text from different
kinds of source is `mixed` (say which in the note), and English you produced is
`machine_translation` no matter how it was produced.

`key_source` — where `correct_response` came from, when a table has one. Allowed values
live in `itemtext/provenance_vocab.csv` alongside `translation_source`, and
`check_provenance.R` enforces both.

- `source_published` — the source states which response is correct; `correct_response`
  transcribes it.
- `derived_from_responses` — no published key existed and it was solved from the response
  data by this project. **Added 2026-09-03 after `mgkt`**, whose codebook prints each
  question's ten alternatives but never says which five are correct; the key was recovered
  by least squares (weights exactly +1/-1, reproducing every stored score to 5e-14). The
  evidence being strong is not the point: this is IRW-generated content in a content field,
  indistinguishable to a reader from a key the study published, so it is disclosed exactly
  as a machine translation is. Say in the `note` HOW it was derived and how well it
  reproduces, so a reader can judge it.
- `read_from_stimulus` — no published key existed, but the answer is legible in the
  stimulus IRW already hosts. **Added 2026-09-18 on `gilbert_meta_70` (irw#1945)**, a Hindi
  standard-1/2 assessment whose deposit leaves the scoring workbook's "Answer Details"
  column empty for all eleven std12 items, while the booklet prints sentence-completions
  against three single-word options where only one reading is grammatical, and
  comprehension questions whose answers appear verbatim in the passage on the same page.
  The previous vocabulary had no way to record this: it is not `source_published`, because
  the source published a question and not an answer, and it is not
  `derived_from_responses`, whose own definition is a key solved from response data. Left
  unrecordable, six recoverable keys were shipped blank rather than mislabelled.
  **Same disclosure class as the other two** — IRW, not the study, is asserting which
  response is correct, and the column does not show a reader which — so it requires an
  entry on the public issues page. Two conditions: say in the `note` which stimulus each
  key was read from, and use it **only where the reading is forced**. Where a competent
  reader of the language could disagree, leave the key blank; this value records
  transcription of an unambiguous answer, not adjudication of a plausible one.
- empty — no `correct_response`, or the instrument has no correct answer at all.

`description_source` — who wrote the descriptions of figures, graphs, tables, equations or
diagrams that sit in `item_text`, when there are any. Allowed values in
`itemtext/provenance_vocab.csv`; `check_provenance.R` enforces them. **Added 2026-09-11 on
#1848** (ENEM 2023), where INEP's accessibility booklet describes most figures itself but five
items needed descriptions written here.

- `source_published` — every description is the source's own wording.
- `partly_generated` — at least one was written by this project. The rules, all enforced by
  `check_provenance.R` against the `__items.csv` beside the provenance file:
  generated descriptions go in `item_text` / `item_text_translated` **only**, each marked
  inline (`(AI-generated)` in English, the source-language equivalent in the base field), and
  **never in `option_text`**. When printed options carry no text at all (bare graphs), leave
  `option_text` blank rather than describing them: a generated label on a response category
  gets joined to `resp` and read as printed, and the marker does nothing for a merge.
  Disclosed on the public issues page, exactly as `machine_translation` is.
- empty — no descriptions of non-text content.

`machine_translation` means this project generated the English rather than the study's
authors. That obliges an entry on the public issues page — ratified 2026-09-02 — and
`check_issues_page.R` now reports those tables as DUE until one exists.

`public_note`, when non-empty, is a one-sentence caveat written for the public issues
page, used verbatim and always emitted regardless of the other fields — use it for
caveats orthogonal to provenance (e.g. `aguirre_camacho_2021_champion`, whose item text
is correctly sourced but whose scale anchors are in a different language than its items).

Then generate draft callouts for the public page:
```bash
Rscript .claude/skills/irw-auto-itemtext/scripts/draft_issues_qmd.R itemtables/batch_<NNN>
```
This writes `fixes/itemtext_issues_draft.md`. The script itself only drafts — **you then
apply the edit directly** to `itemtext_issues.qmd` in the separate site checkout
(`irw/irw_site/`, a sibling of `irw/src/`, so `../../irw_site/` from `itemtext/` — note
it is NOT `../irw_site/`). Confirmed with the user 2026-08-18, replacing the earlier
draft-and-human-pastes rule.

The draft is a starting point, not the text to paste:

- **Apply the issues-page bar yourself.** The page lists concrete text-vs-table
  mismatches, not gaps the source never published. A caveat that amounts to "the source
  never printed the anchors" does not earn an entry; "the canonical prompt we shipped
  describes a face-to-face session the study ran online" does. Record in the round's
  `round_log.md` entry which drafts you dropped and why — batch_006 dropped 3 of 10 and
  batch_007 2 of 12 on this basis.
- **The script emits a callout for BLOCKED tables too**, templated from their empty
  provenance fields, which reads as "the origin of the item text was not recorded" for a
  table that shipped no item text at all. Always drop those. It has happened in both
  rounds run so far.
- **Rewrite the prose.** The templated sentences are conservative to the point of being
  alarming, and several read worse than the underlying situation. Where you verified a
  claim with numbers, put the numbers in the callout — a reader can act on "correlates
  0.88-0.90 with the other two amotivation items" and cannot act on "looks unreliable".
- **Write the note when the table goes live, not when the batch is triaged.** The page
  describes the data a reader can actually fetch, so a table whose `uploaded` stamp is
  still blank gets no entry yet — but that means the note is owed *later*, and nothing
  else will remind you. See the post-upload check under "Uploading" below; it exists
  because three tables (`emidy2024_fevs`, `mohammed_2021_job_satisfaction`,
  `himmelstein-impossible_question-2025`) shipped with a written `public_note` that never
  reached the page, each uploaded in a commit separate from its batch triage.
- **The page is generated from a YAML list, not hand-written callouts.** Since 2026-09-01
  `itemtext_issues.qmd` holds one `issues` list inside an R `yaml.load(r"---( ... )---")`
  block and renders it as a searchable table; the old `::: {.g-col-4 .dataset-item}` /
  `.callout-warning` blocks are gone. Append entries as

  ```yaml
  - table: some_table_name
    issue: |-
      One paragraph, markdown allowed, no trailing period.
  ```

  before the closing `)---")`. Order does not matter — the page sorts by table name. Check
  the YAML still parses (`yaml::yaml.load`) before committing; a stray unquoted `:` or a
  mis-indented block scalar breaks the whole page, not just one entry.
- A note you decide is below the bar goes in `fixes/issues_page_dropped.csv` with a reason,
  so the check below stops re-reporting it. Still log the drop in `round_log.md` too.
- Commit `itemtext_issues.qmd` **by path** in the site repo. That checkout usually has
  other people's in-flight vignette work in it; `git add -A` there will sweep it up.

### Step 6c-bis — The checklist this all reduces to

Before a table leaves your hands, all of these are true and recorded:

1. `validate_items.R` passes (item set, resp set) — hard gate, Step 5.
2. You know which of the three code-derivation patterns applies (core model §3), and for
   positional codes you diffed shipped text against the source header at that position.
3. You used the highest available source (core model §2) and **opened the data file** before
   concluding a better source didn't exist.
4. Every item has an option row for every `resp` level its own respondents used — or the
   gap is a known response-data defect and you said so.
5. `section_id` is a single trivial `<table>_1` unless there is real testlet/passage
   grouping with genuine `section_prompt` text.
6. `item_text` blank where the instrument has no stems; `option_text` blank where no labels
   exist; neither padded with numbers.
7. `resp` is used, not `raw_resp`, unless no scoring key exists anywhere including
   `data/<table>.py|R`. Option rows with neither are a documented gap: named in
   `public_note`, never padded with filler score rows.
8. Every deviation from literal transcription is named in provenance, and every claim in
   the note is one you actually checked.
9. A `mapping_verification.csv` row exists unless `mapping_basis` is `data_labels`, its
   `status` matches what the evidence actually establishes (VERIFIED means every item is
   distinguished from every other), and a re-runnable `verify_<table>.R` sits beside the CSV.
10. `normalize_nulls.R` then `audit_batch.R` run clean, or each WARN is explained;
   `verify_batch.R` and `lint_verification.R` are clean or each flag is explained.
11. `irw-validate` passes over the batch's `*__items.csv` — it checks the table against the
   data standard rather than against its source, and catches the two classes the other
   gates cannot see: a doubled upload (`dup_item_resp`) and two scale directions in one
   table (`resp_ambiguous`).
12. `check_provenance.R` passes — every `translation_source` is in
   `itemtext/provenance_vocab.csv`, every `translated_substitute` row HAS one, and every
   `machine_translation` table has a line on the public issues page. English this project
   generated is always disclosed — until it is **withdrawn**, at which point the entry goes
   away with the wording (a `public_note` opening `IRW does not offer item text for` exempts
   the row, 2026-09-07). Data caveats are the exception: if the entry also records something
   about the response table, rewrite it rather than deleting it.

### Step 6d — Normalize and audit before the batch is considered done

```bash
Rscript .claude/skills/irw-auto-itemtext/scripts/normalize_nulls.R    itemtables/batch_<NNN>
Rscript .claude/skills/irw-auto-itemtext/scripts/audit_batch.R        itemtables/batch_<NNN>
Rscript .claude/skills/irw-auto-itemtext/scripts/verify_batch.R       itemtables/batch_<NNN>
Rscript .claude/skills/irw-auto-itemtext/scripts/lint_verification.R  itemtables/batch_<NNN>

# Added 2026-09-02. The four gates above check a table against its SOURCE -- do the
# item and resp sets match, does the mapping reproduce. These two check it against
# the STANDARD and against the corpus, which nothing in this batch flow did.
irw-validate itemtables/batch_<NNN>/*__items.csv
Rscript check_provenance.R ../../irw_site/itemtext_issues.qmd
```

The last two are the mapping-side gates: `verify_batch.R` re-runs each table's own
`verify_<table>.R`, and `lint_verification.R` checks that no row claims more than its
evidence supports. A FAIL or NO VERDICT means the round's own claim did not reproduce —
read the output before staging that table.

**`lint_verification.R` reads a batch directory via `<batch_dir>/verification_merged.csv`**
— a per-batch extract of that round's `mapping_verification.csv` rows. Batches 006–011 each
carry one; write one for your round too, or lint by passing the central
`itemtext/mapping_verification.csv` path instead. This is not optional bookkeeping: a batch
directory with no `verification_merged.csv` used to be skipped with a bare message, so an
unverified round passed this gate by being invisible rather than by being checked. It is now
reported as an ERROR naming the batch, but the file still has to exist for the round's rows
to actually be linted.

**Re-run the first two after ANY later edit to a CSV**, including a one-line fix made with a
script. Python's `csv` writer and R's `write.csv` disagree about absent values — a
`DictWriter` round-trip turns the bare `NA` token into a quoted `"NA"` string, which
`read.csv` silently reads back as the same value, so nothing downstream complains. Every
manual repair in this pipeline so far has needed a normalize pass afterwards, and one
(a spelling fix to `alsuhibani_2022_gcbs`) sat unnormalized in `batch_004` until a later
sweep caught it.

`normalize_nulls.R` makes the on-disk representation of absent values match the
convention across the 422 published tables (the `NA` token, as `write.csv` emits it).
`audit_batch.R` re-checks the whole batch against live data and flags row-count
anomalies, coverage gaps, and `option_text` padded with its own `resp` value.

**Note for uploads:** the uploader walks a directory recursively. `red_up` excludes
every file that is not `*__items.csv` when the target is an item-text shard and lists
what it excluded, so `notes.csv`, `provenance.csv` and `audit_report.csv` are safe — but
read that exclusion list rather than assuming, and check the target line names an
item-text dataset (`irw_text`, or a later `irw_text_N` — see "Uploading").

## Idempotency & caching

- Never reprocess a table that already has a local `itemtables/{table}__items.csv` or an
  already-populated Sheet1 row, unless told to redo it. **Exception: Audit mode (below)
  deliberately targets already-done tables — that guard protects the queue workflow from
  duplicating in-flight human work and doesn't apply there.**
- Cache fetched PDFs/pages under `itemtext/.cache/<table>/` (gitignored) so retries on
  paywalled/rate-limited sources don't refetch.

## Audit mode — reprocessing tables that already have itemtext

Triggered by **"audit itemtext for X"** / **"audit the itemtext batch"**. Unlike the
queue workflow, this deliberately reprocesses tables that already have a curated Redivis
itemtext entry, to check whether that curation has drifted from the live
`irw::irw_fetch(table)` data. Motivated by
[ben-domingue/irw#1594](https://github.com/ben-domingue/irw/issues/1594) and a follow-up
audit that both found: every time a from-scratch extraction disagreed with existing
curation, the curation was the stale one, not the extraction.

1. **Candidate list** = `irw::irw_list_itemtext_tables()` directly — the ~421 tables that
   already have an itemtext entry. Don't run `list_candidates.R`'s queue diff or check
   Sheet1/index-workbook status for these; that machinery exists to avoid duplicating
   unclaimed human work on new tables and isn't relevant here.
2. **Extract** — same as Steps 2–4 above (fetch the live `item`/`resp` target via
   `table_context.R`, find the source paper, extract and structure). Write the result to
   a staging path, not `itemtext/itemtables/<table>__items.csv` — e.g.
   `itemtext/audit_staging/<table>__items.csv` — so it can never be picked up by a stray
   `red_up itemtables` before review.
3. **Diff** — run:
   ```bash
   Rscript .claude/skills/irw-auto-itemtext/scripts/diff_itemtext.R <table> itemtext/audit_staging/<table>__items.csv itemtext/audit_pending_review/<table>_diff.md
   ```
   This compares the staged extraction against `irw::irw_itemtext(table)` (current
   curation) using the same edit-ratio/Jaccard/resp-set-alignment/swap-tolerant
   instructions-section_prompt logic validated across the 100-table eval, and prints a
   suggested classification (`confirm` or `review`) plus an itemized mismatch list. This
   split is mechanical (similarity thresholds) — treat it as a starting triage, not a
   final answer; every `review` result needs the human judgment call in step 4 below,
   reading the actual mismatches rather than trusting the label. **When eyeballing
   `irw::irw_itemtext()` or `irw::irw_fetch()` output manually (outside the scripts
   above)**, always use `nrow()`/explicit `unique()` on the exact columns needed rather
   than scanning a bare `print()` or `head()` — a tibble's default print truncates to 10
   rows, and a truncated view has caused both a false "mismatch" alarm (an alphabetically-
   first subset of items looked like the wrong instrument until the full set was pulled)
   and an overstated real finding (claiming a field was "entirely missing" when a
   truncated print just hadn't shown the populated rows).
4. **Route the result into one of four statuses** (not just confirm/review — a `review`
   result always resolves into exactly one of green/yellow/red/gray):
   - 🟢 **Green** — `confirm`, or a `review` where the mismatches turn out to be noise
     (e.g. cosmetic wording, not substance). Append one row to
     `itemtext/itemtables/audit_confirmed.csv` (columns `table,date,note`; create with a
     header if it doesn't exist) and stop — no Redivis write, no further action unless
     re-audited later.
   - 🔴 **Red** — the diff shows a genuine, evidence-backed problem with the *curated*
     version (fresh extraction matches a live `irw::irw_fetch(table)` check where curation
     has a gap — missing items, missing `resp` categories, a stale resp range, items that
     don't exist in live data, etc.) that needs human review and likely replacement. File
     a GitHub issue (`gh issue create --repo ben-domingue/irw --label "data fix" --label
     "ITEMS"`, title `` `table_name` <short description> ``, body with Summary/Evidence/
     Recommended fix sections — see #1594/#1600-1607 for the template) **and** list it in
     the batch report. **If the problem looks like it could be systemic** (a mislabeled
     instrument, a swapped dictionary field) rather than a one-off, check sibling tables
     from the same paper/project before writing the issue — every apparent mislabel found
     across this skill's use turned out to be isolated to the one table once siblings were
     checked, so note in the issue whether you verified that (and how), rather than
     leaving it open-ended. **Never run `red_up` on an audit-mode table without the user's
     explicit per-table or per-batch approval first** — filing the issue is not the same
     as approval to replace; an upload replaces a table's entire content (no row-level
     merge), so nothing gets auto-uploaded. Only after explicit approval, copy
     the approved tables' CSVs from `audit_staging/` into a clean temp directory and run
     `red_up <tempdir>`.
   - 🟡 **Yellow** — the curated version is fine to keep as-is, but there's a specific,
     articulable limitation worth telling website users about (e.g. some items aren't
     documented in the one source checked, a translation is independently-derived rather
     than verbatim-sourced) — distinct from red because there's no evidence the curated
     content is *wrong*, just an honest caveat about what was and wasn't confirmed. Draft
     the `.qmd` `.callout-warning` block for `itemtext_issues.qmd` (match the
     existing page's format — see batch01_pilot.md for a worked example), include it in
     the batch report, and apply it to the live page under the same rules as Step 6c —
     direct edits to `itemtext_issues.qmd` are the agreed workflow as of 2026-08-18.
   - ⚪ **Gray** — could not be independently confirmed at all (source blocked, no primary
     material found, or a same-instrument-different-source-language ambiguity like
     `mpsycho_rogers_ocd`'s wording variant) and there's *no evidence either way* — not
     confirmed clean (so not green) and no specific issue to document (so not yellow).
     Log via Step 6b (`itemtext/itemtables/pending_index_notes.csv`) as a candidate for
     retry later with a different source, not as a resolved outcome.
5. **Batch report**: write one `itemtext/audit_batch_reports/batchNN_<label>.md` per
   audit-mode run, using `batch01_pilot.md` as the template — a summary count table, then
   one section per status with the per-table detail (including yellow's ready-to-paste
   website text and red's issue links).

## Batch behavior

- **"Generate item text for X"** — Steps 2–6 for that one table.
- **"Process the itemtext queue"** — Step 1 to get open candidates, then work through
  them one at a time (Steps 2–6 each). Given Step 3's paper/PDF lookup is the slow,
  judgment-heavy part, don't try to batch dozens unattended — process a handful, report
  what landed vs. what's in the "couldn't fully automate" bucket, and let the user
  redirect before continuing.
- **"Audit itemtext"** — same pacing caveat as the queue: Step 3's lookup is still the
  slow part, so process a handful of already-done tables per session (start with a small
  pilot batch before committing to all ~421), write the batch report (green/yellow/red/gray
  breakdown per the Audit mode section above), and let the user redirect rather than
  trying to reprocess everything unattended.

## Expect a real "couldn't fully automate this one" bucket

The validation gate in Step 5 exists precisely because full automation isn't feasible
for every table — some papers simply don't disclose full item text (see
`tables_excluded`'s existing `"couldn't find item text"` entries), some disclose a
different item count than what's in the live data, and some only give categorical
scoring with no recoverable numeric key. **Don't treat anything short of 100% coverage
as a failure of the skill** — a partial extraction with an honest discrepancy note in
`itemtables/pending_index_notes.csv` is a correct outcome, not an incomplete one. Move
on to the next candidate rather than forcing a fabricated match.

## Uploading (separate, explicit step — don't do this automatically)

```bash
red_up itemtables
```

`red_up` sees `*__items.csv` and defaults to the **newest item-text shard** —
`datapages/irw_text:next` today. Redivis caps a dataset at 1000 tables, so item text
shards the way response data does (`irw_text`, `irw_text_2`, …); read the target line
rather than expecting a particular name, and do not "correct" it to `irw_text` if it
names a later shard. It shows the target and the full file list, marks each table NEW or UPDATE, and asks before writing
anything. It uploads only to the draft version, and verifies each table's row count with
a `count(*)` afterwards. Only run this when the user explicitly asks to upload — it's a
shared-system write, same caution as any other Redivis upload in this repo. See
`src/red_up/README.md`.

### After every upload — reconcile the public issues page

Stamp the `uploaded` date into each table's `provenance.csv` row, refresh the
liveness snapshot, then run the reconciler:

```bash
python3 refresh_live_tables.py     # needs Redivis credentials; ~2 API calls
Rscript ../.claude/skills/irw-auto-itemtext/scripts/check_issues_page.R
```

Run the refresh **here**, locally, even though `.github/workflows/itemtext-issues.yml`
runs it daily: that job's token is read-only, so it cannot list a draft and carries
the previous snapshot's `draft` rows forward untouched (it prints a `WARNING:` and
the file's header records it). A table you have just uploaded but not released is
therefore only visible to the snapshot after a local, full-scope run.

`uploaded` records **when**, and only that. Whether a table is live is read from
`live_tables.csv` — a committed snapshot of the published (and draft) shards,
because a hand-kept liveness column has been wrong in both directions:
`himmelstein-admc_raw-2025` read as PENDING while it was live, and 16 rows named
a live table with the column blank (#1828). If the date is genuinely not
recoverable — Redivis cannot supply it, since opening a draft resets every
per-table timestamp — write `unrecorded` rather than a date you know is wrong.

The checker runs without the snapshot, falling back to `uploaded` and saying so,
so it still works with no credentials and no network.

Run from `itemtext/`. It reconciles in **both directions**. Outward, it reads every
`itemtables/batch_*/provenance.csv`, keeps the rows with a non-empty `public_note`, and
reports which of the now-live ones are missing from `../../irw_site/itemtext_issues.qmd`.
Inward, it parses the page's own `- table:` entries and reports the ones whose item text
is not published — the direction the `public_note` filter cannot see, which is how seven
PROMIS entries outlived the wording's withdrawal and two lost carver uploads went
unnoticed for two days (#1985). Exit status is 1 while anything is DUE or ORPHAN, so it
can gate the wrap-up. The categories:

- **DUE** — live and absent. Apply the issues-page bar (Step 6c), then either add the
  entry or record the drop in `fixes/issues_page_dropped.csv`.
- **PENDING** — note written, table not uploaded. Correctly absent; it will turn DUE on
  the upload that stamps it.
- **STAGED** — on the page and in the draft. Correct at the next release; until then
  the page is ahead of what a reader can fetch.
- **CHECK** — on the page, not live, and not in the draft either. The page is describing
  a table nobody can fetch: either it was never uploaded, or it was withdrawn and its
  entry should go with it.
- **STAGED (page-only)** — same, for an entry with no provenance row behind it.
- **ORPHAN** — on the page, and no item text published under that name at all. The page
  is describing wording a reader cannot fetch. Remove the entry, or restage the upload —
  an orphan entry is sometimes the *only* signal an upload was lost, since the internal
  records all say shipped. If the decision is genuinely still open, record it in
  `fixes/issues_page_orphans_ack.csv` (table,reason): that stops it gating, not stops it
  being reported — acknowledged orphans are printed with their reason every run.
  Skipped **loudly** when `live_tables.csv` is absent; it never quietly passes.
- **STAMP OWED** — live in Redivis with no `uploaded` value in any provenance row. Fill
  in the date, or `unrecorded`.
- **GONE** — provenance says uploaded, not live. Recorded withdrawals are counted and
  not listed; what is listed is the remainder, which means an upload did not survive, a
  rename, or a withdrawal nobody wrote down. A withdrawal counts as recorded if the
  `public_note` opens "IRW does not offer item text for" (what
  `tools/withdrawals/withdraw_wording_rights.py` writes) or the `note` opens `WITHDRAWN` (what the
  PROMIS round wrote).

STAMP OWED and GONE do not affect the exit status: they are bookkeeping, not an
unwritten disclosure. They are printed every run so they cannot accumulate silently, which is how
#1828's sixteen built up.

This is the step that closes the loop. Without it a note written at triage time is simply
lost once the upload happens in a later, separate commit — which is how it went wrong for
batches 011, 013 and 014.
