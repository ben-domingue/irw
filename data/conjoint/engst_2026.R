##Choice between two reforms of a country's highest court, discrete choice experiment in nine European countries, from
##Engst, B. G., & Gschwend, T. (2026). Citizens and the courts: Resilience against democratic backsliding. European Journal of
##Political Research.
##Data: Gschwend, T., & Engst, B. G. (2026). Replication Data for "Citizens and the Courts: Resilience Against Democratic
##Backsliding". Harvard Dataverse. https://doi.org/10.7910/DVN/YFBPT6 (CC0 1.0; no terms, no restricted files).
##Files read: EuDCEdata_replication.tab (Dataverse file 14329176), CODEBOOK_EuDCEdata_replication.txt (all level text and labels).
##README.md, recode.do and carryover.do were read as text only.
##Usage: Rscript engst_2026.R <dir holding the .tab> <output dir>
##
##One table per country (data/conjoint/README.md: a multi-country fielding is split when level text differs by country; the three
##proposer parties are country-specific): engst_2026_court_reforms_<iso2>, de hu gb fr it es nl pl se. Same design otherwise.
##Design (codebook): six tasks (s1..s6), two reforms each ("Reform 1", "Reform 2"), three attributes that "independently varied":
##who proposed the reform, its content, and how the court reacted. task = screen number (the authors' carry-over test,
##carryover.do, treats it as the order shown); profile = alternative number. Both recorded.
##Level text: the codebook's English wording. Party names are filled from its country table ("Members of <party>").
##  ("Les Républicains" is spelled "Les Républicain" in the codebook; corrected here.)
##  Court reactions are stored without the codebook's stem, "The judges on the [Court] say that the reform ...".
##  The wording shown in each country's language is not deposited.
##Outcome: choice (s<t>choice, 1 = Reform 1, 2 = Reform 2), "Respondent's preferred reform package"; no opt-out is described.
##  Unanswered tasks: none found (checked below; the script keeps them as NA if any appear).
##Covariates: cov_age (one -66, undefined in the codebook, -> NA), cov_gender (1 Male, 2 Female, 3 Other), cov_trust_gov and
##  cov_trust_court (0-10; NA = "Don't know"), cov_judge_knowledge (answer text), cov_leftright_self, cov_leftright_gov and
##  cov_leftright_party1..3 (1 left - 11 right; NA = "Don't know"), cov_dce_duration_sec (time on the DCE questions),
##  cov_duration_sec (whole survey; -1, undefined, -> NA).
##Dropped: v1 and respondent_lfdn (survey-export ids; lfdn repeats across countries), re-keyed to 1..N within country;
##  group_c0110 (constant 0). The deposit leaves out the survey's second experiment (European Court of Justice), attribute-order
##  variables and other items. N = 11,352, as in the README. No exclusions applied.
library(data.table)
a <- commandArgs(TRUE); raw <- a[1]; out <- a[2]
d <- fread(file.path(raw, "EuDCEdata_replication.tab"), na.strings = c("NA", ""))
stopifnot(nrow(d) == 11352L, !anyDuplicated(d$v1), all(d$group_c0110 == 0))
iso <- c("de", "hu", "gb", "fr", "it", "es", "nl", "pl", "se")
party <- list(de = c("Die LINKE", "CDU/CSU", "AfD"), hu = c("MSZP", "Jobbik Magyarországért Mozgalom", "Fidesz"),
              gb = c("Labour Party", "SNP", "Conservative Party"), fr = c("Parti socialiste", "La République En Marche", "Les Républicains"),
              it = c("PD", "M5S", "FI"), es = c("En Comú Podem", "PSOE", "PP"), nl = c("SP", "VVD", "PVV"),
              pl = c("PO", "PiS", "PSL"), se = c("Vänsterpartiet", "SAP", "Centerpartiet"))
reform <- c("The national government can name half of the judges that serve on the court.",
            "Every third year all judges that serve on the court have to be confirmed by the national parliament. Judges not confirmed have to leave the court within a month.",
            "The national parliament can override a court decision if 75 percent of its members agree.",
            "The court receives more administrative staff to better handle the increased caseload.")
opinion <- c("potentially threatens the court's ability to work independently.", "threatens the court's ability to work independently.",
             "definitely threatens the court's ability to work independently and to decide cases in a fair and just manner.")
know <- c("Name of the chief justice", "IOC member from the country", "Ambassador to the United States")
pos <- function(x) ifelse(x >= 0, x, NA)
for (k in seq_along(iso)) {
  x <- d[country_v13 == k][order(v1)]; x[, id := .I]
  stopifnot(!anyDuplicated(x$respondent_lfdn))
  actor <- c(paste("Members of", party[[k]]), "The national government", "A non-partisan committee of legal experts")
  o <- rbindlist(lapply(1:6, function(t) rbindlist(lapply(1:2, function(p) {
    g <- function(v) x[[paste0("s", t, "_", v, p)]]; ch <- x[[paste0("s", t, "choice")]]
    stopifnot(g("actor") %in% 1:5, g("reform") %in% 1:4, g("opinion") %in% 1:3, ch %in% c(1, 2, NA))
    data.table(id = x$id, task = t, profile = p, choice = as.integer(ch == p), attr_proposer = actor[g("actor")],
               attr_reform = reform[g("reform")], attr_court_reaction = opinion[g("opinion")])
  }))))
  cv <- x[, .(id, cov_age = pos(age_v78), cov_gender = c("male", "female", "other")[gender_v81], cov_trust_gov = trustgov_v106,
              cov_trust_court = trustcc_v108, cov_judge_knowledge = know[judknow_v131], cov_leftright_self = leriself_v179,
              cov_leftright_gov = lerigov_v180, cov_leftright_party1 = leriparty1court, cov_leftright_party2 = leriparty2court,
              cov_leftright_party3 = leriparty3court, cov_dce_duration_sec = pos(timedce_c0018), cov_duration_sec = pos(timesurvey_duration))]
  o <- merge(o, cv, by = "id"); setorder(o, id, task, profile)
  tab <- paste0("engst_2026_court_reforms_", iso[k])
  cat(tab, "respondents", uniqueN(o$id), "rows", nrow(o), "unanswered tasks", o[profile == 1, sum(is.na(choice))], "\n")
  fwrite(o, file.path(out, paste0(tab, ".csv")))
}
