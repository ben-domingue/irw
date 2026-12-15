##Hypothetical primary-candidate conjoints fielded to US voters and US elected officials, from
##Teele, D. L., Kalla, J., & Rosenbluth, F. (2018). The ties that double bind: Social roles and women's
##underrepresentation in politics. American Political Science Review, 112(3), 525-541.
##https://doi.org/10.1017/S0003055418000217
##Replication data: Teele, Kalla & Rosenbluth, Harvard Dataverse doi:10.7910/DVN/FVCGHC, version 2.0.
##LICENCE: the deposit carries custom terms of use ("not to be distributed/posted outside of the Harvard
##Dataverse"), no open licence; no restricted files (Dataverse API, 2026-12-14). Included by written
##permission: Josh Kalla, 2026-12-14, in reply to a request naming all three authors, to reformat and publish
##the data with citation, CC BY 4.0 (the default offered; no other terms asked). Original License =
##Permission via Email, Derived License = CC BY 4.0. Thread: licenseinfo/emails/kalla_double_bind_2026-12-14.txt;
##processing_notes/outreach/outreach_log.csv.
##Files read: conjoint_data.tab and conjoint_data_2017leg.tab (Dataverse "original format" .dta), and as TEXT
##only "Data Dictionary for conjoint_data.csv", README.txt, the online appendix (PDF and .Rmd), Survey
##Screenshot.png, and the .do files for figures 1 and 4 and the two 2017 replications. No deposited code is
##run. respondents_2014/2017.csv (the emailed populations, with a responded flag) and candidate_bios_pvs.csv
##(Project Vote Smart bios of real officeholders) are not used: neither links to a conjoint respondent.
##Usage: Rscript teele_2018.R <dir holding conjoint_data.dta and conjoint_data_2017leg.dta> <output dir>
##
##DESIGN (appendix 1.7-1.8, screenshot). Paired resumes, "Candidate 1" and "Candidate 2", 3 pairs per
##respondent, forced choice. Attribute order "was randomized for each respondent and for each task"
##(appendix 1.7); the order is not in the deposit, so there are no attrpos_ columns. Attributes "are
##independently randomized every time a respondent sees a conjoint question" (appendix 2).
##Original attribute set (2014 voters, 2014 officials, 2017 officials' original block), level text from the
##appendix 1.8 table, matching the screenshot where it shows a level:
##  Gender: Female, Male; Age: 29, 45, 65; Number of Children: 0, 1, 3;
##  Current Occupation: Corporate Lawyer, Third Grade Teacher, Mayor, State Legislator;
##  Number of Years in Politics: None, 1 year, 3 years, 8 years; Spouse's Occupation: Doctor, Farmer, Unmarried.
##The deposit stores these as one 0/1 dummy per level (orig_*; the variable labels name the level, e.g.
##orig_current_occ==state leg); every attribute has exactly one dummy set on every row (checked), so the
##dummies stand one-to-one for the levels.
##2017 variant blocks (conjoint_data_2017leg): level text from the Stata variable labels (corp_occup==Lawyer,
##pol_politics==State legislator, ...), which carry the survey's own strings; the 2014 labels are the authors'
##lowercase recodes and are not used. "lawyer" block: as the original set with "Corporate Lawyer" replaced by
##"Lawyer". "post" block: Gender, Age, Number of Children, Spouse's Occupation as above, plus
##"Highest Elected Politcal Post" (sic, appendix): None, Mayor, State legislator; and "Occupation": Lawyer,
##Third Grade Teacher. The appendix 1.8 table lists the post block's occupation as "Corporate Lawyer", but
##appendix 3.4 ("corporate lawyer was replaced by lawyer and political post was separated"), the Stata labels
##(pol_occup==Lawyer) and the authors' figure code all say Lawyer; Lawyer is used. Casing differs between the
##appendix table ("State Legislator") and the 2017 labels ("State legislator"); each table keeps its own source's.
##
##OUTCOME choice: "Based on the limited information above, which of the two candidates would you be more likely
##to support in the [city council primary / gubernatorial primary / congressional primary]?" (appendix 1.7);
##`winner` in the deposit, one per answered pair. In 2014 the office was randomized per respondent
##(dv: City council, Congress, Governor; constant within respondent, checked) and is stored as trial_office.
##In 2017 the office was always the U.S. House ("congressional primary").
##
##PROFILE POSITION IS INFERRED. The deposit has no Candidate 1/2 column. Each pair is two adjacent rows, and
##profile = row order within the pair (profile_source = inferred). The share of first rows chosen is 0.499
##(2014 officials), 0.498 (2017) and 0.515 (voters), so the order is not sorted on the choice, but nothing
##says it is the left/right order shown. Task = contest (recorded).
##
##TABLES (one population, one attribute set each):
## teele_2018_double_bind_voters  -- sample "usa voter": TESS/GfK KnowledgePanel, December 2014. 2,105
##   respondents in the deposit; the appendix reports 2,144 responses (the 39 are not in the deposit).
##   The GfK weights the appendix mentions are not deposited.
## teele_2018_double_bind_leg2014 -- sample "usa leg", replication 0: 2014 survey of US elected officials
##   (local, county, state, federal), 1,866 respondents, matching the appendix's 1,866. One further
##   respondent has a single row (one profile, not chosen) and is left out.
## teele_2018_double_bind_leg2017 / _leg2017_lawyer / _leg2017_post -- 2017 survey of US elected officials
##   (no federal). Each official did 9 pairs: 3 per block (original, lawyer, post), blocks in random order.
##   The deposit keeps only each official's FIRST block ("we only use the first task type", appendix 1.7):
##   conjoint_data rows with replication 1 are the officials whose first block was the original one (all
##   first_orig = 1), and conjoint_data_2017leg holds the lawyer block for first_corp = 1 and the post block
##   for first_pol = 1. So each 2017 table is the officials who saw that block first, and tasks 1-3 are the
##   first three pairs they saw. The three tables are disjoint random arms of one fielding, but their ids do
##   not link (conjoint_data_2017leg's responseid 1-1078 and conjoint_data's "<n>usa leg" are different keys).
##   Left out of the 2017 variant tables:
##   * 86 officials whose first block was the original one appear in conjoint_data_2017leg with lawyer and
##     post attributes but winner 0 on every profile: their later-block choices were not deposited (not
##     non-response), so these rows are dropped.
##   * responseid 98 and 284 appear three times each (18 rows) with conflicting first_* flags: dropped.
##   * Tasks with no chosen profile in a respondent's first block: never followed by an answered task in that
##     block (patterns 100, 110, 000 only), and the deposit has no later question to show the official got past
##     the conjoint, so they are not counted as shown (README, #3681). Lawyer: 20 officials with none answered
##     left out, 6 + 4 officials keep 1 and 2 tasks. Post: 27 left out, 9 + 3 keep 1 and 2 tasks.
##   In conjoint_data every pair has exactly one winner: unanswered pairs were not deposited, so the 2014 and
##   2017-original tables hold answered pairs only, and respondents with fewer than 3 pairs (2014 officials
##   121, voters 69, 2017 12) either left or skipped; the deposit cannot tell which.
##
##COVARIATES (conjoint_data only; conjoint_data_2017leg has none): cov_gender from female_respondent (value
##labels Male = 0, Female = 1; NA for 157 2014 officials); cov_democrat_respondent and
##cov_republican_respondent, the authors' 0/1 codings ("is respondent a democrat?", data dictionary), as
##deposited. Dropped: responseid (re-keyed 1..n per table in file order; the 2014 officials' ids are Qualtrics
##ResponseIDs), sample, replication, first_orig, orig_cand_gender_string (duplicates the gender dummy).
library(haven); library(data.table)
a <- commandArgs(TRUE); raw <- a[1]; out <- a[2]

