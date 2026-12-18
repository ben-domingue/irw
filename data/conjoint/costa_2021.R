##Three legislator-evaluation experiments fielded to US adults, from
##Costa, M. (2021). Ideology, not affect: What Americans want from political representation.
##American Journal of Political Science, 65(2), 342-358. https://doi.org/10.1111/ajps.12571
##Replication data: Costa, Harvard Dataverse doi:10.7910/DVN/RJKIUP, version 1.1.
##LICENCE: the deposit carries custom terms of use ("made available with limited information on how it can be
##used"), no open licence; no restricted files (Dataverse API, 2026-12-15). Included by written permission:
##Mia Costa, 2026-12-15 ("Yes, go ahead"), in reply to a request to reformat and publish the data with citation,
##CC BY 4.0 (the default offered; no other terms asked). Original License = Permission via Email, Derived
##License = CC BY 4.0. Thread: licenseinfo/emails/costa_ideology_not_affect_2026-12-15.txt;
##processing_notes/outreach/outreach_log.csv.
##Files read: study1_data.csv, study2_data.dta and study3_data.csv (Dataverse "original format"), and as TEXT only
##costa_codebook.pdf, readme.txt and the three study*_analysis.R files. No deposited code is run. The article and
##its supporting information are not public and were not read, so the sample, fielding dates and the study 3
##vignette wording are not known here beyond what the deposit says.
##Usage: Rscript costa_2021.R <dir holding the three data files> <output dir>
##
##No sample exclusions are applied (data/conjoint/README.md, "Keep every respondent"): the authors' figure 2 and
##figure 6 subsets by party are reproducible from the covariates kept.
##
## ---- costa_2021_representation_choice (study 1) ----
##Paired conjoint, Qualtrics, built with Strezhnev et al.'s Conjoint Survey Design Tool (codebook p.1): six tasks,
##two profiles ("member of Congress") each, forced choice. Levels are the deposit's own displayed text
##(F-<task>-<profile>-<attribute> columns). Attribute order: the F-<task>-<attribute> name columns hold the same
##order (Sex, Party, Race/ethnicity, Latest Tweet, Constituent Relations) on every row and task (checked), so the
##order was fixed. Latest Tweet: the codebook says the out-party word in "[Democrats/Republicans] are CORRUPT and
##IMMORAL..." follows the profile's Party (a Democrat's tweet names Republicans); the deposit's text confirms it, so
##that level is nested in Party (restrictions = yes).
##OUTCOME choice: Q22, Q71, Q74, Q77, Q80, Q83 in that order are tasks 1-6. The question text, from the export's
##second header row: "If you had to choose, which member of Congress would you prefer to have as your
##representative?" 1 = profile 1, 2 = profile 2. The codebook labels both Q22 and Q71 "task 1" and stops at task 5;
##the authors' read.qualtrics() call (study1_analysis.R) passes the six in this order as tasks 1-6, and is used.
##Every remaining respondent answered all six tasks.
##Dropped: 4 respondents whose attribute cells are all blank (the levels were not saved; their choices are
##recorded), so 1,505 -> 1,501.
##COVARIATES. pid and ideo keep their codes (cov_party_id_code, cov_ideology_code): the codebook maps pid 1 =
##Strong Democrat ... 7 = Strong Republican, 8 = Not sure, and ideo 1 = Very liberal ... 5 = Very conservative,
##6 = Not sure (2 and 1 blank, NA), but the authors' code reads pid 1-3 as Republican and 5-7 as Democrat, and the data agree with the
##code (support for Medicare for all is 91% at pid 5-7 and 55% at 1-3; at ideo 5 it is 128 of 132). The sources
##disagree, so no labels are attached. The five policy items (1 = Support, 2 = Oppose in the codebook) are mapped
##to text; their direction is consistent with the authors' code (medicare) and with the data by party.
##
## ---- costa_2021_representation_cces (study 2) ----
##Dartmouth team module of the 2018 Cooperative Congressional Election Study (CCES), YouGov; caseid is the CCES
##case id (the CC0 module data, doi:10.7910/DVN/VLVMFW, hold the same 1,000 respondents with identical DAR326
##values; checked 2026-12-15, not read by this script). Three single-profile tasks (pages DAR326a, b, c), each a
##hypothetical member of Congress shown as a table, rated on approval. Display and randomization from the module's
##public questionnaire (CCES18_DAR_pre.txt in that deposit, read as text):
##* Party is NOT randomized per profile: it is $pid7text, the respondent's own party when CCES pid7 is 1-3 or
##  5-7, and a random draw (pidrand) for independents and "not sure"; the deposit's DAR326*_party agrees (checked:
##  constant within respondent, co-partisan for every partisan). So attr_party is the same on all three profiles.
##* Gender, race, tweet, constituent relations, assault-rifle vote and tax vote are each the first element of a
##  random_shuffle() of their codes, per profile: equal probabilities (level_weights = uniform).
##* Latest tweet is displayed from tweetarray with party = "Democrats"/"Republicans" and party_opp the other,
##  following the displayed Party; the displayed strings are rebuilt here from that code, including its curly
##  quotes and the missing space in "today's <party>.They" (tweet 2; the codebook label has the space).
##* The rifle and tax rows display "Voted <u>for</u> ..." with the word underlined; stored without markup.
##* The row labels shown: Gender, Party, Race/ethnicity, Latest tweet, Constituent relations, Ban assault
##  rifles, Increase income tax rate for high income people by 3 percent. Row order fixed.
##OUTCOME rating: "Based on the information provided, would you approve or disapprove of the job this person is
##doing in Congress?" 1 = Approve strongly ... 5 = Disapprove strongly, as stored; the option order was reversed for
##a random half of respondents (order=reverse($agree_ord)), which does not change the codes.
##Unanswered ratings (7, 93 and 37 respondents on tasks 1-3) are kept with rating NA: every respondent finished
##the CCES pre-election questionnaire (endtime present for all 1,000 in the module data), so each task was shown.
##COVARIATES: cov_party_id7 (pid7 value labels; "Not sure" kept as text, 4 missing are NA), cov_gender (gender),
##cov_ban_assault_rifles (CC18_320c, For/Against), cov_primary_vote_2018 (CC18_318a value labels, verbatim,
##including the questionnaire's $Primary_Date_Formatted / $inputstate placeholders). Dropped: probsupport, the
##authors' predicted probability of supporting higher taxes on high incomes (a model output, not an answer).
##The CCES team weights (teamweight) are in the module deposit, not in this one; no weight is kept.
##
## ---- costa_2021_representation_vignette (study 3) ----
##Single-vignette experiment, Qualtrics: one hypothetical member of Congress, one approval rating per respondent
##(3,030). Eight conditions (Dem_/Repub_ x both/quote/issue/neither; exactly one set per respondent, checked) give
##the legislator's party and whether the vignette carried a quote, an issue priority, both or neither. Quote text:
##Dem_quote_text or Repub_quote_text by party (each "We should do everything it takes to make sure <party> win /
##<other party> lose the next election."); shown only in the both/quote conditions. Issue: `issue`, shown only in
##the both/issue conditions (codebook: "only shown in the vignette to two-thirds of respondents"); it is always the
##respondent's own first- or third-ranked issue (ranking1 / ranking3, kept as covariates, so the authors'
##top/3rd split is recoverable; 38 respondents gave the same issue both ranks). The vignette's surrounding text is
##not in the deposit: attr_party, attr_quote and attr_issue_priority hold the inserted components, with
##"(not shown)" where the condition left the quote or issue out.
##Condition shares are unequal (both 44%, quote 22%, issue 22%, neither 12%); no source gives the probabilities.
##OUTCOME rating: the deposit holds approval as text in two columns (Republican and Democrat conditions, both named
##"approval"); combined and coded 1 = Approve strongly ... 5 = Disapprove strongly, the codebook's order and study
##2's coding. The question wording is not in the deposit ("Approval of legislator", codebook);
##the author supplied it by email 2026-12-16 (design_outcomes.csv). All answered.
##COVARIATES: cov_party_id7, cov_ideology, cov_gender (Prefer not to say -> NA), cov_age_group, cov_race,
##cov_issue_rank1, cov_issue_rank3, as answer text; blank -> NA. "Not sure" stays as text.
##
##Respondent ids are re-keyed 1..n in file order in every table (Qualtrics ResponseIDs; CCES case ids).
library(haven); library(data.table)
a <- commandArgs(TRUE); raw <- a[1]; out <- a[2]

