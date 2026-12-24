##Polish forest management choice experiment (POLFOREX) from
##Czajkowski, M., Bartczak, A., Giergiczny, M., Navrud, S., & Zylicz, T. (2014). Providing preference-based support for forest
##ecosystem service management. Forest Policy and Economics, 39, 1-12. https://doi.org/10.1016/j.forpol.2013.11.002
##Data: Zenodo doi:10.5281/zenodo.25327246, CC BY 4.0. Files read: data/polforex_choice.csv, data/polforex_survey.sav.
##Usage: Rscript czajkowski_2014.R <dir holding both files> <output dir>
##
##Representative face-to-face (CAPI) sample of 1,001 Poles, polled for the 2010 data file; 26 tasks x 4 alternatives. The first
##alternative is the status quo, shown with its own levels, so it is a profile and there is no opt-out; one choice per task.
##LEVEL TEXT: English version of the choice card and the level lists of the working paper (WNE 5/2013 (90), section 3, Figure 1).
##The survey was in Polish. Cost: annual, per household, through income tax.
##Order: `task` is the order on screen: the survey file's CS_kol lists the 26 cards in the order shown, and the choice stored
##for task t is the choice recorded for card CS_kol[t] (checked below) for everyone except respondents whose CS_kol is
##malformed: three (161, 784, 830) have repeated cards in it, so trial_card is NA there. The three non-status-quo alternatives were shuffled on screen for
##each respondent and card, and the choice file holds them already shuffled: putting alternative j of the file at place
##CS<card>ROT[j] (e.g. "1,4,3,2") gives the same 4 alternatives for all 998 respondents on every card (checked below), and
##the picks are numbered the same way. So `profile` = the file's alternative number = position on screen, status quo first.
##The survey file also records two more picks per card (CSxW2.., CSxW3..) without any documentation; not used.
##Covariates: cov_gender (M1 1 kobieta, 2 mezczyzna), cov_birth_year (M2, two digits, + 1900), cov_education (M3 labels).
##N vs paper: 1,001 respondents, 26,026 choices.
suppressMessages({library(data.table); library(haven)})
a <- commandArgs(TRUE); x <- fread(file.path(a[1], "polforex_choice.csv")); s <- as.data.table(read_sav(file.path(a[1], "polforex_survey.sav")))
stopifnot(nrow(x) == 104104, uniqueN(x$resp) == 1001, x[, .N, .(resp, task)][, all(N == 4)], x[, sum(CHOICE), .(resp, task)][, all(V1 == 1)],
  x[, all((SQ == 1) == (alt == 1))], x[alt == 1, all(NAT1 + NAT2 + TRA1 + TRA2 + INF1 + INF2 + FEE == 0)], nrow(s) == 1001, !anyDuplicated(s$resp))
##card shown at each task, order of its alternatives, and the recorded first pick
k <- s[, .(card = as.integer(strsplit(as.character(CS_kol), ",")[[1]])), resp]
stopifnot(k[, .N, resp][, all(N == 26)]); k[, task := seq_len(.N), resp]
setnames(s, "CXS20ROT", "CS20ROT")  # typo in the deposit
rot <- melt(s[, c("resp", paste0("CS", 1:26, "ROT")), with = FALSE], id.vars = "resp", value.name = "ord")[, card := as.integer(gsub("\\D", "", variable))]
w <- rbindlist(lapply(1:26, function(j) { m <- as.matrix(as.data.frame(lapply(s[, paste0("CS", j, "W1X", 1:4), with = FALSE], as.numeric)))
  data.table(resp = as.integer(s$resp), card = j, pick = apply(m, 1, function(z) { h <- which(z == 1); if (length(h) == 1) h else NA_integer_ })) }))
k <- merge(merge(k, rot[, .(resp, card, ord)], by = c("resp", "card")), w, by = c("resp", "card"))
k <- merge(k, x[CHOICE == 1, .(resp, task, alt)], by = c("resp", "task"))
badid <- k[, .(dup = anyDuplicated(card) > 0), resp][dup == TRUE, resp]
stopifnot(setequal(as.integer(badid), c(161, 784, 830)), k[!resp %in% badid, all(pick == alt)])
x <- merge(x, k[!resp %in% badid, .(resp, task, card, ord)], by = c("resp", "task"), all.x = TRUE)
lab <- attr(s$M3, "labels"); s[, edu := names(lab)[match(as.numeric(M3), lab)]]
x <- merge(x, s[, .(resp, g = as.integer(M1), by = as.integer(M2), edu)], by = "resp")
stopifnot(attr(s$M1, "labels")[["kobieta"]] == 1)
d <- x[, .(id = as.integer(resp), task = as.integer(task), profile = as.integer(alt), choice = as.integer(CHOICE),
  attr_ecologically_valuable_forests = fcase(NAT1 == 1, "Partial improvement: Passive protection of 75% of the most ecologically valuable forests (2.25% of all forests, 50% increase)",
    NAT2 == 1, "Substantial improvement: Passive protection of 100% of the most ecologically valuable forests (3% of all forests, 100% increase)",
    default = "Status quo: Passive protection of 50% of the most ecologically valuable forests (1.5% of all forests)"),
  attr_litter = fcase(TRA1 == 1, "Partial improvement: Decrease the amount of litter in the forests by half (50% reduction)",
    TRA2 == 1, "Substantial improvement: Litter found in the forests only occasionally (90% reduction)",
    default = "Status quo: No change in the amount of litter in the forests"),
  attr_infrastructure = fcase(INF1 == 1, "Partial improvement: Appropriate tourist infrastructure in 50% more forests (50% increase)",
    INF2 == 1, "Substantial improvement: Appropriate tourist infrastructure available in double the current forests (100% increase)",
    default = "Status quo: No change in tourist infrastructure"),
  attr_cost = paste(FEE, "PLN"),
  cov_gender = c("female", "male")[g], cov_birth_year = 1900L + by, cov_education = edu, trial_card = card, ord)]
stopifnot(!anyNA(d[, .SD, .SDcols = patterns("^attr_")]), nrow(d) == 104104)
##un-shuffled, every card holds the same alternatives for everyone
d[, orig := as.integer(sub(",", "", substr(ord, 2 * profile - 1, 2 * profile - 1)))]
stopifnot(d[!is.na(trial_card), uniqueN(paste(attr_ecologically_valuable_forests, attr_litter, attr_infrastructure, attr_cost)), .(trial_card, orig)][, all(V1 == 1) & .N == 104])
d[, `:=`(ord = NULL, orig = NULL)]
setorder(d, id, task, profile)
fwrite(d, file.path(a[2], "czajkowski_2014_polish_forests.csv"))
