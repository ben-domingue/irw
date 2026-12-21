# IRW recipe: biermann_2021_{fscrs,rses,scs,aas,tdeq,swls,kse}
#
# Source:  Biermann, M., Bohus, M., Gilbert, P., Vonderlin, R., Cornelisse,
#          S. et al. (2021), "Psychometric properties of the German version
#          of the Forms of Self-Criticizing/Attacking and Self-Reassuring
#          Scale (FSCRS)", Psychological Assessment, doi:10.1037/pas0000956.
#          Data: OSF project txbak, "Psychometric properties of the German
#          version of the FSCRS.SAV". https://osf.io/txbak/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  430 German adults in four groups (cov_group: 0 = population
#          sample, 1 = mixed clinical sample, 2 = BPD patients, 3 = healthy
#          controls); not every group answered every scale. Items as
#          answered, names as in the file:
#            _fscrs  FSCRS, 22 items, 0-4
#            _rses   Rosenberg Self-Esteem Scale (RSW_*), 10 items, 1-4
#            _scs    Self-Compassion Scale, 26 items, 1-5
#            _aas    Adult Attachment Scale, 15 items, 1-5
#            _tdeq   Depressive Experiences Questionnaire short form, 7, 1-7
#            _swls   Satisfaction with Life Scale, 5 items, 1-7
#            _kse    social desirability short scale (KSE-G), 6 items, 1-7
#          A few dozen stored values lie outside an item's labelled scale
#          (e.g. 5 on the 0-4 FSCRS); those are set to NA.
#          id = row number. cov_age, cov_sex (1 = female, 2 = male,
#          3 = diverse).
# Left out: the HADS: its stored codes do not match its labels (half the
#          items use 0, 1, 3, 4 and never 2), so the answers cannot be read
#          reliably. Also education (and its free-text field), treatment setting and all
#          diagnosis indicators.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/txbak/FSCRS.SAV", sha256 = "ccfe135f96728b80831680f8d53eed0437e1bfe71e89be94a2e710526d60d1ba", url = osf_url("scrzk"))

d <- haven::read_sav(raw)
scored <- grep("^(FSCRS|RSW|SCS|AAS|TDEQ|SWLS|KSE)_", names(d), value = TRUE)
for (v in scored) {
  x <- as.numeric(haven::zap_labels(d[[v]]))
  x[!x %in% attr(d[[v]], "labels")] <- NA   # off-scale codes
  d[[v]] <- x
}
for (v in c("GROUP", "AGE", "SEX")) d[[v]] <- as.numeric(haven::zap_labels(d[[v]]))
id <- seq_len(nrow(d))
covs <- c(cov_group = "GROUP", cov_age = "AGE", cov_sex = "SEX")
tabs <- c(fscrs = "^FSCRS_", rses = "^RSW_", scs = "^SCS_", aas = "^AAS_", tdeq = "^TDEQ_",
          swls = "^SWLS_", kse = "^KSE_")

expect <- list(
  "biermann_2021_fscrs" = list(rows = 9429, ids = 430, items = 22, resp_sum = 18766, resp_na = 0,
    sha256 = "94c1334aae2cc924a4cf6cc9a2cef736f733c192d26bdad614f8a51bb7bc2485"),
  "biermann_2021_rses" = list(rows = 4287, ids = 430, items = 10, resp_sum = 12428, resp_na = 0,
    sha256 = "96e66c3c5b55f301d2c8381056aa8bf071e657a60647ed16f3deb0be8f34f69d"),
  "biermann_2021_scs" = list(rows = 11160, ids = 430, items = 26, resp_sum = 31509, resp_na = 0,
    sha256 = "1e22b4e33d9deeb12dcacb84eb0f675d7af98eb7b5fe2090acbcefbce7fa25cb"),
  "biermann_2021_aas" = list(rows = 4619, ids = 308, items = 15, resp_sum = 12284, resp_na = 0,
    sha256 = "89c0fcd745c29c1df861372d6783543b2885901f442c05042f3b7bdc02828db2"),
  "biermann_2021_tdeq" = list(rows = 2156, ids = 308, items = 7, resp_sum = 10255, resp_na = 0,
    sha256 = "c8775cb457dd28da7cd9dc96db0af6db4d76884ba05abc95c64abfe6dbd0b451"),
  "biermann_2021_swls" = list(rows = 1538, ids = 308, items = 5, resp_sum = 5810, resp_na = 0,
    sha256 = "b561ef74bf99a5c74d6ee261433e8ff8d5445f55481774fac810b70cf7417b1b"),
  "biermann_2021_kse" = list(rows = 1848, ids = 308, items = 6, resp_sum = 7833, resp_na = 0,
    sha256 = "c2175fd9e6f52461e6dededa960432d2889b4768f5379c224fca0207169d0fc1")
)

for (t in names(tabs)) {
  tab <- paste0("biermann_2021_", t)
  recipe_output(recipe_melt(d, grep(tabs[[t]], names(d), value = TRUE), id, covs), tab, expect[[tab]])
}
