# ipip.1..ipip.20 are taken to be the Mini-IPIP in its published order, which repeats the traits every five
# items (E, A, C, N, O). Checks on the responses as given: each item agrees most, in absolute value, with the
# mean of the other three items of its own trait; and the sign of every same-trait correlation is the one the
# wording predicts (e.g. "Am the life of the party" against "Keep in the background" is negative).
TABLE <- "armijo_2025_mini_ipip"
staged <- file.path("..", "irw_output", paste0(TABLE, ".csv"))
if (!file.exists(staged)) staged <- file.path("irw_output", paste0(TABLE, ".csv"))
if (!file.exists(staged)) staged <- file.path("automated_finding", "irw_output", paste0(TABLE, ".csv"))
d <- if (file.exists(staged)) read.csv(staged) else as.data.frame(irw::irw_fetch(TABLE))
d$n <- as.integer(sub("^ipip\\.([0-9]+).*$", "\\1", d$item))
w <- tapply(d$resp, list(d$id, d$n), mean)
trait <- rep(c("E", "A", "C", "N", "O"), 4)
sign <- c(1, 1, 1, 1, 1, -1, -1, -1, -1, -1, 1, 1, 1, 1, -1, -1, -1, -1, -1, -1)
z <- sweep(w, 2, sign, `*`)
own <- best <- numeric(20)
for (i in 1:20) {
    r <- sapply(unique(trait), function(t) cor(w[, i], rowMeans(z[, setdiff(which(trait == t), i)]), use = "complete.obs"))
    own[i] <- r[[trait[i]]] * sign[i]
    best[i] <- max(abs(r[names(r) != trait[i]]))
    cat(sprintf("item %2d %s  own trait r = %.2f   strongest other trait |r| = %.2f\n", i, trait[i], own[i], best[i]))
}
cat("Imagination pair 5-20 r =", round(cor(w[, 5], w[, 20], use = "complete.obs"), 2),
    " abstract-ideas pair 10-15 r =", round(cor(w[, 10], w[, 15], use = "complete.obs"), 2), "\n")
cat("Note: this fixes each item's trait and direction; it does not separate two same-direction items of one trait.\n")
cat(if (all(own > best)) "VERDICT: PASS\n" else "VERDICT: FAIL\n")
