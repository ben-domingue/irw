# IRW recipe: howard_2023_{honesty_humility,mach}
#
# Source:  Howard, M. C., Manix, K. G. (2023), "Assessing the shared facets
#          of Honesty-Humility and Machiavellianism", Journal of Individual
#          Differences, doi:10.1027/1614-0001/a000384.
#          Data: OSF project kgebj (component f7w23), "Supplemental Material
#          A - Datafile.csv". https://osf.io/kgebj/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  490 US adults. Items as answered, 1-7:
#            _honesty_humility  HEXACO-100 Honesty-Humility, 16 items in
#                               four facets (Sinc, Fair, GreedA, Modest)
#            _mach              Five-factor Machiavellianism items, 16, in
#                               four facets (Amoral, DforC, DforS, Dist)
#          id = row number. cov_age (ages under 16 set to NA: the file has a
#          0), cov_gender (as in the file: 0, 1 or Other).
# Left out: the reversed copies (*R), attention checks, scale means, the
#          typed gender answer and location.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/f7w23/Supplemental Material A - Datafile.csv", sha256 = "afeb96260cf250a66d9ff9f57cc638c23a3ccecd9071b6839f4c6909315bf3d3", url = osf_url("9d4jw"))

d <- utils::read.csv(raw, stringsAsFactors = FALSE)
d$Age[d$Age < 16] <- NA
id <- seq_len(nrow(d))
covs <- c(cov_age = "Age", cov_gender = "Gender")
hh <- paste0(rep(c("Sinc_", "Fair_", "GreedA_", "Modest_"), each = 4), 1:4)
mach <- c(paste0("Amoral_", 1:5), paste0("DforC_", 1:3), paste0("DforS_", 1:3), paste0("Dist_", 1:5))

expect <- list(
  "howard_2023_honesty_humility" = list(rows = 7820, ids = 490, items = 16, resp_sum = 30228, resp_na = 0,
    sha256 = "04a93301c025f3ab34927c2ba9d3aeb87b5913452e1cdfb0e588682f0ffbed03"),
  "howard_2023_mach" = list(rows = 7827, ids = 490, items = 16, resp_sum = 26058, resp_na = 0,
    sha256 = "126c6875f567c314ae77d73bfd5fb067b23a5d448fb45e1ee3382ce4a9518eec")
)

recipe_output(recipe_melt(d, hh, id, covs), "howard_2023_honesty_humility", expect$howard_2023_honesty_humility)
recipe_output(recipe_melt(d, mach, id, covs), "howard_2023_mach", expect$howard_2023_mach)
