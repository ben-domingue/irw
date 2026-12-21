# IRW recipe: kewitz_2024_csas
#
# Source:  Kewitz, S., Leo, K., Rehbein, F. et al. (2024), "Psychometric
#          Properties of the Video Game Dependency Scale in Children",
#          Zeitschrift für Klinische Psychologie und Psychotherapie,
#          doi:10.1026/1616-3443/a000770. Data: OSF project wgy5p,
#          "Data psychometric properties CSAS.sav". https://osf.io/wgy5p/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically (50 KB).
# Output:  one table: the 18 items of the parent-report Video Game Dependency
#          Scale (CSAS, Fremdeinschätzung) about 842 children, 0-3
#          (0 = "stimmt nicht" ... 3 = "stimmt genau"). id = the file's casenum.
# Left out: daily gaming minutes (a measured quantity), the criterion counts
#          and diagnosis derived from the items.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/wgy5p/Data psychometric properties CSAS.sav",
                    sha256 = "179060c37a7555cae3b83c256f1e4fb8a99d8c113fd22fb87712fd363e3a9707",
                    url = osf_url("457qv"))

d <- haven::read_sav(raw)
items <- paste0("CSAS_FE_", 1:18)

expect <- list(
  "kewitz_2024_csas" = list(rows = 15064, ids = 842, items = 18, resp_sum = 6435, resp_na = 0,
    sha256 = "a0ca05797d2ae3ed896abea6960bae6b1df6d4d4f7f34f5feb0b9edf1062980b")
)

recipe_output(recipe_melt(d, items, as.numeric(d$casenum), item_names = paste0("csas", 1:18)),
              "kewitz_2024_csas", expect$kewitz_2024_csas)