finish <- function(d, name, n_id) {
  stopifnot(!anyNA(d[, grep("^attr_", names(d)), with = FALSE]))
  stopifnot(d[, .N, .(id, task)][, all(N == 2L)], d[, sum(choice), .(id, task)][, all(V1 == 1L)])
  stopifnot(d[, uniqueN(id)] == n_id)
  setcolorder(d, c("id", "task", "profile", "choice"))
  setorder(d, id, task, profile)
  fwrite(d, file.path(out, paste0(name, ".csv")))
}
pick <- function(x, cols, labs) {          # one-hot dummies -> level text
  m <- as.matrix(x[, ..cols]); stopifnot(!anyNA(m), all(rowSums(m) == 1L))
  labs[max.col(m, ties.method = "first")]
}

## ---- conjoint_data: 2014 voters, 2014 officials, 2017 officials (original block first)
x <- as.data.table(zap_labels(read_dta(file.path(raw, "conjoint_data.dta"))))
stopifnot(nrow(x) == 25121L, all(x$winner %in% 0:1), all(x$contest %in% 1:3))
x[, grp := fifelse(sample == "usa voter", "voters", fifelse(replication == 1, "leg2017", "leg2014"))]
stopifnot(x[grp == "leg2017", all(first_orig == 1 & is.na(dv))], x[grp != "leg2017", all(dv %in% 1:3)])
x[, src_order := .I]
x[, profile := seq_len(.N), .(responseid, contest)]
x[, npair := .N, .(responseid, contest)]
single <- x[npair == 1L]
stopifnot(nrow(single) == 1L, single$grp == "leg2014", x[responseid == single$responseid, .N] == 1L)
x <- x[npair == 2L]
x[, `:=`(
  attr_gender = fifelse(orig_cand_female == 1, "Female", "Male"),
  attr_age = pick(x, c("orig_29", "orig_45", "orig_65"), c("29", "45", "65")),
  attr_number_of_children = pick(x, c("orig_0ch", "orig_1ch", "orig_3ch"), c("0", "1", "3")),
  attr_current_occupation = pick(x, c("orig_law", "orig_teach", "orig_may", "orig_leg"),
                                 c("Corporate Lawyer", "Third Grade Teacher", "Mayor", "State Legislator")),
  attr_years_in_politics = pick(x, c("orig_0ys", "orig_1ys", "orig_3ys", "orig_8ys"),
                                c("None", "1 year", "3 years", "8 years")),
  attr_spouse_occupation = pick(x, c("orig_MD_sp", "orig_FM_sp", "orig_UN_sp"), c("Doctor", "Farmer", "Unmarried")))]
