# IRW recipe: tan_2026_darktriad_{dd,secq,ptm}
#
# Source:  Tan, H., Wang, Z. (2026), "Is the Dark Triad always dark?",
#          Journal of Individual Differences, doi:10.1027/1614-0001/a000466.
#          Data: OSF project guf74, "dataset for JID.csv". https://osf.io/guf74/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  549 Chinese students aged 16-25. Items as answered:
#            _dd    Dirty Dozen, 12 items, 1-7
#            _secq  Social-Emotional Competence Questionnaire, 25 items, 1-6
#            _ptm   Prosocial Tendencies Measure, 23 items, 1-5
#          id = row number. cov_gender (1/2 as in the file), cov_age.
# Left out: all scale and subscale scores.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/guf74/dataset for JID.csv", sha256 = "584c52c5c0e25a077b5a53e02bd83a87d1f03ae4df1c9fcd573c86ce1fd982c3", url = osf_url("6a7c7e1923372f793eb66dab"))

d <- utils::read.csv(raw)
id <- seq_len(nrow(d))
covs <- c(cov_gender = "Gender", cov_age = "Age")
tabs <- list(dd = paste0("DD", 1:12), secq = paste0("SECQ", 1:25), ptm = paste0("PTM", 1:23))

expect <- list(
  "tan_2026_darktriad_dd" = list(rows = 6588, ids = 549, items = 12, resp_sum = 22529, resp_na = 0,
    sha256 = "7e6ebcc1020bc3e319eeca08a0c1a4872118b4af08b0f55ef7f99fbaab07f420"),
  "tan_2026_darktriad_secq" = list(rows = 13725, ids = 549, items = 25, resp_sum = 62898, resp_na = 0,
    sha256 = "e99ef41b49b693236139d3989698413422b4c038cd9cb61ae52b405bf0a845b3"),
  "tan_2026_darktriad_ptm" = list(rows = 12627, ids = 549, items = 23, resp_sum = 42936, resp_na = 0,
    sha256 = "c149c5fcde0fc223bf58e1392b951384e7bad640d29d2494bc56d68381c665f4")
)

for (t in names(tabs)) {
  tab <- paste0("tan_2026_darktriad_", t)
  recipe_output(recipe_melt(d, tabs[[t]], id, covs), tab, expect[[tab]])
}
