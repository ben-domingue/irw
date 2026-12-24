##Grades for tests with girls', boys', Roma and non-Roma names, Hungarian teachers. Experiment of
##Kisfalusi, D., Hermann, Z., & Keller, T. (2025). Discrimination in track recommendation but not in grading: Experimental evidence among
##primary school teachers in Hungary. European Sociological Review. (preregistered, doi:10.1257/rct.7838-2.0)
##Data: the file of Appendix L in Keller, T. (2026). Girls need not be angels (v1.0.1) [Data set]. Zenodo.
##https://doi.org/10.5281/zenodo.25483007, data CC BY 4.0. File read: data/Appendix_L_experiment_clean_1v.dta.
##Usage: Rscript kisfalusi_2025.R <dir with the file> <output dir>
##
##Online experiment, June - September 2021. 413 teachers (193 literacy, 220 mathematics) each graded six solutions of one test, carrying
##fictitious names drawn to signal gender and Roma origin. One profile per task, rating = the grade, 1 (fail) to 5 (excellent).
##The six solutions are the same for all teachers of a subject; only the names vary. trial_test_id and trial_test_score (points of
##the real pupil's test) describe the solution. LEVEL TEXT: the value labels of the file; the names themselves are not in it.
##task = number of the solution (1-6); Data_L1.do numbers pupils the same way, the order on screen is not stated.
##The points and the secondary school track that teachers also gave are not in this deposit.
##Different teachers, tests and names from keller_2026_pupil_grading (same deposit).
suppressMessages({library(data.table); library(haven)})
a <- commandArgs(TRUE); x <- as.data.table(as_factor(read_dta(file.path(a[1], "Appendix_L_experiment_clean_1v.dta")), levels = "default"))
x[, test := as.integer(as.character(test_id))]; ch <- function(v) as.character(v)
stopifnot(nrow(x) == 2478, uniqueN(x$teacher_id) == 413, uniqueN(x$school_id) == 266, x[, .N, .(teacher_id, test)][, all(N == 1)])
d <- x[, .(id = teacher_id, task = ifelse(test > 6, test - 6L, test), profile = 1L, rating = as.integer(ch(grade)),
  attr_pupil_gender = ch(girl), attr_pupil_ethnicity = ch(roma), trial_test_id = test, trial_test_score = as.numeric(ch(test_score)), cov_subject = ch(subject), cov_school = school_id)]
stopifnot(!anyNA(d), d$rating %in% 1:5); setorder(d, id, task); fwrite(d, file.path(a[2], "kisfalusi_2025_test_grading.csv"))
