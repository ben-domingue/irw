# IRW recipe: bmeess_innamorati_2019_{ees75,ees30,mc,bees,iri,sticsa,tdi}
#
# Source:  Innamorati, M., Ebisch, S. J. H., Gallese, V., Saggino, A. (2019),
#          "A bidimensional measure of empathy: Empathic Experience Scale",
#          PLoS ONE 14(4): e0216164, doi:10.1371/journal.pone.0216164.
#          Data: OSF project 9tkqh, "PsychomData_Study1_Study2.xlsx"
#          (item wording in EES_English.docx / EES_Italian.docx).
#          https://osf.io/9tkqh/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data. These tables were in IRW
#          earlier under the same names and were withdrawn; the recipe
#          rebuilds them from the author's file.
# Raw file: downloaded automatically. 999 marks a missing answer.
# Output:  Italian adults; items as answered, names as in the file:
#   Study 1 (921):  _ees75   Empathic Experience Scale, 75-item pool, 1-5
#   Study 2 (504):  _ees30   EES, 30 items, 1-5
#                   _mc      9 items (MC_i*), 1-5
#                   _bees    Balanced Emotional Empathy Scale, 30, 0-6
#                   _iri     Interpersonal Reactivity Index, 28, 1-5
#                   _sticsa  STICSA trait anxiety, 21, 1-4
#                   _tdi     21 items (TDI_i*), 1-5
#   id = row number within study (Study 2 ids offset by 10000).
#   cov_age, cov_sex, cov_school, cov_job (codes as in each sheet; Study 1
#   codes sex 0/1, Study 2 1/2), cov_marital (Study 1 only).
# Left out: nothing beyond scores; the sheet holds items and demographics.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/9tkqh/PsychomData_Study1_Study2.xlsx", sha256 = "ded06bbe9bc23683999bbe82a639f72b2cdbafcb625b3c9c7f836942d5ec284d", url = osf_url("c472y"))

rd <- function(s) { d <- as.data.frame(readxl::read_excel(raw, sheet = s)); d[d == 999] <- NA; d }
s1 <- rd("Study 1"); s2 <- rd("Study 2")
c1 <- c(cov_age = "Age", cov_sex = "Sex", cov_marital = "Marital", cov_school = "School", cov_job = "Job")
c2 <- c(cov_age = "Age", cov_sex = "Sex", cov_school = "School", cov_job = "Job")
m2 <- function(p) recipe_melt(s2, grep(p, names(s2), value = TRUE), 10000 + seq_len(nrow(s2)), c2)

expect <- list(
  "bmeess_innamorati_2019_ees75" = list(rows = 69074, ids = 921, items = 75, resp_sum = 211492, resp_na = 0,
    sha256 = "a5c1865ecccd36ea318d8c3f8959a23afdd632cc159721421bb8639345351796"),
  "bmeess_innamorati_2019_ees30" = list(rows = 15043, ids = 504, items = 30, resp_sum = 45730, resp_na = 0,
    sha256 = "30505ec21076404a5253a026fd826def81ec8938978390e095742528caf27050"),
  "bmeess_innamorati_2019_mc" = list(rows = 4518, ids = 503, items = 9, resp_sum = 15935, resp_na = 0,
    sha256 = "b3443cab9af1276dfc29985b3d9024123ec4968f442f539814f7bf16833a8431"),
  "bmeess_innamorati_2019_bees" = list(rows = 15041, ids = 504, items = 30, resp_sum = 51446, resp_na = 0,
    sha256 = "fc7b73ab3a09c062eb8b92f007c4f754c32012f2639d6fc008e23f8001791904"),
  "bmeess_innamorati_2019_iri" = list(rows = 14058, ids = 504, items = 28, resp_sum = 45151, resp_na = 0,
    sha256 = "aac93805ea1602ad47f7e337a7a796dbe393073a13d366520488fbbcc1736397"),
  "bmeess_innamorati_2019_sticsa" = list(rows = 10566, ids = 504, items = 21, resp_sum = 20010, resp_na = 0,
    sha256 = "a4ac0613020a7637c018a7b1dde850b3351d2e706a3f6124e70d437527a5d36a"),
  "bmeess_innamorati_2019_tdi" = list(rows = 10517, ids = 503, items = 21, resp_sum = 24610, resp_na = 0,
    sha256 = "ff042f77ef04aef1e5974267fa2ffde3c7fe29b29cf6227e10e2171905e407b0")
)

recipe_output(recipe_melt(s1, paste0("EES", 1:75), seq_len(nrow(s1)), c1), "bmeess_innamorati_2019_ees75", expect$bmeess_innamorati_2019_ees75)
recipe_output(m2("^EES[0-9]+$"), "bmeess_innamorati_2019_ees30", expect$bmeess_innamorati_2019_ees30)
recipe_output(m2("^MC_i"), "bmeess_innamorati_2019_mc", expect$bmeess_innamorati_2019_mc)
recipe_output(m2("^BEES_i"), "bmeess_innamorati_2019_bees", expect$bmeess_innamorati_2019_bees)
recipe_output(m2("^IRI_i"), "bmeess_innamorati_2019_iri", expect$bmeess_innamorati_2019_iri)
recipe_output(m2("^STICSA_i"), "bmeess_innamorati_2019_sticsa", expect$bmeess_innamorati_2019_sticsa)
recipe_output(m2("^TDI_i"), "bmeess_innamorati_2019_tdi", expect$bmeess_innamorati_2019_tdi)
