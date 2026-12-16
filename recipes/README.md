# Recipes: build-it-yourself IRW tables

Some datasets are free to download but IRW may not repost them: the source has
no licence, or its terms ask users not to redistribute the files. For these,
IRW publishes a **recipe**: an R script that takes the file you get from the
source and builds the same IRW-format table IRW uses.

A recipe never contains data. It contains code and a **fingerprint** of the
finished table (row, person and item counts, and a SHA-256 hash of the
canonical CSV). When you run it, it checks that

1. the raw file you have is the one IRW processed, and
2. the table it built is identical to IRW's.

The list of recipes, sources and fingerprints is `manifest.csv`. The site page
"Build-it-yourself tables" is generated from it.

## Running one

```bash
cd recipes
Rscript gss.R        # downloads from NORC, builds three tables, verifies them
```

Recipes for open sources download the raw file into `raw/`. For a source that
needs an account (ESS), the script's header says what to download and where to
put it. Output CSVs are written to the current folder. `raw/` and output CSVs
are git-ignored.

Needs R 4.5 or later (or the `digest` package); SPSS, Stata and SAS sources
also need `haven`.

## Adding one

1. Write `<source>.R`: header (source, citation, why it is a recipe, what the
   user needs, what the output holds), then `recipe_input()` for each raw file,
   the transform, and `recipe_output()` for each table. Build to the current
   data standard (`datastandard.md`) and check the output with `irw-validate`.
2. Verify the result: against IRW's own copy if one exists, otherwise against
   frequencies published by the source. Say which in a comment.
3. Pin the raw-file hash and the fingerprints in the script, run it from an
   empty folder, and confirm every table reports "identical".
4. Add the tables to `manifest.csv`.

**Before opening any raw file, read the source's terms for an AI clause.**
Some studies (for example HRS, and reportedly PSID, Add Health, SHARE and UK
Data Service end-user-licence data) forbid AI tools from processing
person-level data. A recipe for such a source may only be written from its
codebook and must be run and verified by a person, with no AI tool able to
see the data.
