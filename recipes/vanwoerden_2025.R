# IRW recipe: vanwoerden_2025_{cibpd,bpfsc}
#
# Source:  Vanwoerden, S., Sumlin, ..., McLaren, ..., Sharp, C. (2025),
#          "Testing measurement invariance of self-report and interview
#          measures of borderline personality disorder across ethnic/racial
#          groups of inpatient adolescents", Psychological Assessment,
#          doi:10.1037/pas0001401. Data: OSF project 2k7e6, "data.dat".
#          https://osf.io/2k7e6/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically. It is an Mplus data file without a
#          header; the column names below are the ones declared in the
#          project's own Mplus inputs (e.g. "BPFSC Invariance Across
#          Setting.zip"). -999 marks missing.
# Output:  983 adolescent psychiatric inpatients aged 12-17:
#            _cibpd  Childhood Interview for Borderline Personality
#                    Disorder, 9 criteria, 0-2 (clinician-rated)
#            _bpfsc  Borderline Personality Features Scale for Children,
#                    the 11 items in the file (bpfsc2, 6, 8, 9, 11, 13, 14,
#                    15, 16, 18, 20), 1-5, self-report
#          id = row number (the file's id repeats twice). cov_site (0 =
#          private hospital, 1 = public hospital), cov_sex, cov_age.
# Left out: race/ethnicity group, the authors' missingness flag, totals,
#          the diagnosis indicator and the averaged item composite.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/2k7e6/data.dat", sha256 = "5993a8ae744c698928ff5716dbc62e6ce020d2cd5daf89267c45eeb7db4025a0", url = osf_url("c8243"))

bp <- paste0("bpfsc", c(2, 6, 8, 9, 11, 13, 14, 15, 16, 18, 20))
d <- utils::read.table(raw)
stopifnot(ncol(d) == 31)
names(d) <- c("id", "site", "miss", "race", "sex", "age", paste0("cibpd", 1:9), "cibpdtot", "cibpddx",
              bp, "bpdtot10", "bpdtot11", "avg1418c")
d[d == -999] <- NA
id <- seq_len(nrow(d))
covs <- c(cov_site = "site", cov_sex = "sex", cov_age = "age")

expect <- list(
  "vanwoerden_2025_cibpd" = list(rows = 8629, ids = 961, items = 9, resp_sum = 7919, resp_na = 0,
    sha256 = "81bf7d79426531d7af57b60480ebc9dd947d694c052dc60066a497f0f949aebb"),
  "vanwoerden_2025_bpfsc" = list(rows = 10252, ids = 934, items = 11, resp_sum = 31113, resp_na = 0,
    sha256 = "32550f809bbe14da670bae79f5475715ede26cb1ac03b0d6c4258d485044af48")
)

recipe_output(recipe_melt(d, paste0("cibpd", 1:9), id, covs), "vanwoerden_2025_cibpd", expect$vanwoerden_2025_cibpd)
recipe_output(recipe_melt(d, bp, id, covs), "vanwoerden_2025_bpfsc", expect$vanwoerden_2025_bpfsc)
