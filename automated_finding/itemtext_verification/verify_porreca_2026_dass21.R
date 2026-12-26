# Codes DASS_1-DASS_21 are the source's; the wording is the official DASS-21 in its numbered order.
# Test: each item should correlate most with its own subscale under the published key.
# Usage: Rscript verify_porreca_2026_dass21.R [response csv]
a <- commandArgs(TRUE)
d <- if (length(a)) read.csv(a[1]) else as.data.frame(irw::irw_fetch("porreca_2026_dass21"))
m <- tapply(as.numeric(d$resp), list(as.character(d$id), as.character(d$item)), mean)
r <- cor(m, use = "pairwise.complete.obs")
K <- list(D = c(3, 5, 10, 13, 16, 17, 21), A = c(2, 4, 7, 9, 15, 19, 20), S = c(1, 6, 8, 11, 12, 14, 18))
hit <- 0
for (i in 1:21) {
    b <- sapply(K, function(k) mean(r[paste0("DASS_", i), paste0("DASS_", setdiff(k, i))]))
    own <- names(K)[sapply(K, function(k) i %in% k)]
    hit <- hit + (names(which.max(b)) == own)
    cat(sprintf("%2d own %s  D %.2f  A %.2f  S %.2f\n", i, own, b[["D"]], b[["A"]], b[["S"]]))
}
set.seed(1); key <- rep(names(K), each = 7); ord <- unlist(K)
null <- replicate(2000, { g <- sample(key); sum(sapply(1:21, function(i) {
    b <- sapply(names(K), function(k) mean(r[paste0("DASS_", ord[i]), paste0("DASS_", setdiff(ord[g == k], ord[i]))])); names(which.max(b)) == g[i] })) })
cat(sprintf("%d of 21 with own subscale; random keys give at most %d of 21 in 2000 draws\n", hit, max(null)))
cat("This pins the subscale of an item, not its place inside the subscale.\n")
cat(if (hit > max(null)) "VERDICT: PASS\n" else "VERDICT: FAIL\n")
