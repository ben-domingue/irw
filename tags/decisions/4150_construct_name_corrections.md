# Correcting a Sheet construct name at export (#4150)

Decided by Ben, 2026-12-25.

**The problem.** 39 rows of the tags Sheet hold the title of the study as the construct name. The collection rules read that column, so every table of such a study joined whatever collection its title mentioned. An automated row cannot replace a human cell (#1723), and the Sheet is not writable from code.

**The rule.** `tags/construct_name_corrections.csv` records, per table, the Sheet value being replaced and the name to publish. `03_tags.R` applies a row only while the Sheet cell still holds exactly that value. Any later edit in the Sheet wins, and the run prints the correction as not applied.

**Scope.** For construct names that are demonstrably not a construct, such as a study title. It is not a way to prefer one reasonable name over another: `1850_tags_are_living.md` applies.

**Reverting.** Delete the row and run the pipeline. Applied corrections are listed under `construct name` in the tags provenance file.

**Rejected.** Handing over 39 cells to paste into the Sheet.
