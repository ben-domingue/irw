##EU climate policy choice experiment (Czech Republic, United Kingdom, Poland) from
##Scasny, M., Zverinova, I., Czajkowski, M., Kysela, E., & Zagorska, K. (2017). Public acceptability of climate change
##mitigation policies: a discrete choice experiment. Climate Policy, 17(sup1), S111-S130.
##https://doi.org/10.1080/14693062.2016.1248888
##Data: Zenodo doi:10.5281/zenodo.25327501, CC BY 4.0. Files read: data/main_dce1_all.csv, codes from README.md; UK education
##labels from docs/questionnaire_codebook_UK.csv (question EDUCAT).
##Usage: Rscript scasny_2017.R <dir holding main_dce1_all.csv> <output dir>
##
##Online (CAWI) and personal (CAPI) interviews, 6 tasks x 3 alternatives: policy A, policy B and the current policy. The
##current policy is shown with its own levels, so it is a profile and there is no opt-out; one choice in every task.
##ONE TABLE PER COUNTRY: costs were shown in national currency at different amounts, so the level text differs by country.
##LEVEL TEXT (English): the example choice card and Table 2 of the working paper (WNE 11/2016 (202)). Two further rows of the
##card (temperature increase by 2100; likely impacts mild / moderate / severe) follow one to one from the target and are not
##stored as attributes. The card seen is the UK one ("GBP sign 130"); the Czech and Polish amounts are written here with the
##currency code. cost1 = amount shown, per household and month.
##TRAP: in the Czech pilot the codes 0 and 1 of `distrib` are swapped (the authors' script recodes them first). The dummies
##dc_linear / dc_lumpsum / dc_progres / dc_emis are right in every wave and are used here; with them the current policy is
##"everyone pays the same income percentage" everywhere except the Czech pilot, where it is "everyone pays the same amount".
##(The article's Table 2 gives "same amount" for the current policy; its choice card and the main-wave data do not.)
##task = order of the choice sets within the respondent in the file and profile = row order: both inferred (the order of
##tasks was randomized; the file does not say whether it keeps the order shown).
##Kept: all 5,452 respondents, including the last pilot round (cov_main_wave = 0; its cost amounts differ) and speeders. The
##article analyses filter_FIN2 = 1: 4,098 (CZ 1,581, UK 1,251, PL 1,266), kept as cov_article_sample.
##Covariates: cov_gender (1 female, 2 male), cov_birth_year, cov_age, cov_education (UK) / cov_education_code (CZ, PL: national
##codes without labels in the deposit), cov_duration_sec (tsum: interview length, outlying section times replaced by medians
##by the authors), cov_speeder, cov_personal_interview (capi), cov_info_shown (QROTATE), cov_info_type_code (QTTAB, set only
##when information was shown).
suppressMessages(library(data.table))
a <- commandArgs(TRUE); x <- fread(file.path(a[1], "main_dce1_all.csv"), na.strings = c("", "NaN", "NA"))
x[, `:=`(task = frank(pid, ties.method = "dense"), n = .N), ourID][, profile := seq_len(.N), pid]
stopifnot(nrow(x) == 98136, uniqueN(x$ourID) == 5452, all(x$n == 18), x[, .N, pid][, all(N == 3)], x[, sum(decision), pid][, all(V1 == 1)],
  x[, all((SQ == 1) == (profile == 3))], x[SQ == 1, all(target == 0 & burden == 0 & cost1 == 0)], x[SQ == 0, all(cost1 > 0)],
  x[, all(dc_linear + dc_lumpsum + dc_progres + dc_emis == 1)], x[, all(target20 + target40 + target80 == 1)],
  x[filter_FIN2 == 1, uniqueN(ourID), country][order(country), V1] == c(1581, 1251, 1266), x[filter_FIN2 == 1, all(QMAINWAVE == 1)])
swap <- x$QMAINWAVE == 0 & x$country == 1
code <- fcase(x$dc_linear == 1, 0L, x$dc_lumpsum == 1, 1L, x$dc_progres == 1, 2L, x$dc_emis == 1, 3L)
stopifnot(all(code[!swap] == x$distrib[!swap]), all(code[swap] == c(1L, 0L, 2L, 3L)[x$distrib[swap] + 1L]))
uk_edu <- c("No qualifications, and left school before the age 14 inclusive",
  "One or more of the following: CSEs below Grade 1; GCSEs Grades A-C or below or equivalent, O Levels, NVQ Level 1; GNVQ or GSVQ Foundation Level; BTEC or SCOTVEC First or General Certificate RSA Levels 1-3 City & Guilds Part 1 YT or YTP Certificate",
  "No qualifications, and left school after the age of 14",
  "One or more A Levels or AS Levels; One or more SCE Higher Grade; Scottish Certificate of Sixth Year Studies",
  "NVQ Level 3; GNVQ or GSVQ Advanced Level",
  "One or more of the following: NVQ Level 2; GNVQ Intermediate Level; BTEC or SCOTVEC First or General Diploma, RSA Diploma, City & Guilds Part 2",
  "Higher Education Access Course, or equivalent qualification",
  "NVQ Level 4 - 5 or equivalent; HNC or HND; Diploma in Higher Education; Teaching qualification, e.g. Teaching Certificate, PGCE Nursing qualification RSA Higher Diploma",
  "First degree: BA or BSc, or equivalent qualification", "Higher degree, e.g. MA, MBA, MSc, Mphil or equivalent qualification", "Doctorate: PhD or DPhil")
for (k in 1:3) {
  iso <- c("cz", "gb", "pl")[k]
  y <- x[country == k]
  d <- y[, .(id = match(ourID, sort(unique(ourID))), task = as.integer(task), profile = as.integer(profile), choice = as.integer(decision),
    attr_emission_target = c("20% reduction by 2020", "40% reduction by 2030", "80% reduction by 2050")[target + 1L],
    attr_cost_sharing_eu = c("richer states pay more", "states with higher population pay more", "higher emitting states pay more")[burden + 1L],
    attr_cost_sharing_citizens = fcase(dc_linear == 1, "everyone pays the same income percentage", dc_lumpsum == 1, "everyone pays the same amount",
      dc_progres == 1, "the rich pay a higher income percentage", dc_emis == 1, "those who emit more pay more"),
    attr_monthly_cost = if (k == 2) paste0("\u00a3", cost1) else paste(cost1, c("CZK", "", "PLN")[k]),
    cov_gender = c("female", "male")[gender], cov_birth_year = as.integer(year), cov_age = as.integer(age), cov_education_code = as.integer(edu),
    cov_duration_sec = tsum, cov_speeder = as.integer(speeder), cov_personal_interview = as.integer(capi), cov_main_wave = as.integer(QMAINWAVE),
    cov_article_sample = as.integer(filter_FIN2), cov_info_shown = as.integer(QROTATE), cov_info_type_code = fifelse(QROTATE == 1, as.integer(QTTAB), NA_integer_))]
  if (k == 2) { d[, cov_education_code := NULL]; d[, cov_education := uk_edu[y$edu]] }
  stopifnot(!anyNA(d[, .SD, .SDcols = patterns("^attr_")]))
  setorder(d, id, task, profile)
  fwrite(d, file.path(a[2], paste0("scasny_2017_climate_policy_", iso, ".csv")))
}
