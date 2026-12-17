# IRW recipe: wilkowski_2026_goal_commitments
#
# Source:  Wilkowski, B. M., DiMariano, E., Peck, J. (2026), "Understanding
#          the full landscape of values and superordinate goal content: an
#          empirical integration of past models in the American cultural
#          context", Journal of Personality and Social Psychology,
#          doi:10.1037/pspp0000578.
#          Data: OSF project 4utjg, "Study 1 Data.csv" and "Study 2 Data.csv".
#          https://osf.io/4utjg/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw files: downloaded automatically.
# Output:  818 US adults in two independent samples (cov_study 1: 312,
#          2: 506) rating commitment to 359 goals and values, 0-4 as
#          answered. Items keep the file's names (Q1_1 ... Q4_87, four survey
#          blocks). The files have no participant id, so id = study and row
#          number (s1_1, s2_1, ...).
# Left out: the "No Exclusions" files (the authors' pre-exclusion samples)
#          and the "- Ips" files (ipsatised scores, not responses).

source("irw_recipe_helpers.R", local = TRUE)

files <- list(
  "1" = recipe_input("raw/4utjg/Study 1 Data.csv",
                     sha256 = "d537cad01d2eb0123c27c71ce9cfa4660d64361eedb595927b8a9b326b509514",
                     url = osf_url("p6rs2")),
  "2" = recipe_input("raw/4utjg/Study 2 Data.csv",
                     sha256 = "f7cf00542332a4963d186b315a7f5a495e1b8848cb38665881fab0380e44aa8b",
                     url = osf_url("nb2xm")))

out <- do.call(rbind, lapply(names(files), function(s) {
  d <- utils::read.csv(files[[s]], check.names = FALSE)
  d$cov_study <- as.integer(s)
  recipe_melt(d, grep("^Q[0-9]+_[0-9]+$", names(d), value = TRUE), paste0("s", s, "_", seq_len(nrow(d))),
              c(cov_study = "cov_study"))
}))

expect <- list(
  "wilkowski_2026_goal_commitments" = list(rows = 293515, ids = 818, items = 359, resp_sum = 623411, resp_na = 0,
    sha256 = "a7e617e36e2e9aa133d7f7bde938c18af0e84868324928437b8cd794ad527ce9")
)

recipe_output(out, "wilkowski_2026_goal_commitments", expect$wilkowski_2026_goal_commitments)
