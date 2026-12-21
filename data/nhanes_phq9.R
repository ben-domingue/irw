# nhanes_phq9: PHQ-9 depression screener items, NHANES 2005-2023
#
# Source: National Center for Health Statistics, National Health and Nutrition
#   Examination Survey (NHANES), Mental Health - Depression Screener (DPQ) and
#   Demographics (DEMO) public-use files. https://wwwn.cdc.gov/nchs/nhanes/
# Terms: NCHS public-use data, hosted by IRW at Ben's decision (2026-12-16).
#   NCHS Data User Agreement (https://www.cdc.gov/nchs/policy/data-user-agreement.html):
#   use for statistical analysis or reporting only; make no attempt to learn
#   the identity of any participant; do not link to individually identifiable
#   data. These conditions are repeated in the table's dictionary notes.
#
# Cycles: 2005-06 (D) to 2015-16 (I), 2017-March 2020 pre-pandemic (P), and
#   2021-23 (L). The 2017-18 file (J) is not used: P contains it.
# id = SEQN, NHANES's respondent number, unique across cycles.
# item = DPQ010 ... DPQ090, the nine PHQ-9 symptom items, resp 0-3
#   (0 not at all, 1 several days, 2 more than half the days, 3 nearly every
#   day). 7 (refused) and 9 (don't know) are set to NA. DPQ100 (how difficult
#   the problems made things) is left out: it is asked only of people who
#   report a symptom and is not part of the PHQ-9 score.
# A participant with no answer to any item is dropped. The screener is asked
#   of adults 18+ in the mobile examination centre.
# Covariates: cov_cycle, cov_age (RIDAGEYR; top-coded at 85 in 2005-06 and at
#   80 from 2007), cov_gender (RIAGENDR: 1 male, 2 female).
# Survey weights are not included; analyses meant to represent the US
#   population need the NHANES design variables from the DEMO files.

library(haven)

base <- "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/"
cycles <- data.frame(
  cycle = c("2005-2006", "2007-2008", "2009-2010", "2011-2012", "2013-2014",
            "2015-2016", "2017-2020", "2021-2023"),
  year  = c(2005, 2007, 2009, 2011, 2013, 2015, 2017, 2021),
  dpq   = c("DPQ_D", "DPQ_E", "DPQ_F", "DPQ_G", "DPQ_H", "DPQ_I", "P_DPQ", "DPQ_L"),
  demo  = c("DEMO_D", "DEMO_E", "DEMO_F", "DEMO_G", "DEMO_H", "DEMO_I", "P_DEMO", "DEMO_L")
)
items <- sprintf("DPQ%03d", seq(10, 90, by = 10))

get_xpt <- function(year, name, cols) {
  f <- file.path(tempdir(), paste0(name, ".xpt"))
  if (!file.exists(f))
    utils::download.file(paste0(base, year, "/DataFiles/", name, ".xpt"), f,
                         mode = "wb", quiet = TRUE)
  x <- read_xpt(f, col_select = tidyselect::any_of(cols))
  x[] <- lapply(x, function(v) as.numeric(zap_labels(v)))
  as.data.frame(x)
}

L <- lapply(seq_len(nrow(cycles)), function(i) {
  cy <- cycles[i, ]
  dpq <- get_xpt(cy$year, cy$dpq, c("SEQN", items))
  stopifnot(all(items %in% names(dpq)))
  demo <- get_xpt(cy$year, cy$demo, c("SEQN", "RIDAGEYR", "RIAGENDR"))
  w <- as.matrix(dpq[, items])
  w[!w %in% 0:3] <- NA                      # 7 refused, 9 don't know
  keep <- rowSums(!is.na(w)) > 0
  d <- merge(data.frame(SEQN = dpq$SEQN[keep]), demo, by = "SEQN", all.x = TRUE, sort = FALSE)
  d <- d[match(dpq$SEQN[keep], d$SEQN), ]
  data.frame(id         = rep(dpq$SEQN[keep], each = length(items)),
             item       = rep(items, times = sum(keep)),
             resp       = as.vector(t(w[keep, , drop = FALSE])),
             cov_cycle  = cy$cycle,
             cov_age    = rep(d$RIDAGEYR, each = length(items)),
             cov_gender = rep(d$RIAGENDR, each = length(items)))
})
df <- do.call(rbind, L)
stopifnot(!anyDuplicated(df[, c("id", "item")]))
df <- df[order(df$id, df$item), ]

cat("rows", nrow(df), "| people", length(unique(df$id)), "\n")
print(table(df$cov_cycle[!duplicated(df$id)]))
print(table(df$resp, useNA = "always"))

write.csv(df, "nhanes_phq9.csv", row.names = FALSE, na = "")  # not the string "NA" (#2029)
