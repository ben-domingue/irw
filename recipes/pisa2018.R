# IRW recipe: pisa2018_math, pisa2018_read, pisa2018_science, pisa2018_gc
#
# Source:  OECD, PISA 2018 Database, cognitive item data file and cognitive
#          item timing file (SPSS).
#          https://www.oecd.org/en/data/datasets/pisa-2018-database.html
#          Cite: OECD (2019). PISA 2018 Database [Data set]. OECD, Paris.
# Why a recipe: OECD asks users to obtain PISA data from OECD, under OECD's
#          terms of use, and does not authorise redistribution through IRW.
#          IRW hosted these tables until December 2026. This recipe holds no
#          data: you get the files from OECD and agree to its terms yourself.
# Raw files: from the PISA 2018 Database page, two SPSS downloads. Unzip both
#          and put the .sav files in raw/pisa2018/:
#            SPSS_STU_COG.zip -> CY07_MSU_STU_COG.sav (2.9 GB)
#            SPSS_STU_TTM.zip -> CY07_MSU_STU_TTM.SAV (0.9 GB)
#          The cognitive file must be the edition OECD posted in October 2020
#          (2,913,176,664 bytes). The June 2020 edition has no global
#          competence responses, and pisa2018_gc built from it is empty.
#          The timing file is TTM, not CY07_MSU_STU_TIM.sav, which has no
#          item timing for mathematics or reading.
# Needs:   haven; about 6 GB of RAM; about 30 minutes.
# Output:  one table per domain, computer-based assessment only. One row per
#          student and item with a scored response.
#   id                    CNTSTUID, the international student id (unique
#                         across countries)
#   item                  the scored column without its last letter, e.g.
#                         CM033Q01 from CM033Q01S, DM155Q02 from DM155Q02C
#   resp                  credit: 0 none, 1 full; on partial-credit items
#                         1 partial, 2 full. Coder codes are mapped to credit.
#   rt                    total time on the item, seconds
#   cluster_id            CNTSCHID, the school
#   cov_country           CNT, three-letter country code
#   num_actions, num_visits, time_to_first_action (seconds)
#                         process data for the item. A value the files leave
#                         empty is 0, in these three columns and in rt.
#          Not in the table: not-reached, no-response, not-applicable and
#          invalid codes (SPSS user-missing values), responses with no
#          process data at all, and rows with a negative time to first action.
# Check:   each table equals the one IRW hosted (item_response_warehouse,
#          withdrawn at v86.0), row for row, under the column names above
#          (CNT and CNTSCHID were renamed).

source("irw_recipe_helpers.R")

