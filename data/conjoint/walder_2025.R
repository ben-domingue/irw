##Politician behaviour and personal characteristics conjoint (paired MP profiles, one task), from
##Walder, M., Bailer, S., & Giger, N. (2025). Does it matter what you do (or only who you are)? On the effects
##of parliamentarians' behavior on vote choice. Legislative Studies Quarterly, 50(4). https://doi.org/10.1111/lsq.70044
##(open access; read: published PDF from archive-ouverte.unige.ch/unige:189160).
##Replication data: Walder, M. (2025), Harvard Dataverse doi:10.7910/DVN/J5AWOS, CC0 1.0. Built from
##VERSION 2 (released 2026-10-01; licence and file list checked through the Dataverse API 2026-12-14, no
##restricted files). Version 2 differs from version 1 only in `gender`: the authors filled 2,877 profile rows
##whose gender was NA in v1 (nearly all on the second profile; 2,757 of them in the five main countries).
##Coppock et al.'s README reports 484 changed rows; 484 is the count of filled second-profile rows in Belgium
##(their study 1) alone, so their figure appears to cover one country.
##Files read: data.RData (one data.frame `data`, loaded, never sourced), and as TEXT only
##"1. Code analyses paper (Figure 1).R", "2. Code analyses other dependent variables (Figure A1 & A2).R" and
##"9. Code replication Figure 1 with Switzerland and Germany (Figure A21).R" (the authors' level labels).
##Usage: Rscript walder_2025.R <dir holding data.RData> <output dir>
##Credit: Coppock, Blyth, Avina & Sevi, cleaning_code/walder_bailer_giger_2025_study_1_cleaning.R (pairing by
##id, profile from row order, the 88 one-row respondents); their harmonized cand_* codings are not used.
##
##Design (article section 4, Table 1, footnotes 4-5): online surveys with quotas on age, gender and education.
##Respondents saw two politician profiles once (one task) and answered three questions: which is the better
##politician, whom they would vote for, and how likely they would be to vote for each. 8 attributes whose
##values "were randomly shown" (Table 1); no restriction or level probability is stated, every pair of levels
##occurs in both tables, and attribute order is not documented. The article's Table 1 gives the English
##wording of every level; the deposit stores short English labels (`easy acceptance`, `buisness wo/man`, ...).
##Each deposit label is mapped one-to-one to its Table 1 text (LEVELS below); the authors' Figure 1 code labels
##the same factor levels in the same order ("Most projects accepted"/"Some projects accepted", "Little"/"Lot of
##time with voters", "Joined party 3 years ago"/"Party offices in last 15 years", ...), which fixes each pairing.
##Respondents saw the surveys in their national languages (not stated in the article, so display_language is
##unknown); the stored text is the article's English.
##TWO FIELDINGS -> TWO TABLES (footnote 4): a first field in Germany and Switzerland had broken randomization
##(the joint distribution of attributes is skewed: e.g. party career "Served in several party offices" on 524
##of 8,034 profiles, "Personal assistant to a politician" on 1,206); the authors then corrected the randomization and fielded
##Belgium, France, the Netherlands, Poland and the UK between June and August 2021 (the paper's main data).
##  walder_2025_mp_behaviour       Belgium, France, Netherlands, Poland (the second field; UK held, below)
##  Germany, Switzerland (the first field): HELD (irw#3547 follow-up, 2026-12-14). Beyond unequal shares, the five
##  binary attributes come in two fixed bundles (female / few projects / little voter time / ... against the opposite
##  on every one) on about 88% of profiles, and nearly every pair sets one bundle against the other, so their
##  effects cannot be separated. The authors discarded this field as well.
##Within each field every country saw the same attributes and levels, so the countries are pooled with
##cov_country (the deposit's country name). The profiles are politicians: effects may differ by country.
##UNITED KINGDOM HELD: the deposit has no party-career level for the second profile of any UK respondent
##(`career` NA on all 2,993 second rows, in v1 and v2 alike), while the first profile's is saved and balanced.
##A task with a missing level cannot be kept, so no UK task is in the table (2,993 respondents with a pair,
##plus 21 one-row respondents).
##Profiles: the deposit has no profile or position column. It stores every first profile in one block of rows
##and every second profile in a later block; profile = the order of the two rows of an id (profile_source
##inferred). Which was shown on the left is not recorded. task = 1 for every respondent.
##Outcomes (wording paraphrased from the article; the questionnaire is not deposited):
##  choice                 vote_choice: which of the two politicians the respondent would vote for (forced
##                         choice; exactly one per pair, checked)
##  choice_better          better_pol: which is the better politician (forced choice; exactly one, checked)
##  rating_vote_likelihood prob_vote: how likely the respondent would be to vote for this politician. The
##                         article says "a scale from 1 to 10"; the deposit holds 0-10 (all 11 values occur,
##                         0 on about 6% of profiles). Stored as deposited; anchors not documented.
##Dropped (README): 88 respondents with only one profile row (the other profile's levels not saved; 48 in the
##main four countries, 21 UK, 19 DE/CH); one Dutch respondent (id 15660) whose two rows have every attribute NA.
##The deposit holds only the authors' "full responses" (all three outcomes answered), so respondents who saw
##the task and did not answer are not in it. Count discrepancy: the article analyses 17,187 full responses in
##the five countries and 25,118 with DE/CH ("approximately 4000" per country); the deposit has 11,119 and
##15,155 respondents (about 2,000 per country, 3,014 in the UK). The deposit's counts of complete pairs agree
##with Coppock et al.'s studies.csv: BE 2,042, FR 2,135, NL 1,962 (1,961 here after id 15660), PL 1,918, UK 2,993.
##Covariates: cov_country (country); cov_gender_code (Vgender, codes 1/2/3 with no labels anywhere in the
##deposit; Coppock et al. read 1 = male, 2 = female by convention, not from a source, so the codes are kept);
##cov_age_group (Age_group, band text); cov_ed_cat (ed_cat: Low/Medium/High, the authors' education
##categories); cov_ideology (ideology: All left/Left/Center/Right/All right, the authors' grouping; the
##underlying item is not deposited). Dropped: quality_all (a combination of the behaviour attributes). Ids are
##the deposit's integer response numbers, re-keyed 1..n per table in id order. No survey weight in the deposit.
library(data.table)
a <- commandArgs(TRUE); raw <- a[1]; out <- a[2]
e <- new.env(); load(file.path(raw, "data.RData"), envir = e)
x <- as.data.table(e$data); rm(e)
stopifnot(nrow(x) == 30222L, ncol(x) == 18L)
x[, row := .I]
x[, n := .N, id]
x[, profile := frank(row, ties.method = "first"), id]
stopifnot(x[, uniqueN(country), id][, all(V1 == 1L)], all(x$n %in% 1:2), sum(x[profile == 1]$n == 1L) == 88L)
x <- x[n == 2L]
x <- x[id != 15660L]
A <- c("age", "career", "gender", "legeff", "voteror", "voterknow", "prof", "smedia")
stopifnot(x[country != "United Kingdom", !anyNA(.SD), .SDcols = A],
          x[country == "United Kingdom", all(is.na(career) == (profile == 2))])
