# IRW recipe: kuper_2025_isp_{bfi2,honesty,bbi,rsq,inthapp}
#
# Source:  Kuper, N., Gardiner, G., Baranski, E., Funder, D., Rauthmann, J. et
#          al. (2025), "Cultural differences in the personality triad: the
#          interplay of personality traits, situation characteristics, and
#          behavioral states around the world", PsyArXiv,
#          doi:10.31234/osf.io/d936m (International Situations Project data).
#          Data: OSF project c4emf, "Data/dat_item_final.txt". https://osf.io/c4emf/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically (9.5 MB).
# Output:  15,221 adults in 62 countries, describing themselves and the
#          situation they were in at 7 pm the day before. Items as answered,
#          names as in the file:
#            _bfi2     BFI-2, 59 of its 60 items (BFI5 is not in the file), 1-5
#            _honesty  ten honesty-humility items, 1-5
#            _bbi      Brief Behavior Inventory, 12 items, 1-9
#            _rsq      Riverside Situational Q-sort items (NineCat_rsq*), 23, 1-9
#            _inthapp  interdependent happiness, 9 items
#          id = the file's Participant. cov_country, cov_language, cov_age,
#          cov_gender and cov_social_status as in the file.
# Left out: the life-satisfaction, tightness and construal items (the file
#          stores some of them already reversed, marked "r"), and all scale
#          and country scores.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/c4emf/dat_item_final.txt", sha256 = "4de85760a1cdf3b72ece562551ce58a30d518b0f72c048391d88964dd56580ec", url = osf_url("65zg3"))

# The header has one name fewer than the rows: the first field is a row number.
d <- utils::read.table(raw, header = TRUE, row.names = 1, stringsAsFactors = FALSE)
covs <- c(cov_country = "country", cov_language = "Language", cov_age = "Age", cov_gender = "Gender",
          cov_social_status = "SocialStatus")
tabs <- list(bfi2 = grep("^BFI[0-9]+$", names(d), value = TRUE), honesty = paste0("Honest", 1:10),
             bbi = grep("^BBI[0-9]+$", names(d), value = TRUE), rsq = grep("^NineCat_rsq", names(d), value = TRUE),
             inthapp = paste0("IntHapp", 1:9))

expect <- list(
  "kuper_2025_isp_bfi2" = list(rows = 896198, ids = 15221, items = 59, resp_sum = 2901508, resp_na = 0,
    sha256 = "c39c39e51635ffcdf262a4acccdd3d4bde163f595d05fe22accbd06cee7df924"),
  "kuper_2025_isp_honesty" = list(rows = 152079, ids = 15221, items = 10, resp_sum = 428245, resp_na = 0,
    sha256 = "3e5351e8eabcb966d522d4be22a192c1421cd2dede12a8d3dccec07c867abf72"),
  "kuper_2025_isp_bbi" = list(rows = 182652, ids = 15221, items = 12, resp_sum = 874555, resp_na = 0,
    sha256 = "da11d8422db3d95f3446af2cc7f252c681d71fc8706bd7b3c0f1b0d8bad34911"),
  "kuper_2025_isp_rsq" = list(rows = 349761, ids = 15217, items = 23, resp_sum = 1786482, resp_na = 0,
    sha256 = "ac3353fc278bf9e7205c8969d4870a90b3c8e28ac0e2ef46503db3802a584f98"),
  "kuper_2025_isp_inthapp" = list(rows = 136989, ids = 15221, items = 9, resp_sum = 474375, resp_na = 0,
    sha256 = "ded53b1f932313580b4ffeadafe7efe1f1bbb3c36335536561cedb87736c6c6d")
)

for (t in names(tabs)) {
  tab <- paste0("kuper_2025_isp_", t)
  recipe_output(recipe_melt(d, tabs[[t]], d$Participant, covs), tab, expect[[tab]])
}
