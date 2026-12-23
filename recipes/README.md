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

From R, with the irw package (development version):

```r
irw::irw_recipes()                     # what can be built
irw::irw_build("gss_wordsum")          # downloads the recipe, runs it, checks it
irw::irw_build("ess11_pvq21", raw = "ESS11e04_3.zip")   # login-gated source
irw::irw_verify("gss_wordsum", "gss_wordsum.csv")       # check a table built earlier
```

Python lists recipes and checks a table built in R (`irw.recipes()`,
`irw.verify(name, "<name>.csv")`) but does not build tables.

Or run a script directly:

```bash
cd recipes
Rscript gss.R        # downloads from NORC, builds the GSS tables, verifies them
```

Recipes for open sources download the raw file into `raw/`. For a source that
needs an account (ESS), the script's header says what to download and where to
put it. Output CSVs are written to the current folder. `raw/` and output CSVs
are git-ignored.

The fingerprint does not depend on the platform: rows and column names are
sorted byte-wise (`method = "radix"`), not by the locale's collation, and the
CSV is written with `\n` line ends on every OS.

Needs R 4.5 or later (or the `digest` package); SPSS, Stata and SAS sources
also need `haven`.

## Adding one

1. Write `<source>.R`: header (source, citation, why it is a recipe, what the
   user needs, what the output holds), then
   `source("irw_recipe_helpers.R", local = TRUE)`, `recipe_input()` for each
   raw file (under `raw/<folder>/`), the transform, and `recipe_output()` for
   each table. `irw_build()` collects tables only through `recipe_output()`. Build to the current
   data standard (`datastandard.md`) and check the output with `irw-validate`.
2. Verify the result: against IRW's own copy if one exists, otherwise against
   frequencies published by the source. Say which in a comment.
3. Pin the raw-file hash and the fingerprints in the script, run it from an
   empty folder, and confirm every table reports "identical".
4. Add the tables to `manifest.csv`, including `raw_dir` (the folder the
   script reads raw files from; `irw_build(raw = )` copies files there) and
   `resp_sum` and `resp_na` from the script's `expect` list. The packages read
   this file by column name, so add columns freely but never rename or remove
   one.
   Three optional columns give the table its own page on the site, under
   `/tables/<name>/`, in place of a row on the recipes page alone:
   `description` (what the table holds, as on a hosted table's page),
   `citation` and `variables` (the output columns, separated by `; `). A row
   with a `description` gets a page; fill all three for a table IRW used to
   host, so that its old address leads to the recipe.
5. If a table belongs in a collection (depression, math, an exact instrument
   ...), add it to `collections/curated/<slug>.csv` with basis `recipe`. It is
   published apart from the hosted members (`recipe_collection_members` in
   irw_meta), so clients that can only fetch hosted tables never see it; see
   "recipe tables" in `collections/README`.

**Before opening any raw file, read the source's terms for an AI clause.**
Some studies (for example HRS, and reportedly PSID, Add Health, SHARE and UK
Data Service end-user-licence data) forbid AI tools from processing
person-level data. A recipe for such a source may only be written from its
codebook and must be run and verified by a person, with no AI tool able to
see the data.
