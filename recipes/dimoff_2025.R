# IRW recipe: dimoff_2025_{nfc,srt,fluint,satis}
#
# Source:  Dimoff, J. D., Del Pesco, ..., DiLuzio, ..., Perkins, ...,
#          Keefe, ... (2025), "Need for closure moderates the relationship
#          between social circle's and own influenza vaccination behavior in
#          a two-wave survey of U.S. adults", Health Psychology,
#          doi:10.1037/hea0001467. Data: OSF project xs2r8,
#          "PEFSD Data.sav". https://osf.io/xs2r8/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  300 U.S. adults (wave 1), some followed up (wave 2):
#            _nfc     Need for Closure, 15 items, 1-6 (wave 1)
#            _srt     shared reality, 5 items, 1-7 (wave 1)
#            _fluint  flu vaccination intentions, 4 items, 1-5 (wave 2)
#            _satis   satisfaction, 5 items, 1-7 (wave 2)
#          Items as answered. The file stores satisfaction items 3 and 5
#          already reversed (Satis3r, Satis5r: they correlate positively
#          with the others and average to the file's score); the recipe
#          restores the answers as 8 - value and names them Satis3, Satis5.
#          id = the file's Id. cov_age, cov_gender (1-5 as in the file).
# Left out: race, state, education, political orientation, vaccination
#          history and all scores.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/xs2r8/PEFSD Data.sav", sha256 = "784c79dfc46bbc1b3c9f6c4d9744e2f56c059481132b680bbefbf0c320839ea2", url = osf_url("jxpvy"))

d <- haven::read_sav(raw)
d[] <- lapply(d, function(v) if (is.character(v)) v else as.numeric(haven::zap_labels(v)))
d$Satis3 <- 8 - d$Satis3r; d$Satis5 <- 8 - d$Satis5r
covs <- c(cov_age = "Age", cov_gender = "Gender")
mk <- function(items) recipe_melt(d, items, d$Id, covs)

expect <- list(
  "dimoff_2025_nfc" = list(rows = 4500, ids = 300, items = 15, resp_sum = 18409, resp_na = 0,
    sha256 = "048b5962e5e51d2acff78a72c612d554d6be222ff56bca35aa9a96abe08675d5"),
  "dimoff_2025_srt" = list(rows = 1500, ids = 300, items = 5, resp_sum = 8701, resp_na = 0,
    sha256 = "dd2ce062cee69385b58c829b7fdf462de457e2c43c939e6063b30db79d24abeb"),
  "dimoff_2025_fluint" = list(rows = 924, ids = 231, items = 4, resp_sum = 3460, resp_na = 0,
    sha256 = "5538a24e37e5e244f9c0b62afda7f79edaa9b9d9d87c7434d9b4b972c3785a3a"),
  "dimoff_2025_satis" = list(rows = 1005, ids = 201, items = 5, resp_sum = 4182, resp_na = 0,
    sha256 = "19c8effb337ecec5254d488dc5edb761e68354add6701f1cd1397d6f5fefbd8e")
)

recipe_output(mk(paste0("NFC_", 1:15)), "dimoff_2025_nfc", expect$dimoff_2025_nfc)
recipe_output(mk(paste0("SRT_", 1:5)), "dimoff_2025_srt", expect$dimoff_2025_srt)
recipe_output(mk(paste0("FluInt", 1:4)), "dimoff_2025_fluint", expect$dimoff_2025_fluint)
recipe_output(mk(paste0("Satis", 1:5)), "dimoff_2025_satis", expect$dimoff_2025_satis)