# ---- the build (the same code is in pisa2018.R and pisa2022.R) --------------
# One row per student and item, for every item the student has a scored
# response to and at least one process value for.
#   files      SPSS files. The first holds the responses; each is searched for
#              an item's process columns, named <key><suffix>, where <key> is
#              the item name with its first letter set to C.
#   resp_cols  scored-response columns, e.g. CM033Q01S (item CM033Q01) or
#              DM155Q02C (item DM155Q02)
#   suffixes   process-column suffixes, named by the output column they fill
#   coded      items without a D prefix that may still hold coder codes
# The files are read `per_pass` items at a time, to stay under about 5 GB.
pisa_build <- function(files, resp_cols, suffixes, coded = character(),
                       drop_negative_first_action = FALSE, per_pass = 60) {
  cols <- lapply(files, function(f) names(haven::read_sav(f, n_max = 0)))
  stopifnot(all(resp_cols %in% cols[[1]]))
  item_of <- function(col) substr(col, 1, nchar(col) - 1)
  key_of <- function(item) paste0("C", substr(item, 2, nchar(item)))
  keys <- key_of(item_of(resp_cols))
  passes <- split(unique(keys), ceiling(seq_along(unique(keys)) / per_pass))
  ids <- c("CNT", "CNTSCHID", "CNTSTUID")
  out <- vector("list", length(passes))
  for (p in seq_along(passes)) {
    want <- as.vector(outer(passes[[p]], suffixes, paste0))
    rc <- resp_cols[keys %in% passes[[p]]]
    d <- list(haven::read_sav(files[1], col_select = tidyselect::all_of(
      c(ids, rc, intersect(want, cols[[1]])))))
    stopifnot(!anyDuplicated(d[[1]]$CNTSTUID))
    at <- list(seq_len(nrow(d[[1]])))
    for (f in seq_along(files)[-1]) {     # process columns kept in another file
      more <- intersect(want, setdiff(cols[[f]], names(d[[1]])))
      d[[f]] <- haven::read_sav(files[f], col_select = tidyselect::all_of(c(ids, more)))
      at[[f]] <- match(paste(d[[1]]$CNT, d[[1]]$CNTSCHID, d[[1]]$CNTSTUID),
                       paste(d[[f]]$CNT, d[[f]]$CNTSCHID, d[[f]]$CNTSTUID))
    }
    column <- function(name) {            # NULL when no file has it
      for (f in seq_along(d)) if (name %in% names(d[[f]])) return(as.numeric(d[[f]][[name]])[at[[f]]])
      NULL
    }
    country <- as.character(d[[1]]$CNT)
    school <- as.integer(d[[1]]$CNTSCHID); student <- as.integer(d[[1]]$CNTSTUID)
    part <- lapply(rc, function(r) {
      item <- item_of(r)
      P <- lapply(suffixes, function(s) column(paste0(key_of(item), s)))
      P <- P[!vapply(P, is.null, TRUE)]
      if (!length(P)) return(NULL)
      v <- as.numeric(d[[1]][[r]])
      w <- which(!is.na(v) & Reduce(`|`, lapply(P, function(x) !is.na(x))))
      if (!length(w)) return(NULL)
      # A process value the file leaves empty is 0 here, as in IRW's table.
      get <- function(n) if (is.null(P[[n]])) rep(0, length(w)) else { x <- P[[n]][w]; x[is.na(x)] <- 0; x }
      o <- data.frame(id = student[w], item = item, resp = v[w], rt = get("rt") / 1000,
                      cluster_id = school[w], cov_country = country[w], stringsAsFactors = FALSE)
      for (n in setdiff(names(suffixes), c("rt", "time_to_first_action"))) o[[n]] <- as.integer(get(n))
      o$time_to_first_action <- get("time_to_first_action") / 1000
      o
    })
    out[[p]] <- do.call(rbind, part)
    rm(d, part); gc(verbose = FALSE)
    message("  pass ", p, " of ", length(passes))
  }
  x <- do.call(rbind, out); rm(out)
  if (drop_negative_first_action) x <- x[x$time_to_first_action >= 0, ]
  # Coder codes to credit (irw#1342). An item whose values reach 10 holds the
  # two-digit codes: 01, 02 no credit; 11-14 full credit; 21-23 partial credit.
  # An item with single-digit values only is already scored and is left alone.
  cand <- startsWith(x$item, "D") | x$item %in% coded
  top <- tapply(x$resp[cand], x$item[cand], max)
  hit <- x$item %in% names(top)[top >= 10]
  credit <- c(`1` = 0, `2` = 0, `11` = 1, `12` = 1, `13` = 1, `14` = 1, `21` = 2, `22` = 2, `23` = 2)
  m <- unname(credit[as.character(x$resp[hit])])
  x$resp[hit] <- ifelse(is.na(m), x$resp[hit], m)
  x$resp <- as.integer(x$resp)
  x
}

how <- paste("Get SPSS_STU_COG.zip and SPSS_STU_TTM.zip from",
             "https://www.oecd.org/en/data/datasets/pisa-2018-database.html,",
             "unzip them, and put the two .sav files in raw/pisa2018/.")
files <- c(
  recipe_input("raw/pisa2018/CY07_MSU_STU_COG.sav", how = how,
    sha256 = "35d9b21ce78eff25e73bc114e04517877a41a464228012b01933842f0a46927a"),
  recipe_input("raw/pisa2018/CY07_MSU_STU_TTM.SAV", how = how,
    sha256 = "e079e2a87b452cb773b01eff7cacafc7c01a6bb3741bfcb3766e6c0f9bf55353"))

