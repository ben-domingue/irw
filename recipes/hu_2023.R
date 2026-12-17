# IRW recipe: hu_2023_{wsomes,msomes,sataq3_ig,obc_shame,obc_surv,sobbs,isos,media_isos,cme2_as}
#
# Source:  Hu, Z., Wood, C., Buckland, N. et al. (2023), development and
#          validation of the Women- and Men-Sexually Objectifying Media
#          Exposure Scales (W-SOMES, M-SOMES), preprint
#          doi:10.21203/rs.3.rs-2746976/v1. Data: OSF component b9sm6,
#          "Study 3 Dataset (W-SOMES_CFA, Validity, Reliability).sav" and
#          "Study 3 Dataset (M_SOMES_CFA, Validity, Reliability).sav".
#          https://osf.io/b9sm6/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw files: downloaded automatically (0.4 MB each).
# Output:  Study 3: 331 women and 328 men.
#            _wsomes  W-SOMES, 15 items (women), 1-5, wave 1 and a retest wave 2
#            _msomes  M-SOMES, 6 items (men), 1-5, waves 1 and 2
#          and, pooling both samples, the validity measures given to both:
#            _sataq3_ig (9 items, 1-5), _obc_shame (8, 1-7), _obc_surv (8, 1-7),
#            _sobbs (14, 1-5), _isos (15, 1-5), _media_isos (6, 1-5),
#            _cme2_as (12, 1-5).
#          Items are as answered; the files' ".R" reverse-scored copies are
#          left out. id = row number, women 1-331, men 10001-10328.
#          cov_gender: 0 = female (women's sample), 1 = male; cov_age (years).
# Left out: start dates, ethnicity, education, income, free-text answers,
#          daily media use hours, attention checks, all scale scores, and the
#          Study 1 item-generation file.

source("irw_recipe_helpers.R", local = TRUE)

rw <- recipe_input("raw/b9sm6/Study 3 Dataset (W-SOMES_CFA, Validity, Reliability).sav",
                   sha256 = "f09c516fd7dbb1faf50b3ddcc662c6fd893e05cde92c9082cd38d2264967cea7", url = osf_url("gntfs"))
rm <- recipe_input("raw/b9sm6/Study 3 Dataset (M_SOMES_CFA, Validity, Reliability).sav",
                   sha256 = "de626c8ca4db2b62080f84fcf407302a1c2bb214c576844b20b851110a77728e", url = osf_url("zcpd9"))
w <- haven::read_sav(rw); w[] <- lapply(w, haven::zap_labels); w$id <- seq_len(nrow(w))
m <- haven::read_sav(rm); m[] <- lapply(m, haven::zap_labels); m$id <- 10000 + seq_len(nrow(m))
covs <- c(cov_gender = "Gender", cov_age = "Age")

somes <- function(d, stem) {
  do.call(rbind, lapply(1:2, function(t) {
    cols <- grep(paste0("^", stem, "_Item\\.[0-9]+_Time", t, "$"), names(d), value = TRUE)
    out <- recipe_melt(d, cols, d$id, covs, item_names = sub("_Time[12]$", "", cols),
                       extra = data.frame(wave = rep(t, nrow(d))))
    out
  }))
}
shared <- function(p, name) {
  cols <- grep(p, names(w), value = TRUE)
  stopifnot(identical(cols, grep(p, names(m), value = TRUE)))
  rbind(recipe_melt(w, cols, w$id, covs), recipe_melt(m, cols, m$id, covs))
}
scales <- c(sataq3_ig = "^SATAQ3_IG\\.[0-9]+$", obc_shame = "^OBC_BodyShame\\.[0-9]+$",
            obc_surv = "^OBC_BodySurveillance\\.[0-9]+$", sobbs = "^SOBBS\\.[0-9]+$",
            isos = "^ISOS\\.[0-9]+$", media_isos = "^Media_ISOS\\.[0-9]+$", cme2_as = "^CME_2_AS\\.[0-9]+$")

expect <- list(
  "hu_2023_wsomes" = list(rows = 9285, ids = 331, items = 15, resp_sum = 34510, resp_na = 0,
    sha256 = "931ba038c89931ce7d35a32558f83d5fe68efd142fabc1394ce0d34888827d92"),
  "hu_2023_msomes" = list(rows = 3762, ids = 328, items = 6, resp_sum = 10796, resp_na = 0,
    sha256 = "94fc22297e5fe06253f5aaab419cf4d836fb5ed687fb2d63d6fb0416b1514f26"),
  "hu_2023_sataq3_ig" = list(rows = 5931, ids = 659, items = 9, resp_sum = 16834, resp_na = 0,
    sha256 = "38a29c9f09447f359570f231bd047b1fb2bbb10e92b7d613dd256057ec00400a"),
  "hu_2023_obc_shame" = list(rows = 5272, ids = 659, items = 8, resp_sum = 20474, resp_na = 0,
    sha256 = "b00246a1ba64c35d6efab0aa0c8b9112efe1c3845b2e8bb9f5c84221638e12d6"),
  "hu_2023_obc_surv" = list(rows = 5272, ids = 659, items = 8, resp_sum = 21405, resp_na = 0,
    sha256 = "3cfa7cdbf28ce8a07942baf49f8c89c6146f9c53dffa5917b85e0f4586ebaa6b"),
  "hu_2023_sobbs" = list(rows = 9226, ids = 659, items = 14, resp_sum = 24353, resp_na = 0,
    sha256 = "b5852973e4c8ba629e6f788d8397b599d477f885801b70994a8c7ab4c3551fc9"),
  "hu_2023_isos" = list(rows = 9885, ids = 659, items = 15, resp_sum = 17701, resp_na = 0,
    sha256 = "3e2ff6818cc87f233a17e0d9401fddd780c2cf3ba4791ae884519de9033dc7fe"),
  "hu_2023_media_isos" = list(rows = 3954, ids = 659, items = 6, resp_sum = 11401, resp_na = 0,
    sha256 = "c1e916d9f3e3d9ea4c8fac308b232c26882bd5a4a7464e9b7b555c877c426cbb"),
  "hu_2023_cme2_as" = list(rows = 7908, ids = 659, items = 12, resp_sum = 19093, resp_na = 0,
    sha256 = "294500b2e4d30d6b3f25dacbe6291deb28b2d9bd996487a1bddd711442015f2b")
)

recipe_output(somes(w, "W_SOMES"), "hu_2023_wsomes", expect$hu_2023_wsomes)
recipe_output(somes(m, "M_SOMES"), "hu_2023_msomes", expect$hu_2023_msomes)
for (s in names(scales)) {
  tab <- paste0("hu_2023_", s)
  recipe_output(shared(scales[[s]]), tab, expect[[tab]])
}
