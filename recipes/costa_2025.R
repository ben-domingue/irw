# IRW recipe: costa_2025_{mfq,ecse,pvq}
#
# Source:  Costa, P., Moreira, P. (2025), "Unveiling the moral priorities of
#          liberals and conservatives", Journal of Individual Differences,
#          doi:10.1027/1614-0001/a000447.
#          Data: OSF project x8vp6, "PopulaçãoGeral.sav". https://osf.io/x8vp6/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  425 Portuguese adults. Items as answered, names as in the file:
#            _mfq   Moral Foundations Questionnaire, MFQ1-MFQ32, 0-5
#            _ecse  social and economic conservatism, 17 issues, 0-10
#            _pvq   Portrait Values Questionnaire (IVVI1-IVVI20), 1-6
#          id = row number. cov_sex (1 = male, 2 = female), cov_age,
#          cov_education (1-7, primary to doctorate).
# Left out: nationality, occupation, marital status, political position,
#          belief in God and religious attendance, and two resistance-to-
#          change items.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/x8vp6/PopulaçãoGeral.sav", sha256 = "a5ecb493dfa51f72d33ae75278ef644db189c123d3fb5818d8996a26abbb6f30", url = osf_url("s5wxq"))

d <- haven::read_sav(raw)
id <- seq_len(nrow(d))
covs <- c(cov_sex = "Sexo", cov_age = "Idade", cov_education = "Escolaridade")
tabs <- list(mfq = paste0("MFQ", 1:32), ecse = paste0("ECSE", 1:17), pvq = paste0("IVVI", 1:20))

expect <- list(
  "costa_2025_mfq" = list(rows = 11695, ids = 374, items = 32, resp_sum = 35026, resp_na = 0,
    sha256 = "f64fe0efb602b8bcabcd23f54457cab32a461ce3583f858d8f857d847542664a"),
  "costa_2025_ecse" = list(rows = 5829, ids = 344, items = 17, resp_sum = 34578, resp_na = 0,
    sha256 = "f87d6276a152aa3235657c7de358f9d3221c3e6a9a591d516ed09df8757868ba"),
  "costa_2025_pvq" = list(rows = 6575, ids = 329, items = 20, resp_sum = 27742, resp_na = 0,
    sha256 = "f4d9b41e13fbbb896ca5599782ca9d87f64aa4d819ce49800d5d375910383e9b")
)

for (t in names(tabs)) {
  tab <- paste0("costa_2025_", t)
  recipe_output(recipe_melt(d, tabs[[t]], id, covs), tab, expect[[tab]])
}