suffixes <- c(rt = "TT", time_to_first_action = "F", num_actions = "A", num_visits = "V")

# Scored-response columns of each table: the columns IRW's build listed that
# have process columns in the file pair.
resp_math <- scan(quiet = TRUE, what = "", text = "
  CM033Q01S CM474Q01S DM155Q02C CM155Q01S DM155Q03C CM155Q04S CM411Q01S CM411Q02S CM803Q01S
  CM442Q02S DM462Q01C CM034Q01S CM305Q01S CM496Q01S CM496Q02S CM423Q01S CM192Q01S DM406Q01C
  DM406Q02C CM603Q01S CM571Q01S CM564Q01S CM564Q02S CM447Q01S CM273Q01S CM408Q01S CM420Q01S
  CM446Q01S DM446Q02C CM559Q01S DM828Q02C CM828Q03S CM464Q01S CM800Q01S CM982Q01S CM982Q02S
  CM982Q03S CM982Q04S CM992Q01S CM992Q02S DM992Q03C CM915Q01S CM915Q02S CM906Q01S DM906Q02C
  DM00KQ02C CM909Q01S CM909Q02S CM909Q03S CM949Q01S CM949Q02S DM949Q03C CM00GQ01S DM955Q01C
  DM955Q02C CM955Q03S DM998Q02C CM998Q04S CM905Q01S DM905Q02C CM919Q01S CM919Q02S CM954Q01S
  DM954Q02C CM954Q04S CM943Q01S CM943Q02S DM953Q02C CM953Q03S DM953Q04C CM948Q01S CM948Q02S
  CM948Q03S CM936Q01S DM936Q02C DM961Q02C CM961Q03S DM961Q05C CM939Q01S CM939Q02S CM967Q01S
  CM967Q03S")
resp_read <- scan(quiet = TRUE, what = "", text = "
  CR545Q02S CR545Q03S DR545Q04C CR545Q06S CR545Q07S CR220Q01S CR220Q02S CR220Q04S CR220Q05S
  CR220Q06S CR560Q10S CR560Q03S CR560Q06S CR560Q08S CR424Q02S CR424Q03S CR424Q07S CR559Q01S
  CR559Q04S CR559Q03S CR559Q06S DR559Q08C CR404Q03S CR404Q06S CR404Q07S CR565Q01S DR565Q02C
  CR565Q03S DR565Q05C CR565Q08S CR565Q09S CR547Q02S DR547Q09C CR547Q10S CR547Q03S CR547Q06S
  CR547Q07S CR558Q02S DR558Q12C DR558Q04C CR558Q06S CR558Q09S CR558Q10S CR437Q01S DR437Q07C
  CR437Q06S DR455Q02C DR455Q03C CR455Q04S CR455Q05S CR540Q01S CR540Q03S DR540Q04C CR540Q05S
  CR540Q06S CR542Q01S DR542Q02C CR542Q05S CR542Q08S CR542Q09S CR561Q01S CR561Q03S CR561Q04S
  CR561Q06S DR561Q07C CR561Q08S CR564Q01S CR564Q02S CR564Q03S CR564Q04S DR564Q05C CR549Q04S
  DR549Q05C CR549Q06S CR549Q10S CR549Q12S CR549Q13S DR055Q05C CR055Q01S DR055Q02C DR055Q03C
  CR111Q01S DR111Q02BC DR111Q06C DR466Q02C CR466Q03S CR466Q06S CR412Q01S CR412Q05S DR412Q08C
  CR412Q06S CR104Q01S CR104Q02S CR104Q05S CR546Q01S DR546Q03C CR546Q04S CR546Q07S DR550Q09C
  DR550Q10C CR550Q04S CR550Q05S CR550Q06S DR550Q07C CR562Q02S DR562Q03C CR562Q05S DR562Q06C
  CR562Q07S DR420Q02C DR420Q10C DR420Q06C DR420Q09C CR569Q01S CR569Q02S CR569Q03S CR569Q04S
  DR569Q06C CR067Q01S DR067Q04C DR067Q05C CR553Q02S CR553Q01S DR553Q04C CR553Q05S CR553Q07S
  CR456Q01S DR456Q02C DR456Q06C CR446Q03S DR446Q06C CR453Q01S DR453Q04C CR453Q05S DR453Q06C
  CR552Q01S CR552Q09S CR552Q06S DR552Q03C DR552Q04C DR552Q08C CR556Q01S CR556Q03S CR556Q04S
  CR556Q05S DR556Q09C CR556Q10S CR556Q12S CR568Q14S CR568Q05S DR568Q06C CR568Q15S CR568Q08S
  CR568Q10S DR568Q13C CR541Q01S CR541Q03S DR541Q04C CR541Q05S DR541Q09C CR541Q10S DR541Q11C
  CR543Q01S CR543Q03S CR543Q04S CR543Q09S CR543Q10S CR543Q13S DR543Q15C CR544Q04S CR544Q06S
  DR544Q07C CR544Q10S CR544Q12S DR544Q13C CR544Q14S DR563Q09C CR563Q10S CR563Q07S CR563Q02S
  CR563Q03S DR563Q12C CR570Q01S CR570Q08S DR570Q10C CR570Q02S CR570Q04S CR570Q05S CR570Q06S
  CR551Q01S CR551Q09S CR551Q10S DR551Q11C DR551Q05C CR551Q06S CR551Q08S DR566Q03C CR566Q04S
  CR566Q05S CR566Q14S CR566Q06S CR566Q09S DR566Q12C DR567Q03C CR567Q10S CR567Q11S CR567Q04S
  CR567Q06S CR567Q13S CR567Q08S DR219Q01C DR219Q02C DR460Q01C CR460Q05S CR460Q06S CR573Q01S
  CR573Q02S CR573Q03S CR573Q04S DR573Q06C CR227Q01S CR227Q02S DR227Q03C DR227Q06C DR406Q01C
  DR406Q05C DR406Q02C CR554Q01S CR554Q02S CR554Q03S CR554Q05S DR554Q07C DR102Q04C DR102Q05C
  CR102Q07S DR432Q01C DR432Q05C CR432Q06S CR083Q01S CR083Q02S CR083Q03S CR083Q04S DR442Q02C
  DR442Q03C DR442Q05C DR442Q06C CR442Q07S")
resp_sci <- scan(quiet = TRUE, what = "", text = "
  CS408Q01S DS408Q03C CS408Q04S CS408Q05S CS413Q06S CS413Q04S CS413Q05S CS635Q01S CS635Q02S
  DS635Q03C CS635Q04S DS635Q05C CS604Q02S DS604Q04C DS625Q01C CS625Q02S CS625Q03S CS626Q01S
  CS626Q02S CS626Q03S DS425Q03C CS425Q05S CS425Q02S DS425Q04C CS438Q01S CS438Q02S DS438Q03C
  CS608Q01S CS608Q02S CS608Q03S DS608Q04C DS643Q03C CS643Q01S CS643Q02S CS643Q04S DS643Q05C
  DS610Q01C CS610Q02S CS466Q01S CS466Q07S CS256Q01S DS326Q01C DS326Q02C CS326Q03S CS326Q04S
  CS602Q01S CS602Q02S DS602Q03C CS602Q04S CS603Q01S DS603Q02C CS603Q03S CS603Q04S CS603Q05S
  CS657Q01S CS657Q02S CS657Q03S DS657Q04C CS527Q01S CS527Q03S CS527Q04S CS428Q01S CS428Q03S
  DS428Q05C CS634Q01S CS634Q02S DS634Q03C DS634Q05C CS634Q04S DS629Q01C CS629Q02S DS629Q03C
  CS629Q04S DS648Q01C CS648Q02S CS648Q03S CS498Q02S CS498Q03S DS498Q04C DS514Q02C DS514Q03C
  DS514Q04C CS605Q01S CS605Q02S CS605Q03S DS605Q04C CS646Q01S CS646Q02S CS646Q03S DS646Q04C
  DS646Q05C CS620Q01S CS620Q02S CS645Q01S CS645Q03S DS645Q04C CS478Q01S CS478Q02S CS478Q03S
  CS415Q07S CS415Q02S CS415Q08S CS627Q01S CS627Q03S CS627Q04S CS607Q01S CS607Q02S DS607Q03C
  CS638Q01S CS638Q02S CS638Q04S CS615Q07S CS615Q01S CS615Q02S CS615Q05S")
resp_gc <- scan(quiet = TRUE, what = "", text = "
  CG134Q01S CG134Q02S CG134Q03S CG134Q04S DG134Q05C CG128Q01S DG128Q02C CG128Q03S DG128Q05C
  CG136Q01S CG136Q02S CG136Q03S CG132Q01S CG132Q02S CG132Q03S CG121Q01S CG121Q02S CG138Q01S
  CG138Q02S CG138Q03S CG138Q04S CG126Q01S CG126Q03S DG126Q04C CG130Q01S CG130Q04S CG130Q05S
  CG125Q01S CG125Q02S CG125Q03S DG125Q04C CG135Q01S DG135Q04C CG135Q05S CG123Q01S CG123Q02S
  CG123Q03S DG123Q04C CG127Q01S CG127Q02S CG127Q03S CG127Q04S CG127Q05S CG131Q02S CG131Q03S
  CG131Q04S DG131Q05C CG139Q01S CG139Q04S DG139Q05C CG139Q02S CG124Q01S CG124Q02S CG124Q03S
  CG122Q01S CG122Q02S CG122Q03S DG122Q04C CG122Q05S CG129Q02S CG129Q03aS CG129Q03bS
  CG129Q03cS CG129Q03dS DG129Q04C CG137Q01S CG137Q02S CG137Q03S CG133Q02S DG133Q03C
  CG133Q04S")

# Fingerprints of the tables IRW hosted, under this recipe's column names
# (derived from IRW's own copies, 2026-12-23).
expect <- list(
  pisa2018_math = list(rows = 5132859, ids = 266305, items = 82, resp_sum = 2416195, resp_na = 0,
    sha256 = "1fb59a9c6b174fc88d457fbb1c4e3997b5990c9ef110ca3baa4160e95c360b95"),
  pisa2018_read = list(rows = 17614746, ids = 550651, items = 246, resp_sum = 10863721, resp_na = 0,
    sha256 = "fec6635d4b22a937d3fd2bb508aa85b909a3929794c84dd06de5ea24dc247607"),
  pisa2018_science = list(rows = 8392511, ids = 266958, items = 115, resp_sum = 4191718, resp_na = 0,
    sha256 = "5ec89cca615e0e6fa8d36c23f81ddb8bf9b1c51148c6373d2ac575670edd7764"),
  pisa2018_gc = list(rows = 2115346, ids = 73378, items = 71, resp_sum = 1070156, resp_na = 0,
    sha256 = "44860c567fee751c30c3584bb5b1360d981aea068e2b929148ccce1d8bba7691")
)

message("pisa2018_math")
x <- pisa_build(files, resp_math, suffixes, drop_negative_first_action = TRUE)
recipe_output(x, "pisa2018_math", expect$pisa2018_math)
rm(x); invisible(gc(verbose = FALSE))

message("pisa2018_read")
x <- pisa_build(files, resp_read, suffixes,
  coded = c("CR561Q06"), drop_negative_first_action = TRUE)
recipe_output(x, "pisa2018_read", expect$pisa2018_read)
rm(x); invisible(gc(verbose = FALSE))

message("pisa2018_science")
x <- pisa_build(files, resp_sci, suffixes, drop_negative_first_action = TRUE)
recipe_output(x, "pisa2018_science", expect$pisa2018_science)
rm(x); invisible(gc(verbose = FALSE))

message("pisa2018_gc")
x <- pisa_build(files, resp_gc, suffixes,
  coded = c("CG134Q04", "CG138Q04", "CG123Q03", "CG137Q01"), drop_negative_first_action = TRUE)
recipe_output(x, "pisa2018_gc", expect$pisa2018_gc)
rm(x); invisible(gc(verbose = FALSE))
