# verify_midorikawa_2021_fcv19s.R -- Step 5b mapping check
#
# CLAIM: columns "FCV-19S Q1".."Q7" of the S2 file are the seven items of Ahorsu et al. (2020) in their usual order.
# The file numbers the items and gives no wording, so the tie is by number.
# ROUTE: the article reports two factors, emotional fear (1, 2, 4, 5) and bodily symptoms (3, 6, 7: clammy hands, sleep,
# racing heart). Of the 35 ways to pick three items out of seven, 3-6-7 must be the most coherent triple, and those three
# items must have the three lowest means (they are extreme statements).
# NOT CHECKED: order within each group, so the status is PARTIAL.
# Usage: Rscript verify_midorikawa_2021_fcv19s.R [response csv]; without a file the live table is fetched.

a <- commandArgs(trailingOnly = TRUE)
d <- if (length(a)) read.csv(a[1]) else as.data.frame(irw::irw_fetch("midorikawa_2021_fcv19s"))
w <- reshape(d[, c("id", "item", "resp")], idvar = "id", timevar = "item", direction = "wide")
names(w) <- sub("^resp[.]", "", names(w))
x <- as.matrix(w[, paste0("FCV", 1:7)])
cat(sprintf("%d respondents\n", nrow(x)))
m <- colMeans(x, na.rm = TRUE)
print(round(m, 2))
r <- cor(x, use = "pairwise")
tri <- combn(7, 3)
within <- apply(tri, 2, function(t) { s <- r[t, t]; o <- r[t, -t]; mean(s[lower.tri(s)]) - mean(o) })
o <- order(-within)
for (k in o[1:3]) cat(sprintf("triple %s: within minus outside r = %.3f\n", paste(tri[, k], collapse = "-"), within[k]))
ok <- identical(as.integer(tri[, o[1]]), c(3L, 6L, 7L)) && setequal(order(m)[1:3], c(3, 6, 7))
cat(if (ok) "VERDICT: PASS\n" else "VERDICT: FAIL\n")
