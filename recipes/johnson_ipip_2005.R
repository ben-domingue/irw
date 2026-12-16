# IRW recipe: johnson_ipip_2005
#
# Source:  Johnson, J. A. (2005). Ascertaining the validity of web-based
#          personality inventories. J. of Research in Personality, 39, 103-129.
#          doi:10.1016/j.jrp.2004.09.009. Data: https://osf.io/sxeq5/
#          (component of Johnson's IPIP-NEO data repository, https://osf.io/tbmh5/)
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost a reformatted copy.
# Raw file: ipip20993.sav, 9 MB (downloaded automatically from OSF).
# Needs:   R >= 4.5 (or the digest package) and haven.
# Output:  johnson_ipip_2005.csv, 6.3 million rows: the 300 IPIP-NEO items,
#          resp 1-5, with 0 (missing in the source) set to NA. Per the
#          codebook, reverse-scored items were already recoded by the survey
#          software when collected; IRW keeps them as delivered.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/sxeq5/ipip20993.sav",
                    sha256 = "8c5a35045175bd28fd1738caaa351faa8ffb8c82d7e28cde2a86351d6b6b72f5",
                    url = "https://osf.io/download/4sh5n/")

d <- haven::read_sav(raw)
d[] <- lapply(d, haven::zap_labels)
items <- grep("^i[0-9]+$", names(d), value = TRUE)    # i1 ... i300
w <- as.matrix(d[, items])
w[w == 0] <- NA                                       # 0 codes a missing answer

# Codebook (DAT20993.doc): SEX 1 = male, 2 = female. One respondent has an
# undocumented 4, set to NA.
sex <- as.numeric(d$sex)
sex[!sex %in% c(1, 2)] <- NA

long <- data.frame(id      = rep(seq_len(nrow(d)), each = length(items)),
                   item    = rep(sub("^i", "", items), times = nrow(d)),
                   resp    = as.vector(t(w)),
                   cov_age = rep(as.numeric(d$age), each = length(items)),
                   cov_sex = rep(sex, each = length(items)))

recipe_output(long, "johnson_ipip_2005",
  # Fingerprint includes cov_sex, which IRW's earlier copy lacked; every other
  # column was checked identical to that copy (2026-12-16).
  list(rows = 6297900, ids = 20993, items = 300, resp_sum = 21301341, resp_na = 33691,
       sha256 = "340dcae6ac56fd03385bd332049fc5da8a3ffe6f6157d3db9649d527e739d3fe"))
