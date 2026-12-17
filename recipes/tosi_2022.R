# IRW recipe: tosi_2022_{dd,tipi,dass21}
#
# Source:  Tosi, M. et al., "An initial comparison of the psychometric
#          properties of the Dark Triad Dirty Dozen in Spain and Portugal",
#          OSF project 9fs7c, file "dataset.csv". https://osf.io/9fs7c/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically (0.4 MB).
# Output:  three tables, 1423 adults from Portugal and Spain:
#            _dd     Dark Triad Dirty Dozen, 12 items DD1-DD12, 1-7
#            _tipi   Ten-Item Personality Inventory, TIPI1-TIPI10, 1-7, as
#                    answered (the file's *_REV reverse-scored copies are left out)
#            _dass21 DASS-21 (items EADS1-EADS21), 0-3
#          id = row number in the file. cov_country: 1 = Portugal, 2 = Spain;
#          cov_gender: 1 = male, 2 = female, 3 = other (codes inferred from the
#          authors' descriptives tables on the same OSF project); cov_age in
#          years (one age of 0 set to missing).
# Left out: marital status, district, housing, education, income, employment,
#          children, smoking, alcohol, psychiatric and infectious illness, blood
#          type, politics, religion, COVID infection, and all scale scores.
# Verified: N = 1423, matching the authors' descriptives (Portugal 1035, Spain 388).

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/9fs7c/dataset.csv",
                    sha256 = "b385d2fde0014a6479eb504da7f8e8beb3b30ebc0f724de55ece592a19988057",
                    url = osf_url("f2wda"))

d <- utils::read.csv(raw, check.names = FALSE)
d$Age[d$Age == 0] <- NA
id <- seq_len(nrow(d))
covs <- c(cov_country = "Country", cov_gender = "Gender", cov_age = "Age")

expect <- list(
  "tosi_2022_dd" = list(rows = 17076, ids = 1423, items = 12, resp_sum = 31793, resp_na = 0,
    sha256 = "28f1ed59db54459402c048bc47ff25030565f6115e8759dabeb1d8d1546f6e43"),
  "tosi_2022_tipi" = list(rows = 14230, ids = 1423, items = 10, resp_sum = 59726, resp_na = 0,
    sha256 = "b569ba9fc4907ef00741837855c65069a6f58e9eb39fe8747b08f6d3e2805dd8"),
  "tosi_2022_dass21" = list(rows = 29883, ids = 1423, items = 21, resp_sum = 20757, resp_na = 0,
    sha256 = "431ceb47d06a1101a6ce625372c3fbb9b41724cb247052b2e6f5896fd1dd68ed")
)

recipe_output(recipe_melt(d, paste0("DD", 1:12), id, covs), "tosi_2022_dd", expect$tosi_2022_dd)
recipe_output(recipe_melt(d, paste0("TIPI", 1:10), id, covs), "tosi_2022_tipi", expect$tosi_2022_tipi)
recipe_output(recipe_melt(d, paste0("EADS", 1:21), id, covs, item_names = paste0("DASS", 1:21)),
              "tosi_2022_dass21", expect$tosi_2022_dass21)
