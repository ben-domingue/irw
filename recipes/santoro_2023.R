# IRW recipe: santoro_2023_{macrf,bsi18,shai}
#
# Source:  Santoro, G., Billieux, J., Starcevic, V., Khazaal, Y. et al. (2023),
#          "Psychometric Properties of the Multidimensional Assessment of
#          Covid-19-Related Fears (MAC-RF) in French-Speaking ...", Swiss
#          Psychology Open, doi:10.5334/spo.46.
#          Data: OSF project rzvpy, "Database/MACRF_study.xlsx".
#          https://osf.io/rzvpy/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  849 French-speaking adults in two groups (cov_group 1, 2 as in
#          the file; the paper's healthcare professionals and community
#          adults):
#            _macrf  MAC-RF, 8 items, 0-4 (everyone)
#            _bsi18  Brief Symptom Inventory-18, 0-4 (group 1 only)
#            _shai   Short Health Anxiety Inventory, 18 items, 0-3 (group 1)
#          id = row number. cov_age, cov_gender (1-3 as in the file),
#          cov_education (codes as in the file).
# Left out: completion timestamp, employment, profession and COVID-unit
#          details, and all scores.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/rzvpy/MACRF_study.xlsx", sha256 = "691aa2eb2a0174215512bff41000b85de81cbd88c3191b38530040fbaa965bff", url = osf_url("cj8x7"))

d <- as.data.frame(readxl::read_excel(raw))
id <- seq_len(nrow(d))
covs <- c(cov_group = "Group", cov_age = "Age", cov_gender = "Gender", cov_education = "Education")
mk <- function(p) recipe_melt(d, grep(p, names(d), value = TRUE), id, covs)

expect <- list(
  "santoro_2023_macrf" = list(rows = 6792, ids = 849, items = 8, resp_sum = 14257, resp_na = 0,
    sha256 = "7a659a9094620595d093da800c9b6cc7f635abbff6804bbbe55d351ef76fa128"),
  "santoro_2023_bsi18" = list(rows = 9378, ids = 521, items = 18, resp_sum = 5999, resp_na = 0,
    sha256 = "86f969f4de76de393b2aeb17bb163b773fb816293b72712be42c561a8eaa7ee3"),
  "santoro_2023_shai" = list(rows = 8820, ids = 490, items = 18, resp_sum = 7231, resp_na = 0,
    sha256 = "19999d7be9bc4d9397ac3907690f95e9d0a4a0020f69e9f0057ea51b155b439a")
)

recipe_output(mk("^MACRF[0-9]+$"), "santoro_2023_macrf", expect$santoro_2023_macrf)
recipe_output(mk("^BSI[0-9]+$"), "santoro_2023_bsi18", expect$santoro_2023_bsi18)
recipe_output(mk("^SHAI[0-9]+$"), "santoro_2023_shai", expect$santoro_2023_shai)
