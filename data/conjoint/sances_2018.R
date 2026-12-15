##Mock local-election candidate conjoint (Illinois Facebook survey), from
##Sances, M. W. (2018). Ideology and vote choice in U.S. mayoral elections: Evidence from Facebook surveys.
##Political Behavior, 40(3), 737-762. https://doi.org/10.1007/s11109-017-9420-x
##(paywalled; not read: Springer login wall here. Footnote 20 is known through the authors' code and the
##Coppock, Blyth, Avina & Sevi cleaning script, below.)
##Replication data: Sances, M. (2017), Harvard Dataverse doi:10.7910/DVN/CQNETA, version 1, CC0 1.0
##(licence and file list checked through the Dataverse API, 2026-12-14; no restricted files).
##Files read: dataset_illinois.tab (Dataverse "original format" .dta), and as TEXT only
##"figure 5 - conjoint result.do" and "table A2 b - survey dropoff.do" (the conjoint analysis and the
##meaning of v10). No deposited code is run.
##Usage: Rscript sances_2018.R <dir holding dataset_illinois.dta> <output dir>
##Credit: the task/profile layout (q15/q18/q21/q24/q27 blocks, _1-_4 = candidate 1, _5-_8 = candidate 2,
##choice in q14/q17/q20/q23/q26) follows figure 5's .do file and Coppock et al.'s
##cleaning_code/sances_2018_study_1_cleaning.R; their harmonized cand_* codings are not used.
##
##Design: Illinois respondents recruited through Facebook ads (Qualtrics); five pairs of hypothetical local
##candidates, 2 candidates each, 4 attributes. Attribute labels as displayed (the q*_9_text order strings):
##"Race/Ethnicity" (Asian American, Black, Hispanic, White), "On the Issues" (three spending/tax positions,
##full sentences), "Neighborhood" (Lives / Does not live in your neighborhood) and "Experience in Local
##Government" (2, 5, 10, 20 years). Levels are the deposit's own text (the q*_text columns), stored verbatim.
##Profile 1 = candidate 1 (q*_1..4_text), profile 2 = candidate 2 (q*_5..8_text): profile_source recorded.
##Task = pair 1-5 in the order of the survey blocks: task_source recorded.
##Attribute order: the q*_9_text string gives the row order of the four attributes; it is the same in every
##pair of a respondent (checked), i.e. randomized once per respondent (6 of the 24 orders occur):
##attrpos_<attribute> = row 1-4.
##Outcome choice = q14/q17/q20/q23/q26: "1" = candidate 1, "2" = candidate 2, blank = not answered. Only
##1 and 2 occur, so there is no opt-out answer. Question wording is not deposited and the article could not be read.
##
##PAIRS 3-5 DROPPED: a programming error saved the candidate attributes only for the first two pairs (the
##article's footnote 20, as cited by Coppock et al.; the authors' .do keeps pair < 3). In the deposit the
##q21/q24/q27 level columns are blank for 1,010 respondents and, for the other 489, are an exact copy of
##pair 2 (all 8 cells, checked), so pairs 3-5 have no saved levels and cannot be kept. Their answers
##(3,145 answered pairs) are lost with them.
##Shown tasks (README, #3681): pair 1 or 2 is kept when its levels are saved and it was answered, or a later
##pair (1-5) was answered, or the respondent got past the conjoint (v10 = 1, finished: table A2 b's
##dropoff = v10 == "0"; or any post-conjoint question Q28-Q35 answered). 379 respondents have no saved
##levels at all (left before the conjoint) and are not in the table. One respondent has saved levels for
##pairs 1-2 but answered nothing from the conjoint on and did not finish: not shown, left out. 17 answered
##pair 1 and left: pair 2 has no saved levels, so they have one task. One more answered pair 1, has pair-2 levels,
##and then nothing (not finished, no later answer): pair 2 is not counted as shown, so one task.
##Result: 1,119 respondents, 2,220 tasks (pair 1: 1,119, of which 1,099 answered; pair 2: 1,101, of which
##1,078 answered), 4,440 rows. Coppock et al.'s studies.csv: 1,110 respondents and 2,177 tasks = the answered
##tasks here (they drop unanswered ones); it agrees.
##
##Covariates (variable labels give only the Qualtrics question numbers; no value labels):
##cov_age (age, years); cov_gender from female (Q32: 1 -> female, 0 -> male, by the variable's name and the
##authors' census comparison in table 1's .do, which compares mean(female) to the female population share);
##cov_party_id (party, Q30, answer text Democrat/Independent/Republican; blank -> NA);
##cov_white (white, Q33_1, 0/1), cov_college (college, 0/1), cov_homeowner (homeowner, Q29, 0/1), as deposited;
##cov_income_code (income, Q35, codes 1-6, no labels); cov_policyself (Q2, the respondent's own
##spending/tax position, deposited as 0, 0.5, 1; figure 5's .do sets the candidate positions cut/maintain/
##increase to 0/0.5/1 and takes |policyself - position| as issue distance, so 0 = cut taxes, 1 = increase
##spending); cov_ideology (Q4, deposited on 0-1 in steps of 1/6, the authors' rescaling of a 7-point item; no
##labels; Coppock et al. note that 0 is mostly Republican, so it increases to the left); cov_finished (v10,
##1 = completed the survey). Dropped: V1 (Qualtrics ResponseID; ids re-keyed 1..n in file order), zipcode
##and placepopulation (location), ideology2 (a 3-category collapse of ideology).
##No survey weight in the deposit. The 379 respondents who never reached the conjoint answered the pre-conjoint
##questions only (Q2, Q4).
library(haven); library(data.table)
a <- commandArgs(TRUE); raw <- a[1]; out <- a[2]
x <- as.data.table(zap_labels(read_dta(file.path(raw, "dataset_illinois.dta"))))
stopifnot(nrow(x) == 1499L, uniqueN(x$V1) == 1499L)
blk <- c(15, 18, 21, 24, 27); ans <- paste0("q", c(14, 17, 20, 23, 26))
lv <- function(k, j) x[[sprintf("q%d_%d_text", k, j)]]
saved <- sapply(blk, function(k) { m <- sapply(1:8, function(j) lv(k, j) != ""); stopifnot(all(rowSums(m) %in% c(0, 8))); m[, 1] })
for (k in 3:5) stopifnot(all(sapply(1:9, function(j) all(lv(blk[k], j)[saved[, k]] == lv(18, j)[saved[, k]]))))
A <- sapply(ans, function(v) { stopifnot(all(x[[v]] %in% c("", "1", "2"))); x[[v]] != "" })
stopifnot(all(x$v10 %in% c("0", "1")), all(!A[, 1] | saved[, 1]), all(!A[, 2] | saved[, 2]))
past <- x$v10 == "1" | x$party != "" | !is.na(x$female) | !is.na(x$white) | !is.na(x$college) |
  !is.na(x$income) | !is.na(x$homeowner) | !is.na(x$zipcode)
