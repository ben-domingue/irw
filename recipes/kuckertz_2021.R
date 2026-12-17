# IRW recipe: kuckertz_2021_{ybocs,docs}
#
# Source:  Kuckertz, J. M. et al. (2021), "Reevaluating the psychometric
#          properties of symptom measures within longitudinal contexts:
#          Applications to OCD", Psychological Assessment,
#          doi:10.1037/pas0001017. Data: OSF project yz4dr,
#          "R script and data/OCD Psychometrics Data_OSF_paper.csv".
#          https://osf.io/yz4dr/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically (0.5 MB).
# Output:  two tables, 570 patients in residential treatment for OCD, rated at
#          admission and weekly for up to 8 weeks:
#            _ybocs  Y-BOCS, 10 items, 0-4
#            _docs   Dimensional Obsessive-Compulsive Scale, 20 items, 0-4;
#                    item docs_c<category>_<n> is item n of symptom category
#                    1-4 (the file's docs<n>_cat<category>)
#          wave: 0 = admission, 1-8 = treatment week. id = the file's
#          participant id. cov_ocdprimary as in the file (OCD the primary
#          diagnosis).
# Left out: total and subscale scores.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/yz4dr/OCD Psychometrics Data_OSF_paper.csv",
                    sha256 = "e41f96bb337787af779820a8ebaa7884a61289f003a3ee55890b65e786b4c114",
                    url = osf_url("fasr6"))

d <- utils::read.csv(raw, check.names = FALSE)
waves <- c(admit = 0, setNames(1:8, paste0("week", 1:8)))

stack <- function(pattern, rename) {
  cols <- grep(pattern, names(d), value = TRUE)
  do.call(rbind, lapply(cols, function(v) {
    w <- sub(".*_", "", v)
    data.frame(id = d$ocdi_id_participant, item = rename(v), resp = as.numeric(d[[v]]),
               wave = unname(waves[w]), cov_ocdprimary = d$ocdprimary)
  }))
}
yb <- stack("^ybocs[0-9]+_", function(v) sub("_.*", "", v))
dc <- stack("^docs[0-9]_cat[0-9]_", function(v) sub("^docs([0-9])_cat([0-9])_.*", "docs_c\\2_\\1", v))

expect <- list(
  "kuckertz_2021_ybocs" = list(rows = 34778, ids = 570, items = 10, resp_sum = 71728, resp_na = 0,
    sha256 = "b26f40aa1e7c45d9f108961dd158109eaf598469b25e6285ed9375c0dc0d07c0"),
  "kuckertz_2021_docs" = list(rows = 69236, ids = 570, items = 20, resp_sum = 82536, resp_na = 0,
    sha256 = "4fc01cea8c6364688ce8c2e3d87addf9071f9ab40bd7bf62f421906e70fe30d9")
)

recipe_output(yb[!is.na(yb$resp), ], "kuckertz_2021_ybocs", expect$kuckertz_2021_ybocs)
recipe_output(dc[!is.na(dc$resp), ], "kuckertz_2021_docs", expect$kuckertz_2021_docs)
