# IRW recipe: salamon_2026_{stars,rmars,sticsa,rtas,bfne,lsas,cas,ius,ngse,patms}
#
# Source:  Salamon, J., Terry, J., Zsidó, A., Aczel, B., Nagy, T. et al.
#          (2026), "Statistics anxiety: validity, measurement invariance, and
#          educational correlates in the Hungarian STARS", Journal of
#          Statistics and Data Science Education,
#          doi:10.1080/26939169.2026.2646167.
#          Data: OSF project ud973, "stat_anxiety_hun.csv". https://osf.io/ud973/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  377 Hungarian university students in two samples (cov_sample).
#          Items as answered, names as in the file:
#            _stars   Statistics Anxiety Rating Scale, 1-5. Items 1-23 (all
#                     students) are the ones the codebook describes; Sample 1
#                     (170 students) also has stars_24-stars_46, which the
#                     codebook does not describe.
#            _rmars   Revised Maths Anxiety Rating Scale, 1-5; likewise
#                     rmars_1-20 for all, rmars_21-44 for Sample 1 only.
#            _sticsa  STICSA trait anxiety, 21 items, 1-4
#            _rtas    Revised Test Anxiety Scale, 25 items, 1-4
#            _bfne    Brief Fear of Negative Evaluation, 8 items, 1-5
#            _lsas    Liebowitz Social Anxiety Scale, 24 items, 1-4
#            _cas     Creativity Anxiety Scale, 16 items, 1-5
#            _ius     Intolerance of Uncertainty Scale, 12 items, 1-5
#            _ngse    New General Self-Efficacy Scale, 8 items, 1-5
#            _patms   7 items of the Patterns of Adaptive Learning Scales
#                     (mastery goals), 1-5
#          id = the Qualtrics response id. cov_age, cov_gender (answer
#          label), cov_university.
# Left out: dates, the self-generated codes, every typed answer (major,
#          course, maths courses, maths and statistics history), the
#          cognitive reflection items, belief in God, learning-difficulty
#          questions and grades.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/ud973/stat_anxiety_hun.csv", sha256 = "7eccb8bac69da67a4d70aa66eceac1c5b8c6b8232a95ae7d57780bc6fd31e10d", url = osf_url("bwy38"))

d <- utils::read.csv(raw, check.names = FALSE, fileEncoding = "UTF-8-BOM")
covs <- c(cov_sample = "source", cov_age = "age", cov_gender = "gender", cov_university = "university")
sets <- c("stars", "rmars", "sticsa", "rtas", "bfne", "lsas", "cas", "ius", "ngse", "patms")

expect <- list(
  "salamon_2026_stars" = list(rows = 12578, ids = 377, items = 46, resp_sum = 34698, resp_na = 0,
    sha256 = "64656aeb6fc94f46258f701beba1b6f71c0cf17b3565bda79cd5b7b29dfe1486"),
  "salamon_2026_rmars" = list(rows = 11619, ids = 377, items = 44, resp_sum = 30892, resp_na = 0,
    sha256 = "dd461daa9355e7c98f0ac27dc47412aa6bf0c72107aed441b623f3ad9a4c6402"),
  "salamon_2026_sticsa" = list(rows = 7770, ids = 370, items = 21, resp_sum = 16205, resp_na = 0,
    sha256 = "8e0c65cadeda687102d9e8e647daf8ac61a2f49fba1d7a7ef83aa766120c1524"),
  "salamon_2026_rtas" = list(rows = 9250, ids = 370, items = 25, resp_sum = 19647, resp_na = 0,
    sha256 = "e0e18f09d8418c4dd9e52dc5087c72eec8b667683c954a2c4b3f1e79283338e1"),
  "salamon_2026_bfne" = list(rows = 2967, ids = 371, items = 8, resp_sum = 9227, resp_na = 0,
    sha256 = "2d96dd0d708a07afe1f7fad9fe4a9b924f6aeff8cddffa301e59bb1a570065dc"),
  "salamon_2026_lsas" = list(rows = 8928, ids = 372, items = 24, resp_sum = 20236, resp_na = 0,
    sha256 = "8ff1adc71dabb8962fed32900681a1cf6ed8fdd2e166237c70190f538d52eb45"),
  "salamon_2026_cas" = list(rows = 5920, ids = 370, items = 16, resp_sum = 13082, resp_na = 0,
    sha256 = "049ff63cb78616a97238420609ebadd9e158eef88137657c331cd03a24cc55a1"),
  "salamon_2026_ius" = list(rows = 4428, ids = 369, items = 12, resp_sum = 12145, resp_na = 0,
    sha256 = "6d0c5d1741a051f634befb4b770af6ced825ccc32c4bfc85b67be0d36a0dd219"),
  "salamon_2026_ngse" = list(rows = 2968, ids = 371, items = 8, resp_sum = 11065, resp_na = 0,
    sha256 = "0af4c7034fcb34502684b2c3374ef814d9346585b07d645dbaddb05c1728a67f"),
  "salamon_2026_patms" = list(rows = 2562, ids = 366, items = 7, resp_sum = 6778, resp_na = 0,
    sha256 = "68ce015a46b9c72266df605d834095b0d74cac9694a3042a58cb0c2a20f6e2d6")
)

for (s in sets) {
  cols <- grep(paste0("^", s, "_[0-9]+$"), names(d), value = TRUE)
  tab <- paste0("salamon_2026_", s)
  recipe_output(recipe_melt(d, cols, d$ResponseId, covs), tab, expect[[tab]])
}
