# IRW recipe: albursan_2019_jordan_math
#
# Source:  Jordan Ministry of Education (Directorate of Tests), national
#          mathematics test, grade 4, school year 2014/2015. Given at the end
#          of the year in every school to 50% of the pupils of each school.
#          Data: OSF project gu5y7, data/math4thgradenew.sav,
#          https://osf.io/gu5y7/ (posted by Kirkegaard and Fuerst).
# Article: Al-Bursan, I. S., Kirkegaard, E. O. W., Fuerst, J., et al. (2019),
#          "Sex differences in 32,347 Jordanian 4th graders on the national
#          exam of mathematics", Journal of Individual Differences 40(2), 71-81,
#          doi:10.1027/1614-0001/a000278.
# Why a recipe: the CC BY 4.0 on the OSF project was set by the researchers,
#          not by the Ministry, which owns the data and has not given
#          permission to redistribute them. IRW links to the file but does
#          not repost it.
# Raw file: downloaded automatically.
# Output:  32,346 pupils x 40 four-option multiple-choice items.
#            resp      1 = keyed option, 0 = another option (the source's
#                      Ans1-Ans40).
#            resp_raw  option marked, 1-4 (the source's Q1-Q40).
#            Blank answers (31,671 cells; the source scores them 0 and gives
#            no reason: omitted, not reached or a double mark) are dropped,
#            as the data standard asks for a generic missing code.
#          id = the source's serial number (num; 1 to 32,384 with gaps).
#          cov_female (g_st), cov_school_gender (g_sch: 1 boys' school,
#          2 girls' school, 3 mixed; one pupil missing), cov_province
#          (1 Amman, 2 Madaba, 3 Irbid, 4 Jerash, 5 Ajloun, 6 Mafraq, 7 Zarqa,
#          8 Salt, 9 Kerak, 10 Tafeela, 11 Ma'an, 12 Aqaba), cov_urban
#          (rural_urban: 1 urban, 0 rural), cov_private
#          (public_private: 1 private, 0 public).
# Left out: Auth and Dir_num (undocumented codes for the supervising
#          authority and education directorate), class (all grade 4),
#          subject (math; one pupil coded 41), Total and Total100.
# Verified: against the package Santiago Rivadeneira Quintero built for the
#          IRW national exams collection (irw#3498) from the same file: the same
#          ids (Santiago also used num), and every option, score and pupil's
#          sex identical. The key implied by the
#          scores equals the key in sheet 2 of the authors' Excel file.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/gu5y7/math4thgradenew.sav",
  sha256 = "a1569f026421a034d20e274bf65c3572d6810cf8ffc8be32ca2e49a7500c5c1d",
  url = osf_url("mwbt2"))

if (!requireNamespace("haven", quietly = TRUE)) stop("This recipe needs the haven package.", call. = FALSE)
d <- haven::read_sav(raw)
num <- function(v) as.numeric(unclass(v))

long <- do.call(rbind, lapply(1:40, function(j) {
  data.frame(id = num(d$num), item = paste0("q", j),
             resp = num(d[[paste0("Ans", j)]]),
             resp_raw = num(d[[paste0("Q", j)]]),
             cov_female = as.integer(num(d$g_st) == 2),
             cov_school_gender = num(d$g_sch),
             cov_province = num(d$province),
             cov_urban = as.integer(num(d$rural_urban) == 2),
             cov_private = as.integer(num(d$public_private) == 2),
             stringsAsFactors = FALSE)
}))
long <- long[!is.na(long$resp_raw), ]
stopifnot(all(long$resp %in% c(0, 1)), all(long$resp_raw %in% 1:4))

expect <- list(
  "albursan_2019_jordan_math" = list(rows = 1262169, ids = 32346, items = 40, resp_sum = 680332, resp_na = 0,
    sha256 = "2a39de1dd85956701a0b58c5c257868d6908f9d4b43f6d4c2a98f8c40c6f57eb")
)

recipe_output(long, "albursan_2019_jordan_math", expect$albursan_2019_jordan_math)