stopifnot(all((x$orig_cand_female == 1) == (x$orig_cand_gender_string == "Female")))
x[, trial_office := c("City council", "Congress", "Governor")[dv]]
x[, cov_gender := fifelse(female_respondent == 1, "female", fifelse(female_respondent == 0, "male", NA_character_))]
for (g in c("voters", "leg2014", "leg2017")) {
  d <- x[grp == g]
  d[, id := match(responseid, unique(responseid))]
  d <- d[, c("id", "contest", "profile", "winner",
             grep("^attr_", names(d), value = TRUE),
             if (g != "leg2017") "trial_office",
             "cov_gender", "democrat_respondent", "republican_respondent"), with = FALSE]
  setnames(d, c("contest", "winner", "democrat_respondent", "republican_respondent"),
           c("task", "choice", "cov_democrat_respondent", "cov_republican_respondent"))
  d[, task := as.integer(task)]; d[, choice := as.integer(choice)]
  for (v in c("cov_democrat_respondent", "cov_republican_respondent")) set(d, j = v, value = as.integer(d[[v]]))
  finish(d, paste0("teele_2018_double_bind_", g), c(voters = 2105L, leg2014 = 1866L, leg2017 = 312L)[[g]])
}

## ---- conjoint_data_2017leg: 2017 officials whose first block was lawyer or post
y <- as.data.table(zap_labels(read_dta(file.path(raw, "conjoint_data_2017leg.dta"))))
stopifnot(nrow(y) == 4488L)
dup <- y[, .N, responseid][N != 6L]
stopifnot(identical(sort(dup$responseid), c(98, 284)), all(dup$N == 18L))
y <- y[!responseid %in% dup$responseid]
y[, profile := seq_len(.N), .(responseid, contest)]
stopifnot(y[, .N, .(responseid, contest)][, all(N == 2L)])
stopifnot(y[, sum(first_corp == 1 & first_pol == 1)] == 0L)
blocks <- list(
  lawyer = list(flag = "first_corp", w = "corp_winner", n = 310L, attrs = list(
    attr_gender = list("corp_cand_female", NULL),
    attr_age = list(c("corp_29", "corp_45", "corp_65"), c("29", "45", "65")),
    attr_number_of_children = list(c("corp_0ch", "corp_1ch", "corp_3ch"), c("0", "1", "3")),
    attr_current_occupation = list(c("corp_law", "corp_teach", "corp_may", "corp_leg"),
                                   c("Lawyer", "Third Grade Teacher", "Mayor", "State legislator")),
    attr_years_in_politics = list(c("corp_0ys", "corp_1ys", "corp_3ys", "corp_8ys"),
                                  c("None", "1 year", "3 years", "8 years")),
    attr_spouse_occupation = list(c("corp_MD_sp", "corp_FM_sp", "corp_UN_sp"), c("Doctor", "Farmer", "Unmarried")))),
  post = list(flag = "first_pol", w = "pol_winner", n = 299L, attrs = list(
    attr_gender = list("pol_cand_female", NULL),
    attr_age = list(c("pol_29", "pol_45", "pol_65"), c("29", "45", "65")),
    attr_number_of_children = list(c("pol_0ch", "pol_1ch", "pol_3ch"), c("0", "1", "3")),
    attr_highest_political_post = list(c("pol_nopolitical", "pol_mayor", "pol_stateleg"),
                                       c("None", "Mayor", "State legislator")),
    attr_occupation = list(c("pol_law", "pol_teach"), c("Lawyer", "Third Grade Teacher")),
    attr_spouse_occupation = list(c("pol_MD_sp", "pol_FM_sp", "pol_UN_sp"), c("Doctor", "Farmer", "Unmarried")))))
