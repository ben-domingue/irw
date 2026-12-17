# IRW recipe: agadullina_2021_s{1,2,3}_* (Russian system justification scales)
#
# Source:  Agadullina, E., Ivanov, A., Sarieva, I. (2021), "How Do Russians
#          Perceive and Justify the Status Quo: Insights From Adapting the
#          System Justification Scales", Frontiers in Psychology,
#          doi:10.3389/fpsyg.2021.717838.
#          Data: OSF project 3wxge, "Study1.xlsx", "Study2.xlsx",
#          "Study3.xlsx". https://osf.io/3wxge/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw files: downloaded automatically.
# Output:  one table per study and scale, since item sets differ by study
#          (item names as in the files):
#            Study 1 (450): _s1_ssj   general system justification, 8, 1-9
#            Study 2 (553): _s2_ssj (11), _s2_psj political (13), _s2_esj
#                           economic (11), _s2_gsj gender (10); all 1-9
#            Study 3 (1011): _s3_ssj (5), _s3_psj (9), _s3_esj (6), _s3_gsj
#                           (6), all 1-9; _s3_rwa (9, 1-5); _s3_sdo (5, 1-5);
#                           _s3_jwb belief in a just world (6, 1-6); _s3_ote
#                           (12, 1-5); _s3_pse (3, 1-5); _s3_bs benevolent
#                           and _s3_hs hostile sexism (6 each, 1-7)
#          id = row number. cov_sex (as in each file: 1/2 in Studies 1-2,
#          0/1 in Study 3), cov_age, cov_education (codes as in the files).
# Left out: city, ethnicity, religion and religiosity, income, political
#          identification, and Study 3's single-item measures.

source("irw_recipe_helpers.R", local = TRUE)

ids <- c(Study1 = "3xefr", Study2 = "b9knv", Study3 = "7ryg5")
sha <- c(Study1 = "c05e58b9d2916baa30a845c7f5b09bb533d023b5e0f79ad1e0d229cae05ae5b3", Study2 = "b05ed5c13632803291c56358f021c43f491d3a6acc92fa1370a13262a8b687e9", Study3 = "ce0c98d54931697e80c801f3df1b8f3dcf10b7ae191655c9436f9c412ff3b4d8")
scales <- list(Study1 = "SSJ", Study2 = c("SSJ", "PSJ", "ESJ", "GSJ"),
               Study3 = c("SSJ", "PSJ", "ESJ", "GSJ", "RWA", "SDO", "JWB", "OTE", "PSE", "BS", "HS"))

expect <- list(
  "agadullina_2021_s1_ssj" = list(rows = 3600, ids = 450, items = 8, resp_sum = 16208, resp_na = 0,
    sha256 = "cf19c317ab32610ac25baaf755d921830d8401fbc2d509c3b705028af5395f9e"),
  "agadullina_2021_s2_ssj" = list(rows = 6083, ids = 553, items = 11, resp_sum = 25163, resp_na = 0,
    sha256 = "72cc9f8f43bca88a27a8896925f064ea912770d1a056741af33178cad8c51244"),
  "agadullina_2021_s2_psj" = list(rows = 7189, ids = 553, items = 13, resp_sum = 29531, resp_na = 0,
    sha256 = "a044e4975c243412e44bccb38f689694cdb0007e3eb8dd5b5940547f38041181"),
  "agadullina_2021_s2_esj" = list(rows = 6083, ids = 553, items = 11, resp_sum = 25987, resp_na = 0,
    sha256 = "e7d686bf3ccc32025b0979ea56e74913b0813be71f22fb47e8d98bd7d7e134d5"),
  "agadullina_2021_s2_gsj" = list(rows = 5530, ids = 553, items = 10, resp_sum = 27887, resp_na = 0,
    sha256 = "4bf20e2e02f865ca3ba631646a95c832ef164d9db0fd8f370076d78ed4d4b0b6"),
  "agadullina_2021_s3_ssj" = list(rows = 5055, ids = 1011, items = 5, resp_sum = 18659, resp_na = 0,
    sha256 = "f6ea481dde234cdbc9f51be3eb91c002043b557afe049261f01cc6813b0214df"),
  "agadullina_2021_s3_psj" = list(rows = 9099, ids = 1011, items = 9, resp_sum = 37744, resp_na = 0,
    sha256 = "dfa6991f02c3d8826225cf8dcbbd803b8bf6cc0db69ebf34d9f16a5485c94c04"),
  "agadullina_2021_s3_esj" = list(rows = 6066, ids = 1011, items = 6, resp_sum = 30038, resp_na = 0,
    sha256 = "322450e950987ba0edac6d21e12b192e17163b91ff9cd021fd02177c404f73af"),
  "agadullina_2021_s3_gsj" = list(rows = 6066, ids = 1011, items = 6, resp_sum = 28744, resp_na = 0,
    sha256 = "381509a0060431dd6b7f1ba82292e6385e490ec83d2520557a31871cc967186c"),
  "agadullina_2021_s3_rwa" = list(rows = 9099, ids = 1011, items = 9, resp_sum = 26445, resp_na = 0,
    sha256 = "cab75d34956af4a9fc134b0345c4bd9d463353565f1e6ef8509d35820423d500"),
  "agadullina_2021_s3_sdo" = list(rows = 5055, ids = 1011, items = 5, resp_sum = 10299, resp_na = 0,
    sha256 = "94b7503abd464acbe139177e161433ee43b81156bd12268d56799feea9c87bec"),
  "agadullina_2021_s3_jwb" = list(rows = 6066, ids = 1011, items = 6, resp_sum = 21419, resp_na = 0,
    sha256 = "6b067e3ae5905b70390d399bb79e4662a8d0b4da98c5e2a248b7c8798a914f74"),
  "agadullina_2021_s3_ote" = list(rows = 12132, ids = 1011, items = 12, resp_sum = 44805, resp_na = 0,
    sha256 = "e718a2fcb598b4d1c574ac758cc2f6f277c7e2d675886eca833a931caaf78b9e"),
  "agadullina_2021_s3_pse" = list(rows = 3033, ids = 1011, items = 3, resp_sum = 7047, resp_na = 0,
    sha256 = "3b770fced42ee44dae15600372b93b15a7305f005da78b5bf1612ee9cdc97dba"),
  "agadullina_2021_s3_bs" = list(rows = 6066, ids = 1011, items = 6, resp_sum = 25523, resp_na = 0,
    sha256 = "0a5b8c4efd738386f22c856e66a1c11e4a9d1ed32c090a6a75cb3b270e003569"),
  "agadullina_2021_s3_hs" = list(rows = 6066, ids = 1011, items = 6, resp_sum = 23880, resp_na = 0,
    sha256 = "a2e5f5f3a567506a557e309cc064d577dfc30a72161a5d3ade5e029edd408d41")
)

for (s in names(ids)) {
  raw <- recipe_input(paste0("raw/3wxge/", s, ".xlsx"), sha256 = sha[[s]], url = osf_url(ids[[s]]))
  d <- suppressMessages(as.data.frame(readxl::read_excel(raw)))
  covs <- c(cov_sex = "sex", cov_age = "age", cov_education = if (s == "Study1") "edu" else "education")
  for (p in scales[[s]]) {
    tab <- paste0("agadullina_2021_s", substr(s, 6, 6), "_", tolower(p))
    items <- grep(paste0("^", p, "[0-9]+$"), names(d), value = TRUE)
    recipe_output(recipe_melt(d, items, seq_len(nrow(d)), covs), tab, expect[[tab]])
  }
}
