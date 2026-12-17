# IRW recipe: palnetwork_2025_<country>_{reading,numeracy}_booklet{1,2}
#             (44 tables: 11 countries x 2 subjects x 2 booklets)
#
# Source:  PAL Network (2025), International Common Assessment of Numeracy -
#          International Common Assessment of Reading 2025 (ICAN-ICAR),
#          Version 1. Nairobi: PAL Network [producer]. Cape Town: DataFirst
#          [distributor], 2026. doi:10.25828/ah42-xw77.
#          https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/1132
# What:    a household-based oral assessment of foundational reading and
#          numeracy of children aged 5 to 16, in or out of school, national
#          samples in Bangladesh (bd), Kenya (ke), Mali (ml), Mexico (mx),
#          Mozambique (mz), Nepal (np), Nicaragua (ni), Pakistan (pk), Senegal
#          (sn), Tanzania (tz) and Uganda (ug).
# Licence: CC BY 4.0, with DataFirst's download conditions: no attempt to
#          re-identify anyone, and send DataFirst a link to publications
#          based on the data. Cite PAL Network and DataFirst.
# Why a recipe: the conditions bind whoever downloads from DataFirst, and an
#          IRW copy would pass the data on without them; PAL Network has not
#          confirmed redistribution through IRW.
# Raw file: log in at DataFirst (free), open catalogue 1132, "Get
#          Microdata", accept the terms and the confidentiality declaration,
#          download the Stata file, and put ican-icar-2025-v1.dta in
#          raw/ican-icar/.
# Needs:   haven; under 1 GB of RAM.
# Output:  one table per country, subject and booklet (`sample`: PAL's two
#          parallel booklets have different questions and children, so they
#          are separate tables). Only the 89,299 children assessed.
#            reading   l1_1-l6_5 (30 items): listening comprehension, letters
#                      or sounds, words, and three reading passages.
#            numeracy  n1-n36 (36 items).
#            resp      1 = correct, 0 = incorrect or "no response / don't
#                      know" (PAL scores both as errors).
#            resp_raw  the source code: 2 correct, 1 incorrect, 0 no
#                      response / don't know.
#            Items not given because of the stop rules are empty in the
#            source and have no row.
#          id = row number in DataFirst's file. cov_age (ch02, years),
#          cov_female (ch03), cov_urban (Location), cov_language
#          (AssessmentLanguage).
# Left out: household and child ids (random UUIDs), region and village
#          codes, the household questionnaire, the parents' block, weights
#          and PAL's scores.
# Verified: identical, cell by cell, to the package Santiago Rivadeneira
#          Quintero built for the IRW national exams collection (irw#3498)
#          from DataFirst's CSV of the same release.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/ican-icar/ican-icar-2025-v1.dta",
  sha256 = "463434ca77c895a7f960fee2b117ea9954124d57d81d0e354e3ba4cf03e43d6b",
  how = paste("Log in at https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/1132,",
              "Get Microdata, download the Stata file, and put ican-icar-2025-v1.dta in raw/ican-icar/."))

if (!requireNamespace("haven", quietly = TRUE)) stop("This recipe needs the haven package.", call. = FALSE)
reading <- c(paste0("l1_", 1:4), paste0("l2_", 1:5), paste0("l3_", 1:5),
             paste0("l4_", 1:6), paste0("l5_", 1:5), paste0("l6_", 1:5))
numeracy <- paste0("n", 1:36)
keep <- c("CountryName", "assessment", "sample", "ch02", "ch03", "Location", "AssessmentLanguage", reading, numeracy)
d <- haven::read_dta(raw, col_select = tidyselect::all_of(keep))
num <- function(v) as.numeric(unclass(v))
d$id <- seq_len(nrow(d))
stopifnot(nrow(d) == 96452)
d <- d[num(d$assessment) == 1, ]
stopifnot(nrow(d) == 89299, all(num(d$sample) %in% 1:2))

iso <- c(Bangladesh = "bd", Kenya = "ke", Mali = "ml", Mexico = "mx", Mozambique = "mz",
         Nepal = "np", Nicaragua = "ni", Pakistan = "pk", Senegal = "sn", Tanzania = "tz",
         Uganda = "ug")
stopifnot(all(d$CountryName %in% names(iso)), all(num(d$ch03) %in% 1:2),
          all(d$Location %in% c("Rural", "Urban")))

