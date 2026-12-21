# IRW recipe: bls_1986_nlscya_piat_math, bls_1986_nlscya_piat_rc,
#             bls_1986_nlscya_piat_rr, bls_1986_nlscya_ppvt
#
# Source:  Children of the NLSY79 (NLSCYA), public-use release, 1979-2020,
#          from the NLS "cohort data" page
#          (https://www.nlsinfo.org/accessing-data-cohorts).
#          Cite: Bureau of Labor Statistics, U.S. Department of Labor, and
#          National Institute for Child Health and Human Development. Children
#          of the NLSY79, 1979-2020. Produced and distributed by the Center for
#          Human Resource Research (CHRR), The Ohio State University.
#          Columbus, OH.
# Why a recipe: the files are free to download with no account, but the NLS
#          program does not grant permission to redistribute extracts, so IRW
#          links to the file and does not repost it.
# Raw file: nlscya_all_1979-2020.zip, 168 MB (downloaded automatically). It
#          holds a 3 GB CSV, which is streamed, not unzipped, when the `unzip`
#          program is on the PATH. Without it, the CSV is extracted into
#          raw/nls/ first (another 3 GB of disk).
# Needs:   data.table; about 6 GB of RAM.
# Output:  the assessments an interviewer gives at home every two years,
#          1986-2014, to the children (aged 3-14) of the NLSY79 women. All four
#          are adaptive (entry by grade or age, basal and ceiling); paper and
#          pencil until 1992, computer-assisted (CAPI) from 1994. PIAT and PPVT
#          are copyrighted tests (now Pearson); the NLS file and these tables
#          hold only the number of the option chosen and the score.
#            _piat_math PIAT Mathematics, 84 four-option items (mat01-mat84)
#            _piat_rc   PIAT Reading Comprehension, 66 items numbered 19-84,
#                       4 pictures (prc19-prc84)
#            _piat_rr   PIAT Reading Recognition, 84 items: 1-9 with 4 options,
#                       10-84 read aloud and scored right/wrong (prr01-prr84)
#            _ppvt      PPVT-R Form L, 175 words, 4 pictures (ppv001-ppv175)
#          id = CPUBID (the same child in every table and round); wave = survey
#          round, 1 = 1986, 2 = 1988, ... 15 = 2014; cov_mode paper or capi;
#          cov_female 1 female, 0 male.
#          resp: 1 if the chosen option is the key; where the source has no
#          option (Reading Recognition items 10-84 always, items 1-9 in
#          1986-1992), the official right/wrong mark. resp_raw: option chosen
#          1-4, or -1 refusal, -2 don't know, 99 early termination (2010-2014),
#          all three scored 0 as the source does; empty where there is no
#          option.
#          Keys are not printed by NLS (except PIAT Math, in the CAPI
#          instrument). The recipe recovers each from the official right/wrong
#          variable: the option marked correct most often over all rounds
#          (95% or more of the marks for every item). In paper rounds 0.81% of
#          cells disagree with the interviewer's right/wrong mark; resp follows
#          the option and the key.
#          Only items presented have rows; items below the basal have none,
#          although PIAT and PPVT scoring credits them as correct.
#          Left out: an administration (child x round x test) with any code
#          that is not a response (mostly paper rounds, plus 20 PPVT
#          administrations in 1994 with two-digit codes on items 126-144), and
#          one with only refusals, don't knows or early terminations and no
#          valid official raw score.
#          Six item titles of 2010-2014 are wrong in the NLS variable list
#          (PPVT item 10 and Reading Comprehension item 31 repeat another item's
#          number); the second variable with a repeated title is that item.
#          Not separated: the Spanish PPVT (TVIP), used in some 1988-2000
#          administrations.
# Verified 2026-12-18: cell for cell against the build of the national exams
#          collection (irw#3498, irw#4021), which was itself checked against the
#          NLS codebook frequencies of all 11,954 variables used.

source("irw_recipe_helpers.R", local = TRUE)

