##Fame, transformation and lay judgments of fair use, two factorial vignette experiments, from
##Kamper, D. G., Bedell, B., & Holyoak, K. J. (2026). Fame, Transformation, and Lay Judgments of Fair Use: materials, de-identified data and
##analysis code (v1.0.0) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.24378207, data CC BY 4.0 (LICENSE-DATA).
##Files read: Data/Study1_deidentified.csv, Data/Study2_deidentified.csv. Wording from the two .qsf files in Experiment/.
##Usage: Rscript kamper_2026.R <dir with the two files> <output dir>
##
##UCLA undergraduates read one vignette each: artist Alex Martinez sells prints based on a photograph by Jamie Rivera without permission.
##Study 1: fame of the artist x fame of the photographer. Study 2: the same x how far the photograph was transformed. One task, one profile.
##LEVEL TEXT: the passages of the vignette that carry each factor, as displayed (typing errors of the survey corrected:
##"taken Jamie Rivera", "by by"). The rest of the text is constant. Study 1 has a fixed transformation (colours changed, text added).
##RATINGS: the codes of the export, none reversed. The analysis plan reverses rating_should_be_allowed, rating_price_effect, rating_market_value
##and rating_jury_ruling so that high means unfavourable to Martinez.
##Kept: everyone who was assigned a vignette and answered at least one rating. The authors analyse 228 and 261: finished, both reading checks
##right, serious, and in Study 2 the first response only. cov_repeat_response = 1 marks a later response of a person already in the
##file under another id (Study 2 only), so ids are responses there, not persons.
##cov_age is top-coded at 30 in the deposit ("30+", stored as 30).
##Not kept: written explanations, race, native language, dates, page timings.
suppressMessages(library(data.table))
a <- commandArgs(TRUE)
M <- c(Famous = "Alex Martinez is a world-renowned visual artist whose work has been featured in major international museums. He has a large following.",
       LessFamous = "Alex Martinez is a relatively unknown visual artist who primarily shows work at small local galleries. He has a small following.")
R <- c(Famous = "Jamie Rivera, a widely celebrated and influential photographer. He has a large following.",
       LessFamous = "Jamie Rivera, a relatively unknown photographer with a small following.")
rt <- c(AllowedReason = "rating_should_be_allowed", CostReason = "rating_price_effect", ReduceMarket = "rating_market_value", Jury = "rating_jury_ruling",
  MorallyWrong = "rating_morally_wrong", VictimRivera = "rating_photographer_victim", ObjectKnowledge = "rating_artist_aware", Unfairness = "rating_unfair",
  RightsViolation = "rating_rights_violated", Punishment = "rating_punishment", Payment = "rating_should_pay", FinancialHarm = "rating_financial_harm",
  ReputationHarm = "rating_reputation_harm", EmotionalDistress = "rating_emotional_distress", OverallHarm = "rating_overall_harm",
  ArtistStatus = "rating_artist_status", PowertoStop = "rating_power_to_stop", Resources = "rating_more_resources")
fam <- c("Not familiar at all", "Slightly familiar", "Moderately familiar", "Very familiar", "Extremely familiar")
art <- c("1" = "No formal training or experience", "4" = "A little formal training or experience", "5" = "Moderate formal training or experience",
         "6" = "Extensive formal training or experience", "7" = "Very extensive formal training or experience")
for (k in 1:2) {
  x <- fread(file.path(a[1], sprintf("Study%d_deidentified.csv", k)), na.strings = c("", "NA")); stopifnot(nrow(x) == c(276, 599)[k], !anyDuplicated(x$pid))
  x <- x[!is.na(Type)]; stopifnot(nrow(x) == c(269, 502)[k]); x <- x[rowSums(!is.na(x[, names(rt), with = FALSE])) > 0]
  f <- tstrsplit(x$Type, "_")
  d <- data.table(id = x$pid, task = 1L, profile = 1L); for (v in names(rt)) d[, (rt[[v]]) := x[[v]]]
  d[, `:=`(attr_artist = M[f[[1]]], attr_photographer = R[f[[2]]])]
  if (k == 2) { stopifnot(uniqueN(x[, .(TransformCondition, TransformText)]) == 2); d[, attr_new_artwork := x$TransformText] }
  d[, `:=`(cov_gender = c("male", "female", "other", NA)[x$Gender], cov_age = as.integer(sub("30+", "30", x$Age, fixed = TRUE)), cov_art_training = unname(art[as.character(x$ArtTraining)]),
    cov_copyright_familiarity = fam[x$CopyrightFamiliar], cov_duration_sec = x[["Duration (in seconds)"]], cov_finished = x$Finished,
    cov_serious = as.integer(x$Seriousness == 4), cov_reading_check_creator = as.integer(x$WhoNewCheck == 1), cov_reading_check_reason = as.integer(x$ReasonWhyCheck == 2))]
  if (k == 2) d[, `:=`(cov_repeat_response = x$repeat_response, cov_work_highly_different = as.integer(x$WorkTransform == 1))]
  stopifnot(!anyNA(d[, .SD, .SDcols = patterns("^attr_")])); cat(k, nrow(d), "\n")
  fwrite(d, file.path(a[2], sprintf("kamper_2026_fair_use_study%d.csv", k))) }
