# IRW recipe: steinberg_2023_calm_{bfs,sprint,sensitivity}
#
# Source:  Steinberg, J. et al., "Testing the Effects of Project Calm in
#          Ukrainian Schools", a school trial of a single-session
#          intervention for Ukrainian schoolchildren during the war.
#          Data: OSF project ua5fd, "CalmSubmit.csv". https://osf.io/ua5fd/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  about 700 Ukrainian schoolchildren aged 8-18, surveyed at up to
#          five time points (wave 0-4; the file's periods 2.C and 2.Q are
#          both wave 2, kept apart in trial_period, since the crossover put
#          some children through both). id = the file's UID. Items as
#          answered, scored from the leading number of each answer label:
#            _bfs          Behavior and Feelings Survey, 6 internalizing and
#                          6 externalizing items, 0-4
#            _sprint       SPRINT-8 post-traumatic stress items, 0-4
#            _sensitivity  nine sensitivity items, 1-7
#          cov_condition = the child's crossover order (C/W or W/C, taken
#          from the rows where it is recorded); cov_age (8-18) and cov_gender (the answer
#          label) come from the first survey where the child gave them.
# Left out: all dates and Qualtrics fields, assent, nationality, every
#          typed answer, the war-exposure checklist (SPRINT 1), the
#          child's own top problems (each child rates different problems),
#          happiness ratings with unnumbered labels (Peabody), the
#          intervention feedback and expectation items, and the authors'
#          inclusion flag (all rows are kept).

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/ua5fd/CalmSubmit.csv", sha256 = "6e08b9007e613392ce3f62630096e0aacb8304593d9a9f4be983a2893dee03d6", url = osf_url("x7vsr"))

d <- utils::read.csv(raw, check.names = FALSE, stringsAsFactors = FALSE)
lead_num <- function(x) as.numeric(sub("^\\D*?(\\d+).*$", "\\1", ifelse(grepl("\\d", x), x, NA)))
first_seen <- function(v) { v[v == ""] <- NA; f <- tapply(v, d$UID, function(z) z[!is.na(z)][1]); unname(f[as.character(d$UID)]) }
d$cov_condition <- first_seen(d$Condition)
d$cov_age <- suppressWarnings(as.numeric(first_seen(d$Age)))   # "An age not listed above" -> NA
d$cov_gender <- first_seen(d$Gender)
covs <- c(cov_condition = "cov_condition", cov_age = "cov_age", cov_gender = "cov_gender")
extra <- data.frame(wave = as.numeric(substr(d$Period, 1, 1)), trial_period = d$Period)

build <- function(cols, names) {
  for (v in cols) d[[v]] <- lead_num(d[[v]])
  recipe_melt(d, cols, d$UID, covs, item_names = names, extra = extra)
}
bfs <- c(paste0("BFS Internalizing_", 1:6), paste0("BFS Externalizing_", 1:6))

expect <- list(
  "steinberg_2023_calm_bfs" = list(rows = 36961, ids = 718, items = 12, resp_sum = 42886, resp_na = 0,
    sha256 = "e381918126ac856d77266adf9a46606bb346d335b1410fa157bfc370ca411042"),
  "steinberg_2023_calm_sprint" = list(rows = 23457, ids = 715, items = 8, resp_sum = 32700, resp_na = 0,
    sha256 = "7f3bb699918a3f990b5d7e3f6d29a42e95db447fbcab1f36d97d668f36f29a62"),
  "steinberg_2023_calm_sensitivity" = list(rows = 27285, ids = 714, items = 9, resp_sum = 105391, resp_na = 0,
    sha256 = "1aaabaef7e1e6a98b21a1392e81b0e1e75b5906752a1b7817c076d2587009294")
)

recipe_output(build(bfs, c(paste0("bfs_int_", 1:6), paste0("bfs_ext_", 1:6))),
              "steinberg_2023_calm_bfs", expect$steinberg_2023_calm_bfs)
recipe_output(build(paste0("SPRINT 2_", 1:8), paste0("sprint_", 1:8)),
              "steinberg_2023_calm_sprint", expect$steinberg_2023_calm_sprint)
recipe_output(build(paste0("Sensitivity_", 1:9), paste0("sensitivity_", 1:9)),
              "steinberg_2023_calm_sensitivity", expect$steinberg_2023_calm_sensitivity)
