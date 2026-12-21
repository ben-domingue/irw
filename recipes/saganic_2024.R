# IRW recipe: saganic_2024_{mfq,neoffi}
#
# Source:  Saganić, K. et al., "Moral profiles of Croatian students".
#          Data: OSF project q62rk, "data_final.sav". https://osf.io/q62rk/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  352 Croatian students:
#            _mfq     Moral Foundations Questionnaire, 32 items (m1-m32), 1-6
#            _neoffi  NEO-FFI, 60 items (neo1-neo60), 0-4
#          Items as answered. Where the authors replaced a missing MFQ answer
#          with the person's subscale mean (non-integer values), and one
#          out-of-range value (11), resp is set to missing and the row
#          dropped. The file's notes also say one missing NEO-FFI
#          agreeableness answer was filled with 2 per the manual; that cell
#          cannot be identified and is kept. id = the file's
#          participant_number. cov_gender (1 = male, 2 = female), cov_age,
#          cov_ses (subjective SES).
# Left out: political attitudes, religious affiliation and practice, the
#          religious orientation items, the notes column and all scores.
#          Table year is the OSF project's.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/q62rk/data_final.sav", sha256 = "cd4ef544e4b34ff9c39999464734ac79fbc537be7bda315f9aacae3724cfa432", url = osf_url("m67zn"))

d <- haven::read_sav(raw)
d[] <- lapply(d, function(v) if (is.character(v)) v else as.numeric(haven::zap_labels(v)))
m <- paste0("m", 1:32)
d[m] <- lapply(d[m], function(v) ifelse(v %in% 1:6, v, NA))
covs <- c(cov_gender = "gender", cov_age = "age", cov_ses = "SES_sub")

expect <- list(
  "saganic_2024_mfq" = list(rows = 11245, ids = 352, items = 32, resp_sum = 48182, resp_na = 0,
    sha256 = "9026142db71b38729d56ac21b6c611519ae78e7f23ad8ff3574c055996cb0bbc"),
  "saganic_2024_neoffi" = list(rows = 21102, ids = 352, items = 60, resp_sum = 48139, resp_na = 0,
    sha256 = "094ac888b52be8c4455401bcb5bd6f767b8c8d0a04c9637ee066525f78f313e0")
)

recipe_output(recipe_melt(d, m, d$participant_number, covs), "saganic_2024_mfq", expect$saganic_2024_mfq)
recipe_output(recipe_melt(d, paste0("neo", 1:60), d$participant_number, covs), "saganic_2024_neoffi", expect$saganic_2024_neoffi)
