# IRW recipe: cmu_algebra_2006, cmu_algebra_2007, cmu_bridging_algebra_2007,
#             cmu_algebra_2009, cmu_bridging_algebra_2009
#
# Source:  KDD Cup 2010 Educational Data Mining Challenge data sets (Carnegie
#          Learning Algebra I and Bridge to Algebra tutors), hosted by PSLC
#          DataShop. https://pslcdatashop.web.cmu.edu/KDDCup/downloads.jsp
#          Cite: Stamper, J., Niculescu-Mizil, A., Ritter, S., Gordon, G.J.,
#          & Koedinger, K.R. (2010). [Data set name]. Challenge data set from
#          KDD Cup 2010 Educational Data Mining Challenge.
# Why a recipe: downloading needs a DataShop account and agreement to its
#          terms; the files carry no licence that allows reposting.
# Raw files: log in to DataShop, open the KDD Cup download page, and put any
#          of these zips in raw/kdd/ (each builds one table; missing ones are
#          skipped):
#            algebra_2005_2006.zip            -> cmu_algebra_2006
#            algebra_2006_2007.zip            -> cmu_algebra_2007
#            bridge_to_algebra_2006_2007.zip  -> cmu_bridging_algebra_2007
#            algebra_2008_2009.zip            -> cmu_algebra_2009
#            bridge_to_algebra_2008_2009.zip  -> cmu_bridging_algebra_2009
# Needs:   data.table; about 8 GB of RAM for the largest set
#          (bridge_to_algebra_2008_2009, 5.7 GB unzipped).
# Output:  one row per student x step, resp = Correct First Attempt (0/1).
#          item = problem name + step name, numbered in order of first
#          appearance; id = student, numbered the same way; date = Step Start
#          Time in Unix seconds.
# Notes:   2005-07 sets: the master file (test rows with their answers) plus
#          the training file; test-file rows have no answers and drop out.
#          2008-09 sets: no master file was released, so the test rows are
#          kept with resp missing; any student-step row that appears more
#          than once, identically, is dropped entirely (IRW's processing).
#          Timestamps carry no time zone. IRW's copies read them as US
#          Central time (the processing machine's clock), so this recipe does
#          too: absolute times may be an hour off, intervals are exact. One
#          difference from IRW's copies: for 11 March - 1 April 2007 they
#          applied the pre-2007 US daylight-saving rules, so 261,853 rows of
#          cmu_algebra_2007 and 233,182 of cmu_bridging_algebra_2007 were an
#          hour late there. The same holds for the 2008-09 sets (26 Oct -
#          2 Nov 2008 and 8 Mar - 5 Apr 2009; 1,264,480 rows of
#          cmu_algebra_2009, 2,455,996 of cmu_bridging_algebra_2009), and 14 rows at 2:00 a.m. on 5 April 2009, an
#          hour that did not exist under the old rules, had no date in IRW's
#          copy. A few source timestamps are implausible (one in 2048): they
#          are the tutor machines' clocks and are kept as delivered. This
#          recipe uses the correct rules; ids, items and
#          responses match IRW's copies exactly.

source("irw_recipe_helpers.R", local = TRUE)

sets <- list(
  cmu_algebra_2006          = list(stem = "algebra_2005_2006", master = TRUE,
                                   sha256 = "a38d1fb55b139a38dfb019391417824855aef9104f51291d93fba614dacc9c84"),
  cmu_algebra_2007          = list(stem = "algebra_2006_2007", master = TRUE,
                                   sha256 = "934b795de66a8402171b9f98815e10f91c5af93c840225f5c576678bc6a9c49f"),
  cmu_bridging_algebra_2007 = list(stem = "bridge_to_algebra_2006_2007", master = TRUE,
                                   sha256 = "b1294ef413dbf9822a3192f0271a2fed528a067f186739146e2a02bde75081a9"),
  cmu_algebra_2009          = list(stem = "algebra_2008_2009", master = FALSE,
                                   sha256 = "8871ec1ea627cba4d88ecec578af1502a814a0ebe48288bed3a577cbe443086f"),
  cmu_bridging_algebra_2009 = list(stem = "bridge_to_algebra_2008_2009", master = FALSE,
                                   sha256 = "4b776ac65f8de9b03c67e3892fb874fd85d8348156269ab8e97cde58b602d75b")
)

