##Cold-water coral protection choice experiment (Norway) from
##LaRiviere, J., Czajkowski, M., Hanley, N., Aanesen, M., Falk-Petersen, J., & Tinch, D. (2014). The value of familiarity:
##Effects of knowledge and objective signals on willingness to pay for a public good. Journal of Environmental Economics
##and Management, 68(2), 376-389. https://doi.org/10.1016/j.jeem.2014.07.004
##Data: Zenodo doi:10.5281/zenodo.25327798, CC BY 4.0. File read: data/data_CWC_04.csv; codes from README.md.
##The same survey is also deposited as doi:10.5281/zenodo.25136713 (package of Aanesen et al. 2015, Ecological Economics
##112, 53-67, https://doi.org/10.1016/j.ecolecon.2015.02.007), with the same id: not built twice.
##Usage: Rscript lariviere_2014.R <dir holding data_CWC_04.csv> <output dir>
##
##397 respondents in valuation workshops, 12 tasks x 3 alternatives: two protection programmes (alt 1, 2) and the current
##situation (alt 3), which the card shows with its own levels, so it is a profile and there is no opt-out.
##LEVEL TEXT: the English version of the choice card (Aanesen et al. 2015, accepted manuscript, Figure A1), and Table 1
##there for the two commercial levels the example card does not show ("Attractive for the fisheries", "Attractive for
##oil/gas activities"). The survey was run in Norwegian. The card had ONE row for commercial activities, which the authors
##split into two dummies (comm = oil/gas, fish = fisheries; footnote 3): put together again here.
##The questionnaire in the deposit is an earlier draft (6 cards, 5 attributes, other amounts) and is not used for levels.
##Costs: thousand NOK in the file. Batch 1 (16 pilot respondents) saw 100/400/800/1600 kr, the others 100/200/500/1000.
##Unanswered tasks: 81 tasks marked out = 1 keep their rows with choice NA. 5 further people answered no card and are not
##in the deposit (article).
##task = CS, profile = alt (both in the deposit).
##Covariates: cov_gender_code (F1sex 1/2, no labels in the deposit), cov_age (0 in the file = missing, 2 respondents: NA), cov_education (F5edu 1-4, answer options of
##the draft questionnaire in their order, as the article's Table 2: 1 = only obligatory ... 4 = higher degree; one
##stray 5 is NA), cov_batch, cov_quiz_score (0-8), cov_told_score (1 = told the quiz score before the tasks, the
##experiment of the article; = 1 - Treatment). Other survey answers are not kept.
##N vs paper: 397 respondents, 4,683 answered tasks, as in the article.
suppressMessages(library(data.table))
a <- commandArgs(TRUE); x <- fread(file.path(a[1], "data_CWC_04.csv"))
stopifnot(nrow(x) == 14292, uniqueN(x$id) == 397, x[, .N, .(id, CS)][, all(N == 3)],
  x[, .(s = sum(ANS), o = out[1]), .(id, CS)][, all(s == 1 - o)],
  x[alt == 3, all(size == 2.445 & comm == 0 & fish == 0 & hab == 0 & cost == 0)], x[alt != 3, all(size %in% c(5, 10) & cost > 0)])
edu <- c("Primary and secondary school (0-9 years)", "High school (10-12 years)",
  "University college, technical high school, University lower degree (13-15 years)", "University, higher degree (more than 15 years)")
d <- x[, .(id = as.integer(id), task = as.integer(CS), profile = as.integer(alt), choice = ifelse(out == 1, NA_integer_, as.integer(ANS)),
  attr_size_protected_area = fcase(size == 2.445, "2.445 km2", size == 5, "5.000 km2", size == 10, "10.000 km2"),
  attr_commercial_attractiveness = fcase(alt == 3, "Somewhat attractive for oil/gas and fisheries",
    comm == 1 & fish == 1, "Attractive for oil/gas and fisheries", comm == 1, "Attractive for oil/gas activities",
    fish == 1, "Attractive for the fisheries", default = "No, not attractive for any commercial activities"),
  attr_habitat_for_fish = fcase(alt == 3, "Some importance", hab == 1, "Important", default = "Not important"),
  attr_cost = fifelse(cost == 0, "0", paste0(round(cost * 1000), " kr/year")),
  cov_gender_code = as.integer(F1sex), cov_age = fifelse(age == 0, NA_integer_, as.integer(age)), cov_education = fifelse(F5edu %in% 1:4, edu[F5edu], NA_character_),
  cov_batch = as.integer(Batch), cov_quiz_score = as.integer(Score), cov_told_score = 1L - as.integer(Treatment))]
stopifnot(!anyNA(d[, .SD, .SDcols = patterns("^attr_")]), d[!is.na(choice), .N] / 3 == 4683, d[, all(is.na(cov_age) | cov_age >= 18)])
setorder(d, id, task, profile)
fwrite(d, file.path(a[2], "lariviere_2014_coral_norway.csv"))