finish <- function(d, name, n_id) {
  stopifnot(!anyNA(d[, grep("^attr_", names(d)), with = FALSE]),
            !any(d[, unlist(.SD), .SDcols = patterns("^attr_")] == ""))
  stopifnot(d[, uniqueN(id)] == n_id, !anyDuplicated(d[, .(id, task, profile)]))
  setcolorder(d, c("id", "task", "profile"))
  setorder(d, id, task, profile)
  fwrite(d, file.path(out, paste0(name, ".csv")))
}

## ---- study 1
x <- fread(file.path(raw, "study1_data.csv"), colClasses = "character", encoding = "UTF-8")
stopifnot(nrow(x) == 1506L, x$V1[1] == "ResponseID")
qtext <- unique(unlist(x[1, c("Q22", "Q71", "Q74", "Q77", "Q80", "Q83")]))
stopifnot(qtext == "If you had to choose, which member of Congress would you prefer to have as your representative?")
x <- x[-1]
stopifnot(nrow(x) == 1505L, !anyDuplicated(x$V1))
anames <- c("Sex", "Party", "Race/ethnicity", "Latest Tweet", "Constituent Relations")
acols <- c("attr_sex", "attr_party", "attr_race_ethnicity", "attr_latest_tweet", "attr_constituent_relations")
lvl <- grep("^F-[1-6]-[12]-[1-5]$", names(x), value = TRUE)
blank <- x[, rowSums(.SD == "") == length(lvl), .SDcols = lvl]
stopifnot(sum(blank) == 4L, x[!blank, all(unlist(.SD) != ""), .SDcols = lvl])
x <- x[!blank]
for (t in 1:6) for (k in 1:5) stopifnot(all(x[[sprintf("F-%d-%d", t, k)]] == anames[k]))
x[, id := .I]
q <- c("Q22", "Q71", "Q74", "Q77", "Q80", "Q83")
s1 <- rbindlist(lapply(1:6, function(t) rbindlist(lapply(1:2, function(p) {
  r <- data.table(id = x$id, task = t, profile = p, choice = as.integer(x[[q[t]]] == as.character(p)))
  stopifnot(all(x[[q[t]]] %in% c("1", "2")))
  for (k in 1:5) set(r, j = acols[k], value = x[[sprintf("F-%d-%d-%d", t, p, k)]])
  r
}))))
## the out-party tweet names the other party
neg <- grepl("are CORRUPT and IMMORAL", s1$attr_latest_tweet)
stopifnot(all(startsWith(s1$attr_latest_tweet[neg & s1$attr_party == "Democrat"], "Republicans")),
          all(startsWith(s1$attr_latest_tweet[neg & s1$attr_party == "Republican"], "Democrats")))
