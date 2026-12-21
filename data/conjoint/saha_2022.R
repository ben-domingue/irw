##Choice between two hypothetical candidates who differ in gender and in three kinds of ambition (future plans to run for
##higher office, a personality "talent", the scope of the agenda), four of the five conjoint surveys in
##Saha, S., & Weeks, A. C. (2022). Ambitious women: Gender and voter perceptions of candidate ambition. Political Behavior,
##44, 779-805. https://doi.org/10.1007/s11109-020-09636-z (online 2020).
##Data: Saha, S., & Weeks, A. C. (2020). Replication Data for: Ambitious Women: Gender and Voter Perceptions of Candidate
##Ambition. Harvard Dataverse. https://doi.org/10.7910/DVN/KVTPVX (CC0 1.0; no terms of access, no restricted files).
##Files read: dlabss_one.csv, dlabss_third.csv, ssi.csv (Dataverse original of ssi.tab), prolific.csv. The authors' R files
##(Baseline AMCEs ALL SURVEYS.R, Marginal Means ALL SURVEYS.R, Ambitiousness Quantiles Analysis.R,
##Manipulation_Checks_DLABSS3.R) and readme.rtf were read as text only, never run.
##Wording and display: the article's Supplementary Materials (Springer ESM 1, 11109_2020_9636_MOESM1_ESM.pdf), section 1
##(survey wording for each sample, Figure A1 = a screenshot of an SSI task) and Table A3 (DLABSS 2 attributes).
##Credit: Coppock, Blyth, Avina & Sevi's cleaning scripts saha_weeks_2022_study_{1..5}_cleaning.R (contributed to the IRW,
##2026-11) were read for the file layout and the doubled respondent; every mapping below was checked against the deposit.
##Usage: Rscript saha_2022.R <dir holding the four csv files> <output dir>
##
##Tables (separate samples and attribute sets; the authors analyse each sample separately):
##  saha_2022_ambition_dlabss1   DLABSS 1 (Harvard Digital Lab for the Social Sciences volunteer panel, US, 2017).
##                               Governor and school-board arms (between respondents, trial_office), 3 pairs each.
##  saha_2022_ambition_dlabss3   DLABSS 3 (US, 2020), adds candidate party; general election, 5 pairs.
##  saha_2022_ambition_ssi       SSI online panel (US, March 2018), 3 pairs.
##  saha_2022_ambition_prolific  Prolific (UK), pairs of MPs from the respondent's own party, 5 pairs.
##NOT BUILT: DLABSS 2 (dlabss_second.csv). Its candidate age cannot be placed on a profile: the deposit's display record
##(Q40_*_TEXT, below) holds candidate 1's values in slots 1-7 and candidate 2's in slots 8-14 for every other attribute,
##but slot 2 (Q40_2_TEXT) equals the authors' Age on the candidateB row and slot 9 equals it on the candidateA row, in all
##2,443 pairs (the two ages differ in 1,862 of them). Which profile showed which age is not settled by any source. One
##response (id 90) also carries two different pairs per election.
##
##LEVEL TEXT. dlabss_one.csv and ssi.csv carry, on every row, Qualtrics fields Q40_<k>(_TEXT) with the texts piped into
##that pair's table: slots 1, 2, 4, 5, 7 = candidate 1 (gender; experience in DLABSS 1 or children in SSI; talent; future
##plans; agenda) and 8, 9, 11, 12, 14 = candidate 2. These are the displayed texts: Figure A1 shows an SSI table with
##"Number of children" 0 / 2, "Yes"/"No", "Female"/"Male", "Moderate changes", "Tough negotiator", "Determined to succeed",
##exactly the Q40 forms, whereas the authors' analysis columns recase them ("Tough Negotiator", "Complete Overhaul" for
##"A complete overhaul", "2 children" for 2). Each Q40 slot was checked one-to-one against the authors' column for the same
##profile (stopifnot below), and the attr_ columns are the Q40 texts.
##  DLABSS 1 experience (attr_experience_code): the Q40 texts were turned into dates by Excel ("10-May", "20-Oct"; the authors'
##  code says "Excel changed numbers to dates"). Undone, Q40 gives code 3 = 10-20 and code 4 = 5-10, but the authors' Experience
##  column labels code 3 "5 - 10" and code 4 "10 - 20" (their analysis and Figure A2 use those labels). The two sources
##  disagree, so the deposit's code (candidate_exp) is kept: 2 = "0 - 5" and 5 = "More than 20" (both sources agree);
##  3 and 4 are the 5-10 and 10-20 years in an order the sources disagree on. The attribute's row label is not documented.
##  DLABSS 3 has no Q40 record. Its deposited level strings are the Qualtrics forms ("A complete overhaul", "Tough negotiator",
##  children 0-3), identical to the Q40 display texts of the other surveys and not the authors' recased labels, so they are
##  taken as displayed. Candidate party (PartyID, Democrat/Republican) is shown in no source, so it is attr_party_code.
##  Prolific has no Q40 record and no screenshot. Gender (Female/Male), future plans (Yes/No) and children (0-3) are deposited
##  in the same strings as the displayed forms elsewhere and are kept as text; talent and agenda are deposited only in the
##  authors' recased labels ("Tough Negotiator", "Complete Overhaul"), which differ from what the other surveys displayed, so
##  they are attr_talent_code and attr_agenda_code (one-to-one with the displayed levels, exact text unknown).
##Attribute row labels (Figure A1, Table A3): "Gender"; "Talent"; "Future Plans - Has candidate shown interest in running for
##President?" (DLABSS 1 school-board arm: Mayor instead of President, appendix fn. 3; Prolific wording undocumented); "What
##kind of changes to the current political agenda will the candidate bring about?"; "Number of children".
##
##Outcome: choice = candidate_vote (DLABSS 3: chosen), 1 = this profile chosen; exactly one per pair (checked); opt_out = no.
##Wording (appendix section 1): "Based on the limited information above, which of the two candidates would you be more likely
##to support for [Governor / school board]?" (DLABSS 1); "... more likely to support for Governor?" (SSI, DLABSS 3); "Based on
##the limited information above, which of the two MPs would you prefer to have as your MP?" (Prolific).
##rating_ambitious (DLABSS 1, SSI, Prolific): after the last pair, each of its two candidates rated 0-10 on "Thinking about
##candidate X, how does the following phrase describe the candidate? 'They are ambitious'", 0 = "Not at all well", 10 =
##"Extremely well" (appendix, quoted for Prolific; for the US surveys the appendix says only "10 point scale measuring perceived
##ambitiousness", so their wording row is marked paraphrase). Stored on the last pair only: DLABSS 1 Q22_1/Q23_1 (Governor,
##election 3) and Q38_1/Q39_1 (school board, election 6); SSI and Prolific Q27_1/Q29_1 (candidate 1 / 2: authors' code).
##DLABSS 3: three 0-10 ratings of the last pair's candidates (Q31_1-3 candidate 1, Q33_1-3 candidate 2; the authors' per-row
##progressive_/personalistic_/agendabased_ambition equal them, checked): rating_eager_power "They are very eager to achieve higher
##positions of political power even beyond the one they are currently running for.", rating_go_getter "Their personality can be
##described as willful, a go-getter.", rating_big_changes "They plan to make big changes to politics as usual if elected."
##
##task = the deposit's election number (DLABSS 3: task), in the order of the question blocks (Q12, Q16, Q21, ...), numbered
##1.. within respondent, so DLABSS 1 school-board elections 4-6 are tasks 1-3 of that arm. One DLABSS 1 respondent (deposit
##id 247) has Governor elections 1-3 and school-board elections 4-5 in one response (tasks 1-5, trial_office changes at task
##4); kept as recorded. profile = candidateA -> 1 (Candidate 1, left column in Figure A1), candidateB -> 2.
##Attribute order: Figure A1 lists children, future plans, gender, agenda, talent, unlike Table A3's order, so the order may
##have been randomized; no source says, and no order is recorded: attr_order unknown.
##Tasks: the deposit holds answered pairs only. Respondents with fewer pairs than the design (DLABSS 1: 16 of 550; SSI: 7 of
##1,249, all Progress = 50; Prolific: 1 of 867) left the survey or their later pairs were not saved; the unanswered pairs are
##not in the deposit and cannot be kept (#3681). The ratings exist only for respondents who reached the last pair.
##Dropped respondents: DLABSS 1 id 160 (one Qualtrics response with two different pairs for each of elections 4-6 and 12 rows;
##the pairs cannot be told apart). Prolific: 2 respondents whose nationality field reads "CONSENT REVOKED" (they withdrew
##consent on the platform). SSI id 1 holds two Qualtrics responses (2 pairs each, Progress 50); the respondent key is the
##response id, so both are kept, as the authors' N of 1,249 does.
##PII dropped: IP addresses (V6 in dlabss_second.csv, not read), SSI panel ids (psid, pid), Qualtrics response ids (V1,
##ResponseId; used as keys only), dates, recipient fields (all NA), free-text occupation (DLABSS 1).
##Covariates. DLABSS 1 deposit has codes without labels: cov_gender from resp_gender with the authors' recode (1 = Male,
##2 = Female, Marginal Means ALL SURVEYS.R); the rest keep the DLABSS codes: cov_party_code (Party; the authors' code reads
##1 = Democrat, 2 = Republican), cov_party_lean_code (Party.2, same codes), cov_ideology_code, cov_race_code,
##cov_hispanic_code, cov_education_code, cov_salary_code, cov_birth_year_code (two-digit codes, not years).
##DLABSS 3 (text as deposited): cov_gender (Resp_Gender; "Other/Prefer not to answer" mixes other and refusal and is NA),
##cov_birth_year, cov_education, cov_party_id (Party: Democrat/Republican/Other), cov_party_lean (Party.2), cov_ideology,
##cov_race, cov_hispanic, cov_english, cov_live_in_us, cov_income (Salary).
##SSI: cov_age, cov_gender (resp_gender), cov_education (Education_Level_US), cov_party_id
##(Interests.Political.Affiliation, panel profile; the mis-encoded apostrophe in "Don't know, and not intending to vote" is
##repaired), cov_vote_2016 (Q23), cov_ideology (Q24.1), cov_income (Q55), cov_income_panel (Income; "Don't know / prefer not
##to state" is NA), cov_region, cov_employment, cov_finished, cov_progress. Q29_1.1-Q29_5 (five agree/disagree items) are
##dropped: their wording is not documented.
##Prolific: cov_gender, cov_age, cov_ideology, cov_party (RespondentParty; question not documented), cov_nation
##(Nationality (UK)), cov_income (Q55; the deposit's stray byte before the pound sign is removed).
##No survey weights in the deposit. Restrictions and level probabilities are not documented.
##Counts vs the article: SSI 1,249 respondents (appendix Figure A29: 1,249); DLABSS 1 551 in the deposit (550 kept);
##DLABSS 3 850 (Figure A7 caption: 850); Prolific 869 in the deposit (867 kept; Figure A6: 867).
library(data.table)
a <- commandArgs(TRUE); raw <- a[1]; out <- a[2]
rd <- function(f) {                                  # the files are Latin-1 bytes; convert every cell to UTF-8
  d <- fread(file.path(raw, f), na.strings = c("NA", ""), colClasses = "character")
  for (v in names(d)) set(d, j = v, value = iconv(d[[v]], from = "latin1", to = "UTF-8"))
  d
}
na_if <- function(x, v) { x[x %in% v] <- NA; x }
num <- function(x) as.integer(x)
fin <- function(d, name) {
  setorder(d, id, task, profile)
  stopifnot(d[, .N, .(id, task)][, all(N == 2)], d[, sum(choice), .(id, task)][, all(V1 == 1)])
  att <- grep("^attr_", names(d), value = TRUE)
  stopifnot(!anyNA(d[, ..att]))
  fwrite(d, file.path(out, paste0(name, ".csv")))
  cat(name, uniqueN(d$id), "respondents,", nrow(d), "rows\n")
}

