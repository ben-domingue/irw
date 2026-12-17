# IRW recipe: schakowski_2022_icg_study{1,2}
#
# Source:  Schakowski, A., Tönnies, J., Friederich, H.-C., Hartmann, M. et al.
#          (2022), "The Inventory of Complicated Grief - A Systematic
#          Psychometric Review and Conceptual Replication Study of the
#          Structural Validity", Assessment, doi:10.1177/10731911221100980.
#          Data: OSF project vmcsg, "Raw_Data/raw_data_study1.csv" and
#          "Raw_Data/raw_data_study2.csv". https://osf.io/vmcsg/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw files: downloaded automatically (semicolon-separated).
# Output:  two tables, German bereaved adults, the 19 ICG items
#          (ICG01-ICG19), 0-4 as answered:
#            _icg_study1  359 people
#            _icg_study2  259 people
#          id = the file's ID. The files have no covariates.

source("irw_recipe_helpers.R", local = TRUE)

files <- c(study1 = "mjx4b", study2 = "wevzt")
sha <- c(study1 = "27162c87931951ea7a3a54bc05f39d1b6c0bd1deda5c7f816efc9d9bcf1cb931", study2 = "3ae33a58e6dc6c7f8247e8cf4d058b7e729272d067ec16699531cd965a916f56")

expect <- list(
  "schakowski_2022_icg_study1" = list(rows = 6756, ids = 359, items = 19, resp_sum = 9898, resp_na = 0,
    sha256 = "785ebe6f907d125cecf3cffb9a8aac5e8461b3774659daa30d26bc766d2c36e9"),
  "schakowski_2022_icg_study2" = list(rows = 4921, ids = 259, items = 19, resp_sum = 7042, resp_na = 0,
    sha256 = "647fe48b12c09d0c8f847fd118f19edeaaea05eb8bf488c204aaa0fbdc25ac31")
)

for (s in names(files)) {
  raw <- recipe_input(paste0("raw/vmcsg/raw_data_", s, ".csv"), sha256 = sha[[s]], url = osf_url(files[[s]]))
  d <- utils::read.csv(raw, sep = ";")
  tab <- paste0("schakowski_2022_icg_", s)
  recipe_output(recipe_melt(d, sprintf("ICG%02d", 1:19), d$ID), tab, expect[[tab]])
}
