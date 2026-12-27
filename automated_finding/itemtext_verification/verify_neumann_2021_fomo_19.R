# verify_neumann_2021_fomo_19.R -- Step 5b mapping check
#
# CLAIM: the data files call the blocks of the final scale socialdisconnect_in, socialdisconnect_ex, regretanticipation and
# experientialenvy; the survey document calls them inclusion, exclusion, overthinking and experiences, with the same numbers.
# ROUTE: 18 of the 19 statements were also asked in sample B (neumann_2021_fomo_33), where data and survey codes are the same.
# If the renaming is right, item means and item correlations must agree across the two tables for the statements paired by wording,
# and better than when the numbers are shuffled inside the blocks.
# NOT CHECKED: fomo_socialdisconnect_in_3, which sample B did not have, so the status is PARTIAL.
# Usage: Rscript verify_neumann_2021_fomo_19.R [responses 19] [responses 33] [items 19] [items 33]; without files the live tables are fetched.

a <- commandArgs(trailingOnly = TRUE)
T <- c("neumann_2021_fomo_19", "neumann_2021_fomo_33")
resp <- function(k) {
  d <- if (length(a)) read.csv(a[k]) else as.data.frame(irw::irw_fetch(T[k]))
  tapply(d$resp, list(d$id, d$item), mean)
}
text <- function(k) {
  d <- if (length(a)) read.csv(a[k + 2]) else as.data.frame(irw::irw_itemtext(T[k]))
  d <- d[!duplicated(d$item), ]
  setNames(trimws(gsub("[^a-z]+", " ", tolower(d$item_text))), d$item)
}
x <- resp(1); y <- resp(2); tx <- text(1); ty <- text(2)
pair <- setNames(names(ty)[match(tx, ty)], names(tx))
pair <- pair[!is.na(pair)]
cat(length(pair), "statements in both tables\n")
i <- names(pair)
B <- cor(y[, pair], use = "pairwise"); A <- cor(x, use = "pairwise"); low <- lower.tri(B)
fit <- function(j) c(means = cor(colMeans(x[, j], na.rm = TRUE), colMeans(y[, pair], na.rm = TRUE)), cors = cor(A[j, j][low], B[low]))
obs <- fit(i)
print(data.frame(item = i, twin = unname(pair), mean19 = round(colMeans(x[, i], na.rm = TRUE), 2), mean33 = round(colMeans(y[, pair], na.rm = TRUE), 2), row.names = NULL))
set.seed(1)
block <- sub("_[0-9]+$", "", i)
null <- replicate(5000, fit(ave(i, block, FUN = function(z) z[sample.int(length(z))])))
cat(sprintf("agreement of means r = %.3f (best of 5000 shuffles %.3f); of correlations r = %.3f (best %.3f)\n", obs[1], max(null[1, ]), obs[2], max(null[2, ])))
cat(if (all(obs >= apply(null, 1, quantile, .999))) "VERDICT: PASS\n" else "VERDICT: FAIL\n")
