# IRW recipe: chevrier_2022_* (MOPS and the scales given alongside it)
#
# Source:  Chevrier, B., Soenens, B., Skhirtladze, N. et al. (2022), "The
#          psychometric qualities of a short version of the multidimensional
#          overprotective parenting scale", European Journal of Developmental
#          Psychology, doi:10.1080/17405629.2022.2079630.
#          Data: OSF project k4tvw, four files, one per sample:
#          Data_MOPS_AdoSwiss.xlsx, Data_MOPS_AdoYABelgian.xlsx,
#          Data_MOPS_YAGeorgian.xlsx, Data_MOPS_ParentSwiss.xlsx.
#          https://osf.io/k4tvw/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw files: downloaded automatically (0.06-0.24 MB each).
# Design:  adolescents and young adults (Swiss, Belgian, Georgian) rated their
#          mother and, except in Georgia, their father on the parenting
#          scales; the file has one row per child and parent. Parents
#          (Swiss) rated their own parenting. So:
#          - parenting scales reported by children: one row per child, items
#            suffixed _m (about mother) and _f (about father);
#          - the same scales reported by parents: separate _parent tables;
#          - the children's own symptom and well-being scales appear on both
#            of a child's rows with identical values (checked), and are taken
#            once.
#          cov_sample: Swiss adolescents (1), Belgian adolescents and young
#          adults (2), Georgian young adults (3), Swiss parents (4). id =
#          sample * 10000 + the file's id (the Georgian file has no id; row
#          number is used). One Swiss id appears on four rows and is left out.
#          cov_gender, cov_age as in the files (codes unlabelled).
# Output:  child reports: _mops (35 items, 1-5), _crpbi (7, 1-5), _ppass
#          (24, 1-5, Swiss), _pops (7, 1-5, Belgian), _dapcs (20, 1-5,
#          Georgian, mother only);
#          parent reports: _mops_parent, _crpbi_parent, _ppass_parent,
#          _pos_parent (7, 1-5), _stai_parent (6, 1-5), _phq_parent (8, 0-3);
#          children's own scales: _sasa (12, 1-5), _scared (17, 0-2), _sppa
#          (5, 1-5), _phq (8, 0-3) (Swiss); _stai (6, 0-3), _cesd (12, 0-3),
#          _swls (5, 1-5) (Belgian).
#          Items as in the files; names ending in r or d are marked that way
#          in the source and kept as given (direction not documented).
# Left out: nationality, language and all scale scores.

source("irw_recipe_helpers.R", local = TRUE)

files <- c("Data_MOPS_AdoSwiss.xlsx" = "4k2mc", "Data_MOPS_AdoYABelgian.xlsx" = "ath3m",
           "Data_MOPS_YAGeorgian.xlsx" = "n4zuw", "Data_MOPS_ParentSwiss.xlsx" = "gy8cj")
sha <- c("Data_MOPS_AdoSwiss.xlsx" = "a184151a24b649c36869155f91711a3ee02427846d7f84bd3f0643aad9ad43e4", "Data_MOPS_AdoYABelgian.xlsx" = "5548efe20dadda236f24e65f6978f09da51f4b154dc8919dd6d6b2f69233df82",
         "Data_MOPS_YAGeorgian.xlsx" = "277574187dd2ef47fd47708d5d5d8d6e744d08af5592d9fe8ae6e3e47055ea1a", "Data_MOPS_ParentSwiss.xlsx" = "85c7b8ad95d43ad686af729084b1f5da2cb021ba895b328672beccc7c310a057")
S <- lapply(seq_along(files), function(i) {
  f <- names(files)[i]
  p <- recipe_input(file.path("raw/k4tvw", f), sha256 = sha[[f]], url = osf_url(files[[i]]))
  d <- as.data.frame(readxl::read_excel(p))
  if (!"id" %in% names(d)) d$id <- seq_len(nrow(d))
  if (i == 1) d <- d[d$id != names(which(table(d$id) > 2)), ]
  d$pid <- i * 10000 + d$id
  d$sample <- i
  d
})
names(S) <- c("ado_ch", "ado_be", "ya_ge", "par_ch")
covs <- c(cov_sample = "sample", cov_gender = "Gender", cov_age = "Age")
cols <- function(d, p) grep(p, names(d), value = TRUE)

