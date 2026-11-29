# Mirrored-letter masked priming with lexical decision, beginning readers to
# adults (European Portuguese). Trial level, one table:
#   fernandes_2023_mirror_ld
# Fernandes, T., Velasco, S., & Leite, I. (2023). Developmental trajectory of
# mirror-image discrimination in letter processing. Developmental Science.
# doi:10.1111/desc.13447
# Data: OSF https://osf.io/3b6n2 (LDT.xlsx, the trial file; and
# Ancillary&MirrorCost_BeginningReaders.sav, the beginning readers' reading and
# cognitive measures). The OSF project sets no licence. CC BY 4.0 granted by
# email by Tânia Fernandes on 2026-11-29 after IRW asked, citing the paper and
# the deposit (licenseinfo/emails/fernandes_mirrorld_2026-11-29.txt).
#
# Design (the authors' script, Ms_ChildrenLDT_StatisticalAnalysis.R): sandwich
# masked priming with visual lexical decision. 177 people: 49 beginning readers
# (grades 2-4), 52 fifth graders, 42 sixth graders, 34 college students. 768
# targets (384 words, 384 nonwords), each with one of four primes (identical,
# mirrored, rotated, control), assigned by four between-person lists.
#
# Layout (person-first, as for the other lexical decision tables):
#   id   = `Subject`, as given (people are not repeated)
#   item = the target string shown (upper case, as given)
#   resp = `ACC` (1 = correct word/nonword decision; `Err` is its complement)
#   rt   = `rawRT` / 1000, seconds. Empty on the 20,981 trials with no
#          response (all scored 0). 81 error trials have rawRT 0, kept as given.
#   trial_rt_outlier = 1 on the 2,129 correct trials the authors trimmed as RT
#          outliers (`trimRT` NA), 0 on the other correct trials, empty on
#          errors (whose trimRT is NA by construction).
#   trial_list = `List` (1-4), the counterbalancing list, fixed per person
#   trial_prime_condition = `prime` (identical, mirrored, rotated, control)
#   cov_age = age in years. The source gives college students' age in years
#          and children's in months; children's is months / 12 (3 decimals).
#   cov_gender = female / male (`Sex` F / M)
#   cov_grade = 2 ... 6, or college (`Grade`)
#   itemcov_lexicality = word / nonword
#   itemcov_letter_type = reversible / nonreversible: whether the target holds
#          a mirror-reversible letter (`letter` rev / non)
# For the 49 beginning readers only (empty for everyone else), from the .sav,
# joined on `SujN` = `Subject` (age, sex and grade agree for all 49):
#   cov_til = TIL_outof36 (TIL reading test, out of 36)
#   cov_3dm_hf, cov_3dm_lf, cov_3dm_nw = 3DM reading, high- and low-frequency
#          words and nonwords
#   cov_raven_cpm = Raven_PMC_outof36 (Raven coloured progressive matrices)
#   cov_digit_forward, cov_digit_backward = MD_dir, MD_inv (digit span)
#   cov_lk_recognition_upper ... cov_lk_dictation_lower = letter knowledge
#          subtests (recognition, naming, dictation; upper and lower case;
#          dictation empty for 6 children)
#   cov_lk = LK, the letter knowledge score as given (its construction is not
#          documented: it is neither the minimum nor the mean of the subtests)
#   cov_alep_syllable, cov_alep_onset, cov_alep_rhyme = ALEP 7, 9, 11
#          phonological awareness subtests (empty for 6 children)
# Not carried: ReadGroup and Set (follow from Grade), trimRT (rt plus
# trial_rt_outlier), Err; from the .sav, the exact sums @3dm_tot, DigitSpan and
# Meta_ALEP, the per-child Cohen's d priming effects computed from these trials,
# the PCA factor scores LK_A and Phono_A, and the empty V48. The source has no
# trial order. 149 sixth-grade trials are absent from the deposit (42 x 768 =
# 32,256 expected, 32,107 present).
#
# Usage: Rscript fernandes_2023_mirror_ld.R <dir with LDT.xlsx and the .sav> <out_dir>
suppressMessages({library(readxl); library(haven)})

args <- commandArgs(trailingOnly = TRUE)
src <- if (length(args) >= 1) args[1] else "."
out_dir <- if (length(args) >= 2) args[2] else "."

