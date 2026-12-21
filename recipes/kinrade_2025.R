# IRW recipe: kinrade_2025_* (Index of Consensual Sexual Sadism and the
#          scales given alongside it)
#
# Source:  Kinrade, C., Hart, ..., Wahlers, ..., Hall, ..., Lambert, ...
#          (2025), "The Index of Consensual Sexual Sadism (ICSS): Scale
#          development, validation, measurement invariance, and nomological
#          network", Psychological Assessment, doi:10.1037/pas0001365.
#          Data: OSF project u5y8w, "Data/[OSF] ASSS Validation.sav" (the
#          scale is called ASSS in the file). https://osf.io/u5y8w/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  1391 adults; one table per questionnaire, raw answers, item
#          names as in the file. The file also holds the authors' reversed
#          copies of reverse-keyed items (e.g. VAST4R, narc2.R, psy2r,
#          ASP_9r); those are not used. Items whose file names end in _r or
#          _revrs (e.g. VAST_4_r) are the raw answers to reverse-keyed items
#          (checked: they sum to 6 with the reversed copies).
#            _icss      ICSS (ASSS_1-18), 1-7
#            _vast      Varieties of Sadistic Tendencies, 16, 1-5
#            _asp       9 items (ASP_1-9), 1-5
#            _ssis      Short Sadistic Impulse Scale, 10, 1-5
#            _sd3       Short Dark Triad, 27 (mach, narc, psy), 1-5
#            _baq       12 items (BAQ_1-12), 1-5
#            _hexaco18  HEXACO-18, 18, 1-5
#            _pid5bf    PID-5-BF, 25, 0-3
#            _ras       Relationship Assessment Scale, 7, 1-5 (those with a
#                       relationship)
#            _mcsds     Marlowe-Crowne short form, 13 items, 1-2 as stored
#            _sfq       4 sexual-fantasy frequency items, 1-6
#          id = row number. cov_sex (1 = male, 2 = female), cov_age.
# Left out: attention checks, display-order columns, the four vignettes,
#          race, gender identity, sexual orientation and history,
#          incarceration, pornography use, and all scores.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/u5y8w/[OSF] ASSS Validation.sav", sha256 = "e22ee0a38353fa7b14940ad64bb99c75d21a48d282cbe98672c9a5b5226f3d8a", url = osf_url("bh5dm"))

d <- haven::read_sav(raw)
d[] <- lapply(d, function(v) if (is.character(v)) v else as.numeric(haven::zap_labels(v)))
id <- seq_len(nrow(d))
covs <- c(cov_sex = "Sex", cov_age = "Age")
sd3 <- c(paste0("mach", 1:9),
         "narc1", "narc2_revrs", "narc3", "narc4", "narc5", "narc6_revrs", "narc7", "narc8_revrs", "narc9",
         "psy1", "psy2_revrs", "psy3", "psy4", "psy5", "psy6", "psy7_revrs", "psy8", "psy9")
vast <- paste0("VAST_", 1:16); r <- c(4, 6, 9, 15); vast[r] <- paste0(vast[r], "_r")
tabs <- list(
  icss = paste0("ASSS_", 1:18), vast = vast, asp = paste0("ASP_", 1:9), ssis = paste0("SSIS_", 1:10),
  sd3 = sd3, baq = paste0("BAQ_", 1:12),
  hexaco18 = c("HH_1", "HH_2_r", "HH_3_r", "Emo_1_r", "Emo_2", "Emo_3", "Extra_1_r", "Extra_2_r", "Extra_3_r",
               "A_1", "A_2", "A_3_r", "C_1_r", "C_2_r", "C_3_r", "O_1_r", "O_2", "O_3"),
  pid5bf = grep("^(DIS|DET|PSY|NA|ANT)_[1-5]$", names(d), value = TRUE),
  ras = paste0("RAS_", 1:7),
  mcsds = grep("^SocDes_[0-9]+$", names(d), value = TRUE),
  sfq = paste0("SFQ_", 1:4))

expect <- list(
  "kinrade_2025_icss" = list(rows = 23526, ids = 1307, items = 18, resp_sum = 37136, resp_na = 0,
    sha256 = "455a08254814513a41952253ad064773f3efcb081f53d01956f40f18cce1a296"),
  "kinrade_2025_vast" = list(rows = 20960, ids = 1310, items = 16, resp_sum = 38699, resp_na = 0,
    sha256 = "1e049f0f7546491e743038b930b054596df349ceb8935f8eb34bb403d4177c88"),
  "kinrade_2025_asp" = list(rows = 11763, ids = 1307, items = 9, resp_sum = 21048, resp_na = 0,
    sha256 = "50711b23d41ed77324e04bd10ff7af2543dd7b014340cbf02db9c16e624b0351"),
  "kinrade_2025_ssis" = list(rows = 13150, ids = 1315, items = 10, resp_sum = 21245, resp_na = 0,
    sha256 = "64d0683f016c2d99416ffa74d3043b86af46f2dfb50654f4245c14a56154409d"),
  "kinrade_2025_sd3" = list(rows = 35370, ids = 1310, items = 27, resp_sum = 94477, resp_na = 0,
    sha256 = "e1fd44ef01d3ab411be88fbc8e07df55a41f91117229d3260d1d39ba0c6701f3"),
  "kinrade_2025_baq" = list(rows = 15660, ids = 1305, items = 12, resp_sum = 39215, resp_na = 0,
    sha256 = "834d6057ef71aa9bec6e0331cdd484fd20dbf51f34724b61ea30e63083e1a417"),
  "kinrade_2025_hexaco18" = list(rows = 23580, ids = 1310, items = 18, resp_sum = 67175, resp_na = 0,
    sha256 = "1b27f046fd4d4445621062af4305d553825abb802c3faf835d2a9cd2c8d7afb3"),
  "kinrade_2025_pid5bf" = list(rows = 32625, ids = 1305, items = 25, resp_sum = 27588, resp_na = 0,
    sha256 = "a3cd25422bca86b278cc8bd3f9705bf940f8445ab3e2ce5aa01f5fb2f731d85c"),
  "kinrade_2025_ras" = list(rows = 7553, ids = 1079, items = 7, resp_sum = 25415, resp_na = 0,
    sha256 = "c49cb4c53ca463fef8138229e48fe855ce1796da50c135fd9eb76b8e277a022c"),
  "kinrade_2025_mcsds" = list(rows = 17056, ids = 1312, items = 13, resp_sum = 24311, resp_na = 0,
    sha256 = "2ae3f62b1ca557b314cfda8eea7d0fc48ede470f3c8d136eb57cc5bd428569a4"),
  "kinrade_2025_sfq" = list(rows = 5228, ids = 1307, items = 4, resp_sum = 6861, resp_na = 0,
    sha256 = "876924d788c76d26ed0cdd8f3952eed031c6f7f359ce7d87d37abdf7dd8190f3")
)

for (t in names(tabs)) {
  tab <- paste0("kinrade_2025_", t)
  recipe_output(recipe_melt(d, tabs[[t]], id, covs), tab, expect[[tab]])
}
