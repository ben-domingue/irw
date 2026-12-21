# IRW recipe: rader_2024_{rses,eq,sesp,ssam,fsozu}
#
# Source:  Rader, L., Gauggel, S., Drueke, B., Weise, L. et al. (2024),
#          "Internal and external self-affirmation resources: validation and
#          assessment of psychometric properties of the ...", Frontiers in
#          Psychology, doi:10.3389/fpsyg.2024.1217416 (the project also
#          supports later papers by the same group).
#          Data: OSF project 62c3r, "Raw data RSES, EQ, SESP, SSAM,
#          FSOZU.xlsx". https://osf.io/62c3r/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically. Row 1 holds item wordings, row 2 short
#          item codes (RSES1, EQ1, ...), which become the item names.
# Output:  1100 German adults, one table per questionnaire, items as
#          answered:
#            _rses   Rosenberg Self-Esteem Scale, 10 items, 1-4
#            _eq     Experiences Questionnaire (decentering), 20 items, 1-5
#            _sesp   self-enhancement and self-protection strategies, 40
#                    items, 1-6
#            _ssam   Spontaneous Self-Affirmation Measure, 13 items, 1-7
#            _fsozu  F-SozU social support short form, 6 items, 1-5
#          The two attention-check items (att1, att2) are left out; every
#          respondent in the file passed both. id = row number. The file
#          has no demographics.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/62c3r/Raw data RSES, EQ, SESP, SSAM, FSOZU.xlsx", sha256 = "7daa522071a7eaa028c0d49e0bcfb3f31e7e087737c5086a11f335714934bd78", url = osf_url("w8dh2"))

d <- suppressMessages(as.data.frame(readxl::read_excel(raw)))
codes <- unlist(d[1, ]); d <- d[-1, ]
stopifnot(!anyNA(codes), !anyDuplicated(codes))
names(d) <- codes
d[] <- lapply(d, as.numeric)
id <- seq_len(nrow(d))
tabs <- c(rses = "^RSES[0-9]+$", eq = "^EQ[0-9]+$", sesp = "^SESP[0-9]+$", ssam = "^SSAM[0-9]+$", fsozu = "^Fsozu[0-9]+$")

expect <- list(
  "rader_2024_rses" = list(rows = 11000, ids = 1100, items = 10, resp_sum = 25735, resp_na = 0,
    sha256 = "14a59f3b4ee8c87fb08e4e88697ccb7ec95a4fb09e7e1c5128c65fd247b43edb"),
  "rader_2024_eq" = list(rows = 22000, ids = 1100, items = 20, resp_sum = 71650, resp_na = 0,
    sha256 = "1a9abb3d4b829c0cb8277c2b56832f9af54019c154c00cd4aad7e968f699e1e6"),
  "rader_2024_sesp" = list(rows = 43998, ids = 1100, items = 40, resp_sum = 141285, resp_na = 0,
    sha256 = "1d87513893f7e231dc3cdde828e5254490c602e475881c835f5bf00fd3796aa0"),
  "rader_2024_ssam" = list(rows = 14300, ids = 1100, items = 13, resp_sum = 67432, resp_na = 0,
    sha256 = "023462ca0c4434642839da91947b2292d05c875399c90a24dfcaba2c66609ac3"),
  "rader_2024_fsozu" = list(rows = 6600, ids = 1100, items = 6, resp_sum = 23301, resp_na = 0,
    sha256 = "145c6a08fb6ffb9c726966f29fccd3ad7935a7ce2c326c3e00ce20ed7d74ee0d")
)

for (t in names(tabs)) {
  tab <- paste0("rader_2024_", t)
  recipe_output(recipe_melt(d, grep(tabs[[t]], names(d), value = TRUE), id), tab, expect[[tab]])
}
