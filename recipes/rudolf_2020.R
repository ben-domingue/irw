# IRW recipe: rudolf_2020_* (Czech ITVAH and the scales given alongside it)
#
# Source:  Rudolf, P. (2020), "Psychometric properties of the Proneness to
#          Shame and Guilt Inventory (ITVAH)", thesis, Masaryk University;
#          with A. Ťápal. Data: OSF project xwypk, "itvah_data_main.csv".
#          https://osf.io/xwypk/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically (semicolon-separated). Its IPAddress
#          column is empty.
# Sample:  1358 Czech respondents; the 55 the authors marked for removal
#          (removed_if0 = 0, failed checks) are left out, leaving 1303.
# Output:
#   _itvah_a  ITVAH original format (version 1): 16 scenarios x 2 items,
#             1-5 (item names as in the file: scenario number, version
#             letter, and the response type, e.g. i1a_nhch)
#   _itvah_b  ITVAH revised format (version 2): 40 items, 1-5
#   _t_scen   11 further scenarios given to everyone (the file's t_*
#             block), each with shame (t_s), guilt (t_g) and
#             externalisation (t_e) responses, 1-5; the instrument is not
#             named in the file
#   _phq9     PHQ-9, 1-4 as stored
#   _iri      IRI empathic concern (ec) and perspective taking (pt), 14
#             items, 1-5; items marked R in the file are kept as answered
#   _ecr      attachment anxiety (anx) and avoidance (avo), 16 items, 1-7
#   _bpaq     Buss-Perry Aggression Questionnaire short form, 12 items, 1-5
#   _gses     Guilt and Shame Experience Scale, 8 items, 1-4
#   id = the file's ID. cov_version (1, 2: which ITVAH format),
#   cov_gender, cov_age, cov_education (Czech-coded as in the file).
# Left out: dates, durations, response-quality flags, nationality,
#   occupation, psychological-help history, and the separate counterfactual
#   thinking files.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/xwypk/itvah_data_main.csv", sha256 = "7e44c1ad4167b0e9c915ff8ee4d980657ef264e5560b43035b2b839251ee8470", url = osf_url("zt2cj"))

d <- utils::read.csv(raw, sep = ";", check.names = FALSE, fileEncoding = "UTF-8-BOM")
d <- d[d$removed_if0 == 1, ]
covs <- c(cov_version = "verze", cov_gender = "pohl", cov_age = "vek", cov_education = "vzdel")
mk <- function(p) recipe_melt(d, grep(p, names(d), value = TRUE), d$ID, covs)
tabs <- c(itvah_a = "^i[0-9]+a_", itvah_b = "^i[0-9]+b_", t_scen = "^t_[sge][0-9]+$", phq9 = "^phq[0-9]$",
          iri = "^(ec|pt)[0-9]R?$", ecr = "^(anx|avo)[0-9]$", bpaq = "^bpaq[0-9]+$", gses = "^[sg][0-9]_gses$")

expect <- list(
  "rudolf_2020_itvah_a" = list(rows = 20500, ids = 642, items = 32, resp_sum = 69573, resp_na = 0,
    sha256 = "fc335c79c6d254edfaa8413ec78a27336a08e9e83f71c9fda2b3555536030638"),
  "rudolf_2020_itvah_b" = list(rows = 26301, ids = 661, items = 40, resp_sum = 93345, resp_na = 0,
    sha256 = "163d9ed338fe8e4a9bac1a84801e667ba9fd991aa5eb0bbfa8bf42991c3a5bb1"),
  "rudolf_2020_t_scen" = list(rows = 41558, ids = 1285, items = 33, resp_sum = 136359, resp_na = 0,
    sha256 = "ca17fdfd1ff2aa1e6fddd3386961c3349d3086b8229e3f668cb69dc26058e67e"),
  "rudolf_2020_phq9" = list(rows = 11134, ids = 1238, items = 9, resp_sum = 21562, resp_na = 0,
    sha256 = "8a62cd7d424f5146bf0a2bf928c5f445aff4861b79362d80bd3d0049b79be3b9"),
  "rudolf_2020_iri" = list(rows = 17360, ids = 1241, items = 14, resp_sum = 57563, resp_na = 0,
    sha256 = "fcf50d61e9565b7c36668fd190a0f9d256fbc7601392ca9dcf33c2be771ce0a1"),
  "rudolf_2020_ecr" = list(rows = 19573, ids = 1236, items = 16, resp_sum = 90771, resp_na = 0,
    sha256 = "0dffdfc511251023f156ffb3611fc6f1454e87c1df2a8fc2b09d465eaa3fd8ef"),
  "rudolf_2020_bpaq" = list(rows = 14800, ids = 1234, items = 12, resp_sum = 35923, resp_na = 0,
    sha256 = "184d3e74079c44c35f9a42649083fc1793dfea1ac6c631d53b0b96e5411ce842"),
  "rudolf_2020_gses" = list(rows = 9854, ids = 1233, items = 8, resp_sum = 24327, resp_na = 0,
    sha256 = "df58c95620530e1a2a5c08b0c369ccdf2f8774940727946c3c2504609029c221")
)

for (t in names(tabs)) {
  tab <- paste0("rudolf_2020_", t)
  recipe_output(mk(tabs[[t]]), tab, expect[[tab]])
}
