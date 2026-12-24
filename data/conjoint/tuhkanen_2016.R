##Estonian marine waters choice experiment from
##Tuhkanen, H., Piirsalu, E., Nommann, T., Karloseva, A., Nommann, S., Czajkowski, M., & Hanley, N. (2016). Valuing the benefits
##of improved marine environmental quality under multiple stressors. Science of the Total Environment, 551-552, 367-375.
##https://doi.org/10.1016/j.scitotenv.2016.02.011
##Data: Zenodo doi:10.5281/zenodo.25327951, CC BY 4.0. File read: data/EE2_data_01.csv; codes from README.md.
##Usage: Rscript tuhkanen_2016.R <dir holding EE2_data_01.csv> <output dir>
##Not the survey of karlosheva_2016_offshore_wind_mpa (wind farms and protected areas, other attributes).
##
##700 Estonian residents online (pilot and main survey, 2013), 12 tasks x 3 alternatives: A, B and "No additional actions"
##(ALT 3), which the card shows with its own levels, so it is a profile and there is no opt-out; one choice in every task.
##LEVEL TEXT: English version of the choice card and Table 1 of the working paper (WNE 41/2015 (189)). The survey was in Estonian
##or Russian. The words were explained in the questionnaire as: spills very often = more than once in 2 years, often = once
##in 10, sometimes = once in 150, rarely = once in 300 years; reaching the shore very high = 99%, high = 75%, average = 50%,
##low = 25%; new species often = 1 in 1.5 years, rarely = 1 in 15-20 years, in exceptional cases = at most 1 in 50 years.
##Cost: the card's row is "Annual cost to your household (EUR)"; the unit is added to the number.
##task = CT, profile = ALT (both in the deposit). The design was updated between the phases (cov_phase 1 pilot, 2-3 main).
##Covariates: cov_birth_year (q39), cov_gender_code (q40), cov_language_code (Keel), cov_block, cov_phase, cov_survey_weight (Kaal),
##cov_q18_code and cov_q19_code (the questions behind the authors' protest rule). No labels for the codes in the deposit.
##The authors' models leave out protest answers (q18 = 2 and q19 = 3 or 6): 150 respondents, 550 left. All 700 are kept.
suppressMessages(library(data.table))
a <- commandArgs(TRUE); x <- fread(file.path(a[1], "EE2_data_01.csv"))
stopifnot(nrow(x) == 25200, uniqueN(x$ID_new) == 700, x[, .N, .(ID_new, CT)][, all(N == 3)], x[, sum(ANS), .(ID_new, CT)][, all(V1 == 1)],
  x[ALT == 3, all(FOIL == 0 & POIL == 0 & WQ == 0 & IS == 0 & C == 0)], x[ALT != 3, all(C %in% c(2, 5, 10, 20))],
  uniqueN(x[!(q18 == 2 & q19 %in% c(3, 6)), ID_new]) == 550)
d <- x[, .(id = as.integer(ID_new), task = as.integer(CT), profile = as.integer(ALT), choice = as.integer(ANS),
  attr_large_scale_pollution = c("very often", "often", "sometimes", "rarely")[FOIL + 1L],
  attr_pollution_reaches_shore = c("very high", "high", "average", "low")[POIL + 1L],
  attr_water_quality = c("poor", "moderate", "good")[WQ + 1L],
  attr_new_nonindigenous_species = c("often", "rarely", "in exceptional cases")[IS + 1L],
  attr_annual_cost = paste(C, "EUR"),
  cov_birth_year = as.integer(q39), cov_gender_code = as.integer(q40), cov_language_code = as.integer(Keel), cov_block = as.integer(block),
  cov_phase = as.integer(phase), cov_survey_weight = Kaal, cov_q18_code = as.integer(q18), cov_q19_code = as.integer(q19))]
stopifnot(!anyNA(d[, .SD, .SDcols = patterns("^attr_")]))
setorder(d, id, task, profile)
fwrite(d, file.path(a[2], "tuhkanen_2016_estonian_marine.csv"))