for (b in names(blocks)) {
  B <- blocks[[b]]
  d <- y[get(B$flag) == 1]
  stopifnot(!anyNA(d[[B$w]]))
  # officials whose first block was the original one carry this block with winner 0 throughout
  stopifnot(y[first_corp == 0 & first_pol == 0 & !is.na(get(B$w)), all(get(B$w) == 0)],
            y[first_corp == 0 & first_pol == 0, uniqueN(responseid)] == 86L)
  d[, ans := sum(get(B$w)), .(responseid, contest)]
  stopifnot(all(d$ans %in% 0:1))
  # no unanswered task is followed by an answered one
  pat <- unique(d[, .(responseid, contest, ans)])[order(responseid, contest)][, .(p = paste(ans, collapse = "")), responseid]
  stopifnot(all(pat$p %in% c("111", "110", "100", "000")))
  d <- d[ans == 1L]
  d[, id := match(responseid, unique(responseid))]
  r <- d[, .(id, task = as.integer(contest), profile, choice = as.integer(get(B$w)))]
  for (an in names(B$attrs)) {
    s <- B$attrs[[an]]
    r[, (an) := if (is.null(s[[2]])) fifelse(d[[s[[1]]]] == 1, "Female", "Male") else pick(d, s[[1]], s[[2]])]
  }
  finish(r, paste0("teele_2018_double_bind_leg2017_", b), B$n)
}
