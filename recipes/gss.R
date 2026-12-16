# IRW recipe: gss_wordsum, gss_confidence, gss_abortion
#
# Source:  General Social Survey 1972-2024 Cross-Sectional Cumulative Data,
#          Release 3a (July 2026), NORC at the University of Chicago.
#          https://gss.norc.org/get-the-data/stata.html
#          Citation (NORC's wording): "The General Social Survey (GSS) is a
#          project of the independent research organization NORC at the
#          University of Chicago, with principal funding from the National
#          Science Foundation."
# Why a recipe: the GSS data carry no licence, and NORC's site terms reserve
#          reproduction of site content without written consent, so IRW links
#          to the file rather than reposting it.
# Raw file: GSS_stata.zip, 48 MB (downloaded automatically). It contains
#          gss7224_r3a.dta (600 MB once unzipped). NORC reuses the zip's name for each
#          release; the hash check says if you have a different release.
# Needs:   R >= 4.5 (or the digest package) and haven; about 4 GB of RAM.
# Output:  three tables. GSS respondents are fresh cross-sections each year,
#          so id = year + GSS id. Covariates: cov_year, cov_sex (1 male,
#          2 female), cov_age (89 means 89 or older). Items are kept as coded
#          by NORC; every GSS missing code (not asked on this ballot, don't
#          know, no answer, skipped on web) is NA, and a respondent with no
#          answer to any item of a battery is not in that table.
#   gss_wordsum    10 vocabulary items (worda-wordj), 0 incorrect / 1 correct
#   gss_confidence 13 confidence-in-institutions items, 1 a great deal,
#                  2 only some, 3 hardly any
#   gss_abortion   7 items on legal abortion by circumstance, 1 yes / 2 no

source("irw_recipe_helpers.R")

zip <- recipe_input("raw/gss/GSS_stata.zip",
                    sha256 = "d4fd4e5057d53d6023e55d5114685430321c3ab00ef2bc11099c2358efc65dfe",
                    url = "https://gss.norc.org/content/dam/gss/get-the-data/documents/stata/GSS_stata.zip")
dta <- "raw/gss/GSS_stata/gss7224_r3a.dta"
if (!file.exists(dta)) utils::unzip(zip, files = "GSS_stata/gss7224_r3a.dta", exdir = "raw/gss")

batteries <- list(
  wordsum = paste0("word", letters[1:10]),
  confidence = c("confinan", "conbus", "conclerg", "coneduc", "confed", "conlabor",
                 "conpress", "conmedic", "contv", "conjudge", "consci", "conlegis",
                 "conarmy"),
  abortion = c("abdefect", "abnomore", "abhlth", "abpoor", "abrape", "absingle", "abany")
)

d <- haven::read_dta(dta, col_select = tidyselect::any_of(
  c("year", "id", "sex", "age", unlist(batteries))))
d[] <- lapply(d, function(v) as.numeric(haven::zap_labels(haven::zap_missing(v))))

# Verified 2026-12-16 against the file's own frequencies (e.g. worda 27,545
# correct / 5,893 incorrect; confinan 11,077 / 26,663 / 9,663).
expect <- list(
  wordsum = list(rows = 364380, ids = 36438, items = 10, resp_sum = 215559, resp_na = 33051,
    sha256 = "29c1e5920257ed5180c929fa6530a22c2f248fda421339debf29aab4cee09f05"),
  confidence = list(rows = 664898, ids = 51146, items = 13, resp_sum = 1270017, resp_na = 22378,
    sha256 = "22fb42812c5826e1812eae4a8b1732ea107c49ede8bdcc3611dd7e8c77a1ccda"),
  abortion = list(rows = 353066, ids = 50438, items = 7, resp_sum = 454868, resp_na = 22578,
    sha256 = "211a3c08637a32bcfc1f68cea5cce287561b97c607e84e37a93eda4fc2ab35ee")
)

for (b in names(batteries)) {
  items <- batteries[[b]]
  w <- as.matrix(d[, items])
  keep <- rowSums(!is.na(w)) > 0
  n <- sum(keep)
  long <- data.frame(id       = rep(paste(d$year, d$id, sep = "_")[keep], each = length(items)),
                     item     = rep(items, times = n),
                     resp     = as.vector(t(w[keep, , drop = FALSE])),
                     cov_year = rep(d$year[keep], each = length(items)),
                     cov_sex  = rep(d$sex[keep], each = length(items)),
                     cov_age  = rep(d$age[keep], each = length(items)))
  tab <- paste0("gss_", b)
  if (is.null(expect[[b]])) {
    df <- recipe_canonical(long)
    s <- recipe_summary(df); s$sha256 <- recipe_hash(df)
    message(tab, " (not yet pinned): ", paste(names(s), unlist(s), sep = " = ", collapse = ", "))
    utils::write.csv(df, paste0(tab, ".csv"), row.names = FALSE, na = "")
  } else recipe_output(long, tab, expect[[b]])
}
