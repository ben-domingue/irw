# IRW recipe: valencia_2022_{erq,phq4}
#
# Source:  Valencia, P. D., De la Rosa-Gómez, A. (2022), "Psychometric
#          analysis of a simplified version of the Emotion Regulation
#          Questionnaire in Mexican adults: The ERQ-CA-9", Interacciones.
#          Data: OSF project 3adcj, "ERQ-CA-9 Data.csv". https://osf.io/3adcj/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  397 Mexican adults:
#            _erq   the 10 ERQ items in the file (erq1-erq10), 1-5
#            _phq4  GAD-2 (gad1, gad2) and PHQ-2 (phq1, phq2), together the
#                   four PHQ-4 items, 0-3
#          Items as answered. id = the file's Folio. cov_age, cov_sex
#          (0/1 as in the file), cov_education (as in the file).
# Left out: timestamp, gender identity, LGBT identification, state, and the
#          suicidality item.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/3adcj/ERQ-CA-9 Data.csv", sha256 = "639f388829d4a9c409235b14fdbf794203033f367d71873446618972f182640a", url = osf_url("ch7se"))

d <- utils::read.csv(raw, check.names = FALSE)
covs <- c(cov_age = "edad", cov_sex = "sexo", cov_education = "estudios")

expect <- list(
  "valencia_2022_erq" = list(rows = 3970, ids = 397, items = 10, resp_sum = 12972, resp_na = 0,
    sha256 = "99ec7d9d9d813ab43b4f1dead045682e95b8ee710ac4ec2244e1e52a57d91b42"),
  "valencia_2022_phq4" = list(rows = 1588, ids = 397, items = 4, resp_sum = 2451, resp_na = 0,
    sha256 = "a7d15d9c18bae4085546a59df29de3ff9bb1d9a32601987bd1b850f8dd700a77")
)

recipe_output(recipe_melt(d, paste0("erq", 1:10), d$Folio, covs), "valencia_2022_erq", expect$valencia_2022_erq)
recipe_output(recipe_melt(d, c("gad1", "gad2", "phq1", "phq2"), d$Folio, covs), "valencia_2022_phq4", expect$valencia_2022_phq4)
