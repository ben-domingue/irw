# IRW recipe: srsi_dandachifitzgerald_2023
#
# Source:  Dandachi-FitzGerald, B., De Page, L., Merckelbach, H. (2023),
#          "Detecting symptom exaggeration in compensation-seeking
#          individuals, psychotherapy clients, and individuals referred for
#          job assessments", Psychology & Neuroscience, doi:10.1037/pne0000318.
#          Data: OSF project kv2x8, "SRSI_Project1_Dutch_French_Equivalence.sav".
#          https://osf.io/kv2x8/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data. IRW once held this table and
#          withdrew it; the recipe rebuilds it under its old name.
# Raw file: downloaded automatically.
# Output:  451 Belgian adults (Dutch- or French-speaking) on the 107 items of
#          the Self-Report Symptom Inventory, 0/1 as answered (SRSI1-SRSI107;
#          one stray code 7 is set to NA). id = the file's PIN. cov_group
#          (0 = compensation claimants, 1 = psychotherapy clients, 2 = job
#          selection), cov_language (0 = Dutch, 1 = French), cov_age,
#          cov_male.
# Left out: the second copy of the items (SRSI_1-SRSI_107), in which
#          missing answers are filled with 0, and all scale scores. The old
#          IRW build melted both copies; this one keeps only the items as
#          answered.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/kv2x8/SRSI_Project1_Dutch_French_Equivalence.sav", sha256 = "b29cd4f59230813a7ae0b40d51b569abbbeb0417d53b34502cc4219fb421392b", url = osf_url("s8jv5"))

d <- haven::read_sav(raw)
items <- paste0("SRSI", 1:107)
for (v in items) { x <- as.numeric(d[[v]]); x[!x %in% c(0, 1)] <- NA; d[[v]] <- x }
covs <- c(cov_group = "Group", cov_language = "Language", cov_age = "Age", cov_male = "Male")

expect <- list(
  "srsi_dandachifitzgerald_2023" = list(rows = 48111, ids = 451, items = 107, resp_sum = 12946, resp_na = 0,
    sha256 = "8a50e0e9a7f923736c61ca7a56407f52c37fee4f3a3f7a78a0f2c2d7aef6a1a3")
)

recipe_output(recipe_melt(d, items, d$PIN, covs), "srsi_dandachifitzgerald_2023", expect$srsi_dandachifitzgerald_2023)
