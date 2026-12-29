# Item k is tied to its wording by the scale's own numbering (S2 File prints "1.1" ... "3.3"; the data columns are Item_1.1 ... Item_3.3).
# Test: article Table 3 prints each item's correlation with the total score. A swap of two columns would break it.
# Usage: Rscript verify_liang_2026_hd_care_dependency.R [response csv]; reads the live table without an argument.
a <- commandArgs(TRUE)
d <- if (length(a)) read.csv(a[1]) else as.data.frame(irw::irw_fetch("liang_2026_hd_care_dependency"))
PUB <- c(1.1, .923, 1.2, .759, 1.3, .844, 1.4, .779, 1.5, .843, 1.6, .765, 2.1, .662, 2.2, .742, 2.3, .814, 2.4, .813, 2.5, .739,
         2.6, .638, 2.7, .538, 2.8, .859, 3.1, .499, 3.2, .635, 3.3, .313)
PUB <- matrix(PUB, ncol = 2, byrow = TRUE)
m <- tapply(as.numeric(d$resp), list(as.character(d$id), as.character(d$item)), mean)
obs <- sapply(sprintf("Item_%.1f", PUB[, 1]), function(i) cor(m[, i], rowSums(m)))
print(data.frame(published = PUB[, 2], observed = round(obs, 3)))
cat("smallest gap between two published values:", min(diff(sort(PUB[, 2]))), "\n")
cat(if (max(abs(obs - PUB[, 2])) < .00051) "VERDICT: PASS\n" else "VERDICT: FAIL\n")
