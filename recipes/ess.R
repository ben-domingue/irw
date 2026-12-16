# IRW recipe: ess11_pvq21, ess11_social_trust, ess11_political_trust, ess11_cesd8
#
# Source:  European Social Survey European Research Infrastructure (ESS ERIC)
#          (2026). ESS11 - integrated file, edition 4.3 [Data set]. Sikt.
#          https://doi.org/10.21338/ess11e04_3
# Licence: CC BY-NC-SA 4.0 (https://europeansocialsurvey.org/node/58). ESS ERIC
#          asks that datasets not be posted on other websites but linked from
#          the ESS Data Portal, so IRW publishes this recipe instead.
#          Tables built here are "Adapted from ESS Round 11, version 4.3" and
#          stay under CC BY-NC-SA 4.0 (non-commercial, share alike).
# Raw file: log in at https://ess.sikt.no (free), find ESS11 (2023), click
#          "Main data set", download edition 4.3 (SPSS), and put
#          ESS11e04_3.zip in raw/ess/.
# Needs:   R >= 4.5 (or the digest package) and haven.
# Output:  one table per battery. id = country + ESS idno (idno is unique only
#          within a country). Covariates: cov_country, cov_gender (1 male,
#          2 female), cov_age. ESS missing codes (refusal, don't know, no
#          answer) are set to NA. Responses are kept as recorded: for PVQ-21,
#          1 = "very much like me" ... 6 = "not like me at all". Round 11
#          renamed these items with an "a" suffix (ipcrtiva ...) for its
#          gender-neutral wording; the item codes keep ESS's names. The ESS11
#          codebook flags quality issues for the United Kingdom and a filter
#          error for Estonia on these items; IRW keeps them as delivered.
#
# Written 2026-12-16 against the ESS11 e04_3 codebook (shipped in the zip).

source("irw_recipe_helpers.R")

edition <- "ESS11e04_3"
raw_dir <- "raw/ess"
raw_sha256 <- "cb5d8d53777167621ac65139d69e21b49ab004e463234319451a7c2484fcf3f7"

# --- locate the file ---------------------------------------------------------
cand <- list.files(raw_dir, pattern = paste0("^", edition, ".*\\.(zip|dta|sav)$"),
                   full.names = TRUE, ignore.case = TRUE)
if (!length(cand))
  stop("Put the ESS11 edition 4.3 download (ESS11e04_3.zip) in ", raw_dir, "/.\n",
       "Get it at https://ess.sikt.no (free login).", call. = FALSE)
raw <- cand[1]
if (nzchar(raw_sha256)) recipe_input(raw, raw_sha256) else
  message("Raw file sha256: ", recipe_sha256(raw), " (not yet pinned)")

if (grepl("\\.zip$", raw, ignore.case = TRUE)) {
  inner <- utils::unzip(raw, list = TRUE)$Name
  inner <- inner[grepl("\\.(dta|sav)$", inner, ignore.case = TRUE)][1]
  tmp <- tempfile(); utils::unzip(raw, files = inner, exdir = tmp)
  raw <- file.path(tmp, inner)
}

# --- batteries ----------------------------------------------------------------
batteries <- list(
  pvq21 = list(valid = 1:6, items = c(
    "ipcrtiva", "impricha", "ipeqopta", "ipshabta", "impsafea", "impdiffa", "ipfrulea",
    "ipudrsta", "ipmodsta", "ipgdtima", "impfreea", "iphlppla", "ipsucesa", "ipstrgva",
    "ipadvnta", "ipbhprpa", "iprspota", "iplylfra", "impenva", "imptrada", "impfuna")),
  social_trust = list(valid = 0:10, items = c("ppltrst", "pplfair", "pplhlp")),
  political_trust = list(valid = 0:10, items = c(
    "trstprl", "trstlgl", "trstplc", "trstplt", "trstprt", "trstep", "trstun")),
  cesd8 = list(valid = 1:4, items = c(
    "fltdpr", "flteeff", "slprl", "wrhpp", "fltlnl", "enjlf", "fltsd", "cldgng"))
)
covs <- c("cntry", "idno", "gndr", "agea")
want <- unique(c(covs, unlist(lapply(batteries, `[[`, "items"))))

read_any <- function(f, cols) {
  if (grepl("\\.dta$", f, ignore.case = TRUE))
    haven::read_dta(f, col_select = tidyselect::any_of(cols))
  else haven::read_sav(f, col_select = tidyselect::any_of(cols), user_na = TRUE)
}
d <- read_any(raw, want)
d[] <- lapply(d, function(v) { v <- haven::zap_missing(v); haven::zap_labels(v) })

gender <- as.numeric(d$gndr); gender[!gender %in% c(1, 2)] <- NA
age <- as.numeric(d$agea);    age[age > 120] <- NA          # 999 = not available

# Verified 2026-12-16 against the file's own frequencies (e.g. fltdpr
# 31,472 / 14,594 / 2,827 / 941; ppltrst 0-10 counts).
expect <- list(
  pvq21 = list(rows = 1041558, ids = 49598, items = 21, resp_sum = 2835942, resp_na = 8405,
    sha256 = "574c116bd57002e11e1397820f7111f72f2379146ebee56c41d4aa72c934bfe3"),
  social_trust = list(rows = 150276, ids = 50092, items = 3, resp_sum = 773803, resp_na = 572,
    sha256 = "172eed45ea9281337dec3e818e773715a33d51efc597ad5c6a1e64718a222874"),
  political_trust = list(rows = 349811, ids = 49973, items = 7, resp_sum = 1567995, resp_na = 10637,
    sha256 = "577a131283bbb56eda8a16c607fb9c98a57ead18d99ca6e41dbc26253071834b"),
  cesd8 = list(rows = 400416, ids = 50052, items = 8, resp_sum = 762672, resp_na = 2033,
    sha256 = "5a9fba6e23e07e32bf603236f989028f69528e382e52361a7fbc82c3739a9e68")
)

for (b in names(batteries)) {
  items <- intersect(batteries[[b]]$items, names(d))
  missing_items <- setdiff(batteries[[b]]$items, names(d))
  if (!length(items)) { message("ess11_", b, ": not in this round, skipped"); next }
  if (length(missing_items)) message("ess11_", b, ": not in file: ", paste(missing_items, collapse = ", "))
  w <- as.matrix(as.data.frame(lapply(d[items], as.numeric)))
  w[!w %in% batteries[[b]]$valid] <- NA                     # ESS missing codes
  keep <- rowSums(!is.na(w)) > 0
  n <- sum(keep)
  long <- data.frame(id          = rep(paste(d$cntry, d$idno, sep = "_")[keep], each = length(items)),
                     item        = rep(items, times = n),
                     resp        = as.vector(t(w[keep, , drop = FALSE])),
                     cov_country = rep(as.character(d$cntry)[keep], each = length(items)),
                     cov_gender  = rep(gender[keep], each = length(items)),
                     cov_age     = rep(age[keep], each = length(items)))
  tab <- paste0("ess11_", b)
  if (is.null(expect[[b]])) {
    df <- recipe_canonical(long)
    s <- recipe_summary(df); s$sha256 <- recipe_hash(df)
    message(tab, " (not yet pinned): ", paste(names(s), unlist(s), sep = " = ", collapse = ", "))
    utils::write.csv(df, paste0(tab, ".csv"), row.names = FALSE, na = "")
  } else recipe_output(long, tab, expect[[b]])
}
