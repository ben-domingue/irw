# IRW recipe: pisa2022_math, pisa2022_read, pisa2022_science
#
# Source:  OECD, PISA 2022 Database, cognitive item data file (SPSS).
#          https://www.oecd.org/en/data/datasets/pisa-2022-database.html
#          Cite: OECD (2023). PISA 2022 Database [Data set]. OECD, Paris.
# Why a recipe: OECD asks users to obtain PISA data from OECD, under OECD's
#          terms of use, and does not authorise redistribution through IRW.
#          IRW hosted these tables until December 2026. This recipe holds no
#          data: you get the file from OECD and agree to its terms yourself.
# Raw file: from the PISA 2022 Database page, the SPSS cognitive item data
#          file (STU_COG_SPSS.zip, 480 MB). Unzip it and put
#          CY08MSP_STU_COG.SAV (3.7 GB) in raw/pisa2022/.
# Needs:   haven; about 6 GB of RAM; about 45 minutes (the file is read 11
#          times, 60 items at a time).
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
#   num_actions, num_visits, num_short_visits, time_to_first_action (seconds)
#                         process data for the item. A value the file leaves
#                         empty is 0, in these four columns and in rt.
#          Not in the table: not-reached, no-response, not-applicable and
#          invalid codes (SPSS user-missing values), and responses with no
#          process data at all.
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

files <- recipe_input("raw/pisa2022/CY08MSP_STU_COG.SAV",
  sha256 = "709171f8eaaf8dc681edef8d601ad61657896759742c6b8e2d81e900f18e7996",
  how = paste("Get the SPSS cognitive item data file (STU_COG_SPSS.zip) from",
              "https://www.oecd.org/en/data/datasets/pisa-2022-database.html,",
              "unzip it, and put CY08MSP_STU_COG.SAV in raw/pisa2022/."))

suffixes <- c(rt = "TT", time_to_first_action = "F", num_actions = "A", num_visits = "V", num_short_visits = "VS")

