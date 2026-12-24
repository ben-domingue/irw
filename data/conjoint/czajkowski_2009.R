##Bialowieza Forest biodiversity choice experiment (Poland, 2007) from
##Czajkowski, M., Buszko-Briggs, M., & Hanley, N. (2009). Valuing changes in forest biodiversity. Ecological Economics, 68(12),
##2910-2917. https://doi.org/10.1016/j.ecolecon.2009.06.016
##Data: Zenodo doi:10.5281/zenodo.25134376, CC BY 4.0. The same survey is deposited again as doi:10.5281/zenodo.25325065
##(package of Czajkowski & Hanley 2009, Environmental and Resource Economics, https://doi.org/10.1007/s10640-009-9299-z), whose
##CSV version of the same file is read here: data/w6-spi.csv. Labels: data/PB_zbior_danych.sav (value labels) and
##questionnaire/K1..K8_karty.pdf (choice cards).
##Usage: Rscript czajkowski_2009.R <dir holding w6-spi.csv> <output dir>
##
##Face-to-face survey, June 2007, nationwide quota sample of 400 adults; 4 tasks x 3 alternatives (A no change, B extension of
##the national park, C another form of protection). A is shown with its own levels, so it is a profile. The answer sheet also
##offered "Nie chce nic placic" (I do not want to pay anything): code 4 of V16/V20/V24/V28, 387 of 1,600 tasks. It picks no
##profile: opt-out (choice = 0 on the three profiles; the file has no chosen row there).
##LEVEL TEXT: Polish, from the choice cards. The cards of version K3 are missing from the deposit; the levels of the other
##seven versions (28 cards) were read from the PDFs and all agree with the data.
##Design: 8 fixed versions of 4 cards (cov_version = V15).
##task = tabelka (Tabela 1-4 on the cards), profile = alternatywa (columns A, B, C).
##Covariates: cov_gender (V47 1 man, 2 woman), cov_birth_year (V48, two-digit year of birth, + 1900), cov_education (V52).
##Income, household and attitude answers are not kept.
##N vs paper: 400 respondents.
suppressMessages(library(data.table))
a <- commandArgs(TRUE); x <- fread(file.path(a[1], "w6-spi.csv"))
x[, ans := fcase(tabelka == 1, V16, tabelka == 2, V20, tabelka == 3, V24, tabelka == 4, V28)]
stopifnot(nrow(x) == 4800, uniqueN(x$V1) == 400, x[, .N, .(V1, tabelka)][, all(N == 3)], all(x$ans %in% 1:4),
  x[, all(CHOICE == (ans == alternatywa))], x[, all(NAT0 + NAT1 + NAT2 == 1 & GAT0 + GAT1 + GAT2 == 1 & EL0 + EL1 + EL2 + EL3 == 1)],
  x[alternatywa == 1, all(NAT0 == 1 & GAT0 == 1 & EL0 == 1 & FEE == 0)], uniqueN(x[, .(V15, tabelka, alternatywa, NAT1, NAT2, GAT1, GAT2, EL1, EL2, EL3, FEE)]) == 96)
edu <- c("Niepe\u0142ne podstawowe", "Podstawowe", "Zasadnicze zawodowe", "Niepe\u0142ne \u015brednie", "\u015arednie og\u00f3lnokszta\u0142c\u0105ce",
  "\u015arednie zawodowe", "Pomaturalne", "Niepe\u0142ne wy\u017csze", "Wy\u017csze")
d <- x[, .(id = as.integer(V1), task = as.integer(tabelka), profile = as.integer(alternatywa), choice = as.integer(CHOICE),
  attr_protection_form = c("Brak zmian", "Rozszerzenie Parku Narodowego", "Inna forma ochrony")[alternatywa],
  attr_natural_processes = fcase(NAT0 == 1, "bez zmian \u2013 ochrona naturalnych proces\u00f3w na 16% powierzchni Puszczy",
    NAT1 == 1, "cz\u0119\u015bciowa poprawa \u2013 ochrona naturalnych proces\u00f3w na 30% powierzchni Puszczy",
    NAT2 == 1, "znaczna poprawa \u2013 ochrona naturalnych proces\u00f3w na 60% powierzchni Puszczy"),
  attr_rare_species = fcase(GAT0 == 1, "bez zmian - spadek liczebno\u015bci gro\u017c\u0105cy wygini\u0119ciem",
    GAT1 == 1, "cz\u0119\u015bciowa poprawa - utrzymanie i lepsza kondycja istniej\u0105cych stanowisk",
    GAT2 == 1, "znaczna poprawa - utrzymanie i lepsza kondycja istniej\u0105cych stanowisk i tworzenie nowych"),
  attr_forest_elements = fcase(EL0 == 1, "bez zmian - brak niekt\u00f3rych element\u00f3w lasu i dalszy spadek jako\u015bci istniej\u0105cych",
    EL1 == 1, "niewielka poprawa - odtworzenie zdegradowanych element\u00f3w na 10% powierzchni Puszczy",
    EL2 == 1, "cz\u0119\u015bciowa poprawa - odtworzenie zdegradowanych element\u00f3w na 30% powierzchni Puszczy",
    EL3 == 1, "znaczna poprawa - odtworzenie zdegradowanych element\u00f3w na 60% powierzchni Puszczy"),
  attr_yearly_tax_increase = paste0(FEE, " z\u0142"),
  cov_gender = c("male", "female")[V47], cov_birth_year = 1900L + as.integer(V48), cov_education = edu[V52], cov_version = as.integer(V15))]
stopifnot(!anyNA(d[, .SD, .SDcols = patterns("^attr_")]), d[, sum(choice), .(id, task)][, sum(V1 == 0)] == 387)
setorder(d, id, task, profile)
fwrite(d, file.path(a[2], "czajkowski_2009_bialowieza_forest.csv"))
