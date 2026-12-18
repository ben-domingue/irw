##Teachers' job preferences: a discrete choice experiment in Kutno, Poland, from
##Wrona, S., Gajderowicz, T., & Jakubowski, M. (2025). How to keep teachers in a profession in times of budget
##shortages? European Journal of Teacher Education, 48(1), 178-199. https://doi.org/10.1080/02619768.2025.2454635
##(article behind a publisher wall: not read; N not compared).
##Data: Gajderowicz, T. (2025). How to keep teachers in a profession in times of budget shortages? RepOD,
##doi:10.58132/43ILCE, CC BY 4.0 (dataset page and file-level licence: "CC BY - Creative Commons Attribution 4.0").
##Files read: Data_Teachers.tab and Codebook_Teachers.tab (variable labels only, no value labels).
##Usage: Rscript wrona_2025.R <dir holding Data_Teachers.tab> <output dir>
##
##Teachers of the city of Kutno (Poland); long file, one row per respondent x choice set x alternative (3 per set):
##two job profiles (altnr 1, 2) and altnr 3, a row with every attribute blank = the opt-out (the third alternative,
##chosen in 36% of sets; its wording is not documented). `choice` in the file is the number of the selected
##alternative and `selected` the 0/1 flag; choice = 1 on the selected job profile, 0 on both when alt 3 was chosen.
##Exactly one selected row per set (verified). 8 choice sets per respondent.
##Respondent id: userid is a code ("N001001"); userid N009052 holds two people (useridno 141 and 3, with different
##demographics, 24 rows each), so the respondent key is (userid, useridno): 225 respondents (the deposit counts 224
##userids). N002004 has 7 sets (21 rows). Ids re-keyed to integers in order of first appearance.
##Task order is INFERRED from row order within respondent (each 3 consecutive rows are one set, altnr 1,2,3; the file
##also carries choicesetid, the design set id, which repeats across respondents): task_source = inferred.
##Attributes and LABELS: classes = weekly number of compulsory teaching hours (18-23), admintask =
##weekly hours devoted to administrative tasks (0-5), extraclass = weekly hours devoted to extracurricular
##activities (0-5), salary = monthly net salary in PLN, supervisor = being a class supervisor (0/1, written
##No/Yes from the variable label), BENEFITS ("Fringe benefits") and CONDITIONS ("Working conditions") are 0-5 codes
##with no value labels in the codebook. Their labels are the article's Table 1 levels, in its order, with 0 = the
##baseline (irw#3547): conditions 0 No amenities, 1 Laptop for personal use, 2 A well-equipped subject lab, 3 Reading
##rooms for teachers, 4 Lockable shared rooms for teachers, 5 Impact on setting working hours; benefits 0 No fringe
##benefits, 1 Free public transport, 2 Tickets to cinemas and theatres, 3 Integration and training trips, 4 Sports
##pass, 5 Private medical care. Evidence: the article's example choice card (Table 2) is design choice set 61, with
##conditions 5 / 3 and benefits 5 / 2 on its two options, matching that order (checked below); codes 1 and 4 are not
##on the card and rest on the order alone. Hours are written "N hours per week" and salary "N PLN per month" from the
##variable labels.
##Restrictions: none documented. Level weights: unknown (shares near equal for most attributes).
##Covariates (codebook gives no value labels): cov_gender_code (gender, 0/1), cov_age_code (age, 1-7),
##cov_education_code (educ, 5-7). Dropped: tenure, subjects, career status, number of jobs, osobochoice.
library(data.table)
a <- commandArgs(TRUE); raw <- a[1]; out <- a[2]
x <- fread(file.path(raw, "Data_Teachers.tab"))
stopifnot(nrow(x) == 5397)
x[, key := paste(userid, useridno)]
x[, rid := match(key, unique(key))]
x[, k := seq_len(.N), rid]
x[, task := (k - 1L) %/% 3L + 1L]
stopifnot(x[, all(altnr == (k - 1L) %% 3L + 1L)], x[, .N, rid][, all(N %in% c(21L, 24L))], x[, sum(selected), .(rid, task)][, all(V1 == 1)])
stopifnot(x[altnr == 3, all(is.na(salary))], x[altnr < 3, !anyNA(salary)])
p <- x[altnr < 3]
stopifnot(p[, all(benefits %in% 0:5 & conditions %in% 0:5)])
CONDITIONS <- c("No amenities", "Laptop for personal use", "A well-equipped subject lab", "Reading rooms for teachers",
                "Lockable shared rooms for teachers", "Impact on setting working hours")
BENEFITS <- c("No fringe benefits", "Free public transport", "Tickets to cinemas and theatres",
              "Integration and training trips", "Sports pass", "Private medical care")
# The article's example choice card (Table 2: option 1 = 20 h classes, 4 h extracurricular, 2 h admin, supervisor,
# 3500 PLN; option 2 = 19 / 1 / 1 h, no supervisor, 4500 PLN) is a version of design choice set 61; its codes are
# conditions 5 / 3 and benefits 5 / 2 (influence on hours / reading room; medical care / cinema tickets).
o1 <- unique(p[altnr == 1 & classes == 20 & extraclass == 4 & admintask == 2 & supervisor == 1 & salary == 3500, .(choicesetid, conditions, benefits)])
o2 <- unique(p[altnr == 2 & classes == 19 & extraclass == 1 & admintask == 1 & supervisor == 0 & salary == 4500, .(choicesetid, conditions, benefits)])
card <- merge(o1, o2, by = "choicesetid", suffixes = c("1", "2"))
stopifnot(nrow(card) == 1, card$choicesetid == 61, card$conditions1 == 5, card$conditions2 == 3, card$benefits1 == 5, card$benefits2 == 2)
d <- p[, .(id = rid, task, profile = altnr, choice = as.integer(selected),
  attr_class_hours = paste(classes, "hours per week"), attr_admin_hours = paste(admintask, "hours per week"),
  attr_extracurricular_hours = paste(extraclass, "hours per week"), attr_class_supervisor = c("No", "Yes")[supervisor + 1L],
  attr_fringe_benefits = BENEFITS[benefits + 1L], attr_working_conditions = CONDITIONS[conditions + 1L],
  attr_salary = paste(salary, "PLN per month"),
  cov_gender_code = gender, cov_age_code = age, cov_education_code = educ)]
stopifnot(!anyNA(d[, grep("^attr_", names(d)), with = FALSE]))
setorder(d, id, task, profile)
fwrite(d, file.path(out, "wrona_2025_teacher_jobs.csv"))
