# IRW recipe: balcerowska_2022_{gpius2,bfas,bsmas,ppcs,ecrr,tils,lsas}
#
# Source:  Balcerowska, J. M., Bereznowski, P. et al. (2022), "The Generalized
#          Problematic Internet Use Scale 2 in a Polish sample: psychometric
#          validation and relationships with ...", Current Issues in
#          Personality Psychology, doi:10.5114/cipp/151869.
#          Data: OSF project d2t3r, "dataset.sav". https://osf.io/d2t3r/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically (0.1 MB).
# Output:  one table per questionnaire, 1183 Polish young adults:
#            _gpius2 (15 items, 1-7), _bfas (Bergen Facebook Addiction Scale,
#            6, 1-5), _bsmas (Bergen Social Media Addiction Scale, 6, 1-5),
#            _ppcs (Problematic Pornography Consumption Scale, 18, 1-7,
#            answered by 630), _ecrr (ECR-R short, 16, 1-7), _tils
#            (Three-Item Loneliness Scale, 3, 1-3), _lsas (5 items, 1-6, named
#            LSAS in the file).
#          Items as answered (the file has no labels for them). id = the file's
#          "no". cov_gender (1, 2; unlabelled in the file), cov_age (years).
# Left out: frequency of use of each social network, of pornography and of
#          the internet for study and work.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/d2t3r/dataset.sav", sha256 = "ca88c028dad327e72e5501cbb90c2fb29b941e4d546713996ad62e32a57a1c59", url = osf_url("43frp"))

d <- haven::read_sav(raw)
d[] <- lapply(d, haven::zap_labels)
covs <- c(cov_gender = "gender", cov_age = "age")
mk <- function(p) recipe_melt(d, grep(p, names(d), value = TRUE), d$no, covs)
tabs <- c(gpius2 = "^GPIUS", bfas = "^BFAS", bsmas = "^BSMAS", ppcs = "^PPCS", ecrr = "^ECRR", tils = "^TILS", lsas = "^LSAS")

expect <- list(
  "balcerowska_2022_gpius2" = list(rows = 17688, ids = 1182, items = 15, resp_sum = 48358, resp_na = 0,
    sha256 = "1a40ae366ccdad85d37e7a8f751002342611898223b567b9f4e0bdb62dfd6c12"),
  "balcerowska_2022_bfas" = list(rows = 7047, ids = 1176, items = 6, resp_sum = 15078, resp_na = 0,
    sha256 = "aed4ec3a370211a91b22c587c0f7c8d2dd0ba2f3d9e301ce0e41ca39002d6c66"),
  "balcerowska_2022_bsmas" = list(rows = 7081, ids = 1182, items = 6, resp_sum = 17389, resp_na = 0,
    sha256 = "ce68eac2e0993614c332b66a0b856b397dfbc162ac7403faa29951d38a4ef88d"),
  "balcerowska_2022_ppcs" = list(rows = 11324, ids = 630, items = 18, resp_sum = 18732, resp_na = 0,
    sha256 = "cebe062ff688eb31cc32881cac02acdfb9bfba887e810f800129546a17f1f4ab"),
  "balcerowska_2022_ecrr" = list(rows = 18810, ids = 1178, items = 16, resp_sum = 78472, resp_na = 0,
    sha256 = "7bb1a4d23f86069f21e642023efcd789c022ff05efb188a4c92960a6713a4097"),
  "balcerowska_2022_tils" = list(rows = 3536, ids = 1179, items = 3, resp_sum = 5842, resp_na = 0,
    sha256 = "31e7b62f2fb1ff63579681caf226c4b9fcf5be636e6fccedadaab8a01057bfd1"),
  "balcerowska_2022_lsas" = list(rows = 5906, ids = 1182, items = 5, resp_sum = 12858, resp_na = 0,
    sha256 = "13d3085e1fd3edbf00e5ecfa4cf21f88ee68a37925a5fcf58e8fd6a178dd0718")
)

for (t in names(tabs)) {
  tab <- paste0("balcerowska_2022_", t)
  recipe_output(mk(tabs[[t]]), tab, expect[[tab]])
}
