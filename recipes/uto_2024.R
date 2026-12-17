# IRW recipe: uto_2024_aes_ratings
#
# Source:  Uto, M., Aramaki, K. (2024), "Linking essay-writing tests using
#          many-facet models and neural automated essay scoring", Behavior
#          Research Methods, doi:10.3758/s13428-024-02485-2.
#          Data: GitHub AI-Behaviormetrics/LinkingIRTbyAES,
#          source/data/1_for_IRT/{focal,reference}/data.csv, at commit 599a9e8.
# Why a recipe: the repository is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw files: downloaded automatically.
# Output:  1,233 essays (one ASAP prompt) scored 1-5 by human raters, two to
#          four raters per essay; 3,250 ratings. Two groups of essays and
#          raters, as the authors split them for the linking study:
#          cov_group = "focal" (632 essays) or "reference" (601). Ids and
#          rater ids restart at 1 in each source file, so both carry a group
#          prefix (f/r). item = "essay": every essay answers the same prompt.
# Left out: the essay text. Nothing from the essays is kept.

source("irw_recipe_helpers.R", local = TRUE)

base <- "https://raw.githubusercontent.com/AI-Behaviormetrics/LinkingIRTbyAES/599a9e8b954f2a42b193c2c8c95f9033a26652c0/source/data/1_for_IRT"
files <- list(
  focal = recipe_input("raw/gh_aes/focal_data.csv",
                       sha256 = "b35eeceacb08c05d9ef2a9b74427f1743d595f0e7d7c71a97e5175b2bab0d6bb",
                       url = paste0(base, "/focal/data.csv")),
  reference = recipe_input("raw/gh_aes/reference_data.csv",
                           sha256 = "80d200f46a2619dc14677db22c2f71d96aa768ebd66ff75789f5a308c57e4fd7",
                           url = paste0(base, "/reference/data.csv")))

out <- do.call(rbind, lapply(names(files), function(g) {
  d <- utils::read.csv(files[[g]])
  p <- substr(g, 1, 1)
  data.frame(id = paste0(p, d$essay_id), item = "essay", resp = d$score,
             rater = paste0(p, d$rater), cov_group = g)
}))

expect <- list(
  "uto_2024_aes_ratings" = list(rows = 3250, ids = 1233, items = 1, resp_sum = 11985, resp_na = 0,
    sha256 = "3b315ad653ea55397d5cc5a26315bfcae712148579efa95b994ff43b60fe1986")
)

recipe_output(out, "uto_2024_aes_ratings", expect$uto_2024_aes_ratings)
