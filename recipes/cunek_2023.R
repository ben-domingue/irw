# IRW recipe: cunek-handwriting-2023_{bhk,hls,hpsqc}
#
# Source:  Čunek, L., Ondřej, J., Blažíčková, I., Pupíková, V., Lacko, D. et
#          al. (2023), "Handwriting quality: psychometric properties of two
#          evaluation scales with a Czech sample", American Journal of
#          Occupational Therapy, doi:10.5014/ajot.2023.050029.
#          Data: OSF project 3rwbv, "Data_BHK_HLS_HPSQ-C.xlsx", sheet "data".
#          https://osf.io/3rwbv/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data. IRW once held these data as a
#          single table, cunek-handwriting-2023, since withdrawn; the recipe
#          keeps that name and splits it by instrument.
# Raw file: downloaded automatically.
# Output:  161 Czech third- and fourth-graders. Items as answered, names as
#          in the file:
#            _bhk    BHK handwriting scale, 13 criteria scored from a writing
#                    sample, 0-5 (first two) and 0-3
#            _hls    Handwriting Legibility Scale, 5 items, 1-5
#            _hpsqc  Handwriting Proficiency Screening Questionnaire for
#                    Children, 10 items, 0-4
#          id = the file's ID. cov_age (months), cov_sex and cov_class as
#          coded in the file.
# Left out: the dysgraphia indicator (DYS), all subscale and total scores.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/3rwbv/Data_BHK_HLS_HPSQ-C.xlsx", sha256 = "5da4397220d4c39f63165591e4fb8d14f635effb6818446f40a84100ae240108", url = osf_url("5xc3g"))

d <- as.data.frame(readxl::read_excel(raw, sheet = "data", .name_repair = "minimal"))
id <- d[[1]]                      # the sheet has two identical ID columns
d <- d[, !duplicated(names(d))]
covs <- c(cov_age = "age", cov_sex = "sex", cov_class = "class")
tabs <- list(bhk = paste0("BHK_P", 1:13), hls = paste0("HLS_P", 1:5), hpsqc = paste0("HPSQC", 1:10))

expect <- list(
  "cunek-handwriting-2023_bhk" = list(rows = 2093, ids = 161, items = 13, resp_sum = 2597, resp_na = 0,
    sha256 = "6eeeff0ca549a662f22e1fae1fdc9ea16a5c8cc1abddc80efd2b78c5987898d0"),
  "cunek-handwriting-2023_hls" = list(rows = 805, ids = 161, items = 5, resp_sum = 1632, resp_na = 0,
    sha256 = "05c4e152be70c1a8a1a10f1bbd603395823ebe9861e06077fc069c5262db0d9d"),
  "cunek-handwriting-2023_hpsqc" = list(rows = 1597, ids = 160, items = 10, resp_sum = 2364, resp_na = 0,
    sha256 = "d10f34dee9f85434337eaaf932d92b7aa3c0a1cce16aa3488ab7c2da9c7dbaff")
)

for (t in names(tabs)) {
  tab <- paste0("cunek-handwriting-2023_", t)
  recipe_output(recipe_melt(d, tabs[[t]], id, covs), tab, expect[[tab]])
}
