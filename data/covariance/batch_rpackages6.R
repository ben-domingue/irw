## Covariance family (irw_cov, source = "cov"): published matrices from eight R
## packages not looked at before 2026-12-24 (#3582). Read from pinned CRAN
## source tarballs: data files are loaded, vignettes are parsed as text, and
## nothing is installed or run.
##
##  - SIN 0.6 (GPL (>= 2)): school grades, blood pressure, glucose control,
##    infant blood counts, publishing productivity, U.S. colleges 1992 and 1993.
##    SIN stores means of 0 and SDs of 1 when its source prints none; those
##    placeholders are not written. Its ambition, blauduncan, anxietyanger and
##    stressful objects are already in the family (kerckhoff_1974_ambition7,
##    blau_1967_occupation5, cox_1996_anger4, cox_1996_coping4).
##  - Lambda4 3.0 (GPL-2): WAIS subtests (Wechsler, 1955) and De Leeuw's (1983)
##    political survey items.
##  - equaltestMI 0.6.1 (GPL-3): Lee & Al Otaiba (2015), four groups. The help
##    page swaps two group sizes (boys eligible 65, girls ineligible 175) and
##    misprints two others; the n here are the article's (author manuscript
##    PMC4349494, Table 1): 78, 174, 65, 145, total 462. The script checks that
##    the packaged covariances give back the article's Table 1 correlations.
##  - mulSEM 1.2 (GPL (>= 2)): Chittum et al. (2019) and Thorndike (2000).
##  - sca 0.9-3 (GPL (>= 2)): hearing loss (Jackson, 1991), reflexes (Jolliffe, 2002).
##  - Correlplot 1.1.3 (GPL (>= 2)): physiological variables (Hills, 1969).
##  - SEMsens 1.5.5 (GPL-3): matrices typed into three vignettes: Smith & Sivo
##    (2012), Hom & Kinicki (2001), Kim & Schatschneider (2017).
##  - OpenMx 2.22.11 (Apache License 2.0): inst/models/nightly/MIMIC.R, social
##    status and participation, N = 530. The file names no source; SIN's
##    socstatus is the same matrix to two decimals and cites Whittaker (1990,
##    p. 327), a sample of 530 women. The three-decimal copy is used.
##
## Per the IRW licensing summary table, data shipped in a GPL (or Apache)
## package may be reshared modified, with a notice of modification and its
## date, under the same licence.
##
## Modification (2026-12-24): reshaped to the long lower-triangle layout in
## data/covariance/README.md; matrices without variable names get V1, V2, ...
## No value is changed.
##
## Usage:  Rscript data/covariance/batch_rpackages6.R <out dir>

args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 1) stop("usage: Rscript batch_rpackages6.R <out dir>")
out <- args[1]
dir.create(out, showWarnings = FALSE, recursive = TRUE)
cache <- file.path(tempdir(), "cov_tarballs")
dir.create(cache, showWarnings = FALSE)

member <- function(pkg, version, file) {
  dest <- file.path(cache, paste0(pkg, "_", version, ".tar.gz"))
  if (!file.exists(dest)) {
    ok <- FALSE
    for (u in c(sprintf("https://cloud.r-project.org/src/contrib/%s_%s.tar.gz", pkg, version),
                sprintf("https://cloud.r-project.org/src/contrib/Archive/%s/%s_%s.tar.gz", pkg, pkg, version)))
      if (system2("curl", c("-4", "-sfL", "-m", "300", "-o", shQuote(dest), shQuote(u))) == 0) { ok <- TRUE; break }
    if (!ok) stop("could not download ", pkg, " ", version)
  }
  exdir <- file.path(cache, paste0(pkg, "_", version))
  utils::untar(dest, files = file.path(pkg, file), exdir = exdir)
  file.path(exdir, pkg, file)
}
rda <- function(pkg, version, object) {
  e <- new.env()
  load(member(pkg, version, file.path("data", paste0(object, ".rda"))), envir = e)
  get(object, envir = e)
}
exact <- function(x) {
  s <- formatC(x, digits = 15, format = "g")
  redo <- as.numeric(s) != x
  s[redo] <- formatC(x[redo], digits = 17, format = "g")
  trimws(s)
}
to_long <- function(m, stat, n, mean = NULL, sd = NULL, group = NULL) {
  m <- as.matrix(m); v <- colnames(m)
  if (is.null(v) || anyDuplicated(v)) stop("matrix needs unique column names")
  if (anyNA(m)) stop("blank cell")
  if (!isTRUE(all.equal(unname(m), unname(t(m)), tolerance = 0))) stop("matrix is not symmetric")
  if (stat == "cor" && !all(diag(m) == 1)) stop("diagonal is not 1")
  idx <- which(lower.tri(m, diag = TRUE), arr.ind = TRUE)
  idx <- idx[order(idx[, "row"], idx[, "col"]), , drop = FALSE]
  d <- data.frame(stat = stat, var1 = v[idx[, "row"]], var2 = v[idx[, "col"]],
                  value = exact(m[idx]), n = as.integer(n), stringsAsFactors = FALSE)
  for (s in c("mean", "sd")) {
    x <- get(s)
    if (is.null(x)) next
    stopifnot(!is.null(names(x)), all(names(x) %in% v))
    d <- rbind(d, data.frame(stat = s, var1 = names(x), var2 = "", value = exact(unname(x)),
                             n = as.integer(n), stringsAsFactors = FALSE))
  }
  if (!is.null(group)) d$group <- group
  d
}
write_table <- function(df, table)
  utils::write.csv(df, file.path(out, paste0(table, ".csv")), row.names = FALSE, na = "")