expect <- list(
  "palnetwork_2025_bd_reading_booklet1" = list(rows = 88619, ids = 3435, items = 30, resp_sum = 65240, resp_na = 0,
    sha256 = "b54bce55b7777056e792f4dcd01f5709bdfe3ab5e65b5e47932ad1242b37893a"),
  "palnetwork_2025_bd_reading_booklet2" = list(rows = 76235, ids = 3044, items = 30, resp_sum = 56224, resp_na = 0,
    sha256 = "c1a02c61a88a13456a5daa3dbcc50d96f7db0d8b800c0a0284d624a3d436bdb3"),
  "palnetwork_2025_bd_numeracy_booklet1" = list(rows = 113838, ids = 3435, items = 36, resp_sum = 72952, resp_na = 0,
    sha256 = "8f6dee04cdefecfcad16be19ea817c7b80cbb5eda8113a330cdfb0a7cb6fa88e"),
  "palnetwork_2025_bd_numeracy_booklet2" = list(rows = 100699, ids = 3044, items = 36, resp_sum = 64509, resp_na = 0,
    sha256 = "0f328f3b615e726ead95de08b9b6d00c09aec09eb40e78133037317787d20ade"),
  "palnetwork_2025_ke_reading_booklet1" = list(rows = 99351, ids = 3936, items = 30, resp_sum = 76014, resp_na = 0,
    sha256 = "7b403336603a624fdc43f9f1b081be2bc4838eb1c4166643df41a4fc4b85cf7c"),
  "palnetwork_2025_ke_reading_booklet2" = list(rows = 72030, ids = 2733, items = 30, resp_sum = 57389, resp_na = 0,
    sha256 = "b014a2d99b1016f3c940dd63859693789c4fcb25c262f4b0adcf0dd418e0a460"),
  "palnetwork_2025_ke_numeracy_booklet1" = list(rows = 131534, ids = 3936, items = 36, resp_sum = 91142, resp_na = 0,
    sha256 = "16dbbc6e7d7b54f6cf0bd3431222c9914785837236f63e3b96e2fbd8b110a286"),
  "palnetwork_2025_ke_numeracy_booklet2" = list(rows = 92371, ids = 2733, items = 36, resp_sum = 68219, resp_na = 0,
    sha256 = "94a2d5c63fdc10bcd6dc3eb2622def6b8c0fdfd192e15a7eaef2087ece4c033e"),
  "palnetwork_2025_ml_reading_booklet1" = list(rows = 78826, ids = 5293, items = 30, resp_sum = 32477, resp_na = 0,
    sha256 = "cc4284dc7aaf33e77ca5223709c26464e4351871b74080ccd858e880d48c8379"),
  "palnetwork_2025_ml_reading_booklet2" = list(rows = 61045, ids = 4295, items = 30, resp_sum = 24124, resp_na = 0,
    sha256 = "6bcf80b324db1de8e12638f2e44d9369ef41120e4e4d974277ee6e8bc028abc7"),
  "palnetwork_2025_ml_numeracy_booklet1" = list(rows = 165406, ids = 5293, items = 36, resp_sum = 59399, resp_na = 0,
    sha256 = "f147a748fed4a4f1329abb22f3f46a9ecf8b4317e5e9616b618c08332b2f9da6"),
  "palnetwork_2025_ml_numeracy_booklet2" = list(rows = 133663, ids = 4295, items = 36, resp_sum = 46360, resp_na = 0,
    sha256 = "27dcb566d9bd16963edeb959ab0d156875d62cb4c69a16facc6f1900a67d4173"),
  "palnetwork_2025_mx_reading_booklet1" = list(rows = 118470, ids = 4552, items = 30, resp_sum = 97837, resp_na = 0,
    sha256 = "7c5da13bb6df524acac23043a99083333eebed39c68c757e8b04731f355283d8"),
  "palnetwork_2025_mx_reading_booklet2" = list(rows = 92961, ids = 3557, items = 30, resp_sum = 77807, resp_na = 0,
    sha256 = "fa9c75e6af39e0313a4784c71924d90e238a0720846c8b70ba3e08982bb3c592"),
  "palnetwork_2025_mx_numeracy_booklet1" = list(rows = 152345, ids = 4552, items = 36, resp_sum = 107796, resp_na = 0,
    sha256 = "6ae2916883b73185b23c51bbb202e97fa2af73fef40d2e9b0f39f9952d5aeb6d"),
  "palnetwork_2025_mx_numeracy_booklet2" = list(rows = 119749, ids = 3557, items = 36, resp_sum = 86353, resp_na = 0,
    sha256 = "9edeae6d3e4ed6f4dc023f70bdced0f3d5d49bfc47214dba49bbc045a944a3e0"),
  "palnetwork_2025_mz_reading_booklet1" = list(rows = 81185, ids = 4710, items = 30, resp_sum = 44999, resp_na = 0,
    sha256 = "4f19c2cde56ad8f3cb9c36e0627b1fecab0067c8239953cae2b34db0fcbc01a9"),
  "palnetwork_2025_mz_reading_booklet2" = list(rows = 58158, ids = 3471, items = 30, resp_sum = 32612, resp_na = 0,
    sha256 = "02d3ba4ff5679fed446b0e7a2666d1fae182fcbff35b36941144af678a33d7ab"),
  "palnetwork_2025_mz_numeracy_booklet1" = list(rows = 148865, ids = 4710, items = 36, resp_sum = 76762, resp_na = 0,
    sha256 = "78ec9e2ec9912de921c00a3d76eb953e725667944dc415746c0cd30de61bea11"),
  "palnetwork_2025_mz_numeracy_booklet2" = list(rows = 109369, ids = 3471, items = 36, resp_sum = 56481, resp_na = 0,
    sha256 = "059982d30ab48e306a5f84166f377fb814ac1957da21b7f3cad48ca4fb87ffb3"),
  "palnetwork_2025_np_reading_booklet1" = list(rows = 65958, ids = 2504, items = 30, resp_sum = 49504, resp_na = 0,
    sha256 = "a3061c62190994fd92ad6b6253289f6ff80313266ec01c80d3bfd36facafee91"),
  "palnetwork_2025_np_reading_booklet2" = list(rows = 57872, ids = 2190, items = 30, resp_sum = 43203, resp_na = 0,
    sha256 = "9b9fbca1676d9ccd07422f3ebd08d2de2865ff5f284ae22d22a979b9b467afaa"),
  "palnetwork_2025_np_numeracy_booklet1" = list(rows = 82763, ids = 2504, items = 36, resp_sum = 56721, resp_na = 0,
    sha256 = "8647ba5136f19af1151302797ad5c138b12d9689a6d274d5612c68fda8b8637e"),
  "palnetwork_2025_np_numeracy_booklet2" = list(rows = 72364, ids = 2190, items = 36, resp_sum = 49888, resp_na = 0,
    sha256 = "5b84cb0fa84efa0f3e5e568fa7c0a40bb2072b84267cc1f83233f13e162f8ef6"),
  "palnetwork_2025_ni_reading_booklet1" = list(rows = 92261, ids = 3583, items = 30, resp_sum = 76578, resp_na = 0,
    sha256 = "7a45421bdd16283878c4a0b8399c7a8ebde7f7cad77c20f54e9845eca7e20a0d"),
  "palnetwork_2025_ni_reading_booklet2" = list(rows = 70540, ids = 2647, items = 30, resp_sum = 60741, resp_na = 0,
    sha256 = "62988a710db1bf2bf6d85275229f3b78881de816f8d86b3efbcc51ca3d84e951"),
  "palnetwork_2025_ni_numeracy_booklet1" = list(rows = 118315, ids = 3583, items = 36, resp_sum = 81005, resp_na = 0,
    sha256 = "2fb721b00f424841b6a64dbd3045477ee9c4ca1cf812bd26a8a1e59a6ab8d198"),
  "palnetwork_2025_ni_numeracy_booklet2" = list(rows = 88407, ids = 2647, items = 36, resp_sum = 63594, resp_na = 0,
    sha256 = "c85c93db6190b5e851284326791f54946ebc8452c416cdc1fac66de9e4dedd9f"),
  "palnetwork_2025_pk_reading_booklet1" = list(rows = 119244, ids = 5273, items = 30, resp_sum = 89546, resp_na = 0,
    sha256 = "6192c3988d6df6d528e69a727f332bbb68beef64f3ecb0c088786e1c0c93301c"),
  "palnetwork_2025_pk_reading_booklet2" = list(rows = 95808, ids = 3929, items = 30, resp_sum = 77130, resp_na = 0,
    sha256 = "2badd001f360e7f9d3f96be953ee5e322a1ebd3372ca93040de575411f43e50b"),
  "palnetwork_2025_pk_numeracy_booklet1" = list(rows = 174507, ids = 5273, items = 36, resp_sum = 105688, resp_na = 0,
    sha256 = "4487c83e044949743b5c4e7ed45f1c654231a6e2e00623c5ba44d1ec37f6e870"),
  "palnetwork_2025_pk_numeracy_booklet2" = list(rows = 132482, ids = 3929, items = 36, resp_sum = 92343, resp_na = 0,
    sha256 = "b30fda97a071e87ae4f93c144be4ac01bdc86dfcaa0ffa30e1d4cb507ca61e14"),
  "palnetwork_2025_sn_reading_booklet1" = list(rows = 86133, ids = 4409, items = 30, resp_sum = 51025, resp_na = 0,
    sha256 = "44eb3f99f27eacfef39f26df0ae163189984ce9bce9e4d3878ea8496f2943bea"),
  "palnetwork_2025_sn_reading_booklet2" = list(rows = 73979, ids = 3689, items = 30, resp_sum = 46423, resp_na = 0,
    sha256 = "07b607982a914663b29b59677829940696b8393886fc21ab88d588c1154fe033"),
  "palnetwork_2025_sn_numeracy_booklet1" = list(rows = 143034, ids = 4409, items = 36, resp_sum = 80928, resp_na = 0,
    sha256 = "b9d08c9b3a9b19a422ba17aba1ddcb57a63be0a4470d997d65cbe36d7250a6a6"),
  "palnetwork_2025_sn_numeracy_booklet2" = list(rows = 120200, ids = 3689, items = 36, resp_sum = 71675, resp_na = 0,
    sha256 = "f70fd0ec986390f70e2f9060f8eb6dd674ba89f98487fb0dad2a36b84f0da075"),
  "palnetwork_2025_tz_reading_booklet1" = list(rows = 163348, ids = 7204, items = 30, resp_sum = 118036, resp_na = 0,
    sha256 = "9cdc2624310e4b2719169527bba04113d9edcb223de2c621d6179d30ac2ec47f"),
  "palnetwork_2025_tz_reading_booklet2" = list(rows = 134408, ids = 5962, items = 30, resp_sum = 97654, resp_na = 0,
    sha256 = "e528f9ba281b897f7eaf671eba4e28de69c66bb0fe9f81de0ce94060a6874f97"),
  "palnetwork_2025_tz_numeracy_booklet1" = list(rows = 235185, ids = 7204, items = 36, resp_sum = 142879, resp_na = 0,
    sha256 = "a53e06fa5e4e712ae78e94e98034938895305d9ed799f760709611fd3981247d"),
  "palnetwork_2025_tz_numeracy_booklet2" = list(rows = 194684, ids = 5962, items = 36, resp_sum = 119258, resp_na = 0,
    sha256 = "524b5f9e3a2d3b132f79bb3a7fc9c4363aa5d719dbfc0a31c5da3ac3afa6df3a"),
  "palnetwork_2025_ug_reading_booklet1" = list(rows = 91754, ids = 4626, items = 30, resp_sum = 46218, resp_na = 0,
    sha256 = "9f93d03719ad06f99aae55e0fa79e2e9c00c93ce5256641e1b5aced48574729f"),
  "palnetwork_2025_ug_reading_booklet2" = list(rows = 85747, ids = 4257, items = 30, resp_sum = 43633, resp_na = 0,
    sha256 = "61c417d1f36e1eca24adcf8da5b6a84a4058afe04bb3920f94a5d3dd0a4e6aea"),
  "palnetwork_2025_ug_numeracy_booklet1" = list(rows = 148959, ids = 4626, items = 36, resp_sum = 79104, resp_na = 0,
    sha256 = "bc26dcc0f1088234664a8ec9a8a852ad6ca220d13dddffae75323d607190eb7d"),
  "palnetwork_2025_ug_numeracy_booklet2" = list(rows = 137452, ids = 4257, items = 36, resp_sum = 74896, resp_na = 0,
    sha256 = "49400ac3602f611385c3b5e24c6e41d3134bdd4c7d0beecb328ca35ee9784e78")
)

for (cn in names(iso)) for (subj in c("reading", "numeracy")) for (b in 1:2) {
  table <- sprintf("palnetwork_2025_%s_%s_booklet%d", iso[[cn]], subj, b)
  db <- d[d$CountryName == cn & num(d$sample) == b, ]
  items <- if (subj == "reading") reading else numeracy
  long <- do.call(rbind, lapply(items, function(it) {
    raw_code <- num(db[[it]])
    data.frame(id = db$id, item = it, resp = as.numeric(raw_code == 2), resp_raw = raw_code,
               cov_age = num(db$ch02), cov_female = as.integer(num(db$ch03) == 1),
               cov_urban = as.integer(db$Location == "Urban"),
               cov_language = db$AssessmentLanguage, stringsAsFactors = FALSE)
  }))
  long <- long[!is.na(long$resp_raw), ]
  stopifnot(all(long$resp_raw %in% 0:2))
  recipe_output(long, table, expect[[table]])
}