d <- as.data.frame(read_excel(file.path(src, "LDT.xlsx"), guess_max = 2e5))
num <- function(x) suppressWarnings(as.numeric(x))  # "NA" strings -> NA
raw <- num(d$rawRT); trim <- num(d$trimRT)
stopifnot(nrow(d) == 135787, length(unique(d$Subject)) == 177,
          length(unique(d$Item)) == 768, !anyDuplicated(d[, c("Subject", "Item")]),
          all(d$ACC %in% c(0, 1)), all(d$ACC + d$Err == 1),
          sum(is.na(raw)) == 20981, all(d$ACC[is.na(raw)] == 0),
          sum(is.na(d$rawRT) | d$rawRT == "NA") == 20981,
          all(is.na(trim[d$ACC == 0])), sum(d$ACC == 1 & is.na(trim)) == 2129,
          all(trim == raw, na.rm = TRUE), sum(raw == 0, na.rm = TRUE) == 81,
          all(d$prime %in% c("identical", "mirrored", "rotated", "control")),
          all(d$lexicality %in% c("word", "nonword")), all(d$letter %in% c("rev", "non")),
          nrow(unique(d[, c("Item", "lexicality", "letter")])) == 768,
          nrow(unique(d[, c("Subject", "Age", "Sex", "Grade", "List")])) == 177,
          all(d$Age[d$Set == "children"] >= 85), all(d$Age[d$Set == "adults"] <= 37),
          all((d$Set == "adults") == (d$Grade == "college_student")))

a <- as.data.frame(zap_labels(read_sav(file.path(src, "Ancillary&MirrorCost_BeginningReaders.sav"))))
beg <- unique(d[d$ReadGroup == "beggining_reader", c("Subject", "Age", "Sex", "Grade")])
stopifnot(nrow(a) == 49, nrow(beg) == 49, setequal(a$SujN, beg$Subject), all(is.na(a$V48)))
chk <- merge(beg, a, by.x = "Subject", by.y = "SujN")
stopifnot(all(chk$Age == chk$Agemonths), all(chk$Sex.x == chk$Sex.y),
          all(as.character(chk$Grade.x) == as.character(chk$Grade.y)))
anc <- data.frame(
  Subject = a$SujN,
  cov_til = a$TIL_outof36,
  cov_3dm_hf = a[["@3DM_HF"]], cov_3dm_lf = a[["@3DM_LF"]], cov_3dm_nw = a[["@3DM_NW"]],
  cov_raven_cpm = a$Raven_PMC_outof36,
  cov_digit_forward = a$MD_dir, cov_digit_backward = a$MD_inv,
  cov_lk_recognition_upper = a$LK_recognition_upper, cov_lk_recognition_lower = a$LK_recognition_lower,
  cov_lk_naming_upper = a$LK_naming_upper, cov_lk_naming_lower = a$LK_naming_lower,
  cov_lk_dictation_upper = a$LK_dictation_upper, cov_lk_dictation_lower = a$LK_dictation_lower,
  cov_lk = a$LK,
  cov_alep_syllable = a$ALEP7_META_syl, cov_alep_onset = a$ALEP9_META_onset,
  cov_alep_rhyme = a$ALEP11_META_rhyme
)

out <- data.frame(
  Subject = d$Subject,
  id = d$Subject,
  item = d$Item,
  resp = as.integer(d$ACC),
  rt = raw / 1000,
  trial_rt_outlier = ifelse(d$ACC == 1, as.integer(is.na(trim)), NA_integer_),
  trial_list = as.integer(d$List),
  trial_prime_condition = d$prime,
  cov_age = ifelse(d$Set == "children", round(d$Age / 12, 3), d$Age),
  cov_gender = c(F = "female", M = "male")[d$Sex],
  cov_grade = ifelse(d$Grade == "college_student", "college", as.character(d$Grade)),
  itemcov_lexicality = d$lexicality,
  itemcov_letter_type = c(rev = "reversible", non = "nonreversible")[d$letter],
  stringsAsFactors = FALSE
)
out <- merge(out, anc, by = "Subject", all.x = TRUE, sort = FALSE)
out$Subject <- NULL
stopifnot(nrow(out) == 135787, !anyNA(out$cov_gender), !anyNA(out$itemcov_letter_type),
          sum(!is.na(out$cov_til)) == sum(d$ReadGroup == "beggining_reader"))
out <- out[order(out$id, out$item), ]

dir.create(out_dir, showWarnings = FALSE, recursive = TRUE)
f <- file.path(out_dir, "fernandes_2023_mirror_ld.csv")
write.csv(out, f, row.names = FALSE, na = "", fileEncoding = "UTF-8")
cat(sprintf("fernandes_2023_mirror_ld: rows=%d ids=%d items=%d resp_mean=%.3f rt_empty=%d rt=%.3f-%.3f outliers=%d\n",
            nrow(out), length(unique(out$id)), length(unique(out$item)), mean(out$resp),
            sum(is.na(out$rt)), min(out$rt, na.rm = TRUE), max(out$rt, na.rm = TRUE),
            sum(out$trial_rt_outlier %in% 1)))
# Then: irw-validate <out_dir>/fernandes_2023_mirror_ld.csv
