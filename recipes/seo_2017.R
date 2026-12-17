# IRW recipe: seo_2017_knle_{adult,maternal,pediatric,community,psychiatric,
#                            management,fundamental,law}
#
# Source:  Korean Nursing Licensing Examination, January 2014 (the 54th),
#          run by the Korea Health Personnel Licensing Examination Institute.
#          Data: Seo, D. G., Choi, Y., & Huh, S., Harvard Dataverse,
#          doi:10.7910/DVN/O3NUPJ, file "Jeehp_14_32_raw data.dat".
# Article: Seo, D. G., Choi, Y., & Huh, S. (2017), "Usefulness of the DETECT
#          program for assessing the internal structure of dimensionality in
#          simulated data and results of the Korean nursing licensing
#          examination", Journal of Educational Evaluation for Health
#          Professions 14:32, doi:10.3352/jeehp.2017.14.32.
# Why a recipe: the CC0 on the Dataverse record is the repository's default,
#          set on a deposit made by the journal's editor. Nothing on record
#          shows that the Institute, which owns the exam data, allowed
#          redistribution. IRW links to the file but does not repost it.
# Raw file: downloaded automatically.
# Output:  16,085 examinees, right (1) or wrong (0) on the 330 items, one table
#          per subject. The file is one fixed-width line per examinee, with no
#          id and no other fields. Subject boundaries follow the Institute's
#          official subject order (data.go.kr):
#            adult        columns   1- 80  (80 items)
#            maternal     columns  81-120  (40)
#            pediatric    columns 121-160  (40)
#            community    columns 161-200  (40)
#            psychiatric  columns 201-240  (40)
#            management   columns 241-280  (40)
#            fundamental  columns 281-310  (30)
#            law          columns 311-330  (20)
#          id = line number in the file, the same examinee in all eight
#          tables. item = q<column>, zero-padded (q001-q330). Item order
#          within each subject was shuffled by the depositors, and the
#          chosen option and key are not in the file.
# Verified: against the package Santiago Rivadeneira Quintero built for the
#          IRW national exams collection (irw#3498) from the same file (all
#          5,308,050 cells identical). His per-subject means match the
#          Institute's published means within 0.01.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/O3NUPJ/Jeehp_14_32_raw data.dat",
  sha256 = "f95d84c86a810279afe32daaaacb493228f4e6244aaaae2efc0652aad301a0f6",
  url = "https://dataverse.harvard.edu/api/access/datafile/3097343")

lines <- sub("\r$", "", readLines(raw, warn = FALSE))
stopifnot(length(lines) == 16085, all(nchar(lines) == 330), !any(grepl("[^01]", lines)))
m <- do.call(rbind, strsplit(lines, "", fixed = TRUE))
storage.mode(m) <- "integer"

subjects <- list(adult = 1:80, maternal = 81:120, pediatric = 121:160,
                 community = 161:200, psychiatric = 201:240, management = 241:280,
                 fundamental = 281:310, law = 311:330)

subject_table <- function(cols) {
  data.frame(id = rep(seq_len(nrow(m)), times = length(cols)),
             item = rep(sprintf("q%03d", cols), each = nrow(m)),
             resp = as.vector(m[, cols]),
             stringsAsFactors = FALSE)
}

expect <- list(
  "seo_2017_knle_adult" = list(rows = 1286800, ids = 16085, items = 80, resp_sum = 1006009, resp_na = 0,
    sha256 = "347c39d96bab9d98606723ea4bedbcca4cdd0a340a43e2b540d35ab75b07a3eb"),
  "seo_2017_knle_maternal" = list(rows = 643400, ids = 16085, items = 40, resp_sum = 486983, resp_na = 0,
    sha256 = "d7d583816b9c777578b355610adbbded4a38b740526737ca91725a4ba9051310"),
  "seo_2017_knle_pediatric" = list(rows = 643400, ids = 16085, items = 40, resp_sum = 514515, resp_na = 0,
    sha256 = "82c573888dc09c493d4ca17f404dfe1810510a73a50da4916b679d6b0dd3c1d9"),
  "seo_2017_knle_community" = list(rows = 643400, ids = 16085, items = 40, resp_sum = 445452, resp_na = 0,
    sha256 = "e6223bdd7dbbc5e700a524bf4b76799cbfde2f40b5dffc37f8b9ac0ebc4c3fb1"),
  "seo_2017_knle_psychiatric" = list(rows = 643400, ids = 16085, items = 40, resp_sum = 538069, resp_na = 0,
    sha256 = "0e87718288569fd76cf21715ac7082ccb22cef5adb17a0448f6627eeda93a3ae"),
  "seo_2017_knle_management" = list(rows = 643400, ids = 16085, items = 40, resp_sum = 543891, resp_na = 0,
    sha256 = "3900c9dde60e334d14ac3f44ffd8411d9edc90fd9b5087a1edf7f69008f00163"),
  "seo_2017_knle_fundamental" = list(rows = 482550, ids = 16085, items = 30, resp_sum = 377310, resp_na = 0,
    sha256 = "d52373588a8c3e65ee9088ac39f11d1df14c6b5a5d496c7007f159367f7e5e03"),
  "seo_2017_knle_law" = list(rows = 321700, ids = 16085, items = 20, resp_sum = 261153, resp_na = 0,
    sha256 = "b3c8d216ce311471580951782cd98462089763e6ee173cebffda66e88b94ef9f")
)

for (s in names(subjects)) {
  table <- paste0("seo_2017_knle_", s)
  recipe_output(subject_table(subjects[[s]]), table, expect[[table]])
}
