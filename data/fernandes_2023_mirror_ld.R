# Mirrored-letter masked priming with lexical decision (European Portuguese),
# two studies by the same lab with the same 768 targets and four primes, in one
# trial-level table told apart by cov_study:
#   fernandes_2023_mirror_ld
# cov_study = "fernandes_2023":
#   Fernandes, T., Velasco, S., & Leite, I. (2023). Developmental trajectory of
#   mirror-image discrimination in letter processing. Developmental Science.
#   doi:10.1111/desc.13447. OSF https://osf.io/3b6n2 (LDT.xlsx, the trial file;
#   Ancillary&MirrorCost_BeginningReaders.sav, the beginning readers' measures).
#   177 people: 49 beginning readers (grades 2-4), 52 fifth graders, 42 sixth
#   graders, 34 college students.
# cov_study = "fernandes_2025":
#   Fernandes, T., et al. (2025). Mirrored letter processing within words by
#   dyslexic college students. Scientific Reports. doi:10.1038/s41598-025-21092-5.
#   OSF https://osf.io/z38w9 (DYS_TDL.xlsx). 38 college students: 18 with
#   dyslexia, 20 controls.
# Neither OSF project sets a licence. CC BY 4.0 for both granted by email by
# Tânia Fernandes on 2026-11-29 after IRW asked, citing both papers and deposits
# (licenseinfo/emails/fernandes_mirrorld_2026-11-29.txt). The 2025 study alone
# has 38 people, under the 50-person lexical decision floor; Ben ruled
# (2026-11-29) to ship it inside this table with cov_study.
#
# Design (the authors' scripts): sandwich masked priming with visual lexical
# decision; 384 words and 384 nonwords, each shown once per person with one of
# four primes (identical, mirrored, rotated, control). In the 2023 study four
# between-person lists assign the primes. The 768 targets are the same strings
# in both studies (the 2025 file has them in lower case), with the same
# lexicality and letter type for every one (checked).
#
# Layout (person-first, as for the other lexical decision tables):
#   id   = "<study year>_<Subject>", e.g. 2023_201, 2025_2. The two studies
#          number people separately and their codes overlap (code 10 is in both).
#   item = the target string, upper case as in the 2023 file
#   resp = `ACC` (1 = correct word/nonword decision; `Err` is its complement)
#   rt   = `rawRT` / 1000, seconds. Empty on the 20,981 2023 trials with no
#          response (all scored 0; the 2025 file has an RT on every trial).
#          200 error trials (81 in 2023, 119 in 2025) have rawRT 0, kept as given.
#   trial_rt_outlier = 1 on the correct trials the authors trimmed as RT
#          outliers (`trimRT` NA; 2,129 in 2023, 818 in 2025), 0 on other
#          correct trials, empty on errors (whose trimRT is NA by construction).
#   trial_order = `Trial` (1-768), the person's trial position; 2025 only, the
#          2023 file has no trial order
#   trial_list = `List` (1-4), the counterbalancing list; 2023 only
#   trial_prime_condition = `prime` (identical, mirrored, rotated, control)
#   cov_study = fernandes_2023 / fernandes_2025
#   cov_age = age in years. The 2023 file gives children's age in months:
#          converted as months / 12 (3 decimals). College students are in years.
#   cov_gender = female / male (`Sex` F / M)
#   cov_grade = 2 ... 6, or college (`Grade`; everyone in 2025 is college)
#   cov_reading_group = dyslexic / control (`ReadGroup` DYS / CON); 2025 only
#   itemcov_lexicality = word / nonword
#   itemcov_letter_type = reversible / nonreversible: whether the target holds
#          a mirror-reversible letter (`letter` rev / non)
#   itemcov_critical_letter = `letra` (B, D, P reversible; F, R, T not), from
#          the 2025 file, applied to both studies since the targets are the same
#   itemcov_ambiguity = `ambiguity` (0, 1, 2), from the 2025 file, as given;
#          its script says it codes "whether [the item] includes more than one
#          letter of the sets manipulated (see Fernandes et al., 2022)"
# For the 49 beginning readers of the 2023 study only (empty for everyone
# else), from the .sav, joined on `SujN` = `Subject` (age, sex and grade agree
# for all 49):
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
# The 2025 deposit has no per-person reading or cognitive scores (only group
# summaries in Demographics&CognitiveProfile.html).
# Not carried: ReadGroup in 2023 and Set (follow from Grade), trimRT (rt plus
# trial_rt_outlier), Err; from the .sav, the exact sums @3dm_tot, DigitSpan and
# Meta_ALEP, the per-child Cohen's d priming effects computed from these trials,
# the PCA factor scores LK_A and Phono_A, and the empty V48. 149 sixth-grade
# trials are absent from the 2023 deposit (42 x 768 = 32,256 expected, 32,107
# present).
#
# Usage: Rscript fernandes_2023_mirror_ld.R <dir with LDT.xlsx and the .sav> <dir with DYS_TDL.xlsx> <out_dir>
suppressMessages({library(readxl); library(haven)})

