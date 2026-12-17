# IRW recipe: tan_2025_{bas2,cbfpi15}
#
# Source:  Tan, C.-S., Swami, V., Cheng, ..., Cong, ... (2025), "Personality
#          and Positive Body Image", Journal of Individual Differences,
#          doi:10.1027/1614-0001/a000430. Data: OSF project rcz6h,
#          "Big Five & Body Appreciation_Data (N=782).sav".
#          https://osf.io/rcz6h/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically (3.8 MB).
# Output:  782 Malaysian adults:
#            _bas2     Body Appreciation Scale-2, 10 items, 1-5
#            _cbfpi15  Chinese Big Five Personality Inventory-15, 15 items,
#                      1-6 (the file's reverse-scored copies of items 13 and
#                      14 are not used)
#          Items as answered. Non-integer values in the file (imputed by
#          the authors) are left out. id = the file's ID. cov_male (1 =
#          male, 0 = female), cov_age.
# Left out: ethnicity, religion and their free-text fields, nationality,
#          consent, and all scores.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/rcz6h/Big Five & Body Appreciation_Data (N=782).sav", sha256 = "c25190abae05c6a390a8a26768d19d8fec55e54642577ff5a83d2b96c2601a0f", url = osf_url("z2yag"))

d <- haven::read_sav(raw)
d[] <- lapply(d, function(v) if (is.character(v)) v else as.numeric(haven::zap_labels(v)))
bas <- paste0("BAS2__", 1:10); cbf <- paste0("CBF_PI_", 1:15)
d[c(bas, cbf)] <- lapply(d[c(bas, cbf)], function(v) ifelse(v == round(v), v, NA))
covs <- c(cov_male = "Gender", cov_age = "Age")

expect <- list(
  "tan_2025_bas2" = list(rows = 7787, ids = 779, items = 10, resp_sum = 29177, resp_na = 0,
    sha256 = "1ef1d1367a1237353fb2cf1cda4ea6d1355fdc89b2245cd2ecc93ca509916b26"),
  "tan_2025_cbfpi15" = list(rows = 11604, ids = 774, items = 15, resp_sum = 46226, resp_na = 0,
    sha256 = "f01525b2a6e767649c358a00e2ab2bc9c5799d38971d8ce34d6c38e403c5806c")
)

recipe_output(recipe_melt(d, bas, d$ID, covs, item_names = paste0("BAS2_", 1:10)), "tan_2025_bas2", expect$tan_2025_bas2)
recipe_output(recipe_melt(d, cbf, d$ID, covs), "tan_2025_cbfpi15", expect$tan_2025_cbfpi15)
