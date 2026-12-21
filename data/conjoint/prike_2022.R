##Choice between two hypothetical countries to migrate to, paired conjoint with UK and US Prolific samples, from
##Prike, T., Higham, P., Bijak, J., Czaika, M., & Modirrousta-Galian, A. (2022). Conjoint Analysis of Migration Drivers [Data set].
##OSF. https://doi.org/10.17605/osf.io/ayjcq (node licence CC BY 4.0, set by the depositor on 2026-10-22 in reply to IRW's request).
##Files read: Conjoint_Prolific_UK_Data.csv (osf.io/mzxyc) and Conjoint_Prolific_US_Data.csv (osf.io/fybrc): Qualtrics exports with two
##header rows, the second holding the question text. No codebook, questionnaire file or article is in the deposit.
##Usage: Rscript prike_2022.R <dir holding the two .csv files> <output dir>
##
##One table: both samples saw the same English instrument and levels on the same day (13 Dec 2021). cov_country = GB or US.
##Design: 8 tasks ("Scenario k of 8"), Country A / Country B, ten attributes with levels Low / Medium / High. Qualtrics embedded data
##hold what was displayed: attributes<t> (attribute names in the order listed in task t), traits<t>a and traits<t>b (the levels of A and
##B in that order). Attribute order was drawn for every task: attrpos_<name>. task = scenario number, profile 1 = Country A.
##The two practice pairs (example, example2) are left out. No source documents the randomization; level shares are near 1/3.
##Outcomes (wording verbatim):
##  choice: "Assuming you have to migrate, which country would you prefer to migrate to?"; no opt-out. Every task is answered.
##  rating: "Please rate how you much you would like to migrate to each country using a scale of 0 to 100. The higher the number
##    (closer to 100), the more you would like to migrate to that country ..."
##Covariates: cov_age, cov_children, cov_education, cov_employment, cov_income (answer text), cov_migration_intention ("Have you ever
##  seriously considered and/or made plans to migrate to a new country?"), cov_migrated_before, cov_importance_<attribute> (Q70, 0-100
##  importance of each attribute, asked after the tasks), cov_home_<attribute> (Q74-Q83, the respondent's own country rated
##  Low/Medium/High), cov_condition_code (Condition, 1 or 2: an undocumented between-person arm), cov_duration_sec (whole survey).
##Dropped: ResponseId, dates, empty recipient fields, consent, page timers, random seeds, the free-text debriefing comment.
##500 respondents per sample, all with complete surveys (Finished = TRUE): anyone who left early is not in the deposit.
library(data.table)
a <- commandArgs(TRUE); raw <- a[1]; out <- a[2]
nm <- c("Level of Employment" = "employment", "Income Equality and Standard of Living" = "income_equality",
        "Climate and Safety from Extreme Weather Events" = "climate", "Education and Training Opportunities" = "education",
        "Public Infrastructure and Services" = "infrastructure", "Openness of Migration Policies" = "migration_policy",
        "Security, Safety, and Political Stability" = "security", "Migrants from Your Country Already Present" = "migrants_present",
        "Cultural and Language Links" = "cultural_links", "Wage Level" = "wage")
q70 <- paste0("Q70_", c(1, 4:12)); q74 <- paste0("Q", 74:83)
read1 <- function(cc) {
  f <- file.path(raw, sprintf("Conjoint_Prolific_%s_Data.csv", cc))
  h <- fread(f, nrows = 0, encoding = "UTF-8"); x <- as.data.table(read.csv(f, header = TRUE, check.names = FALSE, colClasses = "character", fileEncoding = "UTF-8-BOM"))
  q <- unlist(x[1]); x <- x[-(1:2)]
  stopifnot(nrow(x) == 500L, sub(".* - ", "", gsub("\n", " ", q[q70])) == names(nm), q[q74] == names(nm), all(x$Finished == "TRUE"))
  x[, cov_country := c(UK = "GB", US = "US")[cc]]; x
}
x <- rbind(read1("UK"), read1("US")); x[, id := .I]
split1 <- function(v) { m <- do.call(rbind, strsplit(v, "|", fixed = TRUE)); stopifnot(ncol(m) == 10L); m }
o <- rbindlist(lapply(1:8, function(t) {
  A <- split1(x[[paste0("attributes", t)]]); stopifnot(apply(A, 1, setequal, names(nm)))
  rbindlist(lapply(1:2, function(p) {
    L <- split1(x[[paste0("traits", t, c("a", "b")[p])]]); stopifnot(L %in% c("Low", "Medium", "High"))
    ch <- x[[paste0("profile", t)]]; stopifnot(ch %in% c("Country A", "Country B"))
    r <- data.table(id = x$id, task = t, profile = p, choice = as.integer(ch == c("Country A", "Country B")[p]),
                    rating = as.numeric(x[[paste0("rate", t, "_", p)]]))
    at <- lapply(names(nm), function(k) max.col(A == k))
    for (k in seq_along(nm)) set(r, j = paste0("attr_", nm[k]), value = L[cbind(seq_len(nrow(L)), at[[k]])])
    for (k in seq_along(nm)) set(r, j = paste0("attrpos_", nm[k]), value = at[[k]])
    r
  }))
}))
t0 <- function(v) { v <- trimws(v); ifelse(v == "", NA, v) }
cv <- x[, .(id, cov_country, cov_age = as.integer(Age), cov_children = t0(Children), cov_education = t0(Education), cov_employment = t0(Employment),
            cov_income = t0(Income), cov_migration_intention = t0(MigIntentions), cov_migrated_before = t0(MigActual),
            cov_condition_code = as.integer(Condition), cov_duration_sec = as.integer(`Duration (in seconds)`))]
for (k in seq_along(nm)) set(cv, j = paste0("cov_importance_", nm[k]), value = as.numeric(x[[q70[k]]]))
for (k in seq_along(nm)) set(cv, j = paste0("cov_home_", nm[k]), value = t0(x[[q74[k]]]))
o <- merge(o, cv, by = "id"); setorder(o, id, task, profile)
stopifnot(nrow(o) == 16000L, o[, sum(choice), .(id, task)][, all(V1 == 1L)], o$rating >= 0, o$rating <= 100)
fwrite(o, file.path(out, "prike_2022_migration_drivers.csv"))
cat("prike_2022_migration_drivers", nrow(o), uniqueN(o$id), "\n")
