# IRW recipe: georgescu_2024_{pcl5,dass21,tas20,rs25,des}
#
# Source:  Georgescu, T., Gorbanescu, A., Cosmoiu, A. et al., Romanian
#          validation of the PCL-5 (PsycTESTS doi:10.1037/t93890-000).
#          Data: OSF project 6wam8, "PCL - Psychometric Properties and
#          Diagnostic Utility", file "DB_PCL (N=727).xlsx". https://osf.io/6wam8/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  727 Romanian adults (mostly students). Items as answered, names as
#          in the file:
#            _pcl5    PCL-5, 20 items, 0-4
#            _dass21  DASS-21, 21 items, 0-3
#            _tas20   Toronto Alexithymia Scale, 20 items, 1-5
#            _rs25    Wagnild & Young Resilience Scale (Wagnild*), 25, 1-7
#            _des     Dissociative Experiences Scale, 28 items, 0-10 as
#                     stored (tenths of the 0-100% scale)
#          id = row number. cov_age, cov_gender, cov_education (codes as in
#          the file, 1-3).
# Left out: the trauma-exposure checklist (critA*), marital status, living
#          area, all sum scores, and the second file (DB_SCID), which holds
#          clinical diagnoses.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/6wam8/DB_PCL (N=727).xlsx", sha256 = "189d18ddf8711cdd59836231fae2b4904cc9016aeb200453bf2c0b930b3832f6", url = osf_url("rkgp2"))

d <- as.data.frame(readxl::read_excel(raw, sheet = "Database"))
id <- seq_len(nrow(d))
covs <- c(cov_age = "Age", cov_gender = "Gender", cov_education = "Studies")
tabs <- list(pcl5 = paste0("PCL", 1:20), dass21 = paste0("DASS", 1:21), tas20 = paste0("TAS", 1:20),
             rs25 = paste0("Wagnild", 1:25), des = paste0("DES", 1:28))

expect <- list(
  "georgescu_2024_pcl5" = list(rows = 14540, ids = 727, items = 20, resp_sum = 19013, resp_na = 0,
    sha256 = "735d41558b54515f94ffb57a160976f5b8ee1a0859ba9d6852767228883a8e56"),
  "georgescu_2024_dass21" = list(rows = 15267, ids = 727, items = 21, resp_sum = 13653, resp_na = 0,
    sha256 = "765e6f3eb24b1fa19919d740d9451f226e277f60618c5a440246cfe3deee5ed5"),
  "georgescu_2024_tas20" = list(rows = 14540, ids = 727, items = 20, resp_sum = 35064, resp_na = 0,
    sha256 = "c261733f44f5d2827cad600ee45fa87d064c6efa79bfd28c4b27a16cd9f3981f"),
  "georgescu_2024_rs25" = list(rows = 18175, ids = 727, items = 25, resp_sum = 96281, resp_na = 0,
    sha256 = "14cf10d922c1f3a69a31eefb1051a422ecf5e646daf408a841b16de8763db69f"),
  "georgescu_2024_des" = list(rows = 20356, ids = 727, items = 28, resp_sum = 54772, resp_na = 0,
    sha256 = "f3ff30fd87d6ad5d7c271e9bcbdeec6d016f741b4162f087b988c09b72f8904c")
)

for (t in names(tabs)) {
  tab <- paste0("georgescu_2024_", t)
  recipe_output(recipe_melt(d, tabs[[t]], id, covs), tab, expect[[tab]])
}
