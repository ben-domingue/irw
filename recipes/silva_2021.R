# IRW recipe: silva_2021_spsq
#
# Source:  Silva, L. et al., "SPSQ Validation", OSF project b98kx, file
#          "spsq_cronbach.tsv". https://osf.io/b98kx/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically (5 KB).
# Output:  one table, 110 respondents (61 in Brazil, 49 in Macao) to the 20
#          SPSQ items, 1-5. Items 12 and 13 are marked "(R)" in the file; they
#          are carried as they appear there, and the file does not say whether
#          they were already reversed. id = row number. cov_country (Brazil /
#          Macao).
# Notes:   the authors' script reads the same file. The year in the table name
#          is the OSF project's; no paper was located.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/b98kx/spsq_cronbach.tsv",
                    sha256 = "deb81ed2deccbd3681c0efaaeb09ae937359fde47b5f80c61cecec6b8554ce7f",
                    url = osf_url("94h7y"))

d <- utils::read.delim(raw, check.names = FALSE)
items <- grep("^Item", names(d), value = TRUE)

expect <- list(
  "silva_2021_spsq" = list(rows = 2200, ids = 110, items = 20, resp_sum = 8482, resp_na = 0,
    sha256 = "3281cc3c17079e6a2cf249b0a0818649eb60598a926cda108abe15da086fdb85")
)

recipe_output(recipe_melt(d, items, seq_len(nrow(d)), c(cov_country = "Country"),
                          item_names = paste0("spsq", sub("^Item ([0-9]+).*", "\\1", items))),
              "silva_2021_spsq", expect$silva_2021_spsq)
