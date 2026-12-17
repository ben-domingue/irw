# IRW recipe: datadrive2030_2024_elom45
#
# Source:  DataDrive2030 (2024), ELOM and Thrive by Five Index 2016-2023,
#          Merged Data, Version 1. Cape Town: DataDrive2030 [producer].
#          Cape Town: DataFirst [distributor], 2024. doi:10.25828/WG0D-Y909.
#          https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/962
# What:    the ELOM 4&5 (Early Learning Outcomes Measure), 23 tasks an
#          accredited assessor gives one-on-one to South African children
#          aged 50-69 months, in five domains (gross motor 1-4, fine motor
#          and visual-motor integration 5-8, emergent numeracy 9-13,
#          cognition and executive functioning 14-17, emergent literacy and
#          language 18-23). DataDrive2030's merge of six studies, which used
#          the same instrument: the ELOM age validation study (2016), the
#          ELPO study (2018, with an endline), ELOM in Grade R (2019), the
#          Thrive by Five Index (2021, a national preschool survey) and
#          programme data from DataDrive2030's server (2020-2023, with a 2022
#          endline).
# Licence: CC BY, with DataFirst's download conditions: no attempt to
#          re-identify anyone, and send DataFirst a link to publications
#          based on the data. Cite DataDrive2030 and DataFirst.
# Why a recipe: the conditions bind whoever downloads from DataFirst, and an
#          IRW copy would pass the data on without them; the raw file also
#          carries the dates of birth of children, practitioners and
#          caregivers (left out here).
# Raw file: log in at DataFirst (free), open catalogue 962, "Get Microdata",
#          accept the terms, download the SPSS zip and put
#          elom-tb5i-2016-2023-v1-spss.zip in raw/elom/ (unzipping is not
#          needed).
# Needs:   haven; under 1 GB of RAM and 0.4 GB of temporary disk.
# Output:  one table. id = row number in DataFirst's file; the endlines use
#          the same id as the baseline (wave 2: 324 children in ELPO 2018,
#          690 in DataDrive2030 2022). cov_study and cov_year say where each
#          child comes from: the studies differ in sampling, and DataFirst
#          advises against comparing 2016 with later rounds.
#            item01-item23: resp = the category (0 = lowest; 2 to 9
#            categories per item, as in Table 5 of the ELOM technical
#            manual), recovered from the Rasch-scaled value the source
#            stores; resp_raw = that scaled value.
#            item20 (speech clarity and grammar) is grouped differently by
#            study, and 2020-2022 server data store the category (2, 3)
#            rather than the scaled value (2.47, 3.41): it is not the same
#            item across cov_study values.
#            In 2023 some children lack whole domains (reason not
#            documented); missing tasks have no row.
#          cluster_id = id_facility (the ECD centre); cov_female.
# Left out: 223 rows with no study or year, 49 endline rows in 2022 with
#          only task 10 at 0 and no total (not a measurement), the 2023
#          endline columns (an exact copy of the baseline), dates of birth,
#          child_id (it embeds the assessment date and time), the
#          questionnaires, weights and the source's totals.
# Verified: identical, cell by cell, to the package Santiago Rivadeneira
#          Quintero built for the IRW national exams collection (irw#3498)
#          from DataFirst's Stata file of the same release.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/elom/elom-tb5i-2016-2023-v1-spss.zip",
  sha256 = "e585bdf4d168c068ac6790afa1f8a2a4dc80de9e562fc40f01ec626586d1e1b0",
  how = paste("Log in at https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/962,",
              "Get Microdata, download the SPSS zip, and put elom-tb5i-2016-2023-v1-spss.zip in raw/elom/."))

if (!requireNamespace("haven", quietly = TRUE)) stop("This recipe needs the haven package.", call. = FALSE)