# Scored-response columns of each table: the columns IRW's build listed that
# have process columns in the file.
resp_math <- scan(quiet = TRUE, what = "", text = "
  CM033Q01S CM474Q01S DM155Q02C CM155Q01S CM155Q04S CM411Q01S CM411Q02S CM803Q01S CM442Q02S
  DM462Q01C CM034Q01S CM305Q01S CM496Q01S CM496Q02S CM423Q01S CM192Q01S CM603Q01S CM571Q01S
  CM564Q01S CM564Q02S CM447Q01S CM273Q01S CM408Q01S CM420Q01S CM446Q01S DM446Q02C CM559Q01S
  DM828Q02C CM828Q03S CM464Q01S CM800Q01S CM982Q01S CM982Q02S CM982Q03S CM982Q04S CM992Q01S
  CM992Q02S DM992Q03C CM915Q01S CM915Q02S CM906Q01S DM906Q02C DM00KQ02C CM909Q01S CM909Q02S
  CM909Q03S CM949Q01S CM949Q02S DM949Q03C CM00GQ01S DM955Q01C DM955Q02C CM955Q03S DM998Q02C
  CM905Q01S DM905Q02C CM919Q01S CM919Q02S CM954Q01S DM954Q02C CM954Q04S CM943Q01S CM943Q02S
  DM953Q02C CM953Q03S DM953Q04C CM948Q01S CM948Q02S CM948Q03S CM936Q01S DM936Q02C CM939Q02S
  CM967Q01S CM967Q03S CMA105Q01S CMA105Q02S CMA105Q03S CMA105Q04S CMA105Q05S CMA110Q01S
  CMA110Q02S DMA110Q03C CMA125Q01S CMA125Q02S CMA125Q03S CMA140Q01S CMA140Q02S CMA140Q03S
  CMA146Q01S CMA146Q02S DMA146Q03C DMA136Q02C CMA136Q03S CMA160Q01S CMA160Q02S CMA160Q03S
  CMA133Q01S CMA133Q02S CMA148Q01S CMA148Q02S DMA148Q03C CMA114Q01S CMA114Q03S CMA114Q04S
  CMA150Q01S CMA150Q02S DMA150Q03C CMA161Q01S CMA161Q02S CMA161Q03S DMA161Q04C CMA139Q01S
  CMA139Q02S CMA138Q01S CMA138Q02S CMA127Q01S DMA127Q02C CMA127Q03S CMA162Q01S CMA162Q02S
  CMA162Q03S CMA154Q01S CMA154Q02S DMA154Q03C CMA131Q01S CMA131Q02S CMA131Q03S CMA131Q04S
  CMA152Q01S CMA152Q02S DMA103Q01C CMA103Q02S CMA103Q04S CMA103Q05S CMA130Q01S CMA130Q02S
  CMA130Q03S CMA147Q01S CMA147Q02S CMA147Q03S CMA147Q04S CMA145Q01S CMA145Q02S CMA107Q01S
  CMA107Q02S DMA107Q03C CMA124Q01S CMA124Q02S DMA124Q03C CMA120Q01S CMA120Q02S CMA120Q03S
  CMA109Q01S CMA109Q02S CMA109Q03S CMA101Q01S CMA101Q02S CMA115Q01S CMA115Q02S CMA119Q01S
  CMA119Q02S DMA119Q03C CMA112Q01S CMA112Q02S CMA112Q03S CMA117Q01S CMA117Q02S CMA117Q03S
  CMA117Q04S CMA129Q01S CMA129Q02S CMA129Q03S CMA132Q01S CMA132Q02S DMA156Q01C CMA126Q02S
  CMA126Q03S CMA126Q04S CMA128Q01S CMA128Q02S CMA128Q03S CMA134Q01S CMA134Q02S CMA134Q03S
  DMA153Q01C CMA153Q02S CMA151Q01S CMA151Q02S CMA143Q01S CMA143Q02S CMA143Q03S CMA143Q04S
  CMA157Q01S CMA157Q02S CMA144Q01S CMA144Q03S CMA142Q01S DMA142Q02C CMA116Q01S CMA116Q02S
  CMA116Q03S CMA113Q01S CMA113Q02S CMA113Q03S CMA123Q01S CMA123Q02S CMA102Q01S DMA102Q02C
  CMA102Q03S CMA108Q01S CMA108Q02S CMA108Q03S CMA158Q01S CMA158Q02S DMA158Q03C CMA141Q01S
  CMA141Q02S CMA141Q03S CMA141Q04S CMA137Q01S CMA137Q03S CMA149Q01S CMA149Q02S DMA149Q03C
  CMA121Q01S CMA121Q02S CMA121Q03S CMA111Q01S CMA111Q02S DMA111Q03C CMA135Q01S CMA135Q02S
  CMA135Q03S CMA135Q04S")
resp_read <- scan(quiet = TRUE, what = "", text = "
  CR590Q04S CR590Q27S CR590Q03S CR590Q59S CR590Q33S CR590Q20S CR590Q24S CR590Q43S CR590Q52S
  CR590Q35S CR590Q61S CR590Q02S CR590Q18S CR590Q10S CR590Q37S CR590Q42S CR590Q45S CR590Q25S
  CR590Q13S CR590Q57S CR590Q41S CR590Q60S CR590Q05S CR590Q01S CR590Q22S CR590Q47S CR590Q34S
  CR590Q23S CR590Q38S CR590Q55S CR590Q14S CR590Q65S CR590Q26S CR590Q48S CR590Q44S CR590Q19S
  CR590Q15S CR590Q30S CR590Q28S CR590Q09S CR590Q56S CR590Q16S CR590Q58S CR590Q46S CR590Q06S
  CR590Q50S CR590Q07S CR590Q31S CR590Q32S CR590Q51S CR590Q39S CR590Q54S CR590Q53S CR590Q64S
  CR590Q08S CR590Q36S CR590Q21S CR590Q49S CR590Q40S CR590Q11S CR590Q29S CR590Q63S CR590Q17S
  CR590Q62S CR590Q66S CR545Q02S CR545Q03S DR545Q04C CR545Q06S CR545Q07S CR220Q01S CR220Q02S
  CR220Q04S CR220Q05S CR220Q06S CR560Q10S CR560Q03S CR560Q06S CR560Q08S CR559Q01S CR559Q04S
  CR559Q03S CR559Q06S DR559Q08C CR404Q03S CR404Q06S CR404Q07S CR565Q01S DR565Q02C CR565Q03S
  DR565Q05C CR565Q08S CR565Q09S CR547Q02S DR547Q09C CR547Q10S CR547Q03S CR547Q06S CR547Q07S
  CR558Q02S DR558Q12C DR558Q04C CR558Q06S CR558Q09S CR558Q10S DR455Q02C DR455Q03C CR455Q04S
  CR455Q05S CR540Q01S CR540Q03S DR540Q04C CR540Q05S CR540Q06S CR542Q01S DR542Q02C CR542Q05S
  CR542Q08S CR542Q09S CR561Q01S CR561Q03S CR561Q04S CR561Q06S DR561Q07C CR561Q08S CR564Q01S
  CR564Q02S CR564Q03S CR564Q04S DR564Q05C CR549Q04S DR549Q05C CR549Q06S CR549Q10S CR549Q12S
  CR549Q13S DR055Q05C CR055Q01S DR055Q02C DR055Q03C CR111Q01S DR111Q02BC DR111Q06C DR466Q02C
  CR466Q03S CR466Q06S DR550Q09C DR550Q10C CR550Q04S CR550Q05S CR550Q06S DR550Q07C CR562Q02S
  DR562Q03C CR562Q05S DR562Q06C CR562Q07S CR569Q01S CR569Q02S CR569Q03S CR569Q04S DR569Q06C
  CR553Q02S CR553Q01S DR553Q04C CR553Q05S CR553Q07S CR456Q01S DR456Q02C DR456Q06C CR446Q03S
  DR446Q06C CR453Q01S DR453Q04C CR453Q05S DR453Q06C CR552Q01S CR552Q09S CR552Q06S DR552Q03C
  DR552Q04C DR552Q08C CR556Q01S CR556Q03S CR556Q04S CR556Q05S DR556Q09C CR556Q10S CR556Q12S
  CR568Q14S CR568Q05S DR568Q06C CR568Q15S CR568Q08S CR568Q10S DR568Q13C CR541Q01S CR541Q03S
  DR541Q04C CR541Q05S DR541Q09C CR541Q10S DR541Q11C CR543Q01S CR543Q03S CR543Q04S CR543Q09S
  CR543Q10S CR543Q13S DR543Q15C CR544Q04S CR544Q06S DR544Q07C CR544Q10S CR544Q12S DR544Q13C
  CR544Q14S DR563Q09C CR563Q10S CR563Q07S CR563Q02S CR563Q03S DR563Q12C CR570Q01S CR570Q08S
  DR570Q10C CR570Q02S CR570Q04S CR570Q05S CR570Q06S DR566Q03C CR566Q04S CR566Q05S CR566Q14S
  CR566Q06S CR566Q09S DR566Q12C DR567Q03C CR567Q10S CR567Q11S CR567Q04S CR567Q06S CR567Q13S
  CR567Q08S DR219Q01C DR219Q02C DR460Q01C CR460Q05S CR460Q06S DR102Q04C DR102Q05C CR102Q07S
  DR432Q01C DR432Q05C CR432Q06S")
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

# Fingerprints of the tables IRW hosted, under this recipe's column names
# (derived from IRW's own copies, 2026-12-23).
expect <- list(
  pisa2022_math = list(rows = 14710629, ids = 555135, items = 233, resp_sum = 7481899, resp_na = 0,
    sha256 = "b2c76208534d1a3424ea86dc9779ccb4b2563a50b8e6517cd86bef198a3eb907"),
  pisa2022_read = list(rows = 12990947, ids = 243214, items = 254, resp_sum = 9069814, resp_na = 0,
    sha256 = "8d1faa279a46aeb922383d43d95ebeeef38be5f5e52e776b6285f0e9a282e068"),
  pisa2022_science = list(rows = 8383445, ids = 243131, items = 115, resp_sum = 3972785, resp_na = 0,
    sha256 = "87608c662d686f9f826743aedf3081d1b64a7e9bbde726392771f73c6c844d19")
)

message("pisa2022_math")
x <- pisa_build(files, resp_math, suffixes,
  coded = c("CMA125Q01", "CMA125Q02", "CMA133Q02", "CMA114Q04", "CMA127Q01", "CMA152Q02", "CMA103Q05", "CMA124Q02", "CMA101Q01", "CMA117Q03", "CMA128Q02", "CMA116Q02", "CMA129Q02", "CMA157Q01", "CMA135Q03"))
recipe_output(x, "pisa2022_math", expect$pisa2022_math)
rm(x); invisible(gc(verbose = FALSE))

message("pisa2022_read")
x <- pisa_build(files, resp_read, suffixes,
  coded = c("CR561Q06"))
recipe_output(x, "pisa2022_read", expect$pisa2022_read)
rm(x); invisible(gc(verbose = FALSE))

message("pisa2022_science")
x <- pisa_build(files, resp_sci, suffixes)
recipe_output(x, "pisa2022_science", expect$pisa2022_science)
rm(x); invisible(gc(verbose = FALSE))
