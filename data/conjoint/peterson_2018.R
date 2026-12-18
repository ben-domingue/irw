##Candidate-choice conjoint after an issue-framing experiment (Study 3, the TESS sample), from
##Peterson, E., & Simonovits, G. (2018). The electoral consequences of issue frames. Journal of Politics, 80(4),
##1283-1296. https://doi.org/10.1086/698886 (article behind a publisher wall: not read; N not compared).
##Data: Peterson & Simonovits, "Replication Data for: The Electoral Consequences of Issue Frames", Harvard Dataverse,
##doi:10.7910/DVN/QQBARG, CC0 1.0 (Dataverse API; no restricted files).
##Files read: tess.candidate.features.RData (object tess.candidate.features, 24,960 rows x 31 columns), in its original
##RData format (Dataverse file 3055264, ?format=original). Replication Materials.txt and petersonsimonovits-analysis.R
##were read for meaning only; no deposited code was run.
##Usage: Rscript peterson_2018.R <dir holding tess.candidate.features.RData> <output dir>
##
##SCOPE. The deposit holds three studies, each a framing experiment followed by a paired candidate conjoint. Only
##Study 3 (TESS) is built here. Studies 1 (MTurk) and 2 (Qualtrics) stay held (candidates.csv): their files give the
##candidates' issue positions only as agreement with the respondent's own post-frame opinion (*.issue.agree,
##respondent-relative); Study 2 gives the candidate's party only as copartisan (relative to the respondent, whose party
##is not in the file); both give age only as decades ("30's"), while Coppock et al.'s reading of Appendix Table B1 has
##the 40's as 41-49, i.e. exact ages shown (a coarsening); Study 1 gives profession only as categories (Legal,
##Medical, ...), and its file repeats each profile once per issue shown (two rows per profile). Coppock, Blyth, Avina &
##Sevi's cleaning script (peterson_simonovits_2018_cleaning.R, IRW contribution 2026-11) covers Study 2 only and keeps
##those relative codings; it informed the scope check, not any mapping below.
##
##Design (Study 3): 3,120 respondents (id, the deposit's numeric case number 2-3297, re-keyed to integers in sorted
##order) x 4 tasks (choice.number choice1-choice4, taken as display order: task_source = recorded) x 2 profiles
##(candidate1 = 1, candidate2 = 2: profile_source = recorded). Every respondent has all 8 rows. Replication
##Materials.txt describes this file as the data "for estimating the effects of all candidate traits on candidate
##choice"; it carries five profile attributes, and the authors' Study 3 model uses exactly those five (party via
##copartisan, gender, profession, trade and education positions), so no displayed attribute is known to be missing.
##Attributes:
##  attr_party      candidate.party, "Democrat" / "Republican" (the deposit's level text; the only absolute party record).
##  attr_gender     candidate.gender, "Female" / "Male".
##  attr_profession candidate.profession, 12 levels as deposited (Sales, Doctor, Car dealer, Surgeon, Professor,
##                  Business owner, High school teacher, Farmer, Lawyer, Rancher, Corporate executive, Attorney).
##  CODED (#3474): attr_trade_position_code = candidate.trade, attr_education_position_code = candidate.education,
##                  0/1 as deposited. They are the candidate's own (absolute) position on trade and on education policy,
##                  not relative to the respondent; no deposited source gives the displayed wording. What the codes are
##                  known to mean: in every row trade.frame.agree == (candidate.trade == pro.trade.frame) and
##                  education.frame.agree == (candidate.education == pro.education.frame) (checked below), so code 1 is
##                  the position the respondent's "pro" frame (pro.trade.frame / pro.education.frame = 1) argued for,
##                  and 0 the other. Which policy each issue concerned (Coppock et al. cite Common Core and "increased
##                  trade" from the article's appendix for Study 2) is not confirmed from a source read here.
##Dropped as derived: copartisan (= candidate.party == partisanship), general.election (1 exactly when the two
##candidates' parties differ; checked), trade/education.issue.agree and .frame.agree, trade/education.contrast,
##other.cand.party/trade/education (the other profile's levels), candidate.choice (the chosen profile; it is `choice`).
##Outcome: choice = candidate.selected, the candidate the respondent preferred; question wording not deposited. A task
##answered "Refused" (candidate.choice = "Refused", both profiles 0 in the deposit; 742 of 12,480 tasks) is a shown,
##skipped task: choice is NA on both profiles. 100 respondents refused all four tasks and are kept (README: every
##respondent shown a task is kept); 3,020 answered at least one. No opt-out answer is recorded (opt_out = no).
##Covariates (respondent-level, constant within id; checked): cov_partisanship (the authors' two-category coding,
##Democrat / Republican, NA for 126 respondents with no party; not the reserved cov_party_id, as the question and the
##treatment of leaners are not documented), cov_strong_partisan (0/1), the framing-experiment assignment
##cov_pro_trade_frame and cov_pro_education_frame (0/1: 1 = shown the frame favouring the policy, by the variable
##names), cov_trade_prime and cov_education_prime (0/1, exactly one is 1), cov_top_issue_priority_trade and
##cov_top_issue_priority_education (0/1), and the post-frame opinions cov_trade_opinion_code and
##cov_education_opinion_code (0/1, direction not labelled; NA for 60 and 74 respondents). No demographics or weight
##are in the file. Restrictions, level weights, attribute order and presentation are not documented.
library(data.table)
a <- commandArgs(TRUE); raw <- a[1]; out <- a[2]
e <- new.env(); stopifnot(load(file.path(raw, "tess.candidate.features.RData"), envir = e) == "tess.candidate.features")
x <- as.data.table(e$tess.candidate.features)
stopifnot(nrow(x) == 24960L, uniqueN(x$id) == 3120L, x[, .N, id][, all(N == 8L)])
x[, task := as.integer(sub("^choice", "", choice.number))]
x[, profile := match(candidate, c("candidate1", "candidate2"))]
stopifnot(!anyNA(x$task), !anyNA(x$profile), x[, .N, .(id, task)][, all(N == 2L)], x[, all(sort(profile) == 1:2), .(id, task)]$V1)
## outcome: one chosen profile per answered task, none in a refused task
x[, refused := candidate.choice == "Refused"]
stopifnot(x[, uniqueN(candidate.choice), .(id, task)][, all(V1 == 1L)], all(x$candidate.choice %in% c("candidate1", "candidate2", "Refused")))
stopifnot(x[, .(s = sum(candidate.selected), r = refused[1]), .(id, task)][, all(ifelse(r, s == 0, s == 1))])
stopifnot(x[!(refused), all(candidate.selected == (candidate.choice == candidate))])
## what the position codes mean, and that the dropped columns are derived
stopifnot(all(x$candidate.trade %in% 0:1), all(x$candidate.education %in% 0:1))
stopifnot(x[, all(trade.frame.agree == (candidate.trade == pro.trade.frame))], x[, all(education.frame.agree == (candidate.education == pro.education.frame))])
stopifnot(x[!is.na(trade.opinion), all(trade.issue.agree == (candidate.trade == trade.opinion))],
          x[!is.na(education.opinion), all(education.issue.agree == (candidate.education == education.opinion))])