supp <- function(v) { stopifnot(all(v %in% c("1", "2"))); c("Support", "Oppose")[as.integer(v)] }
cv <- x[, .(id,
            cov_party_id_code = as.integer(pid), cov_ideology_code = as.integer(ideo),
            cov_ban_assault_rifles = supp(guns), cov_border_security_spending = supp(imm1),
            cov_imprison_reentering_deportees = supp(imm2), cov_medicare_for_all = supp(medicare),
            cov_corporate_tax_cut = supp(tax))]
stopifnot(all(cv$cov_party_id_code %in% c(1:8, NA)), all(cv$cov_ideology_code %in% c(1:6, NA)),
          sum(is.na(cv$cov_party_id_code)) == 2L, sum(is.na(cv$cov_ideology_code)) == 1L)
s1 <- merge(s1, cv, by = "id")
stopifnot(s1[, sum(choice), .(id, task)][, all(V1 == 1L)])
finish(s1, "costa_2021_representation_choice", 1501L)

## ---- study 2
y <- as.data.table(read_dta(file.path(raw, "study2_data.dta")))
stopifnot(nrow(y) == 1000L, !anyDuplicated(y$caseid))
lab <- function(v) { l <- attr(v, "labels"); n <- names(l)[match(as.numeric(v), l)]
  stopifnot(all(is.na(v) | !is.na(n))); n }
y[, id := .I]
stopifnot(y[, all(DAR326a_party == DAR326b_party & DAR326a_party == DAR326c_party)],
          y[pid7 %in% 1:3, all(DAR326a_party == 1)], y[pid7 %in% 5:7, all(DAR326a_party == 2)])
