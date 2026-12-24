##Mandated digital systems and administrative burden, public employees in China, from
##Yang, D., & Liu, L. (2026). Data for: When Mandated Digital Systems Do Not Fit: Technology-Institution Misfit as a Source of
##Administrative Burden for Frontline Public Employees [Data set]. Zenodo.
##https://doi.org/10.5281/zenodo.25174530, CC BY 4.0. File read: Study1_DCE_data.xlsx (sheets raw_responses, long_format).
##The deposit replaces Mendeley Data 10.17632/sp4h85xj8s.1, whose derived sheet had an error.
##Usage: Rscript yang_2026_misfit.R <dir with the file> <output dir>
##
##Online panel (Credamo, May 2025), 200 respondents, 9 tasks x 2 systems, forced choice of the system "with the lighter burden".
##Task 7 repeats task 3 (choice only; trial_repeat_of = 3): its levels are copied from task 3, in the same order, as the README's
##"repeat of task 3" says; its ratings are missing.
##Ratings of each system: complexity, redundancy, anxiety (1 strongly disagree - 5 strongly agree) and coping (1 put off and avoid,
##2 do the basic task without extra effort, 3 learn the system actively).
##LEVEL TEXT: the authors' English labels from the README (full alignment / partial misfit / severe misfit). The Chinese
##wording of the levels is not in the deposit (the raw export holds only the questions).
##All answers are read from raw_responses and checked against long_format. Every respondent saw the same 8 choice sets.
suppressMessages({library(data.table); library(readxl)})
a <- commandArgs(TRUE); p <- file.path(a[1], "Study1_DCE_data.xlsx")
r <- as.data.table(read_excel(p, "raw_responses", skip = 1, col_types = "text")); l <- as.data.table(read_excel(p, "long_format"))
stopifnot(nrow(r) == 200, nrow(l) == 3200); r[, id := as.integer(respondent_id)]
q0 <- c(2, 8, 14, 20, 26, 32, 38, 40, 46); set <- c(1:6, 3L, 7L, 8L); cope <- c("\u80fd\u62d6\u5c31\u62d6", "\u6309\u7167\u8981\u6c42", "\u79ef\u6781\u5b66\u4e60")
lev <- c("full alignment", "partial misfit", "severe misfit"); num <- function(v) as.integer(v)
g <- unique(l[, .(choice_set, alternative, goal_misfit, process_misfit, data_misfit)]); stopifnot(nrow(g) == 16)
age <- setNames(c("20 or younger", "21-30", "31-40", "41-50", "51-60", "over 60"), c("0-20\u5c81", "21-30\u5c81", "31-40\u5c81", "41-50\u5c81", "51-60\u5c81", "60\u5c81\u4ee5\u4e0a"))
d <- rbindlist(lapply(1:9, function(t) rbindlist(lapply(1:2, function(k) { q <- q0[t] + c(1, 3)[k]; m <- g[choice_set == set[t] & alternative == k]
  R <- function(i) if (t == 7) NA_integer_ else num(r[[sprintf("Q%d_%d", q, i)]])
  data.table(id = r$id, task = t, profile = k, choice = as.integer(r[[paste0("Q", q0[t])]] == paste0("\u65b9\u6848", k)), rating_complexity = R(1), rating_redundancy = R(2), rating_anxiety = R(3),
    rating_coping = if (t == 7) NA_integer_ else match(substr(r[[paste0("Q", q + 1)]], 1, 4), cope),
    attr_goal_alignment = lev[m$goal_misfit + 1], attr_process_alignment = lev[m$process_misfit + 1], attr_data_standard_alignment = lev[m$data_misfit + 1], trial_repeat_of = if (t == 7) 3L else NA_integer_) }))))
i <- match(d$id, r$id)
d[, `:=`(cov_gender = c("\u7537" = "male", "\u5973" = "female")[r$Q52[i]], cov_age_group = age[r$Q53[i]], cov_education = r$Q54[i], cov_duration_sec = num(r[[4]][i]),
  cov_workplace = c("\u57ce\u5e02" = "city", "\u519c\u6751\u3001\u4e61\u9547" = "rural area or township")[r$Q55[i]])]
for (j in 1:5) set(d, j = paste0("cov_digital_literacy_", j), value = num(r[[paste0("Q51_", j)]][i]))
v <- merge(d[task != 7][, choice_set := set[task]], l, by.x = c("id", "choice_set", "profile"), by.y = c("respondent_id", "choice_set", "alternative"))
stopifnot(nrow(v) == 3200, v[, all(choice.x == choice.y & rating_complexity == complexity & rating_redundancy == redundancy & rating_anxiety == anxiety & rating_coping == coping)],
  d[, sum(choice), .(id, task)][, all(V1 == 1)], !anyNA(d[, .SD, .SDcols = patterns("^cov_")]))
setorder(d, id, task, profile); fwrite(d, file.path(a[2], "yang_2026_digital_misfit.csv"))
