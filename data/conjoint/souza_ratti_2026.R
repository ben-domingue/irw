##Threshold bonus for permanent set-aside, Danish farmers, from
##Souza-Ratti, P. (2026). Danish nationwide data on farmers' adoption of a threshold bonus associated with a permanent
##extensification scheme, individual characteristics, risk attitudes and social influences (Version 2) [Data set]. figshare.
##https://doi.org/10.6084/m9.figshare.35076499.v2, CC BY 4.0 (licence as registered with DataCite; the figshare API returns it
##blank). File read: Dataset_public_eng.csv; wording from Supplementary material - Questionnaire.pdf.
##Usage: Rscript souza_ratti_2026.R <dir with the file> <output dir>
##
##Online survey, December 2025 - January 2026, 447 farmers with at least 30 ha, 6 tasks x 2 contracts.
##"Keep business as usual" is shown without levels (a dash in every row), so it is the opt-out: trial_optout = 1 and choice = 0
##on both contracts (2,161 of 2,682 tasks).
##trial_hectares_enrolled: hectares the farmer would enrol under the chosen contract (asked only after choosing one).
##LEVEL TEXT: English version of the card (Table B2 of the questionnaire); farmers saw Danish. The words for a
##consultant's recommendation follow the peer-farmer cell of that card. The data hold 75 ha where the questionnaire lists 77 ha; the data are kept.
##Farm area (total, owned, rented) and number of employees are in the deposit and not kept.
##The derived risk score is not kept.
suppressMessages(library(data.table))
a <- commandArgs(TRUE); x <- fread(file.path(a[1], "Dataset_public_eng.csv"), encoding = "UTF-8", na.strings = c("", "NA"))
stopifnot(nrow(x) == 2682, uniqueN(x$resp_id) == 447, all(x$choice %in% 1:3), x[, .N, .(resp_id, task)][, all(N == 1)])
n1 <- function(v) as.integer(sub(" .*", "", v)); kr <- function(v) paste(formatC(v, format = "d", big.mark = ","), "DKK/ha")
d <- rbindlist(lapply(1:2, function(k) { g <- function(v) x[[paste0(v, "_", k)]]
  stopifnot(all(paste(g("rec_cons"), g("rec_farm")) %in% c("-1 -1", "1 0", "0 1")))
  data.table(id = x$resp_id, task = x$task, profile = k, choice = as.integer(x$choice == k),
    attr_recommendation = fcase(g("rec_cons") == 1, "This contract has been recommended by a consultant", g("rec_farm") == 1, "This contract has been recommended by a peer farmer", default = "None"),
    attr_threshold_bonus = kr(g("bonus")), attr_minimum_coordinated_area = paste(g("min_req"), "ha"), attr_compensation = kr(g("comp")),
    trial_optout = as.integer(x$choice == 3), trial_hectares_enrolled = fifelse(x$choice == 3, NA_real_, as.numeric(as.matrix(x[, paste0("land_enrolled_", 1:6), with = FALSE])[cbind(seq_len(nrow(x)), x$task)])),
    cov_block = x$version, cov_age = x$House_Age, cov_agricultural_education = x$House_AgriEdu, cov_scheme_experience = x$House_AesExp, cov_farm_type = x$Stru_FarType,
    cov_income_source = x$IncSat_IncSource, cov_income_satisfaction = x$IncSat_Overall, cov_risk_willingness = x$risk_overall, cov_risk_less_farmland = x$risk_ReduLand,
    cov_risk_income_loss = x$risk_ReduIncome, cov_risk_low_compensation = x$risk_LowComp, cov_risk_grassland = x$risk_grassland, cov_risk_rewetting = x$risk_wetland,
    cov_policy_may_change = n1(x$risk_PolScen), cov_knows_no_farmer = n1(x$risk_NoKnownPeer), cov_knows_enrolled_farmers = x$Soc_PeerAdo,
    cov_network_participation_important = n1(x$Soc_PeerAdoImp), cov_greener_than_others = n1(x$Soc_BetEnvPerf), cov_impress_farmers = n1(x$Soc_ImpPeer),
    cov_bothered_if_others_earn_more = n1(x$Soc_WorseInc), cov_follow_other_farms = n1(x$Soc_PeerAdoInf)) }))
stopifnot(x[choice == 3, all(as.matrix(.SD) >= 0), .SDcols = patterns("^land_enrolled")], !anyNA(d[, .SD, .SDcols = patterns("^attr_")]))
setorder(d, id, task, profile); fwrite(d, file.path(a[2], "souza_ratti_2026_threshold_bonus.csv"))
