##Adaptation of vineyards to climate change, Etna winegrowers, from
##Signorello, G., & Giuffrida, L. (2026). Replication package for "Climate change perceptions, vineyard structure and the compensation
##required to adapt: a choice experiment with Etna winegrowers (Italy)" (version 1.0). Zenodo. https://doi.org/10.5281/zenodo.24138015
##CC BY 4.0. Files read: data/etna_choices_long.csv and data/etna_respondents.csv; wording from data/codebook.md.
##Usage: Rscript signorello_2026.R <data dir> <output dir>
##
##Interviews by an agronomist, January - March 2023, 120 registered growers, 6 tasks x 2 strategies plus "neither" (no levels):
##trial_optout = 1 and choice = 0 on both. Two fixed blocks of six tasks.
##LEVEL TEXT: the Italian card is not in the deposit; levels are the English wording of the codebook.
##Kept of the respondent file: block and the three judgments of climate change and eruptions. Vineyard structure, experience and
##adaptation practices are in the deposit and not kept.
suppressMessages(library(data.table)); a <- commandArgs(TRUE)
x <- fread(file.path(a[1], "etna_choices_long.csv")); r <- fread(file.path(a[1], "etna_respondents.csv"))
stopifnot(uniqueN(x$id) == 120, nrow(x) == 2160, x[, sum(choice), .(id, task)][, all(V1 == 1)], !anyDuplicated(r$id))
part <- function(p, t) { stopifnot(all(p + t <= 1)); fcase(t == 1, "Whole vineyard", p == 1, "Part of the vineyard", default = "None") }
x[, trial_optout := as.integer(sum(choice[alt == 3])), .(id, task)]; j <- c("Detrimental", "Beneficial", "Don't know"); x <- merge(x[alt < 3], r[, .(id, q11, q12, q13)], by = "id")
d <- x[, .(id, task, profile = alt, choice, attr_emergency_irrigation = part(irr_p, irr_t), attr_natural_products_at_veraison = part(org_p, org_t),
  attr_shading_nets = part(shd_p, shd_t), attr_replanting_on_tolerant_rootstocks = c("No", "Yes")[repl + 1], attr_annual_payment = paste0("\u20ac", formatC(pay * 1000, format = "d", big.mark = ","), " per hectare"),
  trial_optout, cov_block = block, cov_climate_effect_etna_viticulture = j[q11], cov_climate_effect_own_business = j[q12],
  cov_eruption_concern = c("Not at all", "Slightly", "Moderately", "Very")[q13])]
stopifnot(!anyNA(d)); setorder(d, id, task, profile); fwrite(d, file.path(a[2], "signorello_2026_etna_vineyards.csv"))