## ---------------------------------------------------------------- DLABSS 1
x <- rd("dlabss_one.csv")
stopifnot(nrow(x) == 3280)
x <- x[id != "160"]                                   # doubled response (header)
x[, profile := fifelse(variable == "candidateA", 1L, 2L)]
A <- x$profile == 1L
pick <- function(sa, sb) fifelse(A, x[[sa]], x[[sb]])
x[, `:=`(g = pick("Q40_1_TEXT", "Q40_8_TEXT"), ex = pick("Q40_2_TEXT", "Q40_9_TEXT"), ta = pick("Q40_4_TEXT", "Q40_11_TEXT"),
         fp = pick("Q40_5_TEXT", "Q40_12_TEXT"), ag = pick("Q40_7_TEXT", "Q40_14_TEXT"))]
one2one <- function(u, v) { t <- unique(data.table(u, v)); !anyDuplicated(t$u) && !anyDuplicated(t$v) }
stopifnot(one2one(x$g, x$`Candidate Gender`), one2one(x$ta, x$Talent), one2one(x$fp, x$Progressive),
          one2one(x$ag, x$Agenda), one2one(x$ex, x$candidate_exp))
## Excel dates in the display record vs the authors' labels (header): code 3 <-> "20-Oct", 4 <-> "10-May"
stopifnot(identical(unique(x[, .(candidate_exp, ex)])[order(candidate_exp)]$ex, c("0 - 5", "20-Oct", "10-May", "More than 20")),
          x[candidate_exp == "3", all(trimws(Experience) == "5 - 10")], x[candidate_exp == "4", all(trimws(Experience) == "10 - 20")])
