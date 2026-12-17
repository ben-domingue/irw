# IRW recipe: tsukawaki_2023_tepi
#
# Source:  Tsukawaki, R., Maki, ..., Hirata, ..., Okahana, ..., Shimoda, ...
#          (2023), "Multidimensional Psychometrics of Teacher Educators'
#          Professional Identity: An Initial Validation with Teacher Educators
#          in Southeast Asia", Education Sciences, doi:10.3390/educsci13090943.
#          Data: OSF project 58eaz, "data_set.csv" (item wording in the
#          project's Codebook.docx). https://osf.io/58eaz/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  one table: 192 teacher educators, 32 professional-identity items
#          (Q1-Q32), 1-4 as answered. id = row number. cov_age,
#          cov_gender (0, 1), cov_country (1-3), cov_education (1-4); codes
#          as in the file (see the codebook).
# Left out: years taught at each school level and the six role scores.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/58eaz/data_set.csv", sha256 = "1326418cb1fc29ece7210c87e52d2d6a9b6c3c77447c3f636fa7bdc35d4f8650", url = osf_url("vmxhw"))

d <- utils::read.csv(raw, check.names = FALSE)
covs <- c(cov_age = "age", cov_gender = "gender", cov_country = "country", cov_education = "final_education")

expect <- list(
  "tsukawaki_2023_tepi" = list(rows = 6144, ids = 192, items = 32, resp_sum = 21186, resp_na = 0,
    sha256 = "95aad16b74154f593812aaa35aa6ba9053e110fe788d22d7dedf3f85df2c6216")
)

recipe_output(recipe_melt(d, paste0("Q", 1:32), seq_len(nrow(d)), covs), "tsukawaki_2023_tepi", expect$tsukawaki_2023_tepi)
