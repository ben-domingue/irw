# Codes TIPI1-TIPI10 are the source's; the wording is the originator's numbered form.
# Test: article Table 4 prints the correlation of each two-item subscale. Under the published key (1-6, 2-7, 3-8, 4-9, 5-10) the
# observed correlations must match in size and be negative (raw answers, one item of each pair is keyed the other way).
# Usage: Rscript verify_foulkes_2017_tipi.R [response csv]
a <- commandArgs(TRUE)
d <- if (length(a)) read.csv(a[1]) else as.data.frame(irw::irw_fetch("foulkes_2017_tipi"))
m <- tapply(as.numeric(d$resp), list(as.character(d$id), as.character(d$item)), mean)
PUB <- c(E = .26, A = .10, C = .13, N = .26, O = .17)
obs <- sapply(1:5, function(i) cor(m[, paste0("TIPI", i)], m[, paste0("TIPI", i + 5)], use = "complete.obs"))
print(data.frame(published = PUB, observed = round(obs, 3)))
cat("This pins the pairs, not which member of a pair is which; the deposit's labels name 2, 4, 6, 8 and 10 as the reversed items.\n")
cat(if (all(obs < 0) && max(abs(abs(obs) - PUB)) < .0101) "VERDICT: PASS\n" else "VERDICT: FAIL\n")
