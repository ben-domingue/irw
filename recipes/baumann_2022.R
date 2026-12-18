# IRW recipe: baumann_2022_{camm,scs,ysr,ilk}
#
# Source:  Baumann, I. et al. (2022), "Psychometric Properties of a German
#          Version of the Child and Adolescent Mindfulness Measure (CAMM)",
#          Mindfulness, doi:10.1007/s12671-022-01943-2.
#          Data: OSF project s3cg5, "CAMM Upload.sav". https://osf.io/s3cg5/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically (48 KB).
# Output:  four tables, 248 German children and adolescents:
#            _camm  CAMM, 10 items (CA01_01-10), 1-5
#            _scs   Self-Compassion Scale, German (SCS-D), 26 items, 1-5
#            _ysr   Youth Self-Report short form, 33 items, 0-2
#            _ilk   ILK quality-of-life inventory, 7 items, 1-5 (1 = very good)
#          Item names are the source's (CA01_01 ...); the SPSS file labels each
#          with its wording. Items are as answered (no reverse-scoring).
#          id = row number. cov_age (years), cov_gender (1 = male, 2 = female),
#          cov_school (school type, the file's codes 1-11, e.g. 5 = Gymnasium).
#          Missing codes (-9) are dropped.
# Left out: the survey start time and duration.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/s3cg5/CAMM Upload.sav",
                    sha256 = "a940ed185a092b06c761ecd109e5f789e1355833df8ade46e901c97a72602f57",
                    url = osf_url("en2bk"))

d <- haven::read_sav(raw)
d[] <- lapply(d, function(v) { v <- haven::zap_labels(v); if (is.numeric(v)) v[v < 0] <- NA; v })
id <- seq_len(nrow(d))
covs <- c(cov_age = "DE01_01", cov_gender = "DE02", cov_school = "DE03")
pick <- function(p) grep(p, names(d), value = TRUE)

expect <- list(
  "baumann_2022_camm" = list(rows = 2479, ids = 248, items = 10, resp_sum = 6487, resp_na = 0,
    sha256 = "7b16bc7c2d4f76bcacd3d2fc1a6ba319fcd8ba70ea710bc4d6ab95549290f98b"),
  "baumann_2022_scs" = list(rows = 6446, ids = 248, items = 26, resp_sum = 19944, resp_na = 0,
    sha256 = "afbe4b5b3ab2976174ae7976e954aa45606fdfdb4ca7cef0549a98dbc1730f90"),
  "baumann_2022_ysr" = list(rows = 8018, ids = 243, items = 33, resp_sum = 2910, resp_na = 0,
    sha256 = "801402518f330be9efaf00b288eee38874c96aec25fb9f05962d09332e37fe10"),
  "baumann_2022_ilk" = list(rows = 1719, ids = 246, items = 7, resp_sum = 3370, resp_na = 0,
    sha256 = "a5db60b29db3ee6d0dddcf4a34e83b36c96a1999ffe7fbc80312f81123909006")
)

recipe_output(recipe_melt(d, pick("^CA01_"), id, covs), "baumann_2022_camm", expect$baumann_2022_camm)
recipe_output(recipe_melt(d, pick("^SC01_"), id, covs), "baumann_2022_scs", expect$baumann_2022_scs)
recipe_output(recipe_melt(d, pick("^YS03_"), id, covs), "baumann_2022_ysr", expect$baumann_2022_ysr)
recipe_output(recipe_melt(d, pick("^IL04_"), id, covs), "baumann_2022_ilk", expect$baumann_2022_ilk)
