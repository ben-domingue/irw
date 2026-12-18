# IRW recipe: urruela_2021_{vis,vis_a}
#
# Source:  Urruela, C., Greco, A. M., Díaz-Faes, D. A. et al. (2021),
#          "Validation of an Extended Violent Ideations Scale to measure both
#          non-sexual and sexual violent ideations" (preprint
#          doi:10.31234/osf.io/r4yks). Data: OSF project h3edw,
#          "Data/VIS_ES.csv". https://osf.io/h3edw/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically (0.2 MB).
# Output:  two tables, 752 adults in Spain:
#            _vis    Violent Ideations Scale, 14 items (item_1-item_14)
#            _vis_a  the 6 additional items of the extended scale (A_item_1-6),
#                    answered by a subset
#          resp: 0 = Never, 1 = Rarely, 2 = Occasionally, 3 = Often,
#          4 = Very often (the file stores the labels). id = row number.
#          cov_gender (Female / Male / Others), cov_age (years),
#          cov_education (the file's "Studies" level).
# Left out: occupation, country, migrant origin and ethnicity.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/h3edw/VIS_ES.csv", sha256 = "738cd070ea1d92610408725a4d441c564cc8a4d94e009da30c7718ee291b6093", url = osf_url("usybm"))

d <- utils::read.csv(raw, sep = ";", check.names = FALSE)
lv <- c("Never", "Rarely", "Occasionally", "Often", "Very_Often")
it <- grep("item_", names(d), value = TRUE)
d[it] <- lapply(d[it], function(v) match(v, lv) - 1)
id <- seq_len(nrow(d))
covs <- c(cov_gender = "Gender", cov_age = "Age", cov_education = "Studies")

expect <- list(
  "urruela_2021_vis" = list(rows = 10498, ids = 752, items = 14, resp_sum = 4000, resp_na = 0,
    sha256 = "e015fa9bc5f5e203987168d60f392fe856c4d64c2255c1b7cd35143b05611452"),
  "urruela_2021_vis_a" = list(rows = 3627, ids = 605, items = 6, resp_sum = 1883, resp_na = 0,
    sha256 = "f5c775a7c2ba7edff5765d82936fe5d5d74f748e00444e27312f237f814a740e")
)

recipe_output(recipe_melt(d, paste0("item_", 1:14), id, covs), "urruela_2021_vis", expect$urruela_2021_vis)
recipe_output(recipe_melt(d, paste0("A_item_", 1:6), id, covs), "urruela_2021_vis_a", expect$urruela_2021_vis_a)
