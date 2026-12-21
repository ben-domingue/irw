##Candidate conjoint with indigenous community presidents in Peru, from
##Carter, C. L. (2021). The Representational Effects of Communal Property: Evidence from Peru's Indigenous Groups.
##Comparative Political Studies, 54(12), 2191-2225. https://doi.org/10.1177/0010414021997157
##(article and its SAGE appendix behind the SAGE bot check: not read; the vLex abstract page says the experiments were
##run with "over three-hundred indigenous community presidents").
##Data: Carter, C. (2021). Replication Data for: The Representational Effects of Communal Property. Harvard Dataverse,
##doi:10.7910/DVN/M4ZWL8, CC0 1.0 (dataset licence; no restricted files). The SAGE figshare collection
##doi:10.25384/sage.c.5340269 holds only the supplemental PDF (DataCite: one Text item, "In Copyright"); no data.
##Files read: conjoint.tab (original format conjoint.csv, Latin-1) and codebook.txt. rep_effects_code_final.R was read
##as text (never run) for the level labels.
##Usage: Rscript carter_2021.R <dir holding conjoint.csv> <output dir>
##Mapping informed by Coppock, Blyth, Avina & Sevi's cleaning script carter_2021_study_1_cleaning.R (their *_o columns),
##not their harmonized cand_* codings.
##
##Layout of the deposit: 3,180 rows = 10 blocks of 318 rows, one row per respondent (id 1-318) in each block; blocks
##1-5 are profile A, rounds 1-5, blocks 6-10 profile B, rounds 1-5. Task k pairs the k-th A row and the k-th B row of
##a respondent. The pairing is confirmed by `outcome`: in every one of the 1,419 answered pairs exactly one profile is
##chosen, and 171 pairs are NA on both. Task order is INFERRED from the block order (task_source = inferred); profile
##A = 1, B = 2 (recorded).
##Attributes are dummies (codebook.txt): tu_comunidad / una_comunidad / capital (where the candidate is from),
##male / female, ed / water / roads (main platform issue), pol_party / reg_mov (affiliation). Each set sums to 1 on
##every row. Level text is the author's own labels in rep_effects_code_final.R (Figure 8 coefficient labels):
##"Your community", "Another community", "District capital"; "Male", "Female"; "Education", "Water", "Roads";
##"Political Party", "Regional Movement". These are English labels; the text respondents saw (presumably Spanish)
##is not deposited. The codebook lists "electricity" as an issue, but the data and the author's code have roads, not
##electricity; the roads column is used.
##Outcomes (wording not deposited; codebook paraphrase): outcome = discrete choice between the two profiles, no
##opt-out (one chosen in every answered task); ratings = evaluation of each profile, 1 = Strongly oppose ...
##5 = Strongly support.
##Dropped: respondent id 207, whose ten rows have no attribute levels (NA on every location and issue dummy) and no
##answers. A task with no answer (no choice and no rating on either profile) is kept only when the same respondent
##answered a later task (README, #3681): 5 such tasks are kept with choice and rating NA. Dropped as not shown to have
##been put: the 25 tasks of 5 respondents who answered nothing, and 3 trailing blank rounds of 2 respondents. Tasks
##with a rating but no choice (133) keep their ratings with choice NA. Result: 312 respondents, 1,557 tasks
##(1,419 with a choice), 3,114 rows; 306 respondents made at least one choice. Ids are renumbered 1-312 in the
##order of the deposit id.
##Covariates: cov_district_id (dist) and cov_community_id (comunidad_full) are the author's anonymized integer codes
##(names removed by the author for anonymity); cov_current_president is the deposit's current_president 0/1 as coded
##(meaning not documented). Dropped: lab-in-the-field and community-census variables (outcome_cont, outcome_dum,
##treat_lab, alc_help, support, div, current, year_rec, ayni, conflict_*, new, communal_land, minka, mita, elec_pub,
##gift, campesino), which are undocumented for this file or describe the separate lab experiment; year_rec with the
##district code would also narrow down the anonymized community.
##Restrictions, level weights, attribute order, presentation: not documented (appendix not reachable).
##Count check: Coppock et al. report 306 respondents and 1,419 tasks (answered tasks with one winner), consistent
##with 1,419 answered tasks here.
suppressMessages(library(data.table))
a <- commandArgs(TRUE); raw <- a[1]; out <- a[2]
x <- fread(file.path(raw, "conjoint.csv"), encoding = "Latin-1")
stopifnot(nrow(x) == 3180, uniqueN(x$id) == 318)
x[, block := (.I - 1L) %/% 318L + 1L]
stopifnot(x[, all(id == (.I - 1L) %% 318L + 1L)], x[, all(profile == ifelse(block <= 5, "A", "B"))])
x[, task := (block - 1L) %% 5L + 1L]
x[, prof := ifelse(profile == "A", 1L, 2L)]
bad <- x[is.na(tu_comunidad) | is.na(ed), unique(id)]
stopifnot(identical(bad, 207L), x[id == 207, all(is.na(outcome) & is.na(ratings))])
x <- x[id != 207]
stopifnot(x[, all(tu_comunidad + una_comunidad + capital == 1 & ed + water + roads == 1 &
                  male + female == 1 & pol_party + reg_mov == 1)])
w <- x[, .(s = sum(outcome), n = sum(!is.na(outcome))), .(id, task)]
stopifnot(w[n > 0, all(n == 2 & s == 1)], w[n > 0, .N] == 1419)
# keep a task when it, or a later task of the same respondent, has any answer (choice or rating); the rest cannot
# be shown to have been put (README, #3681): respondents with no answer at all and blank trailing rounds
ans <- x[, .(any = any(!is.na(outcome) | !is.na(ratings))), .(id, task)]
ans[, keep := rev(cummax(rev(any))) == 1, id]
cat("unanswered tasks kept:", ans[keep == TRUE & any == FALSE, .N], "; dropped:", ans[keep == FALSE, .N], "from", ans[keep == FALSE, uniqueN(id)],
    "respondents, of whom", ans[, all(!any), id][, sum(V1)], "answered nothing\n")
stopifnot(ans[keep == TRUE & any == FALSE, .N] == 5, ans[keep == FALSE, .N] == 28, ans[, all(!any), id][, sum(V1)] == 5)
x <- merge(x, ans[keep == TRUE, .(id, task)], by = c("id", "task"))
x[, cid := match(id, sort(unique(id)))]
d <- x[, .(id = cid, task, profile = prof,
  choice = outcome, rating = ratings,
  attr_candidate_origin = fifelse(tu_comunidad == 1, "Your community", fifelse(una_comunidad == 1, "Another community", "District capital")),
  attr_gender = fifelse(male == 1, "Male", "Female"),
  attr_platform_issue = fifelse(ed == 1, "Education", fifelse(water == 1, "Water", "Roads")),
  attr_affiliation = fifelse(pol_party == 1, "Political Party", "Regional Movement"),
  cov_district_id = dist, cov_community_id = comunidad_full, cov_current_president = current_president)]
setorder(d, id, task, profile)
stopifnot(nrow(d) == 3114, uniqueN(d$id) == 312, !anyNA(d[, grep("^attr_", names(d)), with = FALSE]))
fwrite(d, file.path(out, "carter_2021_indigenous_candidates.csv"))