args <- commandArgs(trailingOnly = TRUE)
src23 <- if (length(args) >= 1) args[1] else "."
src25 <- if (length(args) >= 2) args[2] else "."
out_dir <- if (length(args) >= 3) args[3] else "."
num <- function(x) suppressWarnings(as.numeric(x))  # "NA" strings -> NA
gender <- function(s) { stopifnot(all(s %in% c("F", "M"))); c(F = "female", M = "male")[s] }
outlier <- function(acc, trim) ifelse(acc == 1, as.integer(is.na(trim)), NA_integer_)

## 2023
d <- as.data.frame(read_excel(file.path(src23, "LDT.xlsx"), guess_max = 2e5))
raw <- num(d$rawRT); trim <- num(d$trimRT)
stopifnot(nrow(d) == 135787, length(unique(d$Subject)) == 177,
          length(unique(d$Item)) == 768, !anyDuplicated(d[, c("Subject", "Item")]),
          all(d$ACC %in% c(0, 1)), all(d$ACC + d$Err == 1),
          sum(is.na(raw)) == 20981, all(d$ACC[is.na(raw)] == 0),
          all(is.na(trim[d$ACC == 0])), sum(d$ACC == 1 & is.na(trim)) == 2129,
          all(trim == raw, na.rm = TRUE), sum(raw == 0, na.rm = TRUE) == 81,
          all(d$prime %in% c("identical", "mirrored", "rotated", "control")),
          all(d$lexicality %in% c("word", "nonword")), all(d$letter %in% c("rev", "non")),
          nrow(unique(d[, c("Item", "lexicality", "letter")])) == 768,
          nrow(unique(d[, c("Subject", "Age", "Sex", "Grade", "List")])) == 177,
          all(d$Age[d$Set == "children"] >= 85), all(d$Age[d$Set == "adults"] <= 37),
          all((d$Set == "adults") == (d$Grade == "college_student")))
o23 <- data.frame(
  Subject = d$Subject,
  id = paste0("2023_", d$Subject),
  item = d$Item,
  resp = as.integer(d$ACC),
  rt = raw / 1000,
  trial_rt_outlier = outlier(d$ACC, trim),
  trial_order = NA_integer_,
  trial_list = as.integer(d$List),
  trial_prime_condition = d$prime,
  cov_study = "fernandes_2023",
  cov_age = ifelse(d$Set == "children", round(d$Age / 12, 3), d$Age),
  cov_gender = gender(d$Sex),
  cov_grade = ifelse(d$Grade == "college_student", "college", as.character(d$Grade)),
  cov_reading_group = NA_character_,
  itemcov_lexicality = d$lexicality,
  itemcov_letter_type = c(rev = "reversible", non = "nonreversible")[d$letter],
  stringsAsFactors = FALSE
)

a <- as.data.frame(zap_labels(read_sav(file.path(src23, "Ancillary&MirrorCost_BeginningReaders.sav"))))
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
o23 <- merge(o23, anc, by = "Subject", all.x = TRUE, sort = FALSE)
stopifnot(nrow(o23) == 135787, sum(!is.na(o23$cov_til)) == sum(d$ReadGroup == "beggining_reader"))

