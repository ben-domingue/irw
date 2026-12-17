# IRW recipe: resep_2019_l4l_grade3_{isizulu,sepedi,xitsonga,english},
#             resep_2019_l4l_grade6_{english,isizulu,sepedi,xitsonga},
#             resep_2019_l4l_teachers_vocabulary   (9 tables)
#
# Source:  Research on Socio-Economic Policy (RESEP), Stellenbosch University
#          (2019), Leadership for Literacy 2017, Version 1. Stellenbosch:
#          RESEP [producer]. Cape Town: DataFirst [distributor], 2019.
#          doi:10.25828/c5we-fj61.
#          https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/726
# What:    the "Succeeding Against the Odds" project in 61 no-fee schools in
#          KwaZulu-Natal, Gauteng and Limpopo, purposively selected in pairs
#          (an outstanding school and a nearby typical one): not a
#          representative sample. The same tests were given in
#          February-March (wave 1) and October-November 2017 (wave 2) to the
#          same learners.
#            Grade 3: an individual early grade reading assessment on
#              tablets in the school's African language (isiZulu, Sepedi or
#              Xitsonga) and in English: letters, familiar words, nonwords
#              (African language only), an oral reading passage and its
#              comprehension questions. Timed tasks ran 60 seconds; items
#              are the letters or words in order, and a learner has rows up
#              to where they stopped.
#            Grade 6: a whole-class written English test with two PIRLS
#              grade 4 passages (fef_, "Fly, Eagle, Fly"; gtm_, "The Giant
#              Tooth Mystery"), and oral reading with comprehension for a
#              subsample, in English (both waves) and in the African
#              language (October only).
#            Teachers: a vocabulary test for one grade 6 teacher per school.
# Licence: CC BY 4.0, with DataFirst's download conditions: no attempt to
#          re-identify anyone, and send DataFirst a link to publications
#          based on the data. Cite RESEP and DataFirst.
# Why a recipe: the conditions bind whoever downloads from DataFirst, and an
#          IRW copy would pass the data on without them; the raw files also
#          carry learners' birthdays (day and month; left out here).
# Raw file: log in at DataFirst (free), open catalogue 726, "Get Microdata",
#          accept the terms, download the Stata zip and put
#          lfl-2017-v1-stata.zip in raw/l4l/ (unzipping is not needed).
# Needs:   haven.
# Output:  id = RESEP's studentid (the same learner in all tables and both
#          waves; grades 3 and 6 are different learners); teachers have id
#          900000 + 10 x schoolid + teacher_id. cluster_id = schoolid.
#          The African-language tables hold the learners assessed in that
#          language in that wave.
#            Item names: letters_k, words_k, nonwords_k and passage_k (the
#            k-th letter or word of each task), comp_k (comprehension),
#            fef_k and gtm_k (grade 6 written), a_k to d_k (teachers).
#            Oral tasks: 1 correct, 0 incorrect.
#            Grade 6 written: the source's points, doubled for the five
#            items with half points (fef_10, gtm_2, gtm_8, gtm_10, gtm_13)
#            so that resp is an integer; 15 multiple-choice items per wave
#            carry only the score, not the chosen option.
#            Teachers: 1, 0.5 or 0 in the source, doubled to 2, 1, 0.
#            resp_raw is always the value in the source.
#          cov_female.
# Left out: the 10 grade 6 learners of school 2400 in isiZulu oral reading
#          (the user guide says to exclude them); one out-of-range teacher
#          cell (b_1 = 2); grade 6 vocabulary (totals only); birthdays,
#          names of fieldworkers, questionnaires and the source's totals.
# Note:    grade 3 Xitsonga. The instrument says to ask comprehension
#          questions only as far as the learner has read, and isiZulu and
#          Sepedi follow that rule: a learner who did not attempt the
#          passage has no comprehension cells. Xitsonga records all 8
#          questions for almost everyone. For the 29 learner-waves with no
#          passage reading (t5_attempted missing) its 232 cells are all 0
#          but one; those 0s are questions not asked, and this recipe drops
#          them (231 cells), keeping the one correct answer (studentid
#          30369, comp_5, wave 1). It keeps the 606 cells beyond the word
#          thresholds of the instrument (grade 3 instruments, p.74: 14, 22,
#          30, 38, 62, 87, 94, 94 words for questions 1-8): a third of them
#          are correct (59% for comp_5 and comp_6), so many of those
#          questions were asked, and the 0s asked cannot be told apart from
#          the 0s not asked. Users who want the instrument's rule applied
#          can drop comp_k where passage words attempted < the threshold.
# Verified: apart from the 606 cells kept under the note above and
#          30369's comp_5 (which that package dropped), identical,
#          cell by cell, to the package
#          Santiago built for the IRW national exams collection (irw#3498)
#          from DataFirst's CSV and Stata files of the same release.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/l4l/lfl-2017-v1-stata.zip",
  sha256 = "c1a49f1bfbfc6eff879f24581f62c9d1661373e55b3883b2b7faa53c55826e84",
  how = paste("Log in at https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/726,",
              "Get Microdata, download the Stata zip, and put lfl-2017-v1-stata.zip in raw/l4l/."))

