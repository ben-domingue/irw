# IRW recipe: venturaleon_2024_jealousy
#
# Source:  Ventura-León, J. et al., "Validation of the Jealousy Scale from
#          IRT" (Peru). Data: OSF project j9bvu, "df_final2.xlsx".
#          https://osf.io/j9bvu/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  one table: 315 Peruvian adults in a romantic relationship,
#          jealousy items C1-C9, 0-4 as answered. id = row number.
#          cov_sex (Mujer / Varón), cov_age, cov_relationship_type and
#          cov_relationship_months (as in the file).
# Left out: sexual orientation and place of birth. Table year is the OSF
#          project's.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/j9bvu/df_final2.xlsx", sha256 = "7da3d2524452c262161095a4d00971e527aea67becec1500eec285c16853e2df", url = osf_url("yevrm"))

d <- as.data.frame(readxl::read_excel(raw))
covs <- c(cov_sex = "Sexo", cov_age = "Edad", cov_relationship_type = "Tipo_relacion",
          cov_relationship_months = "Tiempo_en_relacion")

expect <- list(
  "venturaleon_2024_jealousy" = list(rows = 2835, ids = 315, items = 9, resp_sum = 6111, resp_na = 0,
    sha256 = "2a1d24276e7c323d289300e70f58398d2e5d8ca4593dc0bd9344229fe0113917")
)

recipe_output(recipe_melt(d, paste0("C", 1:9), seq_len(nrow(d)), covs), "venturaleon_2024_jealousy", expect$venturaleon_2024_jealousy)