x[, election := num(election)]
x[, task := frank(election, ties.method = "dense"), id]
x[, rid := match(id, unique(id))]
stopifnot(identical(x[, uniqueN(Prestige), id][V1 > 1, id], "247"), x[, all((election > 3) == (Prestige == "Schoolboard"))])
x[, rating_ambitious := fifelse(election == 3L, fifelse(A, Q22_1, Q23_1), fifelse(election == 6L, fifelse(A, Q38_1, Q39_1), NA_character_))]
cv <- c("resp_gender", "Party", "Party.2", "Ideology", "Race", "Hispanic", "Education", "Salary", "Birth.Year")
stopifnot(x[, lapply(.SD, uniqueN), id, .SDcols = cv][, all(unlist(.SD) == 1), .SDcols = cv])
d1 <- x[, .(id = rid, task, profile, choice = num(candidate_vote), rating_ambitious = num(rating_ambitious),
  attr_gender = g, attr_experience_code = num(candidate_exp), attr_talent = ta, attr_future_plans = fp, attr_agenda = ag,
  trial_office = fifelse(Prestige == "Governor", "Governor", "School board"),
  cov_gender = c("1" = "male", "2" = "female")[resp_gender], cov_party_code = num(Party), cov_party_lean_code = num(Party.2),
  cov_ideology_code = num(Ideology), cov_race_code = num(Race), cov_hispanic_code = num(Hispanic),
  cov_education_code = num(Education), cov_salary_code = num(Salary), cov_birth_year_code = num(Birth.Year))]