# Verified 2026-12-16 against IRW's private copies (see Notes).
expect <- list(
  cmu_algebra_2006 = list(rows = 812734, ids = 575, items = 211215, resp_sum = 623247, resp_na = 0,
    sha256 = "faa8a5ec24a81a31e8ff2da4c39a2683e5a3ecb5b88037fa851d715cff1717b4"),
  cmu_algebra_2007 = list(rows = 2287192, ids = 1840, items = 584584, resp_sum = 1767249, resp_na = 0,
    sha256 = "25f289f4260a69c173934eda8b213b3eee8c1c28c1c819ba2293aba1f19b0c7a"),
  cmu_bridging_algebra_2007 = list(rows = 3686236, ids = 1146, items = 208222, resp_sum = 3273792, resp_na = 0,
    sha256 = "2c574bcc7efca0f4d9a0904fcdbbe8257b7a7d74bc4f921e3c67068dca9b7de8"),
  cmu_algebra_2009 = list(rows = 8859822, ids = 3310, items = 1235954, resp_sum = 7241125, resp_na = 456373,
    sha256 = "0da3efc8ee042743d8718f8ec56efcfcc60c29ce92f508cf6d8ce2f055337116"),
  cmu_bridging_algebra_2009 = list(rows = 20757507, ids = 6043, items = 574316, resp_sum = 17243974, resp_na = 745131,
    sha256 = "6178e40adb1868570ce05676dc227345318f73d896525065a694d01224215acd")
)

cols <- c("Anon Student Id", "Problem Name", "Step Name", "Step Start Time",
          "Correct First Attempt")
# Reads only the five columns used: the 2008-09 training files are 3-6 GB.
read_kdd <- function(f) {
  if (!requireNamespace("data.table", quietly = TRUE))
    stop("Needs the data.table package (install.packages(\"data.table\")).", call. = FALSE)
  m <- data.table::fread(f, sep = "\t", quote = "", select = cols, colClasses = "character",
                         na.strings = "", showProgress = FALSE, data.table = FALSE)
  m <- m[, cols]
  names(m) <- c("sid", "prob", "step", "start", "resp")
  m
}

for (tab in names(sets)) {
  s <- sets[[tab]]
  zip <- file.path("raw/kdd", paste0(s$stem, ".zip"))
  if (!file.exists(zip)) { message("Skipping ", tab, ": ", zip, " not found."); next }
  if (nzchar(s$sha256)) recipe_input(zip, s$sha256)
  else message("Raw file sha256: ", recipe_sha256(zip), " (not yet pinned)")
  dir <- file.path("raw/kdd", s$stem)
  parts <- paste0(s$stem, c(if (s$master) "_master", "_train", "_test"), ".txt")
  utils::unzip(zip, files = parts, exdir = dir, overwrite = FALSE)
  df <- do.call(rbind, lapply(file.path(dir, parts), read_kdd))

  if (s$master) {
    df <- df[!is.na(df$start), ]
  } else {
    key <- do.call(paste, c(df, sep = "\r"))
    df <- df[!(duplicated(key) | duplicated(key, fromLast = TRUE)), ]
    df <- df[do.call(order, c(unname(as.list(df)), method = "radix", na.last = TRUE)), ]
  }
  itemc <- paste0(df$prob, df$step)
  long <- data.frame(id   = match(df$sid, unique(df$sid)),
                     item = match(itemc, unique(itemc)),
                     resp = as.numeric(df$resp),
                     date = as.numeric(as.POSIXct(df$start, format = "%Y-%m-%d %H:%M:%OS",
                                                  tz = "America/Chicago")))
  rm(df, itemc); gc()
  recipe_output(long, tab, expect[[tab]])
  unlink(dir, recursive = TRUE)
}