shown <- cbind(saved[, 1] & (A[, 1] | rowSums(A[, 2:5]) > 0 | past),
               saved[, 2] & (A[, 2] | rowSums(A[, 3:5]) > 0 | past))
stopifnot(sum(rowSums(saved[, 1:2]) == 0) == 379L, sum(saved[, 1] & !shown[, 1]) == 1L,
          all(!shown[, 2] | shown[, 1]))
keep <- which(shown[, 1])
stopifnot(length(keep) == 1119L, sum(shown[, 2]) == 1101L)
ATTR <- c("Race/Ethnicity" = "race_ethnicity", "On the Issues" = "on_the_issues",
          "Neighborhood" = "neighborhood", "Experience in Local Government" = "experience_local_government")
stopifnot(all(x$q15_9_text[keep] == x$q18_9_text[keep] | !shown[keep, 2]))
ord <- strsplit(x$q15_9_text[keep], ",", fixed = TRUE)
stopifnot(all(sapply(ord, function(o) setequal(o, names(ATTR)) && length(o) == 4)))
rows <- list()
for (t in 1:2) for (p in 1:2) {
  i <- keep[shown[keep, t]]
  r <- data.table(src = i, task = t, profile = p,
                  choice = fifelse(A[i, t], as.integer(x[[ans[t]]][i] == as.character(p)), NA_integer_))
  for (j in 1:4) r[, paste0("attr_", ATTR[j]) := lv(blk[t], (p - 1) * 4 + j)[i]]
  rows[[length(rows) + 1]] <- r
}
d <- rbindlist(rows)
for (an in names(ATTR)) d[, paste0("attrpos_", ATTR[[an]]) := sapply(ord[match(src, keep)], function(o) match(an, o))]
d[, id := match(src, keep)]
cv <- x[d$src]
d[, `:=`(cov_age = as.integer(cv$age),
         cov_gender = fifelse(cv$female == 1, "female", fifelse(cv$female == 0, "male", NA_character_)),
         cov_party_id = fifelse(cv$party == "", NA_character_, cv$party),
         cov_white = as.integer(cv$white), cov_college = as.integer(cv$college),
         cov_homeowner = as.integer(cv$homeowner), cov_income_code = as.integer(cv$income),
         cov_policyself = cv$policyself, cov_ideology = cv$ideology,
         cov_finished = as.integer(cv$v10))]
d[, src := NULL]
stopifnot(!anyNA(d[, grep("^attr", names(d)), with = FALSE]), all(d[, grep("^attr_", names(d)), with = FALSE] != ""))
stopifnot(d[!is.na(choice), sum(choice), .(id, task)][, all(V1 == 1L)], d[, .N, .(id, task)][, all(N == 2L)])
stopifnot(d[, uniqueN(id)] == 1119L, d[, uniqueN(paste(id, task))] == 2220L,
          d[!is.na(choice), uniqueN(paste(id, task))] == 2177L)
setcolorder(d, c("id", "task", "profile", "choice"))
setorder(d, id, task, profile)
fwrite(d, file.path(out, "sances_2018_local_candidates.csv"))
