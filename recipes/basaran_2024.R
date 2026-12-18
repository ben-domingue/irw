# IRW recipe: basaran_2024_apq
#
# Source:  Basaran, ... van den Berg, R. et al. (2024), "The Swedish version
#          of the Alabama parenting questionnaire: Psychometric evaluation and
#          norms", Scandinavian Journal of Psychology, doi:10.1111/sjop.13006.
#          Data: OSF project n7q3p, "APQ_data_public.xlsx". https://osf.io/n7q3p/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically (0.2 MB).
# Output:  one table: 799 Swedish parents on the 42-item Alabama Parenting
#          Questionnaire (parent form), 1-5, items as answered. id = row number.
#          cov_source (Schools / Social media, how the parent was recruited),
#          cov_childsex (Pojke = boy, Flicka = girl), cov_childage (years),
#          cov_respondent (Mamma, Pappa, Bonusmamma, Bonuspappa, Annan).
# Left out: survey duration, country of birth, living arrangement, number of
#          siblings, civil status and the remaining background questions.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/n7q3p/APQ_data_public.xlsx", sha256 = "e64f25de308bfdd709655a092d3156f4d5ea34e64699c73d9263db95db3f7441", url = osf_url("3qzmw"))

d <- as.data.frame(readxl::read_excel(raw))
items <- paste("Item", 1:42)

expect <- list(
  "basaran_2024_apq" = list(rows = 33558, ids = 799, items = 42, resp_sum = 87673, resp_na = 0,
    sha256 = "cd006481ae95a3423ea40498f06ddba91057cc4567eb2253db94a08d953cc7a4")
)

recipe_output(recipe_melt(d, items, seq_len(nrow(d)),
                          c(cov_source = "Data source", cov_childsex = "Q1.3", cov_childage = "Q1.4", cov_respondent = "Q1.8"),
                          item_names = paste0("apq", 1:42)),
              "basaran_2024_apq", expect$basaran_2024_apq)
