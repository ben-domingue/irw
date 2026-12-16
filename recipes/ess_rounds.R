# IRW recipe: ess_r1_11_pvq21, ess_r1_11_social_trust, ess_r1_11_political_trust,
#             ess_r1_11_cesd8
#
# Source:  European Social Survey, Rounds 1-11 integrated files (ESS ERIC),
#          editions: ESS1 6.7, ESS2 3.6, ESS3 3.7, ESS4 4.6, ESS5 3.6, ESS6 2.7,
#          ESS7 2.3, ESS8 2.3, ESS9 3.3, ESS10 3.3 (and ESS10 self-completion
#          3.2), ESS11 4.3. Cite each round
#          used, e.g. "ESS ERIC (2025). ESS11 - integrated file, edition 4.3
#          [Data set]. Sikt. https://doi.org/10.21338/ess11e04_3"; the DOIs
#          for all rounds are in the codebook that comes with the download.
#          Tables built here are "Adapted from ESS Rounds 1-11".
# Why a recipe: data CC BY-NC-SA 4.0, but ESS ERIC asks that datasets be
#          linked, not posted elsewhere.
# Raw file: log in at https://ess.sikt.no (free) and download all rounds at
#          once as SPSS (the portal gives Datafile-subset.zip, 160 MB; 1.7 GB
#          unzipped). Put the zip in raw/ess/. Files the portal builds on
#          request are not byte-identical from one download to the next, so
#          the recipe checks each round's edition inside the file instead of
#          the zip's hash; the output fingerprints are the real check.
# Output:  four tables pooling every round that asked the battery. ESS rounds
#          are fresh cross-sections, so id = round_country_idno.
#          Covariates: cov_round, cov_country, cov_gender (1 male, 2 female),
#          cov_age. Every ESS missing code is NA; a respondent with no answer
#          to any item of a battery is not in that table.
#   pvq21          Rounds 1-11. Round 11 reworded the items in gender-neutral
#                  form and renamed them with an "a" suffix (ipcrtiva ...); the
#                  two versions keep their own item names. 1 = very much like
#                  me ... 6 = not like me at all.
#   social_trust   ppltrst, pplfair, pplhlp, all rounds, 0-10
#   political_trust 7 institutions, all rounds, 0-10
#   cesd8          Rounds 3, 6, 7 and 11, 1-4
# Check:   the Round 11 rows reproduce ess11_* (ess.R), built from the
#          separately downloaded ESS11 file, exactly.

source("irw_recipe_helpers.R")

editions <- c(`1` = "6.7", `2` = "3.6", `3` = "3.7", `4` = "4.6", `5` = "3.6",
              `6` = "2.7", `7` = "2.3", `8` = "2.3", `9` = "3.3", `10` = "3.2/3.3",
              `11` = "4.3")   # Round 10: main file 3.3, self-completion file 3.2

raw_dir <- "raw/ess"
cand <- list.files(raw_dir, pattern = "^Datafile-subset.*\\.(zip|sav)$", full.names = TRUE)
if (!length(cand))
  stop("Put the all-rounds download (Datafile-subset.zip) in ", raw_dir, "/.\n",
       "Get it at https://ess.sikt.no (free login).", call. = FALSE)
raw <- cand[1]
if (grepl("\\.zip$", raw)) {
  tmp <- tempfile()
  utils::unzip(raw, files = "Datafile-subset.sav", exdir = tmp)
  raw <- file.path(tmp, "Datafile-subset.sav")
}

pvq <- c("ipcrtiv", "imprich", "ipeqopt", "ipshabt", "impsafe", "impdiff", "ipfrule",
         "ipudrst", "ipmodst", "ipgdtim", "impfree", "iphlppl", "ipsuces", "ipstrgv",
         "ipadvnt", "ipbhprp", "iprspot", "iplylfr", "impenv", "imptrad", "impfun")
