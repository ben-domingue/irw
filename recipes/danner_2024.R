# IRW recipe: danner_2024_{biss,bfi2}
#
# Source:  Danner, D., Lechner, C. M. (2024), "Big Five domains and facets
#          contextualized to the work domain outperform noncontextualized
#          ones", Journal of Individual Differences, doi:10.1027/1614-0001/a000421.
#          Data: OSF project wn3v6, "data.sas7bdat". https://osf.io/wn3v6/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  290 employed German adults. Items as answered, 1-5:
#            _biss  work-contextualised Big Five inventory, biss1-biss90
#            _bfi2  BFI-2, 60 items
#          id = row number. cov_sex (1/2 as in the file), cov_age, cov_edu.
# Left out: the work outcomes (job satisfaction, turnover intention,
#          citizenship behaviour, burnout, commitment), self-rated health and
#          all scale scores.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/wn3v6/data.sas7bdat", sha256 = "7f0a485a03191498f0cb63cea9e2d150655cc08fcd088e4f51febed3c9958bc9", url = osf_url("rt2v8"))

d <- haven::read_sas(raw)
id <- seq_len(nrow(d))
covs <- c(cov_sex = "sex", cov_age = "age", cov_edu = "edu")

expect <- list(
  "danner_2024_biss" = list(rows = 26028, ids = 290, items = 90, resp_sum = 100123, resp_na = 0,
    sha256 = "9b6a1d3e09b6ee2396f6e3314a2c079f5b55b47a69c941991c3327d7d2f72257"),
  "danner_2024_bfi2" = list(rows = 17400, ids = 290, items = 60, resp_sum = 58525, resp_na = 0,
    sha256 = "9e993db9cebcbc7d3b138cdaec5511cda4a9d6e6e9784d790420863c8c47b6eb")
)

recipe_output(recipe_melt(d, paste0("biss", 1:90), id, covs), "danner_2024_biss", expect$danner_2024_biss)
recipe_output(recipe_melt(d, paste0("bfi2_", 1:60), id, covs), "danner_2024_bfi2", expect$danner_2024_bfi2)
