# IRW recipe: courtney_2022_kazakh_literacy
#
# Source:  pilot monitoring of Kazakhstan's Updated Content of Education
#          (UCE), Kazakh-medium schools: one literacy test a year, 2015 to
#          2019, given to the same pupils. Tests run by Nazarbayev
#          Intellectual Schools for the Ministry of Education.
#          Data: Courtney, M. (2023), "Longitudinal Quasi-Experimental
#          Assessment Data: Kazakhstan", Mendeley Data, V6,
#          doi:10.17632/sxpdsszps8.6, file new.kaz.anon.sch.xlsx.
# Article: Courtney, M. G. R., Rakhymbayeva, Z., Shilibekova, A., Ziyedenova,
#          D., Soltangazina, S., Muratkyzy, A., Goodman, B., & Olzhayeva, A.
#          (2022), "Kazakh, Russian, and Uyghur child language literacy: The
#          role of the updated curriculum on longitudinal growth trajectories
#          in Kazakhstan", Studies in Educational Evaluation 75,
#          101189, doi:10.1016/j.stueduc.2022.101189.
# Why a recipe: the CC BY 4.0 on the deposit was set by the researcher, not
#          by Nazarbayev Intellectual Schools or the Ministry, which ran the
#          tests. IRW links to the file but does not repost it.
# Raw file: Mendeley Data does not allow scripted downloads. Open
#          https://data.mendeley.com/datasets/sxpdsszps8/6, click "Download
#          All", and put the zip, or new.kaz.anon.sch.xlsx taken out of it,
#          in raw/sxpdsszps8/.
# Needs:   readxl.
# Output:  1,920 pupils, 84 right/wrong items over five tests.
#            wave      one cohort followed from grade 1 to grade 4:
#                      1 = Sep 2015, start of grade 1 (11 items),
#                      2 = Apr 2016, end of grade 1 (16),
#                      3 = May 2017, end of grade 2 (12),
#                      4 = Apr 2018, end of grade 3 (21),
#                      5 = Apr 2019, end of grade 4 (24). Column blocks as in
#                      the deposit's description and the author's R code;
#                      dates and grades from Santiago's package notes (checked
#                      against NIS's 2019 annual report).
#            id        the deposit's anonymised Student_id, the same pupil in
#                      every wave.
#            item      the deposit's item code. Link items, given in two
#                      adjacent years and marked A (first year) and B (second
#                      year) in the file, lose the suffix, as the author's
#                      code renames them, so each is one item across years:
#                      OG2.2, OG2.3, OG3 (2015-16), OG7, OG11.1, OG11.2
#                      (2016-17), K1.2, K3.3, K3.6 (2017-18), K5.2, K6,
#                      K10.2, K13.4 (2018-19). Other codes as in the file.
#            treat     1 = UCE pilot school, 0 = control school (assigned by
#                      school, not at random).
#            cluster_id  school code (School_name, already a number 1-29).
#            cov_female, cov_region (17 regions, as spelled in the file),
#            cov_school_type (small, common, gymnasium, lyceum; the file's
#            Cyrillic codes), cov_urban (1 city, 0 rural).
# Left out: Language (all Kazakh).
# Verified: identical, cell by cell (ids, item names, responses), to the
#          package Santiago Rivadeneira Quintero built for the IRW national
#          exams collection (irw#3498) from the same file: 161,280 responses.

source("irw_recipe_helpers.R", local = TRUE)

raw_dir <- "raw/sxpdsszps8"
xlsx <- file.path(raw_dir, "new.kaz.anon.sch.xlsx")
if (!file.exists(xlsx)) {
  zips <- list.files(raw_dir, pattern = "\\.zip$", full.names = TRUE)
  inside <- if (length(zips)) grep("new\\.kaz\\.anon\\.sch\\.xlsx$", utils::unzip(zips[1], list = TRUE)$Name, value = TRUE) else character()
  if (length(inside)) {
    utils::unzip(zips[1], files = inside[1], exdir = raw_dir, junkpaths = TRUE)
  }
}
raw <- recipe_input(xlsx,
  sha256 = "275e1a3256ef6f4424d7093a3e2d40e67cab19424b17ad26ecf5c47d8175c7e3",
  how = paste("Download it from https://data.mendeley.com/datasets/sxpdsszps8/6",
              "(Download All) and put the zip or new.kaz.anon.sch.xlsx in raw/sxpdsszps8/."))

if (!requireNamespace("readxl", quietly = TRUE)) stop("This recipe needs the readxl package.", call. = FALSE)
d <- as.data.frame(readxl::read_excel(raw, sheet = "Sheet 1"))
stopifnot(nrow(d) == 1920, ncol(d) == 92)

blocks <- list(9:19, 20:35, 36:47, 48:68, 69:92)
school_type <- c("\u041c\u041a\u0428" = "small", "\u0421\u0428" = "common",
                 "\u0428\u0413" = "gymnasium", "\u0428\u041b" = "lyceum")
stopifnot(all(d$School_type %in% names(school_type)),
          all(d$experiment %in% c("pilot", "control")),
          all(d$School_location %in% c("city", "rural")),
          all(d$Gender %in% c("male", "female")))

long <- do.call(rbind, lapply(seq_along(blocks), function(w) {
  cols <- names(d)[blocks[[w]]]
  do.call(rbind, lapply(cols, function(cl)
    data.frame(id = d$Student_id,
               item = sub("^((OG|K)[0-9.]+)[AB]$", "\\1", cl),
               resp = as.numeric(d[[cl]]),
               wave = w,
               treat = as.integer(d$experiment == "pilot"),
               cluster_id = as.integer(d$School_name),
               cov_female = as.integer(d$Gender == "female"),
               cov_region = d$Region,
               cov_school_type = unname(school_type[d$School_type]),
               cov_urban = as.integer(d$School_location == "city"),
               stringsAsFactors = FALSE)))
}))
stopifnot(all(long$resp %in% c(0, 1)), !anyDuplicated(long[c("id", "item", "wave")]))

expect <- list(
  "courtney_2022_kazakh_literacy" = list(rows = 161280, ids = 1920, items = 71, resp_sum = 124531, resp_na = 0,
    sha256 = "693f378c42f145e3d85dd678ab0a77114fa5c231a7e30537e494f61e6eb9d958")
)

recipe_output(long, "courtney_2022_kazakh_literacy", expect$courtney_2022_kazakh_literacy)
