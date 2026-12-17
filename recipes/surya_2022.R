# IRW recipe: surya_2022_ipip_{a,c,e,es,i}
#
# Source:  Surya, ... Akhtar, H. et al. (2022), "Analisis Rasch Model
#          Indonesia the International Personality Item Pool-Big Five Markers
#          (IPIP-BFM-50)", Persona, doi:10.30996/persona.v10i2.5552.
#          Data: OSF project uca3p, "Raw data all IPIP-50.xlsx".
#          https://osf.io/uca3p/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically. (The project's per-domain "Winstep"
#          files are the same items prepared for Winsteps; not used.)
# Output:  one table per domain of the Indonesian IPIP-BFM-50, 1019
#          respondents, 10 items each, 1-5, as answered:
#            _a agreeableness, _c conscientiousness, _e extraversion,
#            _es emotional stability, _i intellect.
#          Four responses of 0 (outside the 1-5 scale) are dropped.
#          id = the file's No. cov_gender (Female / Male), cov_age (years),
#          cov_education (JHS, SHS, BA, MA, PHD as in the file).
# Left out: an unlabelled last column (H / S).

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/uca3p/Raw data all IPIP-50.xlsx", sha256 = "defc345377f9a029b69dcffced302640301c4c05afb6af43db93cb9e1de170f6", url = osf_url("qz4ud"))

d <- suppressMessages(as.data.frame(readxl::read_excel(raw)))
covs <- c(cov_gender = "Gender", cov_age = "Age", cov_education = "Eucation")
dom <- c(a = "A", c = "C", e = "E", es = "ES", i = "I")

expect <- list(
  "surya_2022_ipip_a" = list(rows = 10189, ids = 1019, items = 10, resp_sum = 38337, resp_na = 0,
    sha256 = "49b9b6e5f84fb0c8ef7f23fbe0798b5c0128ec7385253d78cb39693f9e0b3060"),
  "surya_2022_ipip_c" = list(rows = 10189, ids = 1019, items = 10, resp_sum = 35510, resp_na = 0,
    sha256 = "30284fb326a79f11160fbd0fa912ec0e3741652af96c7cf99c68967d3f6b7625"),
  "surya_2022_ipip_e" = list(rows = 10188, ids = 1019, items = 10, resp_sum = 31919, resp_na = 0,
    sha256 = "e15366059d47f2f15ad477f4af98cd34bad578ad840340f66e1e3ffbd9660cf4"),
  "surya_2022_ipip_es" = list(rows = 10190, ids = 1019, items = 10, resp_sum = 28790, resp_na = 0,
    sha256 = "2593e12e6bd38ff7c3cc1e0d29366bffca09062bc9ff784ee764e6a12e813f30"),
  "surya_2022_ipip_i" = list(rows = 10190, ids = 1019, items = 10, resp_sum = 35156, resp_na = 0,
    sha256 = "9e04aae1d13b01ddde9b4971d3d1a29ff927b95672060a9a06082caff8ecbe2a")
)

for (k in names(dom)) {
  items <- paste0(dom[[k]], 1:10)
  long <- recipe_melt(d, items, d$No, covs)
  tab <- paste0("surya_2022_ipip_", k)
  recipe_output(long[long$resp %in% 1:5, ], tab, expect[[tab]])
}
