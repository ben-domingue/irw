# IRW recipe: bozyuksekdag_2026_<course>_{midterm,final}, course one of
#             accounting, financial_management, marketing_management,
#             consumer_behaviour (8 tables)
#
# Source:  Anadolu University Open Education Faculty (AÖF), fall-term
#          midterm and final exams in four undergraduate courses.
#          Data: Boz Yüksekdağ, B., Karadağ, N., Akyıldız, M., Aydemir, M., &
#          Bozkurt, A. (2026), "AI-Enhanced Distractors and Test Quality",
#          Mendeley Data, V1, doi:10.17632/45dv52zf7f.1, file
#          paylasilan_aof.csv.
# Why a recipe: the CC BY 4.0 on the deposit was set by the five researchers,
#          not by Anadolu University, which runs and owns the exams. IRW
#          links to the file but does not repost it.
# Raw file: Mendeley Data does not allow scripted downloads. Open
#          https://data.mendeley.com/datasets/45dv52zf7f/1, click "Download
#          All", and put the zip, or paylasilan_aof.csv taken out of it, in
#          raw/45dv52zf7f/.
# Output:  one table per course (dersgosterimkodu) and exam (sinav_adi):
#            accounting            MUH101U Genel Muhasebe
#            financial_management  FİN401U Finansal Yönetim
#            marketing_management  PZL103U Pazarlama Yönetimi
#            consumer_behaviour    PZL209U Tüketici Davranışları
#            _midterm  "GÜZ ARA SINAVI"
#            _final    "GÜZ DÖNEM SONU SINAVI"
#          Each row of the file is one exam sitting, with no student id, so a
#          student's midterm and final cannot be linked, and the two exams
#          have different items: they are separate tables rather than waves.
#          id = row number in the file, unique across all eight tables.
#          item = q01-q20 (the source's Q1-Q20). resp = 1 correct,
#          0 incorrect.
#          Missing answers (500,400 cells) all come after a sitting's last
#          recorded answer, never between two answers; the deposit does not
#          say whether they are unreached items or shorter forms, and they
#          are dropped.
# Left out: test_grubu (always A) and paylasilan_data_sertifika.csv, the
#          later eCertificate administration of the same courses' items with
#          AI-revised distractors, because the deposit does not say which
#          exam's items it repeats.
# Year:    the deposit dates no exam. Santiago's package takes them to be
#          the fall term of 2023-24; treat that as unconfirmed.
# Verified: identical, cell by cell (ids, items, responses), to the package
#          Santiago Rivadeneira Quintero built for the IRW national exams
#          collection (irw#3498) from the same file: 138,128 sittings,
#          2,262,160 responses.

source("irw_recipe_helpers.R", local = TRUE)

raw_dir <- "raw/45dv52zf7f"
csv <- file.path(raw_dir, "paylasilan_aof.csv")
if (!file.exists(csv)) {
  zips <- list.files(raw_dir, pattern = "\\.zip$", full.names = TRUE)
  inside <- if (length(zips)) grep("paylasilan_aof\\.csv$", utils::unzip(zips[1], list = TRUE)$Name, value = TRUE) else character()
  if (length(inside)) {
    utils::unzip(zips[1], files = inside[1], exdir = raw_dir, junkpaths = TRUE)
  }
}
raw <- recipe_input(csv,
  sha256 = "bdce8fa8ad26e8bea82acb8f2056beffb16af14a4c82466e2492578f7c84e439",
  how = paste("Download it from https://data.mendeley.com/datasets/45dv52zf7f/1",
              "(Download All) and put the zip or paylasilan_aof.csv in raw/45dv52zf7f/."))

d <- utils::read.csv(raw, stringsAsFactors = FALSE, encoding = "UTF-8", check.names = FALSE)
stopifnot(nrow(d) == 138128, all(paste0("Q", 1:20) %in% names(d)))
d$id <- seq_len(nrow(d))

courses <- c(MUH101U = "accounting", "F\u0130N401U" = "financial_management",
             PZL103U = "marketing_management", PZL209U = "consumer_behaviour")
exams <- c("G\u00dcZ ARA SINAVI" = "midterm", "G\u00dcZ D\u00d6NEM SONU SINAVI" = "final")
d$course <- enc2utf8(d$dersgosterimkodu)
d$exam <- exams[enc2utf8(d$sinav_adi)]
stopifnot(all(d$course %in% enc2utf8(names(courses))), !anyNA(d$exam))

expect <- list(
  "bozyuksekdag_2026_accounting_midterm" = list(rows = 669176, ids = 43196, items = 20, resp_sum = 173398, resp_na = 0,
    sha256 = "559dd5bb60d43a9cff21218c2b97efb0f0487b5fa0e54831905cf46d25ad5dcf"),
  "bozyuksekdag_2026_accounting_final" = list(rows = 490318, ids = 31796, items = 20, resp_sum = 132388, resp_na = 0,
    sha256 = "4b82a6ec78139feb7c3effbb683677cbbec1b77d75aaf73738f719c2f2939952"),
  "bozyuksekdag_2026_financial_management_midterm" = list(rows = 30893, ids = 1954, items = 20, resp_sum = 9874, resp_na = 0,
    sha256 = "91bac794f49083300a2744611a7c7b05296ea3e8ede9147f7258a2faffa9a3d5"),
  "bozyuksekdag_2026_financial_management_final" = list(rows = 26445, ids = 1578, items = 20, resp_sum = 8086, resp_na = 0,
    sha256 = "801c4f9bdb7b999a20a7395caa74601d128ad09dfefa136fca497f2fcdb7d5ec"),
  "bozyuksekdag_2026_marketing_management_midterm" = list(rows = 457683, ids = 26247, items = 20, resp_sum = 136894, resp_na = 0,
    sha256 = "18ee06f2a4d1134c51b84af7662bc68ccee03a7d554c82667fef98265442c05b"),
  "bozyuksekdag_2026_marketing_management_final" = list(rows = 374727, ids = 21347, items = 20, resp_sum = 129842, resp_na = 0,
    sha256 = "b61d0bf6e95159e3096f49b4f7666afd805a7a92ac649579231189ac9108de90"),
  "bozyuksekdag_2026_consumer_behaviour_midterm" = list(rows = 110353, ids = 6198, items = 20, resp_sum = 47057, resp_na = 0,
    sha256 = "9a6c0414780b303f8050cc32145b233f808c252619de586a20a786b6e5037075"),
  "bozyuksekdag_2026_consumer_behaviour_final" = list(rows = 102565, ids = 5812, items = 20, resp_sum = 42408, resp_na = 0,
    sha256 = "ba8d4ee25aad5120862a092c414d7e6fb69f8f5c900d0d2fbefcc996ce5e7386")
)

for (k in names(courses)) for (e in unname(exams)) {
  table <- paste0("bozyuksekdag_2026_", courses[[k]], "_", e)
  dk <- d[d$course == enc2utf8(k) & d$exam == e, ]
  long <- do.call(rbind, lapply(1:20, function(j)
    data.frame(id = dk$id, item = sprintf("q%02d", j),
               resp = as.numeric(dk[[paste0("Q", j)]]), stringsAsFactors = FALSE)))
  long <- long[!is.na(long$resp), ]
  recipe_output(long, table, expect[[table]])
}