numbers <- function(txt) {
  txt <- gsub("#[^\n]*", "", paste(txt, collapse = "\n"))
  as.numeric(regmatches(txt, gregexpr("-?[0-9]*\\.?[0-9]+", txt))[[1]])
}
quoted <- function(txt) gsub('"', "", regmatches(txt, gregexpr('"[^"]*"', txt))[[1]])
## text between the first match of `from` and the next `to` (fixed string)
between <- function(txt, from, to) {
  txt <- paste(txt, collapse = "\n")
  a <- regexpr(from, txt, fixed = TRUE)
  if (a < 0) stop("not found: ", from)
  rest <- substring(txt, a + nchar(from))
  substring(rest, 1, regexpr(to, rest, fixed = TRUE) - 1)
}
## lower triangle including the diagonal, typed row by row
by_rows <- function(x, v) {
  p <- length(v); stopifnot(length(x) == p * (p + 1) / 2)
  m <- matrix(0, p, p, dimnames = list(v, v))
  m[upper.tri(m, diag = TRUE)] <- x
  m[lower.tri(m)] <- t(m)[lower.tri(m)]
  m
}

## --- SIN ---------------------------------------------------------------------
sin_table <- function(object, table, n, mean = FALSE, sd = FALSE) {
  x <- rda("SIN", "0.6", object)
  stopifnot(x$n == n, identical(rownames(x$corr), colnames(x$corr)))
  if (!mean) stopifnot(all(x$means == 0))
  if (!sd) stopifnot(all(x$stddev == 1))
  write_table(to_long(x$corr, "cor", n, mean = if (mean) x$means, sd = if (sd) x$stddev), table)
}
sin_table("grades", "whittaker_1990_schoolgrades6", 220)
sin_table("bloodpressure", "whittaker_1990_bloodpressure6", 98)
sin_table("glucose", "cox_1993_glucose4", 39, mean = TRUE, sd = TRUE)
sin_table("hiv", "roverato_1996_infantblood6", 107, sd = TRUE)
sin_table("pubprod", "rodgers_1989_pubprod7", 162)
sin_table("university1992", "druzdzel_1999_colleges1992x8", 170)
sin_table("university1993", "druzdzel_1999_colleges1993x8", 159)

## --- Lambda4 -----------------------------------------------------------------
wa <- rda("Lambda4", "3.0", "WAIS1955")
stopifnot(all(dim(wa) == 11), is.null(colnames(wa)))
dimnames(wa) <- list(paste0("V", 1:11), paste0("V", 1:11))
write_table(to_long(wa, "cov", 300), "wechsler_1955_wais11")
dl <- rda("Lambda4", "3.0", "TenBerge2004")
stopifnot(all(dim(dl) == 6), is.null(colnames(dl)))
dimnames(dl) <- list(paste0("V", 1:6), paste0("V", 1:6))
write_table(to_long(dl, "cor", 119), "deleeuw_1983_politicalsurvey6")

## --- equaltestMI: Lee & Al Otaiba (2015) -------------------------------------
le <- rda("equaltestMI", "0.6.1", "LeeAlOtaiba")
ns <- c(BoysIneligible = 78, BoysEligible = 174, GirlsIneligible = 65, GirlsEligible = 145)
stopifnot(identical(names(le), c("BoysIneligible", "BoysEligible", "GirlsIneligible", "GirlsEligible")))
## Table 1 of the article (PMC4349494): lower triangles, column by column
paper <- list(
  BoysIneligible  = c(.66, .53, .40, .50, .47, .60, .49, .53, .54, .56, .52, .50, .53, .56, .83),
  BoysEligible    = c(.75, .52, .37, .49, .54, .55, .40, .54, .54, .67, .67, .60, .60, .56, .77),
  GirlsIneligible = c(.63, .41, .24, .38, .33, .54, .34, .38, .38, .53, .58, .61, .60, .67, .82),
  GirlsEligible   = c(.77, .47, .49, .56, .47, .49, .42, .54, .51, .61, .61, .63, .55, .56, .73))
