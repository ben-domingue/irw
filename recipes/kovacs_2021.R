# IRW recipe: kovacs_2021_rtsq
#
# Source:  Kovács, L. N., Kocsel, N. et al. (2021), "Validating the bifactor
#          structure of the Ruminative Thought Style Questionnaire - A
#          psychometric study", PLoS ONE, doi:10.1371/journal.pone.0254986.
#          Data: OSF project c6zkd, "Study1.sav" and "Study2.sav".
#          https://osf.io/c6zkd/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw files: downloaded automatically (47 KB, 17 KB).
# Output:  one table: the 20 Hungarian RTSQ items, 1-7 ("not at all" to "very
#          well"), Study 1 (1123 adults) and Study 2 (320). id = row number,
#          Study 2 offset by 10000. cov_study (1, 2), cov_gender (1 = male,
#          2 = female), cov_age (years).
# Left out: CES-D, BSI, Zung and RRS, which the files hold only as scores.

source("irw_recipe_helpers.R", local = TRUE)

r1 <- recipe_input("raw/c6zkd/Study1.sav", sha256 = "3e12d6429f38f8e36768793ca9f3ac80fc1ef792ad5ee6f81303f13ca5e490f1", url = osf_url("6zjnm"))
r2 <- recipe_input("raw/c6zkd/Study2.sav", sha256 = "dbf1135669b45592424fadb1781b941fec8ac2464a7cb7c133568dedf7530488", url = osf_url("shj8g"))
s1 <- haven::read_sav(r1); s1[] <- lapply(s1, haven::zap_labels)
s2 <- haven::read_sav(r2); s2[] <- lapply(s2, haven::zap_labels)
s1$study <- 1; s2$study <- 2; s2$gender <- s2$sex
items <- paste0("RTSQ_", 1:20)
covs <- c(cov_study = "study", cov_gender = "gender", cov_age = "age")

expect <- list(
  "kovacs_2021_rtsq" = list(rows = 28810, ids = 1443, items = 20, resp_sum = 118398, resp_na = 0,
    sha256 = "6075c0cf8876bbec3993d38735de2f04781b65987b5f0ea3cb40ea8fb01edbfb")
)

recipe_output(rbind(recipe_melt(s1, items, seq_len(nrow(s1)), covs),
                    recipe_melt(s2, items, 10000 + seq_len(nrow(s2)), covs)),
              "kovacs_2021_rtsq", expect$kovacs_2021_rtsq)