tweet <- function(code, party) {
  p <- c("Democrats", "Republicans")[party]; o <- c("Republicans", "Democrats")[party]
  out <- character(length(code))
  out[code == 1] <- paste0("“", o[code == 1], " are not good for this country. Shameful.”")
  out[code == 2] <- paste0("“I am disgusted at today’s ", o[code == 2], ".They are dishonest, dangerous, and bad for America.”")
  out[code == 3] <- paste0("“Listening to ", o[code == 3], " makes me so angry and fearful for this country. What a disgrace.”")
  out[code == 4] <- paste0("“We ", p[code == 4], " are working hard to solve the nation’s problems.”")
  out[code == 5] <- paste0("“Show your support for ", p[code == 5], " in Congress and follow us on Twitter!”")
  out[code == 6] <- paste0("“Proud of all the good work being done by my fellow ", p[code == 6], ".”")
  stopifnot(all(code %in% 1:6)); out
}
s2 <- rbindlist(lapply(1:3, function(t) {
  k <- c("a", "b", "c")[t]; g <- function(s) y[[paste0("DAR326", k, s)]]
  for (s in c("_gender", "_party", "_race", "_tweet", "_constit", "_rifles", "_tax")) stopifnot(all(as.numeric(g(s)) %in% 1:6))
  r <- data.table(id = y$id, task = t, profile = 1L,
                  rating = as.integer(zap_labels(g(""))),
                  attr_gender = lab(g("_gender")), attr_party = lab(g("_party")),
                  attr_race_ethnicity = lab(g("_race")),
                  attr_latest_tweet = tweet(as.numeric(g("_tweet")), as.numeric(g("_party"))),
                  attr_constituent_relations = lab(g("_constit")),
                  attr_ban_assault_rifles = lab(g("_rifles")),
                  attr_increase_tax_high_income = lab(g("_tax")))
  stopifnot(all(r$rating %in% c(1:5, NA)))
  r
}))
stopifnot(s2[, sum(is.na(rating)), task]$V1 == c(7L, 93L, 37L))
cv2 <- y[, .(id, cov_party_id7 = lab(pid7),
             cov_gender = c("male", "female")[as.integer(zap_labels(gender))],
             cov_ban_assault_rifles = lab(CC18_320c),
             cov_primary_vote_2018 = lab(CC18_318a))]
stopifnot(!anyNA(cv2$cov_gender), sum(is.na(cv2$cov_party_id7)) == 4L)
s2 <- merge(s2, cv2, by = "id")
finish(s2, "costa_2021_representation_cces", 1000L)

## ---- study 3
z <- fread(file.path(raw, "study3_data.csv"), colClasses = "character", encoding = "UTF-8")
stopifnot(nrow(z) == 3030L, !anyDuplicated(z$V1), sum(names(z) == "approval") == 2L)
setnames(z, which(names(z) == "approval"), c("approval_r", "approval_d"))
for (v in names(z)) set(z, i = which(z[[v]] == ""), j = v, value = NA_character_)
cond <- c("Repub_both", "Repub_quote", "Repub_issue", "Repub_neither", "Dem_both", "Dem_quote", "Dem_issue", "Dem_neither")
m <- as.matrix(z[, ..cond]); stopifnot(all(m %in% c("1", NA)), all(rowSums(!is.na(m)) == 1L))
cnd <- cond[max.col(!is.na(m))]
party <- ifelse(startsWith(cnd, "Dem"), "Democrat", "Republican")
showq <- grepl("_(both|quote)$", cnd); showi <- grepl("_(both|issue)$", cnd)
stopifnot(all(is.na(z$approval_r) == (party == "Democrat")), all(is.na(z$approval_d) == (party == "Republican")),
          all(z$issue == z$ranking1 | z$issue == z$ranking3))
appr <- c("Approve strongly", "Approve somewhat", "Neither approve nor disapprove", "Disapprove somewhat", "Disapprove strongly")
ap <- fifelse(party == "Democrat", z$approval_d, z$approval_r); stopifnot(all(ap %in% appr))
qt <- fifelse(party == "Democrat", z$Dem_quote_text, z$Repub_quote_text)
stopifnot(all(grepl("^We should do everything it takes to make sure (Democrats|Republicans) (win|lose) the next election\\.$", qt)))
gen <- c(Female = "female", Male = "male", Other = "other", "Prefer not to say" = NA)
stopifnot(all(is.na(z$gender) | z$gender %in% names(gen)))
s3 <- data.table(id = seq_len(nrow(z)), task = 1L, profile = 1L, rating = match(ap, appr),
                 attr_party = party,
                 attr_quote = fifelse(showq, qt, "(not shown)"),
                 attr_issue_priority = fifelse(showi, z$issue, "(not shown)"),
                 cov_party_id7 = z$pid, cov_ideology = z$ideo,
                 cov_gender = unname(gen[z$gender]), cov_age_group = z$age, cov_race = z$race,
                 cov_issue_rank1 = z$ranking1, cov_issue_rank3 = z$ranking3)
finish(s3, "costa_2021_representation_vignette", 3030L)
