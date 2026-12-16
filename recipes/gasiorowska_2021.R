# IRW recipe: PVPVESQ_Gasiorowska_2021_study2_* (8 tables)
#
# Source:  Gasiorowska et al., "Psychometric validation of the Polish version
#          of the Emotional Style Questionnaire", OSF project twzq4,
#          file "Study 2.sav". https://osf.io/twzq4/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically (0.2 MB).
# Output:  one table per scale, Study 2 only (418 respondents the authors
#          flagged valid == 1; 39 failed the attention check and are left out,
#          as in IRW's copy):
#            _AQ (10 items, 1-4), _AttentControl (20, 1-4), _BIDR (40, 1-7),
#            _LOTR (10, 1-5), _MAIA (32, 1-6), BRC (4, 1-5), MAAS (15, 1-6),
#            and _ESQ (24, the Emotional Style Questionnaire itself, which
#            IRW did not have before; scale as in the file).
#          id is the respondent's row number among valid respondents, as in
#          IRW's copy. cov_gender: 1 = man, 2 = woman, 3 = other / prefer not
#          to say (source labels). cov_age in years.
# Notes:   The file also holds reverse-scored copies (LOTR3_r, AQ1_r, ...).
#          IRW keeps the items as answered and leaves those copies out; IRW's
#          earlier private copy of LOTR wrongly included three of them.
#          Table names keep IRW's existing spelling (study2BRC, study2MAAS
#          have no underscore).

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/gasiorowska/Study 2.sav",
                    sha256 = "47fbabf3150e8e15776b969a2319e66ff2d55f08b7920f8b12b2f59a51a9f179",
                    url = "https://osf.io/download/6213c26d5e7bc20573b897fa/")

d <- haven::read_sav(raw)
d <- d[d$valid == 1, ]
d$id <- seq_len(nrow(d))

scales <- list(
  "PVPVESQ_Gasiorowska_2021_study2_AQ"            = paste0("AQ", 1:10),
  "PVPVESQ_Gasiorowska_2021_study2_AttentControl" = paste0("AttentControl", 1:20),
  "PVPVESQ_Gasiorowska_2021_study2_BIDR"          = paste0("BIDR", 1:40),
  "PVPVESQ_Gasiorowska_2021_study2_LOTR"          = paste0("LOTR", 1:10),
  "PVPVESQ_Gasiorowska_2021_study2_MAIA"          = paste0("MAIA", 1:32),
  "PVPVESQ_Gasiorowska_2021_study2BRC"            = paste0("BRC_", 1:4),
  "PVPVESQ_Gasiorowska_2021_study2MAAS"           = paste0("MAAS", 1:15),
  "PVPVESQ_Gasiorowska_2021_study2_ESQ"           = paste0("ESQ_", 1:24)
)

# Verified 2026-12-16: the seven scales IRW held match its private copies
# value for value (LOTR after dropping its three _r duplicates); ESQ is new.
expect <- list(
  "PVPVESQ_Gasiorowska_2021_study2_AQ" = list(rows = 4050, ids = 405, items = 10, resp_sum = 9510, resp_na = 0,
    sha256 = "1ccfcf7e43b21dace88c59214c27baf2aadb7d77b07c3ad51a6c2d453a7a1c13"),
  "PVPVESQ_Gasiorowska_2021_study2_AttentControl" = list(rows = 8140, ids = 407, items = 20, resp_sum = 19831, resp_na = 0,
    sha256 = "74f98ec01f131dd4126851825249e916300ed390d9c4a3283dbeb481763ff7eb"),
  "PVPVESQ_Gasiorowska_2021_study2_BIDR" = list(rows = 16200, ids = 405, items = 40, resp_sum = 70322, resp_na = 0,
    sha256 = "97b39ca11f36c28d830bf31357c8ba07e97dd142a194d17b265573a8464921fc"),
  "PVPVESQ_Gasiorowska_2021_study2_LOTR" = list(rows = 4030, ids = 403, items = 10, resp_sum = 13436, resp_na = 0,
    sha256 = "ba6fd00a74a4f75bb3a70730bdd2987e61e4b36a897cff83403db1afca829359"),
  "PVPVESQ_Gasiorowska_2021_study2_MAIA" = list(rows = 12960, ids = 405, items = 32, resp_sum = 50005, resp_na = 0,
    sha256 = "324f959e8076b0ec76c2e080dcc0d3441364c821232db4c48efda95ec0771aee"),
  "PVPVESQ_Gasiorowska_2021_study2BRC" = list(rows = 1640, ids = 410, items = 4, resp_sum = 5709, resp_na = 0,
    sha256 = "67480e06fe47d1e82ca2bb8b18146d38cf17aa2340f12d5cd2a5ca550f688f60"),
  "PVPVESQ_Gasiorowska_2021_study2MAAS" = list(rows = 6075, ids = 405, items = 15, resp_sum = 24061, resp_na = 0,
    sha256 = "94569b5e1c730fd1edf4857ce430a9599fd048387d6f80756c5766daa1ffd452"),
  "PVPVESQ_Gasiorowska_2021_study2_ESQ" = list(rows = 10032, ids = 418, items = 24, resp_sum = 39971, resp_na = 0,
    sha256 = "e0e430b1db2f0b6182e7714c454ff8e03c85162fe0c0e55df4e9a955b1672e75")
)

for (tab in names(scales)) {
  items <- scales[[tab]]
  long <- do.call(rbind, lapply(items, function(v)
    data.frame(id = d$id, item = v, resp = as.numeric(d[[v]]),
               cov_gender = as.numeric(d$gender), cov_age = as.numeric(d$age))))
  long <- long[!is.na(long$resp), ]
  recipe_output(long, tab, expect[[tab]])
}
