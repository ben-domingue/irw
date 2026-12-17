# johnson_ipip_2005: IPIP-NEO-300 item responses, Johnson (2005)
#
# Source:  Johnson, J. A. (2005). Ascertaining the validity of web-based
#          personality inventories. J. of Research in Personality, 39, 103-129.
#          doi:10.1016/j.jrp.2004.09.009. Data: https://osf.io/sxeq5/
#          (component of Johnson's IPIP-NEO data repository, https://osf.io/tbmh5/)
# Licence: the OSF nodes carry no licence. John Johnson granted IRW permission by
#          email (2023-09-13) to reformat and share the data under CC BY 4.0, so
#          the dictionary row is Original License "Permission via Email",
#          Derived License "CC BY 4.0". Until 2026-12-16 the table was held
#          privately and published only as a recipe (recipes/johnson_ipip_2005.R);
#          this script replaces that recipe and produces the same table
#          (sha256 340dcae6ac56fd03385bd332049fc5da8a3ffe6f6157d3db9649d527e739d3fe).
# Raw file: ipip20993.sav (https://osf.io/download/4sh5n/, sha256 8c5a3504...).
# Output:  johnson_ipip_2005.csv, 6,297,900 rows: 20,993 respondents x 300 items,
#          resp 1-5 with 0 (missing in the source) set to NA. Per the codebook,
#          reverse-scored items were already recoded by the survey software when
#          collected; IRW keeps them as delivered. cov_age as recorded; cov_sex
#          1 = male, 2 = female (one undocumented 4 set to NA).
#
# Usage:   Rscript data/johnson_ipip_2005.R /path/to/ipip20993.sav

library(haven)

args <- commandArgs(trailingOnly = TRUE)
sav <- if (length(args)) args[1] else "ipip20993.sav"

d <- haven::read_sav(sav)
d[] <- lapply(d, haven::zap_labels)
items <- grep("^i[0-9]+$", names(d), value = TRUE)    # i1 ... i300
w <- as.matrix(d[, items])
w[w == 0] <- NA                                       # 0 codes a missing answer

sex <- as.numeric(d$sex)
sex[!sex %in% c(1, 2)] <- NA

long <- data.frame(id      = rep(seq_len(nrow(d)), each = length(items)),
                   item    = rep(sub("^i", "", items), times = nrow(d)),
                   resp    = as.vector(t(w)),
                   cov_age = rep(as.numeric(d$age), each = length(items)),
                   cov_sex = rep(sex, each = length(items)))

# Same order as the published table: id, then item as text (locale-free radix sort).
long <- long[order(long$id, long$item, method = "radix"), ]

write.csv(long, "johnson_ipip_2005.csv", row.names = FALSE, na = "")
# Validate before upload: irw-validate johnson_ipip_2005.csv