x <- x[country != "United Kingdom"]
LEVELS <- list(
  legeff = c("easy acceptance" = "Is highly successful in getting their suggestions accepted in parliament",
             "hard acceptance" = "Manages to get only some of their suggestions accepted in parliament"),
  voteror = c("lots of time" = "Spends a lot of time with voters in the constituency",
              "limited time" = "Spends little time with voters in the constituency"),
  voterknow = c("Know well voters" = "Knows the positions of the local voters very well",
                "Do not know voters well" = "Knows the positions of local voters not very well"),
  smedia = c("Communicate regularly" = "Communicates regularly views and activities on Twitter, Facebook and Instagram",
             "Do not communicate" = "Does not communicate views and activities on Twitter, Facebook and Instagram"),
  age = c("33" = "33", "43" = "43", "53" = "53", "63" = "63", "73" = "73"),
  gender = c("man" = "Male", "woman" = "Female"),
  prof = c("parliamentary assistant" = "Personal assistant to a politician", "Medical doctor" = "Medical doctor",
           "Lawyer" = "Lawyer", "Farmer" = "Farmer", "buisness wo/man" = "Businessperson"),
  career = c("Work for the last 15 years" = "Served in several party offices (e.g., leader of the regional party) in the last 15 years",
             "Three years before" = "Joined the party three years before entering parliament"))
NAMES <- c(legeff = "legislative_effectiveness", voteror = "voter_orientation", voterknow = "knowledge_of_voters",
           smedia = "social_media_use", age = "age", gender = "gender", prof = "previous_profession",
           career = "party_career_path")
for (v in A) stopifnot(setequal(levels(x[[v]]), names(LEVELS[[v]])))
stopifnot(all(x$prob_vote %in% 0:10), all(x$vote_choice %in% 0:1), all(x$better_pol %in% 0:1),
          x[, sum(vote_choice), id][, all(V1 == 1)], x[, sum(better_pol), id][, all(V1 == 1)])
for (v in c("Vgender", "Age_group", "ed_cat", "ideology")) stopifnot(x[, uniqueN(get(v)), id][, all(V1 == 1L)])
build <- function(cc, name, n_resp) {
  s <- x[country %in% cc]
  setorder(s, id, profile)
  d <- data.table(id = match(s$id, sort(unique(s$id))), task = 1L, profile = s$profile,
                  choice = as.integer(s$vote_choice), choice_better = as.integer(s$better_pol),
                  rating_vote_likelihood = as.integer(s$prob_vote))
  for (v in A) d[, paste0("attr_", NAMES[[v]]) := unname(LEVELS[[v]][as.character(s[[v]])])]
  d[, `:=`(cov_country = s$country, cov_gender_code = as.integer(s$Vgender), cov_age_group = s$Age_group,
           cov_ed_cat = s$ed_cat, cov_ideology = s$ideology)]
  stopifnot(!anyNA(d[, grep("^attr_", names(d)), with = FALSE]), d[, uniqueN(id)] == n_resp)
  fwrite(d, file.path(out, paste0(name, ".csv")))
}
build(c("Belgium", "France", "Netherlands", "Poland"), "walder_2025_mp_behaviour", 8056L)
# Germany/Switzerland (first fielding) is held: see the header.
