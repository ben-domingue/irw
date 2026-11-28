# HeLP: The Hebrew Lexicon Project. Hebrew-speaking adults made visual lexical
# decisions on 10,000 Hebrew words and 10,000 nonwords, and a separate sample
# read 5,000 of the words aloud (naming). Trial level, two tables:
#   stein_2024_help_ld      lexical decision
#   stein_2024_help_naming  word naming
# Stein, R., Frost, R., & Siegelman, N. (2024). HeLP: The Hebrew Lexicon
# Project. Behavior Research Methods, 56(8), 8761-8783.
# doi:10.3758/s13428-024-02502-4
# Data: OSF https://osf.io/nxq8g (raw_LD_data.xlsx, raw_naming_data.xlsx,
# Data_dictionary.docx). Licence CC BY 4.0, set on the OSF project by Noam
# Siegelman on 2026-11-28 after IRW asked (licenseinfo/emails/siegelman_help_2026-11-28.txt).
#
# Both files are "full (unfiltered) trial-level data" (data dictionary).
# People took part over one or more sessions (up to 20 in LD, 5 in naming).
# `Subject` codes are NOT shared across the two files: the same Sub_N has a
# different age in 130 and a different gender in 66 of the 151 naming codes
# (checked 2026-11-28), so the two tables' ids are unrelated.
#
# Layout (person-first, as for the other lexical decision tables):
#   id   = `Subject` (Sub_1 ... ), as given
#   item = the Hebrew string shown (`Stimulus` in LD, `word` in naming)
#   rt   = `RT` / 1000, seconds
#   trial_session = `session_num`, the person's session (1 = first)
#   cov_age = age in years at the person's first session (27 LD participants
#          have a birthday between sessions, so the source age changes)
#   cov_gender = female / male (source coded 1 / 0)
#
# stein_2024_help_ld (748,595 trials, 273 people, 20,000 stimuli):
#   resp = `Correctness` (1 = correct word/nonword decision). On 3,940 trials
#          no response was given (RT empty); the source scores them 0 and so
#          does this table, with rt empty.
#   trial_repeat = 1, 2, ... over a person's presentations of one stimulus.
#          The source has no within-session trial order; 254 person-stimulus
#          pairs occur twice (across or within sessions), numbered by session
#          then source row order. RTs are kept as given (6 are 0 ms).
#   itemcov_lexicality = word / nonword (`Stimulus_type`)
#
# stein_2024_help_naming (183,083 trials, 151 people, 5,000 words):
#   resp = `Correctness` (1 = an accepted pronunciation of the word). Empty on
#          the 1,068 trials coded IVO (an irrelevant sound, not an attempt to
#          name the word), which the source leaves uncoded.
#   resp_raw = `pron_code` (empty on IVO): 0 = no correct pronunciation detected; 1, 2, ... =
#          which of the word's accepted pronunciations was produced
#   rt   = voice onset; empty unless `validity` is V. The source marks RT
#          invalid on IVC (named correctly, RT invalid), IVIC (named
#          incorrectly, RT invalid) and IVO trials.
#   trial_validity = `validity` (V, IVC, IVIC, IVO), as given
# Not carried: LogRT (derived), the session timestamp, the word-level
# predictors repeated on each row (frequency, OLD20, length, semitic, clitics,
# pronunciation entropy; also in Hebrew_words_data.xlsx), and IPA_transcript.
#
# Usage: Rscript stein_2024_help.R <dir with the two xlsx files> <out_dir>
suppressMessages(library(readxl))

args <- commandArgs(trailingOnly = TRUE)
src <- if (length(args) >= 1) args[1] else "."
out_dir <- if (length(args) >= 2) args[2] else "."

first_age <- function(age, subj, sess) {
  o <- order(subj, sess)
  a <- tapply(age[o], subj[o], function(z) z[1])
  as.numeric(a[subj])
}
gender <- function(g) { g <- as.integer(g); stopifnot(all(g %in% c(0L, 1L))); c("male", "female")[g + 1L] }

