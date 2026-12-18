# IRW recipe: cai_2025_clozchi
#
# Source:  Cai, J., Han, Y., Jiang, X. (2025), "ClozCHI: A cloze test for
#          measuring L2 Chinese proficiency from novice to advanced levels",
#          Behavior Research Methods, doi:10.3758/s13428-025-02834-9.
#          Data: OSF project 5kcrq, "ClozCHI_IRT_dataset.csv". https://osf.io/5kcrq/
# Why a recipe: the deposit is licensed CC BY-NC-ND 4.0. The no-derivatives
#          term rules out IRW reposting a reshaped copy, but anyone may
#          download it and reshape it for their own use.
# Raw file: downloaded automatically.
# Output:  225 learners of Chinese (HSK test takers) on the 71 cloze items,
#          scored 0/1 as in the file. id = the file's test-taker ID.
# Left out: the supplementary file of 97 learners below HSK 3 (its scores
#          are fractions, not item responses) and the per-table SPSS files.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/5kcrq/ClozCHI_IRT_dataset.csv", sha256 = "e5cdc33f44903137bd962fec6a6366147bc39ed7b47b2eee5c3c8a43ee668ccc", url = osf_url("fv4zx"))

d <- utils::read.csv(raw, fileEncoding = "UTF-8-BOM", check.names = FALSE)
items <- paste0("item", 1:71)

expect <- list(
  "cai_2025_clozchi" = list(rows = 15975, ids = 225, items = 71, resp_sum = 7475, resp_na = 0,
    sha256 = "8cd186bbabe2988ee99bb9334eba2adbbc8c80b470f70174b89e3c68e3ae8ee6")
)

recipe_output(recipe_melt(d, items, d[["HSK Test Takers ID"]]), "cai_2025_clozchi", expect$cai_2025_clozchi)
