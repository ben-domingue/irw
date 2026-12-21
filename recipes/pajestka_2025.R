# IRW recipe: pajestka_2025_{swls,courage,flourishing,siri,spane}
#
# Source:  Pajestka, G., Poraj-Weder, M. (2025), "Courage to live a good
#          life", Journal of Individual Differences, doi:10.1027/1614-0001/a000441.
#          Data: OSF project ycdxe, "courag, risk, wellbeing data.sav".
#          https://osf.io/ycdxe/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  471 Polish adults. Items as answered (the file's "_r" columns are
#          the raw answers), names as in the file:
#            _swls         Satisfaction with Life Scale, 5 items, 1-7
#            _courage      courage measure (cm_r*), 6 items, 1-7
#            _flourishing  Flourishing Scale, 8 items, 1-7
#            _siri         stimulating and instrumental risk inventory, 17
#                          items (item 17 is not in the file), 1-5
#            _spane        Scale of Positive and Negative Experience, 12, 1-5
#          id = the file's ID. cov_sex (1/2 as in the file), cov_age,
#          cov_education.
# Left out: survey duration, place of residence and the typed occupation.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/ycdxe/courag, risk, wellbeing data.sav", sha256 = "83ba6dcbc1c7474da1092345afb396fefcb41d7278ffa7846ee3950b9da4a643", url = osf_url("8xvwz"))

d <- haven::read_sav(raw)
covs <- c(cov_sex = "sex", cov_age = "age", cov_education = "eductaion")
tabs <- list(swls = "^swls_r[0-9]+$", courage = "^cm_r[0-9]+$", flourishing = "^fs_r[0-9]+$",
             siri = "^siri_r[0-9]+$", spane = "^spane_r[0-9]+$")

expect <- list(
  "pajestka_2025_swls" = list(rows = 2355, ids = 471, items = 5, resp_sum = 9301, resp_na = 0,
    sha256 = "83200831eb69bcc76de95ac6a2c49f43353f1d6512542b5c7d6fc8f153872a44"),
  "pajestka_2025_courage" = list(rows = 2826, ids = 471, items = 6, resp_sum = 13933, resp_na = 0,
    sha256 = "b7cc6ef6e2582722e5d37a6874d38bfd6b2f847242c7dc9906d44d2a9afee4ed"),
  "pajestka_2025_flourishing" = list(rows = 3768, ids = 471, items = 8, resp_sum = 18433, resp_na = 0,
    sha256 = "0ecb774741dc1440749f12b5663e606b250c27e469ccd6ad795aa049e976c4e6"),
  "pajestka_2025_siri" = list(rows = 8007, ids = 471, items = 17, resp_sum = 22367, resp_na = 0,
    sha256 = "80a7051920070d7365a36910e23a04c8d695ef4adc044e79d8c32c37d00a4f80"),
  "pajestka_2025_spane" = list(rows = 5652, ids = 471, items = 12, resp_sum = 17089, resp_na = 0,
    sha256 = "bfd1496983d9c92de5c68309cead571411304e199785930c96afb25c662c951d")
)

for (t in names(tabs)) {
  tab <- paste0("pajestka_2025_", t)
  recipe_output(recipe_melt(d, grep(tabs[[t]], names(d), value = TRUE), d$ID, covs), tab, expect[[tab]])
}