ld <- as.data.frame(read_excel(file.path(src, "raw_LD_data.xlsx"), guess_max = 1e6))
stopifnot(nrow(ld) == 748595, length(unique(ld$Subject)) == 273,
          length(unique(ld$Stimulus)) == 20000,
          all(ld$Stimulus_type %in% c("Word", "NonWord")),
          all(tapply(ld$Stimulus_type, ld$Stimulus, function(z) length(unique(z))) == 1),
          all(ld$Correctness %in% c(0, 1)), sum(is.na(ld$RT)) == 3940,
          all(ld$Correctness[is.na(ld$RT)] == 0),
          all(tapply(ld$Subject_Gender_coded, ld$Subject, function(z) length(unique(z))) == 1))
o <- order(ld$Subject, ld$Stimulus, ld$session_num, seq_len(nrow(ld)))
rep_n <- integer(nrow(ld))
rep_n[o] <- ave(seq_along(o), ld$Subject[o], ld$Stimulus[o], FUN = seq_along)
stopifnot(sum(rep_n > 1) == 254, max(rep_n) == 2)
ld_out <- data.frame(
  id = ld$Subject,
  item = ld$Stimulus,
  resp = as.integer(ld$Correctness),
  rt = ld$RT / 1000,
  trial_session = as.integer(ld$session_num),
  trial_repeat = rep_n,
  cov_age = first_age(ld$Subject_Age, ld$Subject, ld$session_num),
  cov_gender = gender(ld$Subject_Gender_coded),
  itemcov_lexicality = c(Word = "word", NonWord = "nonword")[ld$Stimulus_type],
  stringsAsFactors = FALSE
)
ld_out <- ld_out[order(ld_out$id, ld_out$trial_session, ld_out$item, ld_out$trial_repeat), ]
rm(ld); invisible(gc())

nm <- as.data.frame(read_excel(file.path(src, "raw_naming_data.xlsx"), guess_max = 1e6))
stopifnot(nrow(nm) == 183083, length(unique(nm$Subject)) == 151,
          length(unique(nm$word)) == 5000, !anyDuplicated(nm[, c("Subject", "word")]),
          all(nm$validity %in% c("V", "IVC", "IVIC", "IVO")),
          all(is.na(nm$Correctness) == (nm$validity == "IVO")),
          all(nm$Correctness[nm$validity == "IVC"] == 1),
          all(nm$Correctness[nm$validity == "IVIC"] == 0),
          !anyNA(nm$RT), all(is.na(nm$pron_code) == (nm$validity == "IVO")),
          all((nm$pron_code == 0) == (nm$Correctness %in% 0) | nm$validity == "IVO"),
          all(tapply(nm$Age, nm$Subject, function(z) length(unique(z))) == 1),
          all(tapply(nm$coded_gender, nm$Subject, function(z) length(unique(z))) == 1))
nm_out <- data.frame(
  id = nm$Subject,
  item = nm$word,
  resp = as.integer(nm$Correctness),
  resp_raw = as.integer(nm$pron_code),
  rt = ifelse(nm$validity == "V", nm$RT / 1000, NA),
  trial_session = as.integer(nm$session_num),
  trial_validity = nm$validity,
  cov_age = as.numeric(nm$Age),
  cov_gender = gender(nm$coded_gender),
  stringsAsFactors = FALSE
)
nm_out <- nm_out[order(nm_out$id, nm_out$trial_session, nm_out$item), ]

dir.create(out_dir, showWarnings = FALSE, recursive = TRUE)
for (name in c("stein_2024_help_ld", "stein_2024_help_naming")) {
  out <- if (name == "stein_2024_help_ld") ld_out else nm_out
  f <- file.path(out_dir, paste0(name, ".csv"))
  write.csv(out, f, row.names = FALSE, na = "", fileEncoding = "UTF-8")
  cat(sprintf("%s: rows=%d ids=%d items=%d resp_mean=%.3f resp_empty=%d rt_empty=%d rt=%.3f-%.3f\n",
              name, nrow(out), length(unique(out$id)), length(unique(out$item)),
              mean(out$resp, na.rm = TRUE), sum(is.na(out$resp)), sum(is.na(out$rt)),
              min(out$rt, na.rm = TRUE), max(out$rt, na.rm = TRUE)))
}
# Then: irw-validate <out_dir>/stein_2024_help_ld.csv <out_dir>/stein_2024_help_naming.csv