batteries <- list(
  pvq21 = list(valid = 1:6, items = c(pvq, paste0(pvq, "a"))),
  social_trust = list(valid = 0:10, items = c("ppltrst", "pplfair", "pplhlp")),
  political_trust = list(valid = 0:10, items = c(
    "trstprl", "trstlgl", "trstplc", "trstplt", "trstprt", "trstep", "trstun")),
  cesd8 = list(valid = 1:4, items = c(
    "fltdpr", "flteeff", "slprl", "wrhpp", "fltlnl", "enjlf", "fltsd", "cldgng"))
)
covs <- c("essround", "edition", "cntry", "idno", "gndr", "agea")
d <- haven::read_sav(raw, user_na = TRUE, col_select = tidyselect::any_of(
  c(covs, unlist(lapply(batteries, `[[`, "items")))))
d[] <- lapply(d, function(v) haven::zap_labels(haven::zap_missing(v)))

# Edition check, in place of a file hash.
got <- tapply(as.character(d$edition), d$essround, function(e) paste(sort(unique(e)), collapse = "/"))
bad <- names(editions)[editions != got[names(editions)] | is.na(got[names(editions)])]
if (length(bad))
  warning("Round(s) ", paste(bad, collapse = ", "), " differ from the editions IRW built from: ",
          paste0("R", bad, " ", got[bad], " (expected ", editions[bad], ")", collapse = "; "),
          ". The output will not match.", call. = FALSE) else
  message("All 11 rounds are the editions IRW built from.")

round <- as.numeric(d$essround)
gender <- as.numeric(d$gndr); gender[!gender %in% c(1, 2)] <- NA
age <- as.numeric(d$agea);    age[age > 120] <- NA          # 999 = not available
id <- paste(round, d$cntry, d$idno, sep = "_")

# Verified 2026-12-16: per-round counts match the file (e.g. ipcrtiv R1
# 37,548 ... R10 37,117; fltdpr R3 42,474, R6 54,294, R7 39,975, R11 49,834),
# and the Round 11 rows equal ess11_* from ess.R exactly.
expect <- list(
  pvq21 = list(rows = 10609221, ids = 505201, items = 42, resp_sum = 28937214, resp_na = 97806,
    sha256 = "c4d39fab0ceeef508fa88e5e054d4ddb2ad93ab441bd1ce763981882ee2f03a7"),
  social_trust = list(rows = 1619997, ids = 539999, items = 3, resp_sum = 8258198, resp_na = 7895,
    sha256 = "1d942fe84082ee2e57ab74462e7230717194acb1eb2ff539c883411055ca7d3e"),
  political_trust = list(rows = 3723408, ids = 537931, items = 7, resp_sum = 16359387, resp_na = 147820,
    sha256 = "441734d5297ceb3f9f67ce3583658b296c5786ca79327e002e1dc2ea93ab3d20"),
  cesd8 = list(rows = 1500792, ids = 187599, items = 8, resp_sum = 2868187, resp_na = 11617,
    sha256 = "2b4293221ac2c685c990f754d2afd23cbf7aa57134b1cabfa64a6177edd44256")
)

for (b in names(batteries)) {
  items <- intersect(batteries[[b]]$items, names(d))
  w <- as.matrix(as.data.frame(lapply(d[items], as.numeric)))
  w[!w %in% batteries[[b]]$valid] <- NA
  keep <- rowSums(!is.na(w)) > 0
  # Only the items the respondent's round asked: drop cells for items absent
  # from that round (all-NA in the round), keep item non-response as NA.
  asked <- apply(!is.na(w), 2, function(x) tapply(x, round, any))
  long <- data.frame(id          = rep(id[keep], each = length(items)),
                     item        = rep(items, times = sum(keep)),
                     resp        = as.vector(t(w[keep, , drop = FALSE])),
                     cov_round   = rep(round[keep], each = length(items)),
                     cov_country = rep(as.character(d$cntry)[keep], each = length(items)),
                     cov_gender  = rep(gender[keep], each = length(items)),
                     cov_age     = rep(age[keep], each = length(items)))
  long <- long[asked[cbind(as.character(long$cov_round), long$item)], ]
  recipe_output(long, paste0("ess_r1_11_", b), expect[[b]])
}
