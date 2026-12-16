# IRW recipe: PPCDRSSA_FranciscoJ_2023_{KIDS,SDQ,CDRISC,RCADS30}
#
# Source:  Francisco, J. et al. (2023), Psychometric properties of the
#          Connor-Davidson Resilience Scale ... https://osf.io/f7rp3/
#          Paper: https://pubmed.ncbi.nlm.nih.gov/38311907/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost a reformatted copy.
# Raw file: "Data availability.sav" (downloaded automatically from OSF).
# Needs:   R >= 4.5 (or the digest package) and haven.
# Run:     Rscript PPCDRSSA_FranciscoJ_2023.R   (from this folder)
# Output:  four IRW-format CSVs in the current folder.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/f7rp3/Data availability.sav",
                    sha256 = "8527ed309e67eb5fd057e4b55ca716cef05518d37ea49a5f4afa128c6fcb0580",
                    url = "https://osf.io/download/gh5ju/")

d <- haven::read_sav(raw)
d[] <- lapply(d, haven::zap_labels)
d$id <- trimws(as.character(d$COD1))   # the SPSS string is space-padded

# One table per instrument. Composite scores in the file are not responses and
# are left out; CDRISC_10 is the CD-RISC-10 total, not an item.
blocks <- list(
  KIDS    = "^KIDS",
  SDQ     = "^SDQ",
  CDRISC  = "^CDRISC",
  RCADS30 = "^RCADS30"
)
composites <- c("SDQ_E_S", "SDQ_CP", "SDQ_HYP", "SDQ_Peers", "SDQ_Prosocial_behavior", "CDRISC_10")

expect <- list(
  KIDS = list(rows = 4570, ids = 457, items = 10, resp_sum = 15862, resp_na = 0,
    sha256 = "c41616094fde742f881ac77c4678e84002c3eb3a41afa02e0dda8ba0da5a7e83"),
  SDQ = list(rows = 11575, ids = 463, items = 25, resp_sum = 11105, resp_na = 0,
    sha256 = "6de1bae793e5b0a39bd08322288d22e71e11607af431de4626ff6d8f5f4eee33"),
  CDRISC = list(rows = 11575, ids = 463, items = 25, resp_sum = 31688, resp_na = 0,
    sha256 = "deabb7315a4702a80b5d2fcabc82fec6b34887aefa819f37f1d2e548c0eea445"),
  RCADS30 = list(rows = 13830, ids = 461, items = 30, resp_sum = 10370, resp_na = 0,
    sha256 = "8be33266c6de7a073655f7656505d556f1b2b2c8099cd85f4008e41cda4e9890")
)

for (b in names(blocks)) {
  items <- setdiff(grep(blocks[[b]], names(d), value = TRUE), composites)
  w <- d[, items]
  keep <- rowSums(!is.na(w)) > 0                 # drop people with no response at all
  long <- data.frame(id   = rep(d$id[keep], each = length(items)),
                     item = rep(items, times = sum(keep)),
                     resp = as.vector(t(as.matrix(w[keep, ]))))
  recipe_output(long, paste0("PPCDRSSA_FranciscoJ_2023_", b), expect[[b]])
}
