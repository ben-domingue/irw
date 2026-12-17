# IRW recipe: diaz-narvaez_2024_dental_students
#
# Source:  OSF project zuphw, "Family Functioning Scale (FACES III) in Latin
#          American Dental Students" (Díaz-Narváez, Reyes-Reyes et al.), file
#          "Data_Family functioning dental students Latin America.sav".
#          https://osf.io/zuphw/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data. IRW once held this table and
#          withdrew it; the recipe rebuilds it under its old name.
# Raw file: downloaded automatically.
# Output:  2,888 dental students in five Latin American countries on the 20
#          FACES III items, 0-4 as stored (P1c-P20: c = cohesion, a =
#          adaptability items; P20 is an adaptability item). id = the file's
#          ID. cov_country (1 = Colombia, 2 = Dominican Republic, 5 = Chile,
#          7 = El Salvador, 8 = Argentina), cov_university (code), cov_sex
#          (1 = woman, 2 = man).
# Left out: the study-programme code (one value), the two scale scores and
#          the family-type classifications derived from them.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/zuphw/Data_Family functioning dental students Latin America.sav",
                    sha256 = "95e76e94c5aba905f22b3f666a1da154385c64d8efc1c127adc5838532f419b8", url = osf_url("yazdu"))

d <- haven::read_sav(raw)
items <- c("P1c", "P2a", "P3a", "P4c", "P5c", "P6a", "P7a", "P8c", "P9a", "P10c",
           "P11c", "P12a", "P13c", "P14a", "P15c", "P16a", "P17c", "P18a", "P19c", "P20")
covs <- c(cov_country = "Country", cov_university = "University", cov_sex = "Sex")

expect <- list(
  "diaz-narvaez_2024_dental_students" = list(rows = 57760, ids = 2888, items = 20, resp_sum = 169767, resp_na = 0,
    sha256 = "0480d73382598bbec7e28a9dc529a649a7939b7618f93e23649a4457020e87f1")
)

recipe_output(recipe_melt(d, items, d$ID, covs), "diaz-narvaez_2024_dental_students", expect[["diaz-narvaez_2024_dental_students"]])
