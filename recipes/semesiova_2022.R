# IRW recipe: semesiova_2022_{rfis,czs,affect}
#
# Source:  Semešiová, M., Ráczová, B., Babinčák, P., "Reported father
#          involvement and indicators of subjective well-being in transition
#          to adulthood" (Slovak). Data: OSF component nhvc5 of project
#          xctsw, "Data (filtered).csv". https://osf.io/xctsw/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Sample:  400 Slovak adolescents aged 15-18; the one who declined consent
#          is left out (399).
# Output:  items as answered, names as in the file:
#            _rfis    Reported Father Involvement Scale, Slovak, 19 items
#                     (real1-real19), 1-5
#            _czs     the file's CZS well-being scale, 7 items, 1-6
#            _affect  ten emotion ratings (anger, guilt, enjoyment, shame,
#                     freshness, fear, pain, joy, sadness, happiness; Slovak
#                     names as in the file), 1-6
#          id = row number. cov_age (years), cov_male (1 = male, 0 = female, from
#          the file's recode), cov_lives_with_father (1 = yes, from the
#          file's recode).
# Left out: response timestamp and all scores. Table year is the OSF
#          project's.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/nhvc5/Data (filtered).csv", sha256 = "ba373d91b1801fb19d7f2881bda5712a3dd2dbb2f5777420307820d9ff9e040b", url = osf_url("2hpdf"))

d <- utils::read.csv(raw, check.names = FALSE)
d <- d[startsWith(d[["Súhlas"]], "Súhlasím"), ]
stopifnot(all(table(d$Pohlavie, d$Pohlavie_prekod)[cbind(c("Žena", "Muž"), c("0", "1"))] > 0))
id <- seq_len(nrow(d))
covs <- c(cov_age = "Vek", cov_male = "Pohlavie_prekod", cov_lives_with_father = "Spolunažívanie s otcom_prekod")
emo <- c("HNEV", "VINA", "POZITOK", "HANBA", "SVIEZOST", "STRACH", "BOLEST", "RADOST", "SMUTOK", "STASTIE")

expect <- list(
  "semesiova_2022_rfis" = list(rows = 7581, ids = 399, items = 19, resp_sum = 25523, resp_na = 0,
    sha256 = "cffbdb994a65153898e33417f0920a28bd6c0401c7354d3552448842e08b5253"),
  "semesiova_2022_czs" = list(rows = 2793, ids = 399, items = 7, resp_sum = 12088, resp_na = 0,
    sha256 = "47eca20e74ca5923b1dcef423d27c59279cfdd547d3634f32e3a9c0f02c25f37"),
  "semesiova_2022_affect" = list(rows = 3990, ids = 399, items = 10, resp_sum = 13775, resp_na = 0,
    sha256 = "5b5e0fa6258a543c4189d1a6e7c391f87f9b53d767f64924617e6ca08c2d6bb6")
)

recipe_output(recipe_melt(d, paste0("real", 1:19), id, covs), "semesiova_2022_rfis", expect$semesiova_2022_rfis)
recipe_output(recipe_melt(d, paste0("CZS", 1:7), id, covs), "semesiova_2022_czs", expect$semesiova_2022_czs)
recipe_output(recipe_melt(d, emo, id, covs), "semesiova_2022_affect", expect$semesiova_2022_affect)
