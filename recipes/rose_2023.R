# IRW recipe: rose_2023_sco_{sco,rses,bsmas,bmes,fomo,ucla}
#
# Source:  Rose, J. P. et al., "Social Comparison Orientation (SCO) and the
#          Fear of Missing Out (FoMO)". Data: OSF project c3nq2, "SCO Study
#          1_Posting.sav". https://osf.io/c3nq2/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  288 US respondents (Study 1; ages 14-40). Items as answered, names
#          as in the file:
#            _sco    Iowa-Netherlands Comparison Orientation items, SCO1-SCO23, 1-5
#            _rses   Rosenberg Self-Esteem Scale, RSE1-RSE10, 1-4
#            _bsmas  Bergen Social Media Addiction Scale, 6 items, 1-5
#            _bmes   Benign and Malicious Envy Scale, 10 items, 1-6
#            _fomo   Fear of Missing Out scale, 10 items, 1-5
#            _ucla   UCLA Loneliness Scale, 20 items, 1-4
#          id = the file's Participant. cov_gender (1 = female, 2 = male,
#          3 = other), cov_age.
# Left out: the reversed copies (*_R), all means and centred scores,
#          duration, relationship status, ethnicity, race, parental education
#          and income. Study 2 is not used: it is an experiment whose file
#          also holds typed descriptions of a real person the participant
#          knows.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/c3nq2/SCO Study 1_Posting.sav", sha256 = "03052d5ce2c4cbecab2cb775c58f29f88442990144223180d74f9192d3d9e58c", url = osf_url("fcdth"))

d <- haven::read_sav(raw)
covs <- c(cov_gender = "Gender", cov_age = "Age")
tabs <- list(sco = paste0("SCO", 1:23), rses = paste0("RSE", 1:10), bsmas = paste0("BSMAS_", 1:6),
             bmes = paste0("BMES", 1:10), fomo = paste0("FOMO", 1:10), ucla = paste0("UCLALS_", 1:20))

expect <- list(
  "rose_2023_sco_sco" = list(rows = 6624, ids = 288, items = 23, resp_sum = 20939, resp_na = 0,
    sha256 = "0bf5c47570dfeb52cb7db1158d48daac585d4c6913c399f3b1cc25aa18c89fce"),
  "rose_2023_sco_rses" = list(rows = 2880, ids = 288, items = 10, resp_sum = 7651, resp_na = 0,
    sha256 = "793a77a9a699a4978bafbfd13cf27a05df94e1fe6f7b4c09a595765ec250caf4"),
  "rose_2023_sco_bsmas" = list(rows = 1728, ids = 288, items = 6, resp_sum = 4445, resp_na = 0,
    sha256 = "c25c8000ebf6df0f0def7024c700f94d9905e170edc609deef15ac7fd8add0a6"),
  "rose_2023_sco_bmes" = list(rows = 2880, ids = 288, items = 10, resp_sum = 8904, resp_na = 0,
    sha256 = "dd714c7fbd991d8cbfedf67a268d114330863b0d83ff0cea7f4d3b0b9c37b815"),
  "rose_2023_sco_fomo" = list(rows = 2880, ids = 288, items = 10, resp_sum = 7032, resp_na = 0,
    sha256 = "120f02483cf81efb00a631ed314e72bb887b98267f8cb13c9d427b07f1160dec"),
  "rose_2023_sco_ucla" = list(rows = 5755, ids = 288, items = 20, resp_sum = 15256, resp_na = 0,
    sha256 = "ed65d94c1c32cad300c96450d7befa29307fe750d2ef9d09892264660375ea35")
)

for (t in names(tabs)) {
  tab <- paste0("rose_2023_sco_", t)
  recipe_output(recipe_melt(d, tabs[[t]], d$Participant, covs), tab, expect[[tab]])
}
