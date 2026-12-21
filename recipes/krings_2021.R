# IRW recipe: krings_2021_* (French BADS)
#
# Source:  Krings, A., Bortolon, C., Yazbek, H., Blairy, S. (2021),
#          "Psychometric Properties and Factor Structure of the French Version
#          of the Behavioral Activation for Depression Scale (BADS) in
#          Non-Clinical Adults", Psychologica Belgica, doi:10.5334/pb.542.
#          Data: OSF project 8ct7f, "Open_Data_Study_1.xlsx",
#          "Open_Data_Study_2.xlsx". https://osf.io/8ct7f/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw files: downloaded automatically.
# Output:
#   Study 1 (131 bilingual adults answered both language versions):
#     _s1_bads_en  English BADS, 25 items, 0-6
#     _s1_bads_fr  French BADS, 25 items, 0-6
#     cov_age, cov_education (1-7 as in the file). The file has two gender
#     columns that disagree, so neither is kept.
#   Study 2 (409 French-speaking adults):
#     _s2_bads (25, 0-6, the raw answers; the file's *_R reversed copies are
#     not used), _s2_bdi (BDI-II, 21, 0-3), _s2_rrs (22, 1-4), _s2_bisbas
#     (24, 1-4), _s2_aaq (AAQ-II as given, 10, 1-7, raw answers only),
#     _s2_atq (30, 1-5). Item names as in the file (one BDI item is named
#     BDI133 there, between BDI15 and BDI17). cov_gender, cov_age,
#     cov_education (labels as in the file).
#   id = the file's subject number.
# Left out: Study 1 mood ratings; Study 2 nationality, professional status
#   and past depressive episode; all scores.

source("irw_recipe_helpers.R", local = TRUE)

r1 <- recipe_input("raw/8ct7f/Open_Data_Study_1.xlsx", sha256 = "16bb0a0635609081347232576f04cbd7a5266be400e066810330dae47045daad", url = osf_url("xuscq"))
r2 <- recipe_input("raw/8ct7f/Open_Data_Study_2.xlsx", sha256 = "9ef8f48b6e3a9088106721e3e449c2724fe0a190ad78188910b30f51bd049ff0", url = osf_url("khcuj"))
s1 <- suppressMessages(as.data.frame(readxl::read_excel(r1)))
s2 <- suppressMessages(as.data.frame(readxl::read_excel(r2)))
stopifnot(names(s1)[4] == "Age", startsWith(names(s1)[5], "1. < 3 years"))
names(s1)[5] <- "edu"
c1 <- c(cov_age = "Age", cov_education = "edu")
c2 <- c(cov_gender = "Gender", cov_age = "Age", cov_education = "Level of education")
m2 <- function(p) recipe_melt(s2, grep(p, names(s2), value = TRUE), s2$Subejct, c2)

expect <- list(
  "krings_2021_s1_bads_en" = list(rows = 3274, ids = 131, items = 25, resp_sum = 6715, resp_na = 0,
    sha256 = "2d1fef11d55d358115af5dcb0e701d95be8872d022aa11e38db30b1aa2ee8926"),
  "krings_2021_s1_bads_fr" = list(rows = 3267, ids = 131, items = 25, resp_sum = 6453, resp_na = 0,
    sha256 = "31007dc76b4167f168a2db199e477d60546c5d7d2056b51dda911e3a7f9299f3"),
  "krings_2021_s2_bads" = list(rows = 10225, ids = 409, items = 25, resp_sum = 20495, resp_na = 0,
    sha256 = "b5e1edc67f35b2ae044e010103ed6776f8f6e89d302ab85b8b14cdaf96b4b0b8"),
  "krings_2021_s2_bdi" = list(rows = 8589, ids = 409, items = 21, resp_sum = 4834, resp_na = 0,
    sha256 = "224fd2619141d5c1d182cd4389520e2e4810aaaa5e6ae24a32e3b2860eac5580"),
  "krings_2021_s2_rrs" = list(rows = 8976, ids = 408, items = 22, resp_sum = 17722, resp_na = 0,
    sha256 = "fed7791e54590e3257b2e53a4554f390757824864f69a84239b547865beca12b"),
  "krings_2021_s2_bisbas" = list(rows = 9816, ids = 409, items = 24, resp_sum = 28113, resp_na = 0,
    sha256 = "ef970032c3a68a444ee3db63354b34163a1190864848c1bab1ade084183bb862"),
  "krings_2021_s2_aaq" = list(rows = 4080, ids = 408, items = 10, resp_sum = 14156, resp_na = 0,
    sha256 = "454079566e00427a36b8d470f0bc35b9abbdde55a138f042c528397996ca6b7f"),
  "krings_2021_s2_atq" = list(rows = 12270, ids = 409, items = 30, resp_sum = 21173, resp_na = 0,
    sha256 = "c86ff556c2a1541d9d3bf08e94283c6d64ed41c55d648907df4cd58d993ef745")
)

recipe_output(recipe_melt(s1, paste0("E_BADS", 1:25), s1$Subject, c1), "krings_2021_s1_bads_en", expect$krings_2021_s1_bads_en)
recipe_output(recipe_melt(s1, paste0("F_BADS", 1:25), s1$Subject, c1), "krings_2021_s1_bads_fr", expect$krings_2021_s1_bads_fr)
recipe_output(m2("^BADS_[0-9]+$"), "krings_2021_s2_bads", expect$krings_2021_s2_bads)
recipe_output(m2("^BDI[0-9]+$"), "krings_2021_s2_bdi", expect$krings_2021_s2_bdi)
recipe_output(m2("^RRS[0-9]+$"), "krings_2021_s2_rrs", expect$krings_2021_s2_rrs)
recipe_output(m2("^BIS/BAS[0-9]+$"), "krings_2021_s2_bisbas", expect$krings_2021_s2_bisbas)
recipe_output(m2("^AAQ[0-9]+$"), "krings_2021_s2_aaq", expect$krings_2021_s2_aaq)
recipe_output(m2("^ATQ[0-9]+$"), "krings_2021_s2_atq", expect$krings_2021_s2_atq)
