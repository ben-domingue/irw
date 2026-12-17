# IRW recipe: erfanian_2023_{sfive,sfive_t,pswq,iri,cerq,maia}
#
# Source:  Erfanian, M., Komasi, Z., Vitoratou, S. et al., "Multidimensional
#          Characterization of Misophonia: Toward the Emerging Psychometric
#          Perspective" (Farsi validation of the S-Five). Data: OSF project
#          wku58, "SFive + Validity initial merge.xlsx". https://osf.io/wku58/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically (0.4 MB). The project also holds an
#          identical copy ("..._1.xlsx") and the same data as .xls.
# Output:  408 Iranian adults (cov_sample 0/1 as in the file):
#            _sfive    S-Five misophonia scale, 25 items, 0-10 (item names
#                      keep the file's factor prefix, e.g. ext_S506)
#            _sfive_t  S-Five-T trigger list: intensity of reaction to 37
#                      trigger sounds (S5I_01-37), 0-10
#            _pswq     Penn State Worry Questionnaire, 16 items, 1-5
#            _iri      Interpersonal Reactivity Index, 28 items, 1-5
#            _cerq     CERQ short form, 18 items, 1-5
#            _maia     MAIA, 32 items, 0-5
#          Items as answered. id = the file's ID. cov_gender (1, 2, 3 as in
#          the file), cov_age (years).
# Left out: the S-Five-T reaction-type answers (S5R_*, a nominal category per
#          trigger), every self-reported psychiatric, neurodevelopmental and
#          sound-processing diagnosis, ethnicity, education, job and country
#          history, and all scores. Table year is the OSF project's.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/wku58/SFive + Validity initial merge.xlsx", sha256 = "dcecbfbb8bc8e74239b2221e9fff5f716bd114c957bc6e2176a40bb51e3f92e7", url = osf_url("tb9sq"))

d <- as.data.frame(readxl::read_excel(raw))
covs <- c(cov_sample = "sample", cov_gender = "gender", cov_age = "age")
mk <- function(p) recipe_melt(d, grep(p, names(d), value = TRUE), d$ID, covs)

expect <- list(
  "erfanian_2023_sfive" = list(rows = 10200, ids = 408, items = 25, resp_sum = 45584, resp_na = 0,
    sha256 = "d26288777e48ee6027eb7e232600e83b317df482ea08cdf84cf5ebdc6bca59e7"),
  "erfanian_2023_sfive_t" = list(rows = 9348, ids = 407, items = 37, resp_sum = 29278, resp_na = 0,
    sha256 = "a126518bb2f07b4e16254ef1ed94225799c98ce9744ad0093a2fabcbb503eba4"),
  "erfanian_2023_pswq" = list(rows = 6191, ids = 407, items = 16, resp_sum = 18000, resp_na = 0,
    sha256 = "db0d3135b708da812ff7fc395d9ee6b9a9279f0da8e88d468838c408eafd3980"),
  "erfanian_2023_iri" = list(rows = 8528, ids = 312, items = 28, resp_sum = 26493, resp_na = 0,
    sha256 = "cd798a6a612143b98085b01d9dc8b0f58bb5b5f3f5a8aeffe57e26bff85064bf"),
  "erfanian_2023_cerq" = list(rows = 5040, ids = 306, items = 18, resp_sum = 15459, resp_na = 0,
    sha256 = "9b35845a26ca26139fe0bb55a1068ab0edf8cbaf90441ed5b6339017141609d9"),
  "erfanian_2023_maia" = list(rows = 9165, ids = 297, items = 32, resp_sum = 24914, resp_na = 0,
    sha256 = "6dc93ea7e50a24a1bc17fd8a987e6195fab7e689142c51bcddcac16cd91f1c7f")
)

recipe_output(mk("^(ext|int|imp|out|thr)_S5"), "erfanian_2023_sfive", expect$erfanian_2023_sfive)
recipe_output(mk("^S5I_"), "erfanian_2023_sfive_t", expect$erfanian_2023_sfive_t)
recipe_output(mk("^PSWQ[0-9]+$"), "erfanian_2023_pswq", expect$erfanian_2023_pswq)
recipe_output(mk("^IRI"), "erfanian_2023_iri", expect$erfanian_2023_iri)
recipe_output(mk("^CERQ"), "erfanian_2023_cerq", expect$erfanian_2023_cerq)
recipe_output(mk("^MAIA"), "erfanian_2023_maia", expect$erfanian_2023_maia)
