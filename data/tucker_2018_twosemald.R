# TWOSE-MALD: the Massive Auditory Lexical Decision task run with visitors to
# Telus World of Science, Edmonton, trial level. Auditory lexical decision on
# English words and pseudowords, on tablets, in short sessions (200 trials) amid
# real-world museum distractions.
# Tucker, B. V., Nenadić, F., & Kelley, M. C. (2018). Auditory lexical decision
# in the wild. Journal of the Acoustical Society of America, 144(3 Suppl.),
# 1799-1800. doi:10.1121/1.5067940 (conference abstract; citation checked
# against Crossref)
# Project page: University of Alberta ERA doi:10.7939/r3-hrnv-sn79.
# Data: OSF https://osf.io/zag9b (TWOSE_MALD_v1.Rda, data frame `datTWOSE`).
# Licence: CC BY-NC 4.0, set on the OSF project by Benjamin V. Tucker on
# 2026-12-07 when he granted IRW permission (licenseinfo/emails/
# tucker_twosemald_2026-12-07.txt). Sibling of tucker_2019_mald (MALD 1.1).
#
# Layout (person-first):
#   id   = basename of `participant` without ".csv" (e.g. AD1_subject-170804012);
#          the source value is a file path whose folder only repeats the prefix
#   item = `Item`: the word's spelling, or the pseudoword in ARPAbet, as given
#   resp = `correct` (1/0)
#   rt   = `response_time` / 1000, seconds. Empty on the 6,141 no-response
#          trials (`response` "None", all scored incorrect; RT there is the
#          ~3 s timeout) and on one responded trial with RT 0. 2,942 responses
#          under 200 ms are kept as given.
#   trial_number = `count_Stim`, 0-199 as given
#   trial_response = `response`: 2 = "word", 1 = "nonword" (inferred from the
#          cross-tab with IsWord and correct, which it matches exactly);
#          empty on no-response trials
#   cov_list (1-20; the person's 200-item list, NOT the MALD 1.1 list numbers),
#   cov_age, cov_gender (`gen`, the authors' cleaned gender), cov_handedness
#   (`hand` with the display markup stripped: right / left, and "no" as given),
#   cov_native_english (`isNative`) and cov_monolingual_native_english
#   (`isMonolinguaNativeEnglish`): the authors' "rough automatized"
#   assessments, 1/0, NA as given
#   itemcov_lexicality = word / nonword (`IsWord`)
# Not carried: the free-text language history and raw gender fields (child,
#   learned, lived, native, oldenglish, gender), which the readme marks NOT
#   CLEANED; isNativeF (a copy of isNative); prevRT and totalstim (derived);
#   Duration, FreqCOCA, FreqSUBTLEX (item norms, as in tucker_2019_mald); WAV.
#
# Usage: Rscript tucker_2018_twosemald.R <TWOSE_MALD_v1.Rda> <out_dir>
args <- commandArgs(trailingOnly = TRUE)
src <- if (length(args) >= 1) args[1] else "TWOSE_MALD_v1.Rda"
out_dir <- if (length(args) >= 2) args[2] else "."

e <- new.env()
load(src, envir = e)
d <- e$datTWOSE
stopifnot(nrow(d) == 250800, !anyNA(d$Item), !anyNA(d$correct))

id <- sub("\\.csv$", "", basename(d$participant))
stopifnot(length(unique(id)) == length(unique(d$participant)))
resp_code <- as.character(d$response)
stopifnot(all(resp_code %in% c("1", "2", "None")))
# response 2 = "word": every word answered 2 is correct, every nonword answered 1
stopifnot(all(d$correct[resp_code == "2"] == d$IsWord[resp_code == "2"]),
          all(d$correct[resp_code == "1"] == !d$IsWord[resp_code == "1"]),
          all(d$correct[resp_code == "None"] == 0))
stopifnot(all(tapply(d$list, id, function(x) length(unique(x))) == 1))
hand <- trimws(gsub("<[^>]+>", "", as.character(d$hand)))
hand <- c("Right handed" = "right", "Left handed" = "left", "no" = "no")[hand]
stopifnot(!anyNA(hand))

out <- data.frame(
  id = id,
  item = as.character(d$Item),
  resp = as.integer(d$correct),
  rt = ifelse(resp_code == "None" | d$response_time == 0, NA, d$response_time / 1000),
  trial_number = as.integer(d$count_Stim),
  trial_response = unname(c("1" = "nonword", "2" = "word", "None" = NA)[resp_code]),
  cov_list = as.integer(d$list),
  cov_age = d$age,
  cov_gender = d$gen,
  cov_handedness = unname(hand),
  cov_native_english = as.integer(d$isNative),
  cov_monolingual_native_english = as.integer(d$isMonolinguaNativeEnglish),
  itemcov_lexicality = ifelse(d$IsWord, "word", "nonword"),
  stringsAsFactors = FALSE
)
stopifnot(!anyDuplicated(out[, c("id", "trial_number")]),
          !anyDuplicated(out[, c("id", "item")]))
out <- out[order(out$id, out$trial_number), ]

name <- "tucker_2018_twosemald"
dir.create(out_dir, showWarnings = FALSE, recursive = TRUE)
f <- file.path(out_dir, paste0(name, ".csv"))
write.csv(out, f, row.names = FALSE, na = "", fileEncoding = "UTF-8")
cat(sprintf("%s: rows=%d ids=%d items=%d resp_mean=%.3f rt_empty=%d rt=%.3f-%.3f\n",
            name, nrow(out), length(unique(out$id)), length(unique(out$item)),
            mean(out$resp), sum(is.na(out$rt)), min(out$rt, na.rm = TRUE),
            max(out$rt, na.rm = TRUE)))
# Then: irw-validate <out_dir>/tucker_2018_twosemald.csv
