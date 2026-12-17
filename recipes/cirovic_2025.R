# IRW recipe: cirovic_2025_cmq
#
# Source:  Ćirović, N., Pedović, I. (2025), "Construct Validity, Measurement
#          Invariance, and Nomological Network of Conspiracy Mentality
#          Questionnaire (CMQ) Across Four Different Languages", Journal of
#          Personality Assessment, doi:10.1080/00223891.2025.2465830.
#          Data: OSF project 37csb, "cmq matrix.sav". https://osf.io/37csb/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  one table: 2897 adults answering the 5-item Conspiracy Mentality
#          Questionnaire (cm1-cm5), 1-5 as answered. id = the file's rbr
#          (row number when missing). cov_language (1 = Serbian,
#          2 = Bulgarian, 3 = English, 4 = Greek), cov_gender
#          (1, 2 unlabelled), cov_age, cov_education (1-7 unlabelled).
# Left out: country (free text), political orientation, religiosity, and the
#          other measures, which the file holds only as scale scores.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/37csb/cmq matrix.sav", sha256 = "2842af0301aac9a3dce578ed752184a3480be5a30aaf09d59fba55204d343053", url = osf_url("t9emv"))

d <- haven::read_sav(raw)
d[] <- lapply(d, function(v) if (is.character(v)) v else as.numeric(haven::zap_labels(v)))
id <- ifelse(is.na(d$rbr), 100000 + seq_len(nrow(d)), d$rbr)
stopifnot(!anyDuplicated(id))
covs <- c(cov_language = "language", cov_gender = "gender", cov_age = "age", cov_education = "education")

expect <- list(
  "cirovic_2025_cmq" = list(rows = 14485, ids = 2897, items = 5, resp_sum = 52851, resp_na = 0,
    sha256 = "48ba4ac62915d006610094b0120437f8bb499ee1bdd53db66c4f388732a01ee4")
)

recipe_output(recipe_melt(d, paste0("cm", 1:5), id, covs), "cirovic_2025_cmq", expect$cirovic_2025_cmq)