# Scaled value of each category, from Santiago's package notes and Table 5
# of the ELOM technical manual (category 0, 1, 2, ...).
scaled <- list(
  c(0, 1.36, 2.91), c(0, 1.00, 2.07, 3.59), c(0, 2.22, 3.69, 6.30), c(0, 2.62, 4.25, 7.20),
  c(0, 3.11, 4.20), c(0, 4.58), c(0, 3.12, 3.77, 4.74),
  c(0, 1.00, 2.03, 2.75, 3.41, 3.95, 4.51, 5.33, 6.48), c(0, 2.81, 4.05, 6.03),
  c(0, 2.84, 4.51), c(0, 2.47, 4.01), c(0, 1.38, 2.80), c(0, 1.00, 2.65), c(0, 1.00, 3.11),
  c(0, 1.34, 2.68, 4.37, 6.72), c(0, 2.11, 4.03), c(0, 1.26, 3.02, 6.14), c(0, 3.21),
  c(0, 2.64, 3.42), c(0, 1.00, 2.47, 3.41), c(0, 1.25, 2.40, 3.17), c(0, 2.19, 3.09),
  c(0, 2.97, 3.70))
category <- function(j, v) {
  s <- scaled[[j]]
  k <- vapply(v, function(x) which.min(abs(s - x)), 1L)
  off <- abs(s[k] - v)
  # item 20 in 2020-2022 stores the category itself (2, 3): allow that one.
  stopifnot(all(off < 0.01 | (j == 20 & v %in% c(2, 3))))
  k - 1L
}

tmp <- tempfile("elom"); dir.create(tmp)
on.exit(unlink(tmp, recursive = TRUE), add = TRUE)
inside <- "elom-tb5i-2016-2023-v1-spss/elom-tb5i-2016-2023-v1.sav"
utils::unzip(raw, files = inside, exdir = tmp, junkpaths = TRUE)
base_cols <- paste0("child_score_item_", 1:23)
end_cols <- paste0(base_cols, "_w2")
d <- haven::zap_labels(haven::read_sav(file.path(tmp, basename(inside)),
  col_select = tidyselect::all_of(c("data_source", "data_year", "child_gender", "id_facility",
                                    "child_total_elom_w2", base_cols, end_cols))))
stopifnot(nrow(d) == 19097)
d$id <- seq_len(nrow(d))

study <- function(src, yr) {
  out <- ifelse(src == "THRIVE BY FIVE INDEX", "thrive_by_five_index",
         ifelse(src == "DD2030 SERVER", "datadrive2030",
         ifelse(src == "DATAFIRST" & yr == 2016, "elom_age_validation",
         ifelse(src == "DATAFIRST" & yr == 2018, "elpo",
         ifelse(src == "DATAFIRST" & yr == 2019, "elom_grade_r", NA)))))
  out
}
d$cov_study <- study(d$data_source, d$data_year)
stopifnot(sum(is.na(d$cov_study)) == 223, all(d$data_source[is.na(d$cov_study)] == ""))
d <- d[!is.na(d$cov_study), ]
stopifnot(all(d$child_gender %in% c("Female", "Male")))

n_end <- rowSums(!is.na(as.matrix(d[, end_cols])))
junk <- n_end == 1 & !is.na(d$child_score_item_10_w2) & d$child_score_item_10_w2 == 0 &
  is.na(d$child_total_elom_w2)
has_end <- n_end > 0 & !junk &
  ((d$cov_study == "elpo") | (d$cov_study == "datadrive2030" & d$data_year == 2022))
stopifnot(sum(junk) == 49, sum(has_end) == 324 + 690)

melt_wave <- function(rows, cols, wave) {
  do.call(rbind, lapply(1:23, function(j) {
    v <- as.numeric(d[[cols[j]]][rows])
    keep <- !is.na(v)
    r <- which(rows)[keep]
    data.frame(id = d$id[r], item = sprintf("item%02d", j), resp = category(j, v[keep]),
               resp_raw = v[keep], wave = wave, cluster_id = d$id_facility[r],
               cov_female = as.integer(d$child_gender[r] == "Female"),
               cov_study = d$cov_study[r], cov_year = as.integer(d$data_year[r]),
               stringsAsFactors = FALSE)
  }))
}
long <- rbind(melt_wave(rep(TRUE, nrow(d)), base_cols, 1L), melt_wave(has_end, end_cols, 2L))

expect <- list(
  "datadrive2030_2024_elom45" = list(rows = 452962, ids = 18874, items = 23, resp_sum = 607051, resp_na = 0,
    sha256 = "e1cea30226c0c0d4166904fe881760f7d8df7112c706a48430c3c039bd1c450e")
)

recipe_output(long, "datadrive2030_2024_elom45", expect[["datadrive2030_2024_elom45"]])
