# IRW recipe: kankaanpaa_2023_cries8
#
# Source:  Kankaanpää, R. et al. (2023), "Psychometric properties of the
#          Children's Revised Impact of Event Scale (CRIES-8) among refugee
#          adolescents from Afghanistan, Syria, and Somalia".
#          Data: OSF project zmcfb, "EU_T1_refugees_AF_SY_SO_OSFio.sav".
#          https://osf.io/zmcfb/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  one table: the 8 CRIES-8 items, 0-3 as stored, 557 refugee
#          adolescents. id = row number. cov_origin (0, 1, 2 as in the file;
#          the three origin groups of the title, coding not documented).
# Left out: two unlabelled 0/1 indicators (LabelB, TIC) and all sum scores.
#          This is a sample of minors; nothing beyond the grouping is kept.
#          Table year is the OSF project's.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/zmcfb/EU_T1_refugees_AF_SY_SO_OSFio.sav", sha256 = "743b20459a2d57c890ffdc074a97875a5347ebf11d42d86f9891fe260c7eab95", url = osf_url("x4ktn"))

d <- haven::read_sav(raw)
d[] <- lapply(d, haven::zap_labels)

expect <- list(
  "kankaanpaa_2023_cries8" = list(rows = 4194, ids = 548, items = 8, resp_sum = 5358, resp_na = 0,
    sha256 = "0637659459ced10072f82d89a4fe939254e49de18134dee4eec14199b4ff3cd4")
)

recipe_output(recipe_melt(d, paste0("CRIES", 1:8), seq_len(nrow(d)), c(cov_origin = "ORIGIN")),
              "kankaanpaa_2023_cries8", expect$kankaanpaa_2023_cries8)
