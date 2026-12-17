# IRW recipe: lehmivaara_2024_{tpas,panas,stai_s,stai_t}
#
# Source:  Lehmivaara, J. et al. (2024), "Psychometric Evaluation of the
#          Swedish Version of the Types of Positive Affect Scale (TPAS)".
#          Data: OSF project th643, "tpas_440.sav". https://osf.io/th643/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically (58 KB).
# Output:  four tables, 440 Swedish adults (40 did not finish the survey;
#          their answers are kept):
#            _tpas    Types of Positive Affect Scale, 18 items (tp1-tp18), 1-5
#            _panas   short PANAS, 5 positive (pa1-5) and 5 negative (na1-5)
#                     adjectives, 1-5
#            _stai_s  5 state-anxiety items (as1-as5), 1-5
#            _stai_t  5 trait-anxiety items (at1-at5), 1-5
#          The SPSS file labels each item with its Swedish wording.
#          id = row number. cov_age (years), cov_gender (1 = woman, 2 = man,
#          3 = non-binary, 4 = prefer not to say), cov_education (years of
#          schooling, 1-25).
# Left out: relationship status, consent answers, median splits and scale scores.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/th643/tpas_440.sav", sha256 = "74aa9f606596bcb911f62904f200b108ad1e933bbc348bd5a3ee087eacdc0280", url = osf_url("8m465"))

d <- haven::read_sav(raw)
d[] <- lapply(d, haven::zap_labels)
id <- seq_len(nrow(d))
covs <- c(cov_age = "Age", cov_gender = "Gender", cov_education = "Education")

expect <- list(
  "lehmivaara_2024_tpas" = list(rows = 7920, ids = 440, items = 18, resp_sum = 23141, resp_na = 0,
    sha256 = "2e5bef7f1fa9a45e46158c3ff376d3285db1eabbb0fbc86daeede5ef33bdf897"),
  "lehmivaara_2024_panas" = list(rows = 4030, ids = 403, items = 10, resp_sum = 9590, resp_na = 0,
    sha256 = "32fb59c6a653af577f5d3e693757c390ce582a1c7041309da12bc76ace54df37"),
  "lehmivaara_2024_stai_s" = list(rows = 2005, ids = 401, items = 5, resp_sum = 3302, resp_na = 0,
    sha256 = "cb8fcb29ec742675f3b7283f88c10bdd9b8339ae301e55a6d24b3ed4c86da7e9"),
  "lehmivaara_2024_stai_t" = list(rows = 2000, ids = 400, items = 5, resp_sum = 4249, resp_na = 0,
    sha256 = "e2c62e586e0cdbdbc5da92ee024ce738686eef41e3f2bf7d54c8ea179dac8547")
)

recipe_output(recipe_melt(d, paste0("tp", 1:18), id, covs), "lehmivaara_2024_tpas", expect$lehmivaara_2024_tpas)
recipe_output(recipe_melt(d, c(paste0("pa", 1:5), paste0("na", 1:5)), id, covs), "lehmivaara_2024_panas", expect$lehmivaara_2024_panas)
recipe_output(recipe_melt(d, paste0("as", 1:5), id, covs), "lehmivaara_2024_stai_s", expect$lehmivaara_2024_stai_s)
recipe_output(recipe_melt(d, paste0("at", 1:5), id, covs), "lehmivaara_2024_stai_t", expect$lehmivaara_2024_stai_t)
