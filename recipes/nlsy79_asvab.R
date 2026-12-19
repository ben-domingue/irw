# IRW recipe: bls_1980_nlsy79_asvab_ar, bls_1980_nlsy79_asvab_mk,
#             bls_1980_nlsy79_asvab_wk, bls_1980_nlsy79_asvab_pc
#
# Source:  National Longitudinal Survey of Youth 1979 (NLSY79), public-use
#          release, all rounds 1979-2022, from the NLS "cohort data" page
#          (https://www.nlsinfo.org/accessing-data-cohorts).
#          Cite: Bureau of Labor Statistics, U.S. Department of Labor. National
#          Longitudinal Survey of Youth 1979 cohort, 1979-2022 (rounds 1-30).
#          Produced and distributed by the Center for Human Resource Research
#          (CHRR), The Ohio State University. Columbus, OH.
# Why a recipe: the files are free to download with no account, but the NLS
#          program does not grant permission to redistribute extracts, so IRW
#          links to the file and does not repost it.
# Raw file: nlsy79_all_1979-2022.zip, 450 MB (downloaded automatically). It
#          holds a 6.7 GB CSV, which is streamed, not unzipped, when the
#          `unzip` program is on the PATH. Without it, the CSV is extracted into
#          raw/nls/ first (another 6.7 GB of disk).
# Needs:   data.table; about 7 GB of RAM (the CSV has 178,000 columns).
# Output:  the ASVAB (Armed Services Vocational Aptitude Battery, form 8A) given
#          in 1980 to the NLSY79 cohort (born 1957-1964): right/wrong on every
#          item of the four AFQT subtests, one table per subtest. Four-option
#          multiple choice; questions and key are not public, and the public
#          file has only the right/wrong score.
#            _ar arithmetic reasoning (30 items), _mk mathematics knowledge (25),
#            _wk word knowledge (35), _pc paragraph comprehension (15)
#          id = NLSY79 case id (the same person in all four tables);
#          item = subtest + item number (ar01 ...); resp 1 right, 0 wrong, as
#          CHRR scores it; cov_female 1 female, 0 male.
#          resp_raw = -4 where the source codes "not answered", scored 0 as CHRR
#          does, and empty otherwise. The source does not separate omitted from
#          not reached; long runs of -4 at the end of a subtest look like not
#          reached. Drop resp_raw == -4 for a table without them. A person whose
#          every item in a subtest is -4 (did not take the ASVAB) is left out of
#          that table.
# Verified 2026-12-18: cell for cell against the build of the national exams
#          collection (irw#3498, irw#4021), which was itself checked against
#          CHRR's item frequencies and 3PL parameters.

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

stem <- "nlsy79_all_1979-2022"
zip <- recipe_input(paste0("raw/nls/", stem, ".zip"),
                    sha256 = "efb3bbd17ed602abf100be44802778ef88fad68aa80913cd07dce778ebda72d7",
                    url = paste0("https://nlsinfo.org/cohort-data/", stem, ".zip"))

subtests <- c("ARITHMETIC REASONING" = "ar", "MATHEMATICS KNOWLEDGE" = "mk",
              "WORD KNOWLEDGE" = "wk", "PARAGRAPH COMPREHENSION" = "pc")
re <- paste0("^PROFILES, ASVAB VOCATIONAL TEST - +SECTION [0-9]+ - (",
             paste(names(subtests), collapse = "|"), ") - ITEM ([0-9]+)$")
v <- nls_sdf(zip, stem)
v <- v[grepl(re, v$title), ]
v$sub <- unname(subtests[sub(re, "\\1", v$title)])
v$num <- as.integer(sub(re, "\\2", v$title))
stopifnot(identical(as.vector(table(v$sub)[c("ar", "mk", "wk", "pc")]), c(30L, 25L, 35L, 15L)))

# R0000100 = case id, R0214800 = sex (1 male, 2 female).
d <- nls_columns(zip, stem, c("R0000100", "R0214800", v$var))
stopifnot(all(d$R0214800 %in% 1:2))

expect <- list(
  ar = list(rows = 335130, ids = 11171, items = 30, resp_sum = 176407, resp_na = 0,
    sha256 = "f8724df1aaa9231bc3cbde8e7a5d5fc47ada0c068f9811e8689b4dbab013fe25"),
  mk = list(rows = 278825, ids = 11153, items = 25, resp_sum = 134066, resp_na = 0,
    sha256 = "ef4d819aa0c132f229c0444aae335e3aec6358ec9a5b04f5d3b4bbb90d48e505"),
  wk = list(rows = 390600, ids = 11160, items = 35, resp_sum = 262358, resp_na = 0,
    sha256 = "2c26bdc28a3a2c7e60ca400392dab944b4359753656592f4f28107fe0bd2c898"),
  pc = list(rows = 167265, ids = 11151, items = 15, resp_sum = 110957, resp_na = 0,
    sha256 = "3fd4217b34948b2a5bff0433275463beb09258e7740160c8799e051bb0bf363d")
)

for (s in c("ar", "mk", "wk", "pc")) {
  vs <- v[v$sub == s, ]
  vs <- vs[order(vs$num), ]
  m <- as.matrix(d[, vs$var, with = FALSE])
  stopifnot(all(m %in% c(-4L, 0L, 1L)))
  took <- rowSums(m != -4L) > 0
  m <- m[took, , drop = FALSE]
  long <- data.frame(
    id = rep(d$R0000100[took], times = ncol(m)),
    item = rep(sprintf("%s%02d", s, vs$num), each = nrow(m)),
    resp = as.vector(m),
    cov_female = rep(as.integer(d$R0214800[took] == 2L), times = ncol(m)))
  long$resp_raw <- ifelse(long$resp == -4L, -4L, NA_integer_)
  long$resp[long$resp == -4L] <- 0L
  recipe_output(long, paste0("bls_1980_nlsy79_asvab_", s), expect[[s]])
}
