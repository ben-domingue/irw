# IRW recipe: cabedo_2024_{las,gn,sds,bsss}
#
# Source:  Cabedo Peris, J., Merino-Soto, C., Martí-Vilar, M. et al., "Loss
#          Aversion Scale: Assessment of Psychometric Properties in Spanish
#          Samples". Data: OSF project wcmvb, "Sample 2 data of LAS Spanish
#          Validation/LAS Spanish Validation- Sample 2.xlsx"; codes in
#          "Description of the variables' codes/Variables' codification.pdf".
#          https://osf.io/wcmvb/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically (0.1 MB).
# Output:  four tables from Sample 2 (Spanish adults aged 18-35):
#            _las   Loss Aversion Scale, 8 items, 1-5
#            _gn    Glover-Nilsson smoking behaviour test, 11 items, 0-4
#                   (answered by the 567 smokers)
#            _sds   social desirability scale, 11 items, 1-5
#            _bsss  Brief Sensation Seeking Scale, 4 items, 1-5
#          Rows without consent (4) and the three test entries ("Prova",
#          "PRUEBA" as region) are left out. id = row number in the file.
#          cov_age (years), cov_sex as in the file (0, 1, 2: the codebook
#          lists 1 = woman, 2 = man, but the file uses 0/1/2, so read with
#          care), cov_education (0-8, codebook levels).
# Left out: nationality and region (open text), smoking frequency.
#          Sample 1 (24 people, test-retest) is under IRW's sample floor.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/wcmvb/LAS Spanish Validation- Sample 2.xlsx", sha256 = "f52586f9b08ef0b7d1d66fc2aa3ecf2df46b194b790a0fb520f8685cc8d29e99", url = osf_url("mt658"))

d <- as.data.frame(readxl::read_excel(raw))
d$rowid <- seq_len(nrow(d))
test <- !is.na(d$NacEsp) & toupper(d$NacEsp) %in% c("PROVA", "PRUEBA")
d <- d[d$Consentimiento == 1 & !test, ]
covs <- c(cov_age = "Edad", cov_sex = "Sexo", cov_education = "Estudios")
mk <- function(p) recipe_melt(d, grep(p, names(d), value = TRUE), d$rowid, covs)

expect <- list(
  "cabedo_2024_las" = list(rows = 6664, ids = 833, items = 8, resp_sum = 22668, resp_na = 0,
    sha256 = "8b042a6291ebe542c26c15b98c7858d0bb117a31b2a71120b029ef82cd226510"),
  "cabedo_2024_gn" = list(rows = 6204, ids = 564, items = 11, resp_sum = 7668, resp_na = 0,
    sha256 = "6c9b78233c907f0055d8959597b41692a08eb784f7a0f7bedb26942ca9b528d7"),
  "cabedo_2024_sds" = list(rows = 9163, ids = 833, items = 11, resp_sum = 38185, resp_na = 0,
    sha256 = "10db5b100671b56f6205f62beadbbea33c91b4a9627039a57854a80affa38c11"),
  "cabedo_2024_bsss" = list(rows = 3332, ids = 833, items = 4, resp_sum = 10967, resp_na = 0,
    sha256 = "c5053875bb4cf89b92aedb7fb0ceda2b4c193999733268b0d5512a4efa6384dc")
)

recipe_output(mk("^LAS[0-9]+$"), "cabedo_2024_las", expect$cabedo_2024_las)
recipe_output(mk("^GN[0-9]+$"), "cabedo_2024_gn", expect$cabedo_2024_gn)
recipe_output(mk("^SD[0-9]+$"), "cabedo_2024_sds", expect$cabedo_2024_sds)
recipe_output(mk("^BSSS[0-9]+$"), "cabedo_2024_bsss", expect$cabedo_2024_bsss)