if (!requireNamespace("haven", quietly = TRUE)) stop("This recipe needs the haven package.", call. = FALSE)

tmp <- tempfile("l4l"); dir.create(tmp)
on.exit(unlink(tmp, recursive = TRUE), add = TRUE)
files <- c("gr3_feb_oct_clean.dta", "gr6_feb_oct_clean.dta", "teachertest_feb_clean.dta")
utils::unzip(raw, files = file.path("lfl-2017-v1-stata", files), exdir = tmp, junkpaths = TRUE)
rd <- function(f) as.data.frame(haven::zap_labels(haven::read_dta(file.path(tmp, f))))
g3 <- rd(files[1]); g6 <- rd(files[2]); tt <- rd(files[3])
stopifnot(!anyDuplicated(g3$studentid), !anyDuplicated(g6$studentid))

# Columns matching `pattern` (with one (k) group for the item number),
# renamed prefix_k, kept in item order.
grab <- function(d, pattern, prefix) {
  cols <- grep(pattern, names(d), value = TRUE)
  k <- as.integer(sub(pattern, "\\1", cols))
  cols <- cols[order(k)]
  stats::setNames(cols, paste0(prefix, "_", sort(k)))
}

melt_cols <- function(d, rows, cols, wave, female) {
  if (!length(cols)) return(NULL)
  do.call(rbind, lapply(names(cols), function(it) {
    v <- as.numeric(d[[cols[[it]]]][rows])
    keep <- !is.na(v)
    if (!any(keep)) return(NULL)
    r <- which(rows)[keep]
    out <- data.frame(id = d$studentid[r], item = it, resp = v[keep], resp_raw = v[keep],
                      wave = wave, cluster_id = d$schoolid[r], cov_female = female[r],
                      stringsAsFactors = FALSE)
    if (is.na(wave)) out$wave <- NULL
    out
  }))
}

expect <- list(
  "resep_2019_l4l_grade3_isizulu" = list(rows = 107351, ids = 510, items = 286, resp_sum = 90518, resp_na = 0,
    sha256 = "79d0064e441c83d074153763faffc7d649af6d6e63b2676207c0ea7db69afe77"),
  "resep_2019_l4l_grade3_sepedi" = list(rows = 35233, ids = 135, items = 318, resp_sum = 30162, resp_na = 0,
    sha256 = "88801a11c1e3ba398e9520943406948eccc7d6c9a829134fda0210f30761ef58"),
  "resep_2019_l4l_grade3_xitsonga" = list(rows = 30271, ids = 111, items = 333, resp_sum = 26774, resp_na = 0,
    sha256 = "5990e538cb9f4bebc89ac7ddf8c8c6b0fc656e5e6ba0a5aab1ca32b30d0b7290"),
  "resep_2019_l4l_grade3_english" = list(rows = 96063, ids = 752, items = 224, resp_sum = 75832, resp_na = 0,
    sha256 = "0d242350e4725535e4807e9a81c28d2e475f2b9b89b51c60255bebb5449cef24"),
  "resep_2019_l4l_grade6_english" = list(rows = 262816, ids = 2814, items = 236, resp_sum = 169567, resp_na = 0,
    sha256 = "aaaf14fd8588af65d71866975aa0ee258f2131290ae5c27e172e081eab0bf42a"),
  "resep_2019_l4l_grade6_isizulu" = list(rows = 19130, ids = 386, items = 100, resp_sum = 17822, resp_na = 0,
    sha256 = "fada9cdb3207ddf12f248c45f6e97454e65e741cfb290028f1f947d3497baaaf"),
  "resep_2019_l4l_grade6_sepedi" = list(rows = 6476, ids = 93, items = 148, resp_sum = 5859, resp_na = 0,
    sha256 = "b894f0ab310adad68d521c2f5d0bccfd5fe02a7b378b2c6324304fca3907e22f"),
  "resep_2019_l4l_grade6_xitsonga" = list(rows = 7889, ids = 110, items = 165, resp_sum = 7596, resp_na = 0,
    sha256 = "56aa48ae4e3a7e34cc2814778726b771c1e75f172917fd8ff0e137fbfbe609b6"),
  "resep_2019_l4l_teachers_vocabulary" = list(rows = 4345, ids = 61, items = 72, resp_sum = 5783, resp_na = 0,
    sha256 = "73b379ff08c406204e7434b66613fa08f56d0d11c74f3fbef31b26841c3259fe")
)
emit <- function(long, table) {
  stopifnot(all(long$resp == round(long$resp)))
  recipe_output(long, table, expect[[table]])
}

