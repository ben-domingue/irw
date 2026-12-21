# IRW recipe: buss_2022_{ccts,erq,wsas,who5,ders18,dsm_dep,dsm_anx,dsm_anger}
#
# Source:  Buss, J. F., Rutter, L. A., Howard, J., Lorenzo-Luaces, L. (2022),
#          "The road to cognitive skill acquisition: psychometric evaluation
#          of the Competencies of Cognitive Therapy Scale", American Journal
#          of Psychotherapy, doi:10.1176/appi.psychotherapy.20210002.
#          Data: OSF project km29b, "Emotions in Everyday Life Dataset.xlsx".
#          https://osf.io/km29b/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  471 US adults. Items as answered, names as in the file:
#            _ccts       Competencies of Cognitive Therapy Scale, 29, 1-7
#            _erq        Emotion Regulation Questionnaire, 10, 1-7
#            _wsas       Work and Social Adjustment Scale, 5, 1-9 as stored
#            _who5       WHO-5 Well-Being Index, 5, 1-6
#            _ders18     DERS-18, 18 items, 1-5
#            _dsm_dep    DSM-5 Level 2 depression (PROMIS), 8 items, 1-5
#            _dsm_anx    DSM-5 Level 2 anxiety (PROMIS), 7 items, 1-5
#            _dsm_anger  DSM-5 Level 2 anger (PROMIS), 5 items, 1-5
#          id = row number (the file's ID column is 1 throughout). cov_age,
#          cov_gender, cov_education (codes as in the file).
# Left out: race, income, marital status, sexual orientation, a personality
#          disorder screen (pdq_*), ten unlabelled yes/no items (ZS*) and two
#          single questions.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/km29b/Emotions in Everyday Life Dataset.xlsx", sha256 = "d7e15bc719275f219f5f73fa3fe79fc14dd89d9ea443df635525fa46b25ccbe0", url = osf_url("zhj5k"))

d <- as.data.frame(readxl::read_excel(raw, sheet = "in"))
id <- seq_len(nrow(d))
covs <- c(cov_age = "age", cov_gender = "gender", cov_education = "education")
tabs <- list(ccts = paste0("CCTS", 1:29), erq = paste0("ERQ", 1:10), wsas = paste0("wsas", 1:5),
             who5 = paste0("who_", 1:5), ders18 = paste0("ders18_", 1:18), dsm_dep = paste0("DSMD", 1:8),
             dsm_anx = paste0("DSMA", 1:7), dsm_anger = paste0("DSMAng", 1:5))

expect <- list(
  "buss_2022_ccts" = list(rows = 12958, ids = 457, items = 29, resp_sum = 53664, resp_na = 0,
    sha256 = "10be3016b5f1ea880cea8d7394d4de0b2b3ec43c8c4c5bf00f47ab76baae3e2b"),
  "buss_2022_erq" = list(rows = 4695, ids = 470, items = 10, resp_sum = 21390, resp_na = 0,
    sha256 = "997e6e74a11374ee80f6e475f06dc2f5d19634a9ba89a51b0c5412d17aa8ee03"),
  "buss_2022_wsas" = list(rows = 2353, ids = 471, items = 5, resp_sum = 7095, resp_na = 0,
    sha256 = "1af6a62329996dd308ebbe2082f6199d7943a88b3ac6aa212c6cb6bb02b6ab9c"),
  "buss_2022_who5" = list(rows = 2165, ids = 433, items = 5, resp_sum = 8311, resp_na = 0,
    sha256 = "4694d824f63778176cdb1fd3e318021d4d1e8f4a6ff1ace2c37028db1d05d3a0"),
  "buss_2022_ders18" = list(rows = 8380, ids = 467, items = 18, resp_sum = 21351, resp_na = 0,
    sha256 = "2269ebb56a80555010e32a5eae06248abb97c6ce3f6505598d281d25933cc866"),
  "buss_2022_dsm_dep" = list(rows = 3446, ids = 431, items = 8, resp_sum = 8459, resp_na = 0,
    sha256 = "03c4ab390f1c63f291e5e780e23c58f27058faa25d03f6b9e1c221bfc43fe53a"),
  "buss_2022_dsm_anx" = list(rows = 3009, ids = 430, items = 7, resp_sum = 7995, resp_na = 0,
    sha256 = "92bac0cfaa46fdacde8468cd84e0b34b2224db80cef31e3d7e04fe5e54467354"),
  "buss_2022_dsm_anger" = list(rows = 2149, ids = 430, items = 5, resp_sum = 5439, resp_na = 0,
    sha256 = "0b4f8477d0301c0c83b93d93a6132ff122c793b4fd197845bc2618e03e3b8f7f")
)

for (t in names(tabs)) {
  tab <- paste0("buss_2022_", t)
  recipe_output(recipe_melt(d, tabs[[t]], id, covs), tab, expect[[tab]])
}
