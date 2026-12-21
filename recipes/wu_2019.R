# IRW recipe: wu_2019_{narcissism,fne,dishonesty}
#
# Source:  Wu, S., Liang, J., Lin, J., Cai, W. (2019), "Oneself is more
#          important: exploring the role of narcissism and fear of negative
#          evaluation in the relationship between subjective social class and
#          dishonesty", PLOS ONE, doi:10.1371/journal.pone.0218076.
#          Data: OSF project f4bsq, "Data/data.sav". https://osf.io/f4bsq/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  400 Chinese adults (ages 17-62). Items as answered, 1-7:
#            _narcissism  18 narcissism items (narci_*)
#            _fne         fear of negative evaluation, 12 items
#            _dishonesty  12 dishonest-behaviour items
#          id = row number. cov_gender (-1 = female, 1 = male), cov_age,
#          cov_ssc (subjective social class, 1-10).

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/f4bsq/data.sav", sha256 = "ac31e5f5307b08fb1626f5009414ba31cdcc78002a43a22b64b528c4144c08c0", url = osf_url("43vzu"))

d <- haven::read_sav(raw)
id <- seq_len(nrow(d))
covs <- c(cov_gender = "gender", cov_age = "age", cov_ssc = "SSC")
tabs <- list(narcissism = paste0("narci_", 1:18), fne = paste0("FNE_", 1:12), dishonesty = paste0("dishonesty_", 1:12))

expect <- list(
  "wu_2019_narcissism" = list(rows = 7200, ids = 400, items = 18, resp_sum = 24242, resp_na = 0,
    sha256 = "efbe981e8da5c9a5190171d78723d34077cb41acc920ceae0b84dbb00562dac5"),
  "wu_2019_fne" = list(rows = 4800, ids = 400, items = 12, resp_sum = 18583, resp_na = 0,
    sha256 = "3942998b8247ef91a0339fd197ea8053d1d3798bf8b0f79213f6ae4ca4b31634"),
  "wu_2019_dishonesty" = list(rows = 4800, ids = 400, items = 12, resp_sum = 15759, resp_na = 0,
    sha256 = "a7a4412bede773e0f7f0bda756533d599c4d7dcec4b1bf157e1cb60325344a21")
)

for (t in names(tabs)) {
  tab <- paste0("wu_2019_", t)
  recipe_output(recipe_melt(d, tabs[[t]], id, covs), tab, expect[[tab]])
}
