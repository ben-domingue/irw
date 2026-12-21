# IRW recipe: cyniakcieciura_2023_{fczkt,aaq,swls}
#
# Source:  Cyniak-Cieciura, M., Białaszek, W., Dudek, J., Ostaszewski, P.
#          (2023), "Temperament, life satisfaction, and the role of
#          psychological flexibility", Journal of Individual Differences,
#          doi:10.1027/1614-0001/a000396.
#          Data: OSF project pjrza, "final_dataset.sav". https://osf.io/pjrza/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  538 Polish adults. Items as answered:
#            _fczkt  Formal Characteristics of Behaviour - Temperament
#                    Inventory (FCZ-KT), 100 items, 1-4
#            _aaq    Acceptance and Action Questionnaire-II, AAQ1-AAQ7, 1-7
#            _swls   Satisfaction with Life Scale, 5 items, 1-7
#          id = the file's ID. cov_gender (0 = female, 1 = male), cov_age,
#          cov_education (1 = primary, 2 = high school, 3 = university).
# Left out: the reversed AAQ copies (AAQ*R), scale scores and temperament
#          clusters.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/pjrza/final_dataset.sav", sha256 = "7c7cd21feb1d0273ac202c54183c4dc443bbdaa4e12a1c34cd38c15b0062e21a", url = osf_url("cp9fz"))

d <- haven::read_sav(raw)
covs <- c(cov_gender = "Gender", cov_age = "Age", cov_education = "education")
tabs <- list(fczkt = paste0("FCZ_", 1:100), aaq = paste0("AAQ", 1:7), swls = paste0("SWLS", 1:5))

expect <- list(
  "cyniakcieciura_2023_fczkt" = list(rows = 53561, ids = 537, items = 100, resp_sum = 142239, resp_na = 0,
    sha256 = "1e4603aeaa1dd47bc0f77242b9974f708ff98ab9b94a0ca25aef3caba24960ae"),
  "cyniakcieciura_2023_aaq" = list(rows = 3725, ids = 533, items = 7, resp_sum = 11225, resp_na = 0,
    sha256 = "b656dd59631f2de7bbf9a42f83b34b5c887ecb848f1e52db8dd16174d10bece4"),
  "cyniakcieciura_2023_swls" = list(rows = 2674, ids = 535, items = 5, resp_sum = 11304, resp_na = 0,
    sha256 = "812468be947cde7950beb9c094e562fc0211840770167beab5ae85b2f550c5fb")
)

for (t in names(tabs)) {
  tab <- paste0("cyniakcieciura_2023_", t)
  recipe_output(recipe_melt(d, tabs[[t]], d$ID, covs), tab, expect[[tab]])
}