lang <- c(isizulu = "zul", sepedi = "sep", xitsonga = "tso")
waves <- c(feb = 1L, oct = 2L)

# Grade 3 ---------------------------------------------------------------
f3 <- ifelse(is.na(g3$girl), NA, as.integer(g3$girl == 1))
for (L in names(lang)) {
  long <- do.call(rbind, lapply(names(waves), function(wv) {
    rows <- g3[[paste0("lang_af_", wv)]] %in% lang[[L]]
    cols <- c(grab(g3, sprintf("^t1_([0-9]+)_af_%s$", wv), "letters"),
              grab(g3, sprintf("^t2_([0-9]+)_af_%s$", wv), "words"),
              grab(g3, sprintf("^t3_([0-9]+)_af_%s$", wv), "nonwords"),
              grab(g3, sprintf("^t5_([0-9]+)_af_%s$", wv), "passage"),
              grab(g3, sprintf("^comp([0-9]+)_af_%s$", wv), "comp"))
    out <- melt_cols(g3, rows, cols, waves[[wv]], f3)
    if (L == "xitsonga") {  # see Note: 0s of learners with no passage reading
      none <- g3$studentid[rows & is.na(g3[[paste0("t5_attempted_af_", wv)]])]
      out <- out[!(startsWith(out$item, "comp_") & out$id %in% none & out$resp == 0), ]
    }
    out
  }))
  emit(long, paste0("resep_2019_l4l_grade3_", L))
}
long <- do.call(rbind, lapply(names(waves), function(wv) {
  cols <- c(grab(g3, sprintf("^t1_([0-9]+)_eng_%s$", wv), "words"),
            grab(g3, sprintf("^t3_([0-9]+)_eng_%s$", wv), "passage"),
            grab(g3, sprintf("^comp([0-9]+)_eng_%s$", wv), "comp"))
  melt_cols(g3, rep(TRUE, nrow(g3)), cols, waves[[wv]], f3)
}))
emit(long, "resep_2019_l4l_grade3_english")

# Grade 6 ---------------------------------------------------------------
f6 <- ifelse(g6$gender %in% 1:2, as.integer(g6$gender == 2), NA)
halves <- c("fef_10", "gtm_2", "gtm_8", "gtm_10", "gtm_13")
long <- do.call(rbind, lapply(names(waves), function(wv) {
  oral <- if (wv == "feb") "" else "eng_"
  cols <- c(grab(g6, sprintf("^t1_([0-9]+)_%s%s$", oral, wv), "passage"),
            grab(g6, sprintf("^comp([0-9]+)_%s%s$", oral, wv), "comp"),
            grab(g6, sprintf("^fef_([0-9]+)_%s$", wv), "fef"),
            grab(g6, sprintf("^gtm_([0-9]+)_%s$", wv), "gtm"))
  melt_cols(g6, rep(TRUE, nrow(g6)), cols, waves[[wv]], f6)
}))
long$resp <- ifelse(long$item %in% halves, 2 * long$resp_raw, long$resp_raw)
emit(long, "resep_2019_l4l_grade6_english")
for (L in names(lang)) {
  rows <- g6$lang_af_oct %in% lang[[L]] & !(L == "isizulu" & g6$schoolid == 2400)
  cols <- c(grab(g6, "^t1_([0-9]+)_af_oct$", "passage"), grab(g6, "^comp([0-9]+)_af_oct$", "comp"))
  emit(melt_cols(g6, rows, cols, NA, f6), paste0("resep_2019_l4l_grade6_", L))
}

# Teachers --------------------------------------------------------------
tt$studentid <- 900000 + 10 * tt$schoolid + tt$teacher_id
cols <- unlist(lapply(c("a", "b", "c", "d"), function(p) grab(tt, sprintf("^%s_([0-9]+)$", p), p)))
long <- melt_cols(tt, rep(TRUE, nrow(tt)), cols, NA, rep(NA_integer_, nrow(tt)))
long$cov_female <- NULL
stopifnot(sum(long$resp_raw > 1) == 1)
long <- long[long$resp_raw <= 1, ]
long$resp <- 2 * long$resp_raw
emit(long, "resep_2019_l4l_teachers_vocabulary")
