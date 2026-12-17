# IRW recipe: wehner_2021_{usdt,sdt,dd,bfi2,ffni_sf,i8,narq_s,niss,nn,npi15,pid5_b5,rses,soi_r,vast}
#
# Source:  Wehner, C., Maaß, U., Ziegler, M. et al., validation of a German
#          ultra-short version of the Short Dark Triad (uSDT); PsycTests
#          record doi:10.1037/t78340-000. Data: OSF project sn2wj,
#          "data/uSDT_data.csv" with "data/codebook_uSDT.xlsx".
#          https://osf.io/sn2wj/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw files: both downloaded automatically (1 MB, 50 KB). The codebook assigns
#          each column to its questionnaire; the recipe uses that assignment.
# Output:  one table per questionnaire, about 1100 German adults (each person
#          answered a subset; counts per table differ):
#            _usdt (9 items, 1-6), _sdt (Short Dark Triad, 27, 1-6),
#            _dd (Dirty Dozen, 12, 1-9), _bfi2 (60, 1-5), _ffni_sf (60, 1-5),
#            _i8 (8, 1-5), _narq_s (6, 1-6), _niss (11, 1-5), _nn (Naughty
#            Nine, 9, 1-6), _npi15 (15, 0-1), _pid5_b5 (25, 1-4), _rses
#            (10, 1-4), _soi_r (9, 1-5), _vast (16, 1-6).
#          Item names are the file's. Items the codebook marks "R" (names
#          ending in R in BFI-2) are already reverse-scored in the file: e.g.
#          BFI-2 E1 and E3R correlate +0.25. They are kept as given.
#          id = row number. cov_age (years; one value of 99 kept as given),
#          cov_gender (1 = male, 2 = female, per the codebook).
# Left out: marital, occupational and educational status; the criterion
#          questions (crimes, debts, convictions, car races, spending, jobs),
#          which are counts or sensitive self-reports outside any scale; all
#          mean and sum scores.
# Name:    the year is uncertain (paper not located; PsycTests record 2020).

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/sn2wj/uSDT_data.csv", sha256 = "a71e3cdfc933bab85c041666d2460bc66c55db874e5bb2a452ffe028317caa7b", url = osf_url("g2m4z"))
cb <- recipe_input("raw/sn2wj/codebook_uSDT.xlsx", sha256 = "24b085e96c0d77bf66e2262de34a6887c995fcb9c874206e027f4b859fd7604b", url = osf_url("fpj95"))

d <- utils::read.csv2(raw, check.names = FALSE, fileEncoding = "UTF-8-BOM")
x <- as.data.frame(readxl::read_excel(cb, .name_repair = "minimal"))
names(x)[1] <- "var"
id <- seq_len(nrow(d))
covs <- c(cov_age = "demo_age", cov_gender = "demo_gender")
tabs <- c("uSDT" = "usdt", "SDT" = "sdt", "DD" = "dd", "BFI-2" = "bfi2", "FFNI-SF" = "ffni_sf",
          "I-8" = "i8", "NARQ-S" = "narq_s", "NISS" = "niss", "NN" = "nn", "NPI-15" = "npi15",
          "PID-5-B5" = "pid5_b5", "RSES" = "rses", "SOI-R" = "soi_r", "VAST" = "vast")

expect <- list(
  "wehner_2021_usdt" = list(rows = 8559, ids = 951, items = 9, resp_sum = 24035, resp_na = 0,
    sha256 = "4a64e4c37e271f663fa54b39d042faa0c66a21080ce2df210741e5484b7ad519"),
  "wehner_2021_sdt" = list(rows = 21726, ids = 810, items = 27, resp_sum = 64864, resp_na = 0,
    sha256 = "3f80d6e7b75fa740b4aac38c23580280a1721f8b50e762af8187abaaf7a78608"),
  "wehner_2021_dd" = list(rows = 9444, ids = 787, items = 12, resp_sum = 35491, resp_na = 0,
    sha256 = "04262b5f583ff33ccd6165f53399d9c0d743f56f5510aaf4aae477d157d161a2"),
  "wehner_2021_bfi2" = list(rows = 51236, ids = 866, items = 60, resp_sum = 172835, resp_na = 0,
    sha256 = "7355d20a50a77955748a0c753668881e983cdef83b500768729cd50f638c9a50"),
  "wehner_2021_ffni_sf" = list(rows = 54008, ids = 927, items = 60, resp_sum = 140015, resp_na = 0,
    sha256 = "0aeb07466fdfce8750924303a84933faff8e2659ed02c729d5c8178436560173"),
  "wehner_2021_i8" = list(rows = 4216, ids = 527, items = 8, resp_sum = 13602, resp_na = 0,
    sha256 = "7d7cd92d3664993d67b7090e588da5f4cb3ac5826812356b331bbb57f9a8ba40"),
  "wehner_2021_narq_s" = list(rows = 5604, ids = 934, items = 6, resp_sum = 14607, resp_na = 0,
    sha256 = "19738c298fe155684911ba122c7c56c5240e1937fa2f963d4059aa96d95141a0"),
  "wehner_2021_niss" = list(rows = 9108, ids = 828, items = 11, resp_sum = 25656, resp_na = 0,
    sha256 = "463f7b9b7b194dde1010f90b442905b67d7502513c2baa6cf8e41a97075595ca"),
  "wehner_2021_nn" = list(rows = 8775, ids = 975, items = 9, resp_sum = 26278, resp_na = 0,
    sha256 = "eb209bb25523edb48d0273c0d1f73ff532efadb013d72dc225516ce3b590da4b"),
  "wehner_2021_npi15" = list(rows = 12390, ids = 826, items = 15, resp_sum = 3822, resp_na = 0,
    sha256 = "9037adbbacf6e050b6afa5189b374528dd47669296639b81d717073473321312"),
  "wehner_2021_pid5_b5" = list(rows = 20260, ids = 817, items = 25, resp_sum = 40631, resp_na = 0,
    sha256 = "375d8baa6f13a4ce3262361c5c86865c807fc7f1e55f55c5d4b6a0d6d2ade7d3"),
  "wehner_2021_rses" = list(rows = 8340, ids = 834, items = 10, resp_sum = 24970, resp_na = 0,
    sha256 = "b743f1efb54648610d2dba6d654ed53086845d15c7ac5ebd7a9851d6ed3e74b1"),
  "wehner_2021_soi_r" = list(rows = 7230, ids = 805, items = 9, resp_sum = 20026, resp_na = 0,
    sha256 = "bfe168b3bafb9630ca87da9a9b945745d5f84e6853635799c993d75b7286cdc2"),
  "wehner_2021_vast" = list(rows = 15454, ids = 970, items = 16, resp_sum = 32495, resp_na = 0,
    sha256 = "dc10decc3c80958c5c05861553f2efb797b15bd9ca4b6576ae1cef511faf830e")
)

for (q in names(tabs)) {
  cols <- x$var[!is.na(x$questionnaire) & x$questionnaire == q]
  tab <- paste0("wehner_2021_", tabs[[q]])
  recipe_output(recipe_melt(d, cols, id, covs), tab, expect[[tab]])
}