# parenting scale reported by children: mother/father rows side by side
child_rep <- function(p, samples) do.call(rbind, lapply(samples, function(s) {
  d <- S[[s]]
  do.call(rbind, lapply(c(m = "Mother-child", f = "Father-child"), function(v) {
    x <- d[d$MOPSversion == v, ]
    if (!nrow(x)) return(NULL)
    it <- cols(x, p)
    recipe_melt(x, it, x$pid, covs, item_names = paste0(it, "_", substr(tolower(v), 1, 1)))
  }))
}))
# own scales: one row per person
own <- function(p, samples) do.call(rbind, lapply(samples, function(s) {
  x <- S[[s]][!duplicated(S[[s]]$pid), ]
  recipe_melt(x, cols(x, p), x$pid, covs)
}))

expect <- list(
  "chevrier_2022_mops" = list(rows = 56325, ids = 1000, items = 70, resp_sum = 132542, resp_na = 0,
    sha256 = "b0dc1359f8064fa1ee02a7b926d20756c6ac8923e5e8d013c5599ad610c7ee3d"),
  "chevrier_2022_crpbi" = list(rows = 9085, ids = 688, items = 14, resp_sum = 34945, resp_na = 0,
    sha256 = "ef523964d3ecf87d14837b022c7c2ac5a6d497fd3e7cb31df5ff20a8c7ddc781"),
  "chevrier_2022_ppass" = list(rows = 14481, ids = 313, items = 48, resp_sum = 44913, resp_na = 0,
    sha256 = "d8ae6c8200f6fac7bfd842bb4ae3eee6b800af13f3957710912401c03b6fab94"),
  "chevrier_2022_pops" = list(rows = 4874, ids = 375, items = 14, resp_sum = 18785, resp_na = 0,
    sha256 = "42bf407d83ef493009ead63dab2beffb7631476b7fa4ca4326a489a7dd1bc0b6"),
  "chevrier_2022_dapcs" = list(rows = 6240, ids = 312, items = 20, resp_sum = 12263, resp_na = 0,
    sha256 = "d6c365d796584b3fee63a71f609f517beab31bb9daf4c1c3005ef344008c40a9"),
  "chevrier_2022_mops_parent" = list(rows = 16193, ids = 465, items = 35, resp_sum = 34842, resp_na = 0,
    sha256 = "977d386329a41b8cce9062ce98e0bc9c0f199e56e8500db3cf2bd945b1f777ce"),
  "chevrier_2022_crpbi_parent" = list(rows = 3239, ids = 464, items = 7, resp_sum = 14026, resp_na = 0,
    sha256 = "1217b933cd43bb96431d30d523945c445fed54268b77f4a3ef026bb75b19059b"),
  "chevrier_2022_ppass_parent" = list(rows = 11105, ids = 465, items = 24, resp_sum = 33431, resp_na = 0,
    sha256 = "03d0df006230fea9d6f00e6e46f4d144543ff21f71746208d598773c01d5f96c"),
  "chevrier_2022_pos_parent" = list(rows = 3200, ids = 464, items = 7, resp_sum = 7498, resp_na = 0,
    sha256 = "3044bfc82129e6c0965a9d688cc060aa484ee000b59b24e8035b7b293fed96a4"),
  "chevrier_2022_stai_parent" = list(rows = 2772, ids = 463, items = 6, resp_sum = 6563, resp_na = 0,
    sha256 = "036bbeb162b540c0096d338c9d97b748dacc2aaacc8a18f4ff25a9b806fd8a71"),
  "chevrier_2022_phq_parent" = list(rows = 3685, ids = 462, items = 8, resp_sum = 2654, resp_na = 0,
    sha256 = "4158258e1b12cde7cbb2d2fa44b9efaabd46573b6f43d3eb273f0bcd467d26a3"),
  "chevrier_2022_sasa" = list(rows = 3730, ids = 312, items = 12, resp_sum = 8909, resp_na = 0,
    sha256 = "ad5ef16db2fd2dfa5a2f920cb7a26532ef416b4ea907ee45e160d228036a0948"),
  "chevrier_2022_scared" = list(rows = 5250, ids = 311, items = 17, resp_sum = 3536, resp_na = 0,
    sha256 = "e9038a7fe9c332264f4e5430355addf77f9bc3f67a8f7dc5272ace42934de268"),
  "chevrier_2022_sppa" = list(rows = 1554, ids = 312, items = 5, resp_sum = 5794, resp_na = 0,
    sha256 = "9e82638273d90ac53d46afc721b243decb734ac202c577c51cc5188044518130"),
  "chevrier_2022_phq" = list(rows = 2446, ids = 309, items = 8, resp_sum = 2573, resp_na = 0,
    sha256 = "f0d546c5d756955de83301901fe0352e80e67819d004aec385d7fe2369fc477d"),
  "chevrier_2022_stai" = list(rows = 2113, ids = 356, items = 6, resp_sum = 2576, resp_na = 0,
    sha256 = "28996f2e7b431ee86ed9496b84ecb6194ddd6f11e02f6002db26561a7093aabc"),
  "chevrier_2022_cesd" = list(rows = 4233, ids = 355, items = 12, resp_sum = 4829, resp_na = 0,
    sha256 = "ca7441554d884464dc6ae2da9919fd3344028d577917dc7c3f5405af7b0c79e2"),
  "chevrier_2022_swls" = list(rows = 1697, ids = 342, items = 5, resp_sum = 5676, resp_na = 0,
    sha256 = "707d2bcc30bd5a0af7c2ddf67547c124998beb90035a39c3e9e3b8d656d6d7f6")
)

