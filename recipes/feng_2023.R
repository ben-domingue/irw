# IRW recipe: feng_2023_{mopds,ohip14}
#
# Source:  Feng, ... Guo, Y. et al. (2023), "Cross-cultural adaptation and
#          psychometric properties of the Mainland Chinese version of the
#          Manchester Orofacial Pain Disability Scale ...", BMC Medical
#          Research Methodology, doi:10.1186/s12874-023-01976-8.
#          Data: OSF project 7dnvq, "raw data.xlsx". https://osf.io/7dnvq/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically (0.3 MB). Columns are named by the full
#          item wording; the recipe takes them by position and checks the
#          first wording of each block.
# Output:  1015 Chinese university students:
#            _mopds   Manchester Orofacial Pain Disability Scale, 25 items as in
#                     the file (its numbering skips 6), 0-2
#            _ohip14  Oral Health Impact Profile-14, 0-4 ("(Skip)" dropped)
#          Items named mopds1... / ohip1... in file order. id = row number
#          (the file's "Number" repeats). cov_age, cov_gender (1, 2 as in the
#          file), cov_grade (1-3), cov_subject (1-4, field of study).
# Left out: self-rated health, clinic visits, diagnoses and the pain screening
#          questions (mixed free-text duration answers).

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/7dnvq/raw data.xlsx", sha256 = "a2fed44ee9f2d25aa70896b784b44406f22ed270d10f345dfb405804755bf301", url = osf_url("8efp3"))

d <- as.data.frame(readxl::read_excel(raw))
stopifnot(startsWith(names(d)[32], "1. Have you ever had problems with your teeth"),
          startsWith(names(d)[46], "MOPD_1."), ncol(d) == 70)
oh <- names(d)[32:45]; mo <- names(d)[46:70]
d[oh] <- lapply(d[oh], function(v) suppressWarnings(as.numeric(ifelse(v == "(Skip)", NA, v))))
id <- seq_len(nrow(d))
covs <- c(cov_age = "Age", cov_gender = "Gender", cov_grade = "Grade", cov_subject = "Subject")

expect <- list(
  "feng_2023_mopds" = list(rows = 25375, ids = 1015, items = 25, resp_sum = 4821, resp_na = 0,
    sha256 = "ae73a62e9fbac3ca8cfafa4dedcc27ab9c49981fd8ef41deea76288b58dea7f8"),
  "feng_2023_ohip14" = list(rows = 13704, ids = 984, items = 14, resp_sum = 6876, resp_na = 0,
    sha256 = "e745bb5bdee8b6c4b3e45b2a8009043fbf82277077d63f6630730c55ecb2ee83")
)

recipe_output(recipe_melt(d, mo, id, covs, item_names = paste0("mopds", seq_along(mo))), "feng_2023_mopds", expect$feng_2023_mopds)
recipe_output(recipe_melt(d, oh, id, covs, item_names = paste0("ohip", seq_along(oh))), "feng_2023_ohip14", expect$feng_2023_ohip14)