stopifnot(x[, .(g = uniqueN(general.election), d = uniqueN(as.character(candidate.party)) == 2L, ge = general.election[1]), .(id, task)][, all(g == 1L & d == (ge == 1))])
stopifnot(x[!is.na(partisanship), all(copartisan == (as.character(candidate.party) == partisanship))])
cv <- c("partisanship", "strong.partisan", "pro.trade.frame", "pro.education.frame", "trade.prime", "education.prime",
        "top.issue.priority.trade", "top.issue.priority.education", "trade.opinion", "education.opinion")
stopifnot(x[, lapply(.SD, uniqueN), id, .SDcols = cv][, all(as.matrix(.SD) == 1L), .SDcols = cv])
stopifnot(x[, all(trade.prime + education.prime == 1)])
ids <- sort(unique(x$id))
d <- x[, .(id = match(id, ids), task, profile,
  choice = fifelse(refused, NA_integer_, as.integer(candidate.selected)),
  attr_party = as.character(candidate.party), attr_gender = as.character(candidate.gender),
  attr_profession = as.character(candidate.profession),
  attr_trade_position_code = as.integer(candidate.trade), attr_education_position_code = as.integer(candidate.education),
  cov_partisanship = partisanship, cov_strong_partisan = as.integer(strong.partisan),
  cov_pro_trade_frame = as.integer(pro.trade.frame), cov_pro_education_frame = as.integer(pro.education.frame),
  cov_trade_prime = as.integer(trade.prime), cov_education_prime = as.integer(education.prime),
  cov_top_issue_priority_trade = as.integer(top.issue.priority.trade),
  cov_top_issue_priority_education = as.integer(top.issue.priority.education),
  cov_trade_opinion_code = as.integer(trade.opinion), cov_education_opinion_code = as.integer(education.opinion))]
stopifnot(!anyNA(d[, grep("^attr_", names(d)), with = FALSE]), uniqueN(d$attr_profession) == 12L)
stopifnot(d[, any(!is.na(choice)), id][, sum(V1)] == 3020L)
setorder(d, id, task, profile)
fwrite(d, file.path(out, "peterson_2018_issue_frames.csv"))
