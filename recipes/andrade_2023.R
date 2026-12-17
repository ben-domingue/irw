# IRW recipe: andrade_2023_spai_sf
#
# Source:  Andrade, A. L. M. et al. (2023), "Psychometric properties of the
#          Smartphone Addiction Inventory - Short Form (SPAI-SF) ...",
#          Psychiatry Research, doi:10.1016/j.psychres.2022.115001.
#          Data: OSF project yefqu, "SPAI_Analyses_Dataset.csv".
#          https://osf.io/yefqu/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically (41 KB).
# Output:  one table, 394 Brazilian schoolchildren aged 10-14: the 10 SPAI-SF
#          items (0 = no, 1 = yes). id = row number. cov_gender (as in the
#          file: Female / Male), cov_grade (6-9, from the file's "Sixth" ...
#          "Ninth"), cov_age in years.
# Left out: smartphone use hours and checks (measured quantities), and the
#          SAS-SV and IAT, which the file holds only as scores.
# Verified: 394 rows in the file, 392 with at least one SPAI-SF answer; 20
#          missing item responses dropped.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/yefqu/SPAI_Analyses_Dataset.csv",
                    sha256 = "8b1e8505f0886935ca0deff0b1f12740bab7908f0dd3c34fc80677bfe89a75c2",
                    url = osf_url("k75y6"))

d <- utils::read.csv(raw, sep = ";", check.names = FALSE, fileEncoding = "UTF-8-BOM")
d$grade <- match(d[["Elementary grade"]], c("Sixth", "Seventh", "Eighth", "Ninth")) + 5
items <- paste0("SPAI-SF_IT", 1:10)

expect <- list(
  "andrade_2023_spai_sf" = list(rows = 3920, ids = 392, items = 10, resp_sum = 1677, resp_na = 0,
    sha256 = "579c7f7cd9043913fd931572b8e584773d85573d455648607cd7389869c8d496")
)

recipe_output(recipe_melt(d, items, seq_len(nrow(d)),
                          c(cov_gender = "Gender", cov_grade = "grade", cov_age = "Age"),
                          item_names = paste0("spai", 1:10)),
              "andrade_2023_spai_sf", expect$andrade_2023_spai_sf)