le_out <- do.call(rbind, lapply(names(le), function(g) {
  x <- as.matrix(le[[g]])
  stopifnot(rownames(x)[1] == "Mean", identical(rownames(x)[-1], colnames(x)))
  m <- x[-1, ]
  ## the packaged triangles differ by up to 4e-6 (rounding); the lower one is used
  stopifnot(max(abs(m - t(m))) < 5e-6)
  m[upper.tri(m)] <- t(m)[upper.tri(m)]
  r <- stats::cov2cor(m)
  bad <- which(abs(r[lower.tri(r)] - paper[[g]]) > 0.0051)
  if (length(bad)) cat("Lee & Al Otaiba", g, "cells differing from Table 1:",
                       paste(round(r[lower.tri(r)][bad], 3), "vs", paper[[g]][bad], collapse = "; "), "\n")
  to_long(m, "cov", ns[[g]], mean = x[1, ], group = g)
}))
write_table(le_out, "lee_2015_earlyliteracy6")

## --- mulSEM ------------------------------------------------------------------
ch <- rda("mulSEM", "1.2", "Chittum19"); stopifnot(ch$n == 533)
write_table(to_long(ch$data, "cor", ch$n), "chittum_2019_coursemotivation12")
th <- rda("mulSEM", "1.2", "Thorndike00"); stopifnot(th$n == 679)
write_table(to_long(th$data, "cor", th$n), "thorndike_2000_disgust13")

## --- sca ---------------------------------------------------------------------
tab <- function(f) {
  x <- as.matrix(utils::read.table(member("sca", "0.9-3", file.path("data", f)), header = TRUE))
  rownames(x) <- colnames(x); x
}
write_table(to_long(tab("hearlossC.tab"), "cor", 100), "jackson_1991_hearingloss8")
write_table(to_long(tab("reflexesC.tab"), "cor", 143), "jolliffe_2002_reflexes10")

## --- Correlplot: Hills (1969) ------------------------------------------------
hi <- rda("Correlplot", "1.1.3", "fysiologyR")
stopifnot(all(dim(hi) == 13), is.null(rownames(hi)) || identical(rownames(hi), colnames(hi)))
write_table(to_long(hi, "cor", 48), "hills_1969_physiology13")

## --- SEMsens vignettes -------------------------------------------------------
sm <- readLines(member("SEMsens", "1.5.5", "vignettes/Smith12vignette.Rmd"), warn = FALSE)
v <- quoted(between(sm, "names = c(", ")"))
sds <- stats::setNames(numbers(between(sm, "sds= c(", ")")), v)
stopifnot(length(v) == 6, length(sds) == 6, any(grepl("sample.nobs=517", sm, fixed = TRUE)))
write_table(to_long(by_rows(numbers(between(sm, "lower = '", "'")), v), "cor", 517, sd = sds),
            "smith_2012_onlinepd6")

ki <- readLines(member("SEMsens", "1.5.5", "vignettes/SEMsens.Rmd"), warn = FALSE)
v <- quoted(between(ki, "names = c(", ")"))
sds <- stats::setNames(numbers(between(ki, "sds = c(", ")")), v)
stopifnot(length(v) == 11, length(sds) == 11, any(grepl("sample.nobs = 193", ki, fixed = TRUE)))
write_table(to_long(by_rows(numbers(between(ki, "lower = '", "'")), v), "cor", 193, sd = sds),
            "kim_2017_writing11")

ho <- readLines(member("SEMsens", "1.5.5", "vignettes/Hom-vignette.Rmd"), warn = FALSE)
v <- quoted(between(ho, "colnames(covmat) <- c(", ")"))
x <- numbers(between(ho, "cormat[lower.tri(cormat)] <- c( # add lower triangle data", ")"))
sds <- stats::setNames(numbers(between(ho, "sds <- diag(c(", "))")), v)
stopifnot(length(v) == 29, length(x) == 29 * 28 / 2, length(sds) == 29,
          any(grepl("sample.nobs = 410", ho, fixed = TRUE)),
          sds[["FACES"]] == 1, sds[["Unemployed"]] == 1)
m <- diag(1, 29); m[lower.tri(m)] <- x          # typed column by column
m[upper.tri(m)] <- t(m)[upper.tri(m)]
dimnames(m) <- list(v, v)
## FACES and Unemployed have an SD of exactly 1 in the vignette, which looks
## like a placeholder (a 0/1 variable cannot reach it): no sd row for them.
write_table(to_long(m, "cor", 410, sd = sds[setdiff(v, c("FACES", "Unemployed"))]),
            "hom_2001_jobwithdrawal29")

## --- OpenMx MIMIC.R: social status and participation -------------------------
mi <- readLines(member("OpenMx", "2.22.11", "inst/models/nightly/MIMIC.R"), warn = FALSE)
v <- quoted(between(mi, "manifests = c(", ")"))
x <- numbers(between(mi, "data = structure(c(", ")"))
stopifnot(length(v) == 6, length(x) == 36, any(grepl("numObs = 530", mi, fixed = TRUE)))
m <- matrix(x, 6, 6)
stopifnot(all(m[upper.tri(m)] == 0))
m[upper.tri(m)] <- t(m)[upper.tri(m)]
dimnames(m) <- list(v, v)
stopifnot(max(abs(m - rda("SIN", "0.6", "socstatus")$corr)) < 0.0051)
write_table(to_long(m, "cor", 530), "hodge_1968_socialstatus6")

cat("wrote", length(list.files(out, pattern = "\\.csv$")), "tables to", out, "\n")