out <- list(
  chevrier_2022_mops         = child_rep("^mops[0-9]+$", c("ado_ch", "ado_be", "ya_ge")),
  chevrier_2022_crpbi        = child_rep("^crpbi[0-9]+$", c("ado_ch", "ado_be")),
  chevrier_2022_ppass        = child_rep("^ppass[0-9]+$", "ado_ch"),
  chevrier_2022_pops         = child_rep("^pops[0-9]+$", "ado_be"),
  chevrier_2022_dapcs        = child_rep("^dapcs[0-9]+d?$", "ya_ge"),
  chevrier_2022_mops_parent  = own("^mops[0-9]+$", "par_ch"),
  chevrier_2022_crpbi_parent = own("^crpbi[0-9]+$", "par_ch"),
  chevrier_2022_ppass_parent = own("^ppass[0-9]+$", "par_ch"),
  chevrier_2022_pos_parent   = own("^pos[0-9]+$", "par_ch"),
  chevrier_2022_stai_parent  = own("^stai[0-9]+r?$", "par_ch"),
  chevrier_2022_phq_parent   = own("^phq[0-9]+$", "par_ch"),
  chevrier_2022_sasa         = own("^sasa[0-9]+$", "ado_ch"),
  chevrier_2022_scared       = own("^scared[0-9]+$", "ado_ch"),
  chevrier_2022_sppa         = own("^sppa[0-9]+r?$", "ado_ch"),
  chevrier_2022_phq          = own("^phq[0-9]+$", "ado_ch"),
  chevrier_2022_stai         = own("^stai[0-9]+r?$", "ado_be"),
  chevrier_2022_cesd         = own("^cesd[0-9]+r?$", "ado_be"),
  chevrier_2022_swls         = own("^swls[0-9]+$", "ado_be")
)
for (tab in names(out)) recipe_output(out[[tab]], tab, expect[[tab]])
