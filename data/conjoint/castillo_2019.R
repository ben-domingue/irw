##Urdaibai Biosphere Reserve management choice experiment (Basque Country, Spain) from
##Castillo-Eguskitza, N., Hoyos, D., Onaindia, M., & Czajkowski, M. (2019). Unraveling local preferences and willingness to
##pay for different management scenarios: A choice experiment to biosphere reserve management. Land Use Policy, 88, 104200.
##https://doi.org/10.1016/j.landusepol.2019.104200
##Data: Zenodo doi:10.5281/zenodo.25327330, CC BY 4.0. Files read: data/basque_data_3.csv, codes from data/codebook_es.csv.
##Usage: Rscript castillo_2019.R <dir holding basque_data_3.csv> <output dir>
##
##266 residents interviewed face to face (August-October 2016, in Spanish or Basque), 6 tasks x 3 alternatives: the current
##situation (alternative 1) and two programmes. The current situation is shown with its own levels, so it is a profile and
##there is no opt-out; exactly one alternative is chosen in every task.
##LEVEL TEXT: the English translation of the choice card (working paper WNE 5/2019 (290), Figure 2 and Table 1). On the card
##the levels of water quality and native forest were shown as maps with this text. The file's 0/1 dummies are turned back
##into levels; AGR_0, BIO_0 and AUTOC_0 (the original level values) are checked against them.
##task = CSET, profile = ALTI (both in the deposit).
##Covariates: cov_gender (SEXO 1 hombre, 0 mujer), cov_age_group (EDAD), cov_education (ESTUD), cov_block (BLOC),
##cov_protest_reason_code (PROTES_2, main reason for choosing the current situation; no labels in the deposit).
##The authors' models leave out 77 respondents whose code is 6-9 (189 left): kept here.
##N vs paper: 266 interviews, as in the paper.
suppressMessages(library(data.table))
a <- commandArgs(TRUE); x <- fread(file.path(a[1], "basque_data_3.csv"), na.strings = c("", "NaN", "NA"))
stopifnot(nrow(x) == 4788, uniqueN(x$NUM) == 266, x[, .N, .(NUM, CSET)][, all(N == 3)], x[, sum(ANS), .(NUM, CSET)][, all(V1 == 1)],
  x[ALTI == 1, all(AGR1 + AGR2 + BIO1 + BIO2 + WAT1 + WAT2 + NAT1 + NAT2 + REC1 + REC2 + COST == 0)],
  x[, all(abs(AGR_0 - fcase(AGR1 == 1, .02, AGR2 == 1, .05, default = .005)) < 1e-9)],
  x[, all(BIO_0 == fcase(BIO1 == 1, 15, BIO2 == 1, 25, default = 5))],
  x[, all(abs(AUTOC_0 - fcase(NAT1 == 1, .3, NAT2 == 1, .4, default = .17)) < 1e-9)],
  x[, all((Protest == 1) == (PROTES_2 %in% 6:9))])
d <- x[, .(id = as.integer(NUM), task = as.integer(CSET), profile = as.integer(ALTI), choice = as.integer(ANS),
  attr_organic_farming = fcase(AGR1 == 1, "2%", AGR2 == 1, "5%", default = "0.5%"),
  attr_biodiversity_protection = fcase(BIO1 == 1, "15 species protected", BIO2 == 1, "25 species protected", default = "5 species protected"),
  attr_water_quality = fcase(WAT1 == 1, "Better", WAT2 == 1, "Optimum", default = "No changes"),
  attr_native_forest = fcase(NAT1 == 1, "30%", NAT2 == 1, "40%", default = "17%"),
  attr_recreation = fcase(REC1 == 1, "Better", REC2 == 1, "Optimum", default = "No changes"),
  attr_cost = paste0(COST, " \u20ac"),
  cov_gender = fcase(SEXO == 1, "male", SEXO == 0, "female"),
  cov_age_group = c("18-30", "31-45", "46-60", "61-75", ">76")[EDAD],
  cov_education = c("Primaria", "Medio", "Superior", "Ninguno")[ESTUD],
  cov_block = as.integer(BLOC), cov_protest_reason_code = as.integer(PROTES_2))]
stopifnot(!anyNA(d[, .SD, .SDcols = patterns("^attr_")]))
setorder(d, id, task, profile)
fwrite(d, file.path(a[2], "castillo_2019_urdaibai_reserve.csv"))
