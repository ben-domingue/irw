# IRW recipe: bls_1997_nlsy97_piat_math
#
# Source:  National Longitudinal Survey of Youth 1997 (NLSY97), public-use
#          release, all rounds 1997-2023, from the NLS "cohort data" page
#          (https://www.nlsinfo.org/accessing-data-cohorts).
#          Cite: Bureau of Labor Statistics, U.S. Department of Labor. National
#          Longitudinal Survey of Youth 1997 cohort, 1997-2023 (rounds 1-21).
#          Produced and distributed by the Center for Human Resource Research
#          (CHRR), The Ohio State University. Columbus, OH.
# Why a recipe: the files are free to download with no account, but the NLS
#          program does not grant permission to redistribute extracts, so IRW
#          links to the file and does not repost it.
# Raw file: nlsy97_all_1997-2023.zip, 475 MB (downloaded automatically). It
#          holds an 8.1 GB CSV, which is streamed, not unzipped, when the
#          `unzip` program is on the PATH. Without it, the CSV is extracted into
#          raw/nls/ first (another 8.1 GB of disk).
# Needs:   data.table; about 9 GB of RAM (the CSV has 305,000 columns).
# Output:  PIAT-R Mathematics (Peabody Individual Achievement Test-Revised, 100
#          four-option items) in rounds 1-6 (1997-2002), given face to face at
#          home: in 1997 to everyone in grade 9 or lower (ages 12-17), and from
#          1998 to 2002 again to those born in 1984. Adaptive: entry by age,
#          basal of 5 correct, ceiling of 5 wrong in 7. The PIAT-R is a
#          copyrighted test (now Pearson); the NLS file and this table hold only
#          the number of the option chosen and the score.
#          id = PUBID (the same youth in every round); wave = round 1-6
#          (1997-2002); item = i001-i100, the same item in every round;
#          resp 1 if the chosen option is the key; resp_raw = option chosen 1-4,
#          or -1 refusal, -2 don't know (both scored 0, as the source does);
#          cov_female 1 female, 0 male.
#          The key is not printed by NLS. The recipe recovers it from the
#          official right/wrong variable of the same release: for every item,
#          one option is marked correct, in every round.
#          Only items presented have rows. Items below the basal were not
#          presented and have no row, although PIAT scoring credits them as
#          correct; items above the ceiling have rows although the official raw
#          score ignores them. Administrations with no option chosen at all
#          (only refusals or don't knows; 240) are left out.
# Verified 2026-12-18: cell for cell against the build of the national exams
#          collection (irw#3498, irw#4021), whose recovered key reproduces the
#          official raw score in every administration with a basal and a
#          ceiling.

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

stem <- "nlsy97_all_1997-2023"
zip <- recipe_input(paste0("raw/nls/", stem, ".zip"),
                    sha256 = "8c513e4804e5b07fce0e6b913258747dcf8707c73bb9ae54cce88dbff6d23c28",
                    url = paste0("https://nlsinfo.org/cohort-data/", stem, ".zip"))

re <- "^PIAT MATH: RESPONSE TO ITEM ([0-9]+)( CORRECT OR WRONG)?$"
v <- nls_sdf(zip, stem)
v <- v[grepl(re, v$title) & v$year %in% 1997:2002, ]
v$num <- as.integer(sub(re, "\\1", v$title))
v$kind <- ifelse(nzchar(sub(re, "\\2", v$title)), "rw", "opt")
stopifnot(nrow(v) == 1200)

# R0000100 = PUBID, R0536300 = sex (1 male, 2 female).
d <- nls_columns(zip, stem, c("R0000100", "R0536300", v$var))
stopifnot(all(d$R0536300 %in% 1:2))

long <- do.call(rbind, lapply(1997:2002, function(y) {
  vo <- v[v$year == y & v$kind == "opt", ]; vo <- vo[order(vo$num), ]
  vw <- v[v$year == y & v$kind == "rw", ];  vw <- vw[order(vw$num), ]
  stopifnot(identical(vo$num, 1:100), identical(vw$num, 1:100))
  o <- as.matrix(d[, vo$var, with = FALSE])
  w <- as.matrix(d[, vw$var, with = FALSE])
  # -4 not presented, -5 not interviewed; -1 refusal, -2 don't know.
  stopifnot(all(o %in% c(-5L, -4L, -2L, -1L, 1:4)))
  keep <- rowSums(o >= 1L) > 0  # at least one option chosen
  o <- o[keep, , drop = FALSE]; w <- w[keep, , drop = FALSE]
  out <- data.frame(id = rep(d$R0000100[keep], times = 100),
                    wave = y - 1996L,
                    num = rep(1:100, each = nrow(o)),
                    resp_raw = as.vector(o), rw = as.vector(w),
                    cov_female = rep(as.integer(d$R0536300[keep] == 2L), times = 100))
  out[out$resp_raw %in% c(-2L, -1L, 1:4), ]
}))

# Key: the option the official right/wrong variable marks correct (rw = 1).
marked <- long[long$resp_raw >= 1L & long$rw == 1L, c("num", "resp_raw")]
key <- tapply(marked$resp_raw, marked$num, function(x) {
  stopifnot(length(unique(x)) == 1L)
  x[1]
})
stopifnot(length(key) == 100)
long$resp <- as.integer(long$resp_raw == key[as.character(long$num)])
long$item <- sprintf("i%03d", long$num)
long$num <- NULL; long$rw <- NULL

recipe_output(long, "bls_1997_nlsy97_piat_math",
              list(rows = 345718, ids = 6209, items = 100, resp_sum = 216025, resp_na = 0,
                   sha256 = "d27fa9b0f774f88f392406b955120b791e360d3f2d05e09feb492ef063d0f588"))
