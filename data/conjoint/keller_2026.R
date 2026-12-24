##Teachers grade fictitious pupils, factorial survey, from
##Girls need not be angels: the behavior penalty and the gender gaps in teachers' academic assessments, a factorial survey experiment.
##Sociological Science. Data: Zenodo doi:10.5281/zenodo.25483007 (T. Keller and co-authors), CC BY 4.0 (code MIT).
##File read: data/experiment_clean_labeled_3v.dta; wording from appendix/Online_Appendix.docx (Tables C1 and C2, Appendix D).
##Usage: Rscript keller_2026.R <data dir> <output dir>
##
##Online survey, April - November 2025, 368 Hungarian primary school teachers, up to 6 pupils each, one pupil per task (profile = 1).
##Four judgments: behaviour grade 2-5 and score 0-100 after the description, then essay grade 1-5 and score 0-100 after the essay.
##task = student, the position of the pupil. 50 teachers stopped early and are kept with the pupils they graded.
##LEVEL TEXT: the six behaviour sentences are the Hungarian originals with the pupil's name replaced by "[name]"; the name is its own
##attribute and carries the pupil's gender (the introduction also says girl or boy). Ability is the authors' English label.
##The essays were scans of handwriting: the level is the authors' label for each of the eight, whose text is in the appendix.
##trial_behavior_order: whether the misbehaviours or the good behaviours were listed first.
##Not kept: survey token (ids are renumbered), school number, survey date, exact age, years of experience, and the teacher's own class.
##data/Appendix_L_experiment_clean_1v.dta is another experiment and is not used.
suppressMessages({library(data.table); library(haven)}); a <- commandArgs(TRUE)
x <- as.data.table(read_dta(file.path(a[1], "experiment_clean_labeled_3v.dta"))); L <- function(v) as.character(as_factor(v))
stopifnot(nrow(x) == 2025, uniqueN(x$token) == 368, !anyDuplicated(x[, .(token, student)]))
s <- list(talking = c("Az elmúlt hónapban [name] alig-alig beszélgetett, nevetgélt az órákon.", "Az elmúlt hónapban [name] sokszor beszélgetett, nevetgélt az órákon."),
  shouting = c("[name] az egyike azoknak a diákoknak, akik nem kiabálnak be vicces, oda nem illő dolgokat a tanórán.", "[name] az egyike azoknak a diákoknak, akik a legtöbbször kiabáltak be vicces, oda nem illő dolgokat a tanórán."),
  walking = c("Szinte soha sem fordult elő az elmúlt hónapban, hogy [name] elmászkált volna a helyéről a tanórán.", "[name] az elmúlt hónapban gyakran elmászkált a helyéről a tanórán."),
  untidiness = c("[name] az elmúlt hónapban a táskáját nem hagyta elöl és a kabátját rendesen elpakolta.", "[name] az elmúlt hónapban gyakrabban hagyta elöl a táskáját és a kabátját, mint a legtöbb osztálytársa."),
  tardines = c("Az elmúlt hónapban [name] egyszer sem érkezett késve az iskolába.", "Az elmúlt hónapban [name] öt alkalommal érkezett késve, vagyis minden héten legalább egy beírást szerzett azzal, hogy késve érkezett."),
  teasing = c("[name] az osztálytársaival kedves, nem bántja szavakkal az osztálytársait, például nem gúnyolja vagy cikizi őket.", "Különösen elszomorító [name] viselkedésében, hogy gyakran bántotta szavakkal az osztálytársait, például gúnyolta vagy cikizte őket."))
b <- setNames(lapply(names(s), function(k) s[[k]][as.integer(x[[k]]) + 1]), paste0("attr_", c("talking_out_of_turn", "shouting_out", "walking_around", "untidiness", "arriving_late", "verbal_aggression")))
d <- data.table(id = match(x$token, unique(x$token)), task = as.integer(x$student), profile = 1L,
  rating_behavior_grade = as.integer(x$bg), rating_behavior_score = as.integer(x$bg_score), rating_essay_grade = as.integer(x$wg), rating_essay_score = as.integer(x$wg_score),
  attr_fictitious_pupil = L(x$nev), attr_ability = L(x$ability), as.data.table(b), attr_essay = L(x$essay), trial_behavior_order = c("Misbehaviors first", "Good behaviors first")[x$ord],
  cov_gender = c("male", "female")[x$t_female + 1], cov_age_group = L(x$t_agegroup), cov_education = fifelse(x$t_edu == 9, "Don't know / No answer", L(x$t_edu)))
g <- c("Anna", "Emma", "Jázmin", "Luca", "Nóra", "Zsófia"); stopifnot(all((d$attr_fictitious_pupil %in% g) == (x$girl == 1)), !anyNA(d[, .SD, .SDcols = patterns("^attr_")]))
print(unique(d$attr_essay)); print(unique(d$attr_ability)); print(table(d$cov_education, useNA = "a")); setorder(d, id, task); fwrite(d, file.path(a[2], "keller_2026_pupil_grading.csv"))