## 2025
e <- as.data.frame(read_excel(file.path(src25, "DYS_TDL.xlsx"), guess_max = 1e5))
e$IT <- toupper(e$Item)
trim25 <- num(e$trimRT)
stopifnot(nrow(e) == 29184, length(unique(e$Subject)) == 38,
          length(unique(e$IT)) == 768, setequal(e$IT, d$Item),
          !anyDuplicated(e[, c("Subject", "IT")]), !anyDuplicated(e[, c("Subject", "Trial")]),
          all(tapply(e$Trial, e$Subject, function(z) all(sort(z) == 1:768))),
          all(e$ACC %in% c(0, 1)), all(e$ACC + e$Err == 1), !anyNA(e$rawRT),
          all(is.na(trim25[e$ACC == 0])), sum(e$ACC == 1 & is.na(trim25)) == 818,
          all(trim25 == e$rawRT, na.rm = TRUE), sum(e$rawRT == 0) == 119, all(e$ACC[e$rawRT == 0] == 0),
          all(e$prime %in% c("identical", "mirrored", "rotated", "control")),
          all(e$ReadGroup %in% c("DYS", "CON")),
          nrow(unique(e[, c("Subject", "Sex", "Age", "ReadGroup")])) == 38)
items <- unique(e[, c("IT", "lexicality", "letter", "letra", "ambiguity")])
stopifnot(nrow(items) == 768)
same <- merge(unique(d[, c("Item", "lexicality", "letter")]), items, by.x = "Item", by.y = "IT")
stopifnot(nrow(same) == 768, all(same$lexicality.x == same$lexicality.y), all(same$letter.x == same$letter.y),
          all(items$letra[items$letter == "rev"] %in% c("B", "D", "P")),
          all(items$letra[items$letter == "non"] %in% c("F", "R", "T")))
o25 <- data.frame(
  id = paste0("2025_", e$Subject),
  item = e$IT,
  resp = as.integer(e$ACC),
  rt = e$rawRT / 1000,
  trial_rt_outlier = outlier(e$ACC, trim25),
  trial_order = as.integer(e$Trial),
  trial_list = NA_integer_,
  trial_prime_condition = e$prime,
  cov_study = "fernandes_2025",
  cov_age = as.numeric(e$Age),
  cov_gender = gender(e$Sex),
  cov_grade = "college",
  cov_reading_group = c(DYS = "dyslexic", CON = "control")[e$ReadGroup],
  itemcov_lexicality = e$lexicality,
  itemcov_letter_type = c(rev = "reversible", non = "nonreversible")[e$letter],
  stringsAsFactors = FALSE
)

## combine; item properties from the 2025 file apply to both studies
o23$Subject <- NULL
for (v in setdiff(names(o23), names(o25))) o25[[v]] <- NA
out <- rbind(o23, o25[, names(o23)])
ic <- data.frame(item = items$IT, itemcov_critical_letter = items$letra,
                 itemcov_ambiguity = as.integer(items$ambiguity), stringsAsFactors = FALSE)
out <- merge(out, ic, by = "item", all.x = TRUE, sort = FALSE)
front <- c("id", "item", "resp", "rt", "trial_rt_outlier", "trial_order", "trial_list",
           "trial_prime_condition", "cov_study", "cov_age", "cov_gender", "cov_grade",
           "cov_reading_group", "itemcov_lexicality", "itemcov_letter_type",
           "itemcov_critical_letter", "itemcov_ambiguity")
out <- out[, c(front, setdiff(names(out), front))]
stopifnot(nrow(out) == 135787 + 29184, !anyDuplicated(out[, c("id", "item")]),
          length(unique(out$id)) == 177 + 38, !anyNA(out$itemcov_critical_letter),
          !anyNA(out$cov_gender), !anyNA(out$itemcov_letter_type))
out <- out[order(out$cov_study, out$id, out$trial_order, out$item), ]

dir.create(out_dir, showWarnings = FALSE, recursive = TRUE)
f <- file.path(out_dir, "fernandes_2023_mirror_ld.csv")
write.csv(out, f, row.names = FALSE, na = "", fileEncoding = "UTF-8")
for (s in c("fernandes_2023", "fernandes_2025")) {
  x <- out[out$cov_study == s, ]
  cat(sprintf("%s: rows=%d ids=%d items=%d resp_mean=%.3f rt_empty=%d outliers=%d\n", s, nrow(x),
              length(unique(x$id)), length(unique(x$item)), mean(x$resp), sum(is.na(x$rt)),
              sum(x$trial_rt_outlier %in% 1)))
}
cat(sprintf("fernandes_2023_mirror_ld: rows=%d ids=%d items=%d cols=%d\n",
            nrow(out), length(unique(out$id)), length(unique(out$item)), ncol(out)))
# Then: irw-validate <out_dir>/fernandes_2023_mirror_ld.csv