# NLS ships a variable list (.sdf) with every cohort zip: reference number,
# survey year, title, question name.
nls_sdf <- function(zip, stem) {
  l <- readLines(unz(zip, paste0(stem, ".sdf")), warn = FALSE)
  l <- l[grepl("^[A-Z][0-9]{5}\\.[0-9]{2} ", l)]
  re <- "^([A-Z][0-9]{5})\\.([0-9]{2}) +([0-9X][0-9RND]{3}) +(.*?) {2,}(\\S+) *$"
  data.frame(var = sub(re, "\\1\\2", l, perl = TRUE), year = sub(re, "\\3", l, perl = TRUE),
             title = sub(re, "\\4", l, perl = TRUE), qname = sub(re, "\\5", l, perl = TRUE),
             stringsAsFactors = FALSE)
}
# Read only the columns needed from the cohort CSV (every NLS value is an integer).
nls_columns <- function(zip, stem, cols) {
  csv <- paste0(stem, ".csv")
  if (nzchar(Sys.which("unzip")))
    return(data.table::fread(cmd = paste("unzip -p", shQuote(zip), csv), select = cols,
                             colClasses = "integer", showProgress = FALSE))
  f <- file.path(dirname(zip), csv)
  if (!file.exists(f)) utils::unzip(zip, files = csv, exdir = dirname(zip))
  data.table::fread(f, select = cols, colClasses = "integer", showProgress = FALSE)
}

stem <- "nlscya_all_1979-2020"
zip <- recipe_input(paste0("raw/nls/", stem, ".zip"),
                    sha256 = "3c9834bcab972edf41413ce950590c4a39a76f9f034584c1adcae38163785c27",
                    url = paste0("https://nlsinfo.org/cohort-data/", stem, ".zip"))

tests <- c(piatmath = "piat_math", piatrc = "piat_rc", piatrr = "piat_rr", ppvt = "ppvt")
prefix <- c(piatmath = "mat%02d", piatrc = "prc%02d", piatrr = "prr%02d", ppvt = "ppv%03d")
sdf <- nls_sdf(zip, stem)

# Item variables: "<TEST>: RESPONSE TO ITEM n" (option) and "... CORRECT OR WRONG".
re <- "^(PIAT MATH|PIAT READING COMPREHENSION|PIAT READING RECOGNITION|PPVT): RESPONSE TO ITEM ([0-9]+)( CORRECT OR WRONG)?$"
v <- sdf[grepl(re, sdf$title), ]
v$test <- unname(c("PIAT MATH" = "piatmath", "PIAT READING COMPREHENSION" = "piatrc",
                   "PIAT READING RECOGNITION" = "piatrr", "PPVT" = "ppvt")[sub(re, "\\1", v$title)])
v$num <- as.integer(sub(re, "\\2", v$title))
v$kind <- ifelse(nzchar(sub(re, "\\3", v$title)), "rw", "opt")
v <- v[order(v$var), ]
dup <- duplicated(v[, c("year", "test", "num", "kind")])
stopifnot(sum(dup) == 6, all(v$year[dup] %in% c("2010", "2012", "2014")))
v$num[dup & v$test == "ppvt"] <- 10L
v$num[dup & v$test == "piatrc"] <- 31L
stopifnot(!anyDuplicated(v[, c("year", "test", "num", "kind")]))

# Official raw scores: question names MATHyyyy, COMPyyyy, RECOGyyyy, PPVTyyyy.
sc <- sdf[grepl("^(MATH|RECOG|COMP|PPVT)(19|20)[0-9]{2}$", sdf$qname), ]
sc$test <- unname(c(MATH = "piatmath", RECOG = "piatrr", COMP = "piatrc", PPVT = "ppvt")[sub("[0-9]+$", "", sc$qname)])

# C0000100 = CPUBID, C0005400 = sex of child (1 male, 2 female).
d <- nls_columns(zip, stem, c("C0000100", "C0005400", v$var, sc$var))