fin(d1, "saha_2022_ambition_dlabss1")

## ---------------------------------------------------------------- DLABSS 3
x <- rd("dlabss_third.csv")
stopifnot(nrow(x) == 8500)
x[, profile := fifelse(profile == "A", 1L, 2L)]
A <- x$profile == 1L
r3 <- function(k) fifelse(x$task == "5", fifelse(A, x[[paste0("Q31_", k)]], x[[paste0("Q33_", k)]]), NA_character_)
stopifnot(all(fifelse(A, x$Q31_1, x$Q33_1) == x$progressive_ambition), all(fifelse(A, x$Q31_2, x$Q33_2) == x$personalistic_ambition),
          all(fifelse(A, x$Q31_3, x$Q33_3) == x$agendabased_ambition))
x[, rid := match(respondent, unique(respondent))]
d3 <- x[, .(id = rid, task = num(task), profile, choice = num(chosen),
  rating_eager_power = num(r3(1)), rating_go_getter = num(r3(2)), rating_big_changes = num(r3(3)),
  attr_gender = Gender, attr_children = Children, attr_talent = Personalistic, attr_future_plans = Progressive,
  attr_agenda = Agenda, attr_party_code = PartyID,
  cov_gender = c(Male = "male", Female = "female")[Resp_Gender], cov_birth_year = num(Birth.Year), cov_education = Education,
  cov_party_id = Party, cov_party_lean = Party.2, cov_ideology = Ideology, cov_race = Race, cov_hispanic = Hispanic,
  cov_english = English, cov_live_in_us = Live.in.US, cov_income = Salary)]
