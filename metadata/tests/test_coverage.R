## Run from metadata/: Rscript tests/test_coverage.R
## Stage 17 on a synthetic corpus, offline (--live-from). Checks the two
## 2026-12-22 rulings on #3564: item text is counted over core tables only, and
## the stage prints one headline line that the pipeline workflow can lift.
suppressPackageStartupMessages(library(readr))

tmp <- tempfile("coverage_"); dir.create(tmp)
w <- function(name, df) write_csv(df, file.path(tmp, name))
core <- paste0("zz_fixture_core_", 1:4)
comp <- paste0("zz_fixture_comp_", 1:2)
row <- function(t) data.frame(table = t, BibTex = "@x{}", Derived_License = "CC BY 4.0")
w("metadata.csv", data.frame(table = core, dataset = "irw"))
w("biblio.csv", row(core))
w("comps_metadata.csv", data.frame(table = comp))
w("comps_biblio.csv", row(comp))
## One core table ships item text. So does a comp name, which must not count.
w("itemtext_metadata.csv", data.frame(table = c(core[1], comp[1])))
w("live.csv", data.frame(table = c(core, comp), source = rep(c("core", "comp"), c(4, 2))))

out <- suppressWarnings(system2("Rscript", c("17_coverage.R", "--dir", shQuote(tmp), "--live-from",
                                             shQuote(file.path(tmp, "live.csv"))),
                                stdout = TRUE, stderr = FALSE))
stopifnot(is.null(attr(out, "status")))

m <- read_csv(file.path(tmp, "coverage_matrix.csv"), show_col_types = FALSE,
              col_types = cols(.default = "c"), na = character())
is_core <- m$source == "core"
## Non-core: not_applicable and blank, never unassessed.
stopifnot(all(m$itemtext_status[!is_core] == "not_applicable"),
          all(m$itemtext_shipped[!is_core] == ""))
## Core: as before.
stopifnot(m$itemtext_status[m$table == core[1]] == "shipped",
          m$itemtext_shipped[m$table == core[1]] == "TRUE",
          all(m$itemtext_status[is_core & m$table != core[1]] == "unassessed"))

## The denominator is the 4 core tables: 1 of 4, not 1 of 6.
line <- grep("^  itemtext_shipped", out, value = TRUE)
stopifnot(length(line) == 1L, grepl("^\\s*itemtext_shipped\\s+4\\s+1\\s+3\\s+25$", line))

## The headline: one stdout line, repeated in the report.
head_line <- grep("^Coverage headline: ", out, value = TRUE)
stopifnot(length(head_line) == 1L,
          grepl("script .*, column docs .*, codebook link .*, item text 25% of core tables, [0-9]+ tables with >= 3 gaps$",
                head_line))
report <- readLines(file.path(tmp, "coverage_report.md"))
stopifnot(any(report == paste0("**Headline:** ", sub("^Coverage headline: ", "", head_line), ".")),
          any(grepl("^\\| not_applicable \\| 2 \\|$", report)))

## The workflow's own awk program lifts that line from the bracketed log, and
## prints nothing when stage 17 did not run.
wf <- readLines(file.path("..", ".github", "workflows", "metadata-pipeline.yml"))
prog <- regmatches(wf, regexpr("(?<=headline=\"\\$\\(awk ').*(?=' pipeline\\.log)", wf, perl = TRUE))
stopifnot(length(prog) == 1L)
log <- file.path(tmp, "pipeline.log")
writeLines(c("Coverage headline: outside the block", "--- ADVISORY 17 BEGIN ---", out,
             "--- ADVISORY 17 END ---"), log)
got <- system2("awk", c(shQuote(prog), shQuote(log)), stdout = TRUE)
stopifnot(identical(got, sub("^Coverage headline: ", "", head_line)))
writeLines(c("--- ADVISORY 12 BEGIN ---", "x", "--- ADVISORY 12 END ---"), log)
stopifnot(length(system2("awk", c(shQuote(prog), shQuote(log)), stdout = TRUE)) == 0L)

unlink(tmp, recursive = TRUE)
cat("test_coverage.R: all passed\n")