cells <- list()
for (yr in seq(1986L, 2014L, 2L)) for (t in names(tests)) {
  y <- as.character(yr)
  capi <- yr >= 1994
  vo <- v[v$year == y & v$test == t & v$kind == "opt", ]
  vw <- v[v$year == y & v$test == t & v$kind == "rw", ]
  nums <- sort(unique(c(vo$num, vw$num)))
  O <- matrix(-7L, nrow(d), length(nums)); W <- O
  O[, match(vo$num, nums)] <- as.matrix(d[, vo$var, with = FALSE])
  W[, match(vw$num, nums)] <- as.matrix(d[, vw$var, with = FALSE])
  # Three kinds of item. optitem: the option chosen is recorded. readaloud
  # (Reading Recognition 10-84 in CAPI): the "response" variable is the score,
  # 1 right, 0 or 2 wrong (2004-2008 code wrong as 2). rwonly (Reading
  # Recognition in paper rounds): only the right/wrong mark, 1 right, 2 wrong.
  optitem <- if (t == "piatrr") nums <= 9 & capi else rep(TRUE, length(nums))
  readaloud <- t == "piatrr" & capi & nums > 9
  rwonly <- !optitem & !readaloud
  miss <- c(-1L, -2L, if (capi) 99L)      # refusal, don't know, early termination
  absent <- c(-7L, if (capi) 9L)          # not presented
  X <- O
  X[, rwonly] <- W[, rwonly]
  ok <- matrix(TRUE, nrow(X), ncol(X))
  ok[, optitem] <- X[, optitem] %in% c(1:4, miss, absent)
  ok[, readaloud] <- X[, readaloud] %in% c(0:2, miss, absent)
  ok[, rwonly] <- X[, rwonly] %in% c(1:2, miss, absent)
  presented <- matrix(!(X %in% absent), nrow(X))
  answered <- presented & matrix(!(X %in% miss), nrow(X))
  score <- d[[sc$var[sc$year == y & sc$test == t]]]
  keep <- rowSums(!ok) == 0 & rowSums(presented) > 0 & (rowSums(answered) > 0 | score >= 0)
  ix <- which(presented & keep, arr.ind = TRUE)
  j <- ix[, 2]
  cells[[length(cells) + 1]] <- data.frame(
    test = t, wave = (yr - 1986L) %/% 2L + 1L, cov_mode = if (capi) "capi" else "paper",
    id = d$C0000100[ix[, 1]], num = nums[j], x = X[ix], rw = W[ix],
    optitem = optitem[j], stringsAsFactors = FALSE)
}
cells <- do.call(rbind, cells)
sex <- d$C0005400[match(cells$id, d$C0000100)]
stopifnot(all(sex %in% 1:2))
cells$cov_female <- as.integer(sex == 2L)

# Keys: per test and item, the option the official right/wrong mark calls
# correct (rw = 1) most often, over all rounds.
marked <- cells[cells$optitem & cells$x %in% 1:4 & cells$rw %in% 1L, ]
tab <- table(paste(marked$test, marked$num), marked$x)
key <- setNames(as.integer(colnames(tab)[max.col(tab, ties.method = "first")]), rownames(tab))
stopifnot(min(apply(tab, 1, max) / rowSums(tab)) >= 0.95)

k <- key[paste(cells$test, cells$num)]
miss_cell <- cells$x %in% c(-1L, -2L, 99L)
cells$resp <- ifelse(cells$optitem, as.integer(cells$x == k), as.integer(cells$x == 1L))
cells$resp[miss_cell] <- 0L
cells$resp_raw <- ifelse(cells$optitem | miss_cell, cells$x, NA_integer_)
stopifnot(!anyNA(cells$resp))

expect <- list(
  piatmath = list(rows = 865762, ids = 9243, items = 84, resp_sum = 525707, resp_na = 0,
    sha256 = "5d7667c0f408895aa235d84c61a82057377f4c3c9178b415938b05a2878a2dd6"),
  piatrc = list(rows = 580322, ids = 8880, items = 66, resp_sum = 305231, resp_na = 0,
    sha256 = "2ea77e4a0ad248e0aea414246644a00b874cd562fc4c41819fd96de50bb49efc"),
  piatrr = list(rows = 664141, ids = 9238, items = 84, resp_sum = 387999, resp_na = 0,
    sha256 = "669deabfaaacf403d758b9bcafdfedb66ece5a067e7cadf6acc02eb46d837657"),
  ppvt = list(rows = 1046555, ids = 9513, items = 175, resp_sum = 663118, resp_na = 0,
    sha256 = "28fc243744bff841820c042e401a402c4369be9adf1b5716aa11e69cac85c8eb")
)

for (t in names(tests)) {
  x <- cells[cells$test == t, ]
  out <- data.frame(id = x$id, item = sprintf(prefix[[t]], x$num), resp = x$resp,
                    resp_raw = x$resp_raw, wave = x$wave, cov_mode = x$cov_mode,
                    cov_female = x$cov_female, stringsAsFactors = FALSE)
  recipe_output(out, paste0("bls_1986_nlscya_", tests[[t]]), expect[[t]])
}
