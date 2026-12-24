##Farmers' preferences for integrated pest management (SUPPORT project), 10 European countries x 8 crops, from
##Miriti, P. K., Akter, S., Finger, R., Sciffer, C., Wauters, E., et al. (2026). Data collection on farmers' preferences for
##integrated pest management (IPM) practices in European agriculture [Data set]. Zenodo.
##https://doi.org/10.5281/zenodo.23101725, CC BY 4.0. Files read: SUPPORT_DCE_data.zip, unpacked (25 country-crop folders).
##Usage: Rscript miriti_2026.R <dir holding the 25 folders> <output dir>
##
##Online survey, 6 tasks x 2 options (A, B), forced choice, no opt-out. One table: the design and the level codes are the same in
##all 25 files; cov_country and cov_crop say which file a respondent comes from.
##ID: the file's `id` is NOT unique. In 14 files a second respondent carries an id used earlier (another place in the file,
##other answers). Every respondent is 12 consecutive rows (checked), so id = running number of the block of 12 rows; this gives
##the respondent counts of the README (3,199). The file's id is not kept.
##LEVEL TEXT (English; farmers saw their national language): Table A3 of Miriti et al. (2026, Sustainable Development; copy at
##doi:10.5281/zenodo.20783832), which describes the same experiment among the German and Polish potato farmers. The codebooks
##label ipmadvspprt "2: Public; 3: Public" in all 25 files; level 3 is "private bodies" in that table.
##One profile (a Dutch apple grower) has blank levels; they are filled from the other
##respondents who saw the same block, task and option. One Swiss wheat grower has the levels of another block than
##the one recorded; the row's own levels are kept.
##Attitude items: 1 strongly disagree - 5 strongly agree; 0 = "I don't know", stored as NA. Farm income per ha is
##open text in national currency with implausible values and is not kept.
##NOTE ON DATA QUALITY: 21 Spanish forms (17 strawberry, 4 grape) have the same answers throughout: attitudes alternating 5, 4,
##5, 4, ..., income 1000 and Option A in every task. They are kept.
suppressMessages(library(data.table))
a <- commandArgs(TRUE); f <- sort(list.files(a[1], "^SUPPORT_.*[.]csv$", recursive = TRUE, full.names = TRUE)); stopifnot(length(f) == 25)
x <- rbindlist(lapply(f, function(p) { d <- fread(p, na.strings = c("", "NA")); d[, `:=`(file = sub(".csv", "", basename(p), fixed = TRUE), row = .I)]; d }), fill = TRUE)
x[, id := .GRP, .(file, (row - 1L) %/% 12L)]
stopifnot(nrow(x) == 38388, uniqueN(x$id) == 3199, x[, identical(as.integer(cno), rep(1:6, each = 2)) && identical(as.integer(alt), rep(1:2, 6)), id][, all(V1)],
  x[, sum(choice), .(id, cno)][, all(V1 == 1)])
L <- c("ipmadvspprt", "pscdrctn", "timeflly", "frmincme", "prodloss")
b <- which(is.na(x$ipmadvspprt)); stopifnot(length(b) == 1, all(is.na(x[b, ..L])))
s <- unique(x[-b][x[b, .(file, block, cno, alt)], on = .(file, block, cno, alt), ..L]); if (!nrow(s) || anyNA(s)) s <- unique(x[-b][x[b, .(block, cno, alt)], on = .(block, cno, alt)][file != "SUPPORT_CHdata_wheat", ..L])
stopifnot(nrow(s) == 1, !anyNA(s)); x[b, (L) := s]
cc <- c(IT = "IT", NL = "NL", PL = "PL", GR = "GR", ES = "ES", DA = "DK", RO = "RO", CH = "CH", BE = "BE", DE = "DE")
d <- x[, .(id, task = as.integer(cno), profile = as.integer(alt), choice = as.integer(choice),
  attr_advisory_support = c("No support", "Public bodies", "Private bodies")[ipmadvspprt], attr_pesticide_residue_reduction = c("Small", "Substantial")[pscdrctn],
  attr_time_to_transition = paste("In", timeflly, "years"), attr_farm_income = c("No change", "5% decrease", "5% increase")[frmincme],
  attr_production = c("Production reduces by 5%", "Production reduces by 10%", "Production reduces by 15%")[prodloss],
  cov_country = cc[substr(file, 9, 10)], cov_crop = sub(".*_", "", file), cov_block = as.integer(block), cov_language = lang)]
it <- c(frmer_hlth = "ipm_farmer_health", envr_frdly = "ipm_environment", incr_ylds = "ipm_increases_yields", incr_cstprd = "ipm_increases_costs", ingtd_pstbp = "ipm_combines_with_pesticides",
  crp_rsky = "ipm_risky", kwgi_complx = "ipm_complex", t_lngt = "ipm_long_transition", mre_conp = "ipm_more_effective", tme_consm = "ipm_time_consuming", advsprt_uptk = "advice_leads_to_uptake",
  frmer_netwrks = "farmer_networks_effective", prvt_advb = "private_advisors_pesticides", publ_advb = "public_advisors_ipm", ngbd_adpd = "adopt_if_neighbours", opnn_matrs = "adopt_if_important_people",
  otrs_frmrs = "adopt_if_other_farmers", prmt_5yrs = "tailored_ipm_in_5_years", cmpst_5yrs = "compensation_change_in_5_years")
for (k in names(it)) { v <- as.integer(x[[k]]); stopifnot(all(v %in% 0:5)); set(d, j = paste0("cov_", it[[k]]), value = fifelse(v == 0L, NA_integer_, v)) }
stopifnot(!anyNA(d[, .SD, .SDcols = patterns("^attr_")]), !anyNA(d$cov_country), d[cov_country == "CH", uniqueN(id)] == 700)
setorder(d, id, task, profile); fwrite(d, file.path(a[2], "miriti_2026_ipm_farmers.csv"))
