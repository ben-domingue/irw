# IRW recipe: starsinca_perlstein_2022
#
# Source:  Perlstein, S., Wagner, N. J., Domínguez-Álvarez, B. et al. (2022),
#          "Psychometric Properties, Factor Structure, and Validity of the
#          Sensitivity to Threat and Affiliative Reward Scale in Children and
#          Adults", Assessment, doi:10.1177/10731911221128946.
#          Data: OSF project 5qxv6, "Data File - Sample 1/STARS_Sample1.sav".
#          https://osf.io/5qxv6/
# Why a recipe: the OSF project is public but carries no licence. IRW once
#          hosted this table under the same name and withdrew it; the recipe
#          rebuilds it from the authors' file instead.
# Raw file: downloaded automatically (51 KB).
# Output:  one table: parent reports on 303 children for the 64 STARS items
#          (STAR1-STAR64), 1-4 (Never ... Always). id = the file's ID.
#          cov_childage (years), cov_childsex (0 = female, 1 = male), cov_site.
#          The retired IRW table had the same items and ids but no covariates.
# Left out: family income, education, ethnicity, parent characteristics,
#          and the BIS/BAS, SDQ, CBCL and ICU scores.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/5qxv6/STARS_Sample1.sav",
                    sha256 = "a12b682f574d48aa494add06022b020b8f422f603017e0173d919559d7f69ae9",
                    url = osf_url("p9mnw"))

d <- haven::read_sav(raw)
d[] <- lapply(d, function(v) { v <- haven::zap_labels(v); if (is.numeric(v)) v[v == -9999] <- NA; v })
items <- paste0("STAR", 1:64)

expect <- list(
  "starsinca_perlstein_2022" = list(rows = 19350, ids = 303, items = 64, resp_sum = 53143, resp_na = 0,
    sha256 = "bc1ee79d3c5f0235792bf7230bc5216dfc0bce45e573ea2b7ae7db8c9b468b3c")
)

recipe_output(recipe_melt(d, items, d$ID, c(cov_childage = "Childage", cov_childsex = "childsex", cov_site = "site")),
              "starsinca_perlstein_2022", expect$starsinca_perlstein_2022)
