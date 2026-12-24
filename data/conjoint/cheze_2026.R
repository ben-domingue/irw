##Advanced biofuels in France, choice experiment with a split sample, from the replication package of
##Cheze, B., Richard, T., & Gastineau, P. Do respondents integrate multiple monetary attributes? Evidence from a split-sample
##discrete choice experiment. Energy Economics, manuscript ENEECO-D-25-03014R2.
##Data: figshare doi:10.6084/m9.figshare.35464915, CC BY 4.0 as registered with DataCite.
##Files read: data/raw/CE4att.dta and data/raw/CE5att.dta; wording from DATA_DICTIONARY.md.
##Usage: Rscript cheze_2026.R <data/raw dir> <output dir>
##
##Online survey, March 2018, France, 2,023 respondents, 5 tasks x 3 alternatives: two biofuel policies and the status quo. The status quo
##is shown with its own levels, so it is a profile and there is no opt-out; one choice in every task.
##ONE TABLE for the two random halves (cov_treatment): the five-attribute half also saw the fuel expenditure, which the four-attribute
##half was never shown: "(not shown)". Two blocks of five tasks in each half; the task order was fixed.
##LEVEL TEXT: the French card is not in the deposit; levels are the English wording of the data dictionary. Fuel expenditure is
##100 euros per 1,000 km minus the saving stored in prix_vente, which is how the dictionary says the card showed it.
##Kept: everyone (997 and 1,026). The article drops the 36 respondents who are missing from the second questionnaire file
##(972 and 1,015). That file is not read here, so they are not flagged.
##Not kept: income and kilometres driven. cov_region is NA for 30 rows where no region is marked.
suppressMessages({library(data.table); library(haven)})
a <- commandArgs(TRUE); rd <- function(f) as.data.table(lapply(read_dta(file.path(a[1], f)), as.numeric))
x <- rbind(rd("CE4att.dta")[, tr := "four attributes"], rd("CE5att.dta")[, tr := "five attributes"], fill = TRUE)
stopifnot(uniqueN(x$id) == 2023, x[, .N, .(id, num_cart)][, all(N == 3)], x[, sum(y), .(id, num_cart)][, all(V1 == 1)],
          x[num_alt == 3, all(contribution == 0 & emission == 0 & agricole == 0 & alimentaire == 0)], x[tr == "four attributes", all(is.na(prix_vente))])
pick <- function(cols, labs) { m <- as.matrix(x[, ..cols]); fifelse(rowSums(m) == 1, labs[max.col(m, "first")], NA_character_) }
yn <- c("No", "Yes")
d <- x[, .(id, task = num_cart, profile = num_alt, choice = y,
  attr_annual_contribution = paste("\u20ac", contribution, sep = ""), attr_fuel_expenditure = fifelse(is.na(prix_vente), "(not shown)", paste0("\u20ac", 100 - prix_vente, " per 1,000 km")),
  attr_emission_reduction = paste0(emission, "%"), attr_support_agriculture = yn[agricole + 1], attr_impact_food_prices = yn[alimentaire + 1],
  cov_treatment = tr, cov_block = block, cov_gender = fifelse(femme == 1, "female", "male"),
  cov_age_group = pick(c("jeune", "jeune_adulte", "adulte", "vieux"), c("18-29", "30-44", "45-59", "60 and over")),
  cov_occupation = pick(c("csp_sup", "csp_moy", "csp_inf", "csp_retraite", "csp_inactif"), c("Higher", "Intermediate", "Lower", "Retired", "Other without occupation")),
  cov_education = pick(c("diplome_aucun", "diplome_bepc", "diplome_bac", "diplome_licence", "diplome_master", "diplome_doctorat"), c("None", "Lower secondary", "Upper secondary", "Bachelor", "Master", "PhD")),
  cov_region = pick(c("north", "paris", "paris_bassin", "east", "west", "mediterranee", "south_west", "south_east"), c("North", "Paris", "Paris basin", "East", "West", "Mediterranean", "South-west", "South-east")),
  cov_environmental_member = asso_donateur, cov_n_vehicles = c("None", "One", "Two", "Three or more")[nb_vehicule])]
print(colSums(is.na(d))); setorder(d, id, task, profile); fwrite(d, file.path(a[2], "cheze_2026_biofuels.csv"))
