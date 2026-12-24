##Which shirt to launder, choice experiment in Canada, from
##McQueen, R., Khumorikov, A., Han, J., & Anders, S. (2026). Sweat, wear and care: The influence of fibre type, situational contexts, and
##psychological factors on consumer laundering choice decisions [Data set]. Borealis. https://doi.org/10.5683/SP4/1OB6OP, CC0 1.0.
##Files read (tab versions): DCE_formatted.tab, Survey_data.tab; wording from Survey_Codebook.pdf and the description of the dataset.
##Usage: Rscript mcqueen_2026.R <dir with the files> <output dir>
##
##Online survey, February - May 2022, 584 adults in Canada, 9 scenarios x 2 shirts. "Which shirt would you launder before wearing it again?"
##A, B or neither (no attributes: the opt-out). For the same pair: which would have become the dirtiest, which the most odorous (A or B).
##One fixed set of nine pairs for everyone. LEVEL TEXT: English labels of the dataset description; the card itself is not in the deposit.
##task = number of the set; the order of presentation is not documented.
##DCE_formatted.tab gives the levels, Survey_data.tab the answers; both hold the same laundering answers (checked).
##The quiz on fibres, the environmental concern and disgust items (7 each) and the habits by fibre are in the deposit and not kept.
suppressMessages(library(data.table))
a <- commandArgs(TRUE); g <- fread(file.path(a[1], "DCE_formatted.tab")); s <- fread(file.path(a[1], "Survey_data.tab"))
stopifnot(nrow(g) == 5256, nrow(s) == 584, !anyDuplicated(s$ID))
lv <- c(outer(c("wool", "cotton", "polyester", "ntimes", "casual", "exercise", "formal", "sweat"), 1:2, paste, sep = "_"))
D <- unique(g[, c("set", lv), with = FALSE]); stopifnot(nrow(D) == 9); setorder(D, set)
A <- melt(s, id.vars = "ID", measure.vars = patterns(l = "^Set[1-9]LAUND$", t = "^Set[1-9]DIRT$", o = "^Set[1-9]ODOR$"), variable.name = "set")[, set := as.integer(set)]
k <- merge(A, g[, .(ID = id, set, launder)], by = c("ID", "set"), all = TRUE); stopifnot(nrow(k) == 5256, k[!is.na(l) & !is.na(launder), all(l == launder)])
ed <- c("Less than high school", "High school diploma", "Some college or university", "Apprenticeship or Trades certificate", "College diploma", "Bachelor's degree",
        "Graduate degree or diploma", "Doctorate", "I prefer not to answer")
em <- c("Employed full-time", "Employed part-time", "Not employed, looking for work", "Not employed, not looking for work", "Retired", "Student", "I prefer not to answer")
d <- rbindlist(lapply(1:2, function(j) { v <- function(n) D[[paste0(n, "_", j)]][A$set]; one <- function(...) { m <- cbind(...); stopifnot(all(rowSums(m) == 1)); max.col(m) }
  data.table(id = A$ID, task = A$set, profile = j, choice = as.integer(A$l == j), choice_dirtiest = as.integer(A$t == j), choice_most_odorous = as.integer(A$o == j),
    attr_fibre = c("Wool", "Cotton", "Polyester")[one(v("wool"), v("cotton"), v("polyester"))], attr_occasion = c("Casual", "Exercise", "Formal")[one(v("casual"), v("exercise"), v("formal"))],
    attr_times_worn = c("Once", "Twice", "Three times")[v("ntimes")], attr_sweat_level = c("Low", "Moderate", "High intensity")[v("sweat")], trial_optout = as.integer(A$l == 3)) }))
d[is.na(trial_optout), trial_optout := NA]
cv <- s[, .(id = ID, cov_gender = c("male", "female", "other", NA)[Q2Gender], cov_age_group = c("18-25", "26-35", "36-45", "46-55", "56-65", "Over 65", "Prefer not to say")[Q1Age],
  cov_province_code = Q3Province, cov_education = ed[Q16EDUC], cov_employment = em[Q17EMPL], cov_household_size = c(1:6, "7 or more")[Q14HOUSE], cov_children_code = Q15CHILD,
  cov_fibre_knowledge_self_rating = Q9SELFEVAL, cov_fibre_quiz_score = Q10SumQuiz)]
d <- merge(d, cv, by = "id"); stopifnot(nrow(d) == 10512, !anyNA(d[, .SD, .SDcols = patterns("^attr_")])); setorder(d, id, task, profile)
fwrite(d, file.path(a[2], "mcqueen_2026_shirt_laundering.csv"))
