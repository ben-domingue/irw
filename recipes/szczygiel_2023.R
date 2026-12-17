# IRW recipe: szczygiel_2023_masa_{masa,amas,maqa}
#
# Source:  Szczygieł, M. (2022), "The psychometric properties of the
#          Mathematics Attitude Scale for Adults (MASA)", Current Psychology,
#          doi:10.1007/s12144-022-02980-9.
#          Data: OSF project m593n, "MASA_Validity_Dataset_OSF.xlsx", sheet
#          "Data". https://osf.io/m593n/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data. These tables were in IRW
#          before and were withdrawn; the recipe rebuilds them under their
#          old names.
# Raw file: downloaded automatically.
# Output:  1,237 Polish adults (high-school students, STEM students and
#          non-students: cov_group 1-3). Items as answered:
#            _masa  Mathematics Attitude Scale for Adults, 19 items, 1-4
#            _amas  Abbreviated Math Anxiety Scale, 9 items, 1-5 (about
#                   half the sample)
#            _maqa  Mathematics Anxiety Questionnaire for Adults, 19, 1-4
#          id = the file's ID. MASA and MAQA were given again to 71 people:
#          the first sitting is wave 1, the retest wave 2 (item names as at
#          wave 1). cov_gender (0/1 as in the file), cov_age, cov_efa_cfa
#          (which analysis sample the authors assigned the person to).
# Left out: school grades and exam scores, four single-item self-concept and
#          self-efficacy ratings, a one-item math anxiety rating (SIMA), and
#          all means. The old IRW build also had a table of the four
#          single-item ratings; it is not rebuilt.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/m593n/MASA_Validity_Dataset_OSF.xlsx", sha256 = "add36be1c4a94a8f4fefbbcfe02869ef7454c57e187f9a98d2f0ecd2eacaf870", url = osf_url("26vxm"))

d <- as.data.frame(readxl::read_excel(raw, sheet = "Data"))
covs <- c(cov_gender = "Gender", cov_age = "Age", cov_group = "Group", cov_efa_cfa = "EFA_CFA")
two_waves <- function(scale, n) {
  w1 <- paste0(scale, 1:n); w2 <- paste0(scale, "_retest", 1:n)
  rbind(recipe_melt(d, w1, d$ID, covs, item_names = tolower(w1), extra = data.frame(wave = 1)),
        recipe_melt(d, w2, d$ID, covs, item_names = tolower(w1), extra = data.frame(wave = 2)))
}

expect <- list(
  "szczygiel_2023_masa_masa" = list(rows = 24621, ids = 1228, items = 19, resp_sum = 68786, resp_na = 0,
    sha256 = "5f3deaab2605ece7e7c0ac9391b9b92a56665e669f65867b53f8d0386179d4ee"),
  "szczygiel_2023_masa_amas" = list(rows = 5983, ids = 665, items = 9, resp_sum = 12698, resp_na = 0,
    sha256 = "031c3bc43917726134a79b5c18301449be79488c8b1ac0604a217065b560ebc6"),
  "szczygiel_2023_masa_maqa" = list(rows = 24426, ids = 1218, items = 19, resp_sum = 41946, resp_na = 0,
    sha256 = "eb8b3035487d5c2031fc3fb6497b851eed72152f0c8326fd20d51ad834706dc0")
)

recipe_output(two_waves("MASA", 19), "szczygiel_2023_masa_masa", expect$szczygiel_2023_masa_masa)
recipe_output(recipe_melt(d, paste0("Amas", 1:9), d$ID, covs, item_names = paste0("amas", 1:9)),
              "szczygiel_2023_masa_amas", expect$szczygiel_2023_masa_amas)
recipe_output(two_waves("MAQA", 19), "szczygiel_2023_masa_maqa", expect$szczygiel_2023_masa_maqa)