stopifnot(d3[, uniqueN(cov_education), id][, all(V1 == 1)])
fin(d3, "saha_2022_ambition_dlabss3")

## ---------------------------------------------------------------- SSI
x <- rd("ssi.csv")
stopifnot(nrow(x) == 7480, uniqueN(x$ResponseId) == 1249)
x[, profile := fifelse(variable == "candidateA", 1L, 2L)]
A <- x$profile == 1L
pick <- function(sa, sb) fifelse(A, x[[sa]], x[[sb]])
x[, `:=`(g = pick("Q40_1", "Q40_8"), ch = pick("Q40_2", "Q40_9"), ta = pick("Q40_4", "Q40_11"), fp = pick("Q40_5", "Q40_12"),
         ag = pick("Q40_7", "Q40_14"))]
stopifnot(all(x$g == x$`Candidate Gender`), one2one(x$ta, x$Talent), all(x$fp == x$Progressive), one2one(x$ag, x$Agenda),
          one2one(x$ch, x$Children), setequal(x$ch, as.character(0:3)))
x[, rid := match(ResponseId, unique(ResponseId))]
x[, rating_ambitious := fifelse(election == "3", fifelse(A, Q27_1, Q29_1), NA_character_)]
x[, pa := Interests.Political.Affiliation]
x[grepl("^Don.*know, and not intending to vote$", pa), pa := "Don't know, and not intending to vote"]
ds <- x[, .(id = rid, task = num(election), profile, choice = num(candidate_vote), rating_ambitious = num(rating_ambitious),
  attr_gender = g, attr_children = ch, attr_talent = ta, attr_future_plans = fp, attr_agenda = ag,
  cov_age = num(Age), cov_gender = resp_gender, cov_education = Education_Level_US, cov_party_id = pa, cov_vote_2016 = Q23,
  cov_ideology = Q24.1, cov_income = Q55, cov_income_panel = na_if(Income, "Don't know / prefer not to state"),
  cov_region = Geo.Census.Region..US., cov_employment = Employment_status,
  cov_finished = fifelse(Finished == "TRUE", 1L, 0L), cov_progress = num(Progress))]
fin(ds, "saha_2022_ambition_ssi")

## ---------------------------------------------------------------- Prolific (UK)
x <- rd("prolific.csv")
stopifnot(nrow(x) == 8682)
rev_ids <- unique(x[Nationality..UK. == "CONSENT REVOKED", id]); stopifnot(length(rev_ids) == 2)
x <- x[!id %in% rev_ids]
x[, profile := fifelse(variable == "candidateA", 1L, 2L)]
A <- x$profile == 1L
stopifnot(setequal(x$Parental, as.character(0:3)), setequal(x$Gender, c("Female", "Male")), setequal(x$Progressive, c("No", "Yes")))
x[, rid := match(id, unique(id))]
x[, rating_ambitious := fifelse(election == "5", fifelse(A, Q27_1, Q29_1), NA_character_)]
x[, inc := gsub("\u008c", "", Q55, fixed = TRUE)]
stopifnot(!any(grepl("\u008c", x$inc, fixed = TRUE)))
dp <- x[, .(id = rid, task = num(election), profile, choice = num(candidate_vote), rating_ambitious = num(rating_ambitious),
  attr_gender = Gender, attr_children = Parental, attr_talent_code = Personalistic, attr_future_plans = Progressive,
  attr_agenda_code = Agenda,
  cov_gender = c(Female = "female", Male = "male")[RespondentGender], cov_age = num(age), cov_ideology = RespondentIdeology,
  cov_party = RespondentParty, cov_nation = Nationality..UK., cov_income = inc)]
fin(dp, "saha_2022_ambition_prolific")
