# Mapping check for three tables whose item text was attached by position:
#   cardillo_2026_afs, strakeljahn_2026_dass21, cordonier_2026_cmq
# Usage: Rscript verify_psyarxiv_2026_12_31.R [folder with the response tables]
# Default folder: automated_finding/irw_output (run from the repo root).
a <- commandArgs(trailingOnly = TRUE)
dir <- if (length(a)) a[1] else "automated_finding/irw_output"
wide <- function(t) {
    d <- read.csv(file.path(dir, paste0(t, ".csv")))[, c("id", "item", "resp")]
    m <- tapply(d$resp, list(d$id, d$item), mean)
    m[, unique(d$item)]
}
ok <- c()

# 1. Artists and terms follow the survey file's order. Artist fame is public knowledge: the four
#    most familiar should be household names, and styles should go with their own painters.
m <- wide("cardillo_2026_afs")
top <- names(sort(colMeans(m[, 1:25]), decreasing = TRUE))[1:4]
cat("AFS top four artists:", top, "\n")
R <- cor(m)
best <- function(term, own) names(which.max(R[term, paste0("AFS_Artists_", 1:25)])) %in% own
s1 <- setequal(top, paste0("AFS_Artists_", c(11, 6, 10, 7)))   # van Gogh, Monet, Dali, O'Keeffe
s2 <- best("AFS_Terms_6", "AFS_Artists_25")                     # Pointillism with Seurat
cat("Pointillism goes most with Seurat:", s2, "\n")
ok["afs"] <- s1 && s2

# 2. DASS-21: the deposit's own subscale scores, rebuilt from the standard key, are checked in the build
#    source; here the within-subscale correlations must beat every rotation of the standard key.
m <- wide("strakeljahn_2026_dass21")
R <- cor(m); diag(R) <- NA
key <- rep("D", 21); key[c(1, 6, 8, 11, 12, 14, 18)] <- "S"; key[c(2, 4, 7, 9, 15, 19, 20)] <- "A"
gap <- function(k) mean(R[outer(k, k, "==")], na.rm = TRUE) - mean(R[outer(k, k, "!=")], na.rm = TRUE)
g <- sapply(0:20, function(s) gap(key[(seq_len(21) - 1 + s) %% 21 + 1]))
cat(sprintf("DASS within-minus-between r: standard key %.3f, best rotation %.3f\n", g[1], max(g[-1])))
ok["dass"] <- g[1] > max(g[-1])

# 3. CMQ, survey against experiment (whose form prints Consp1-Consp5 with the wording): of the 120
#    orders, the one shipped must fit the experiment's item means and correlations best.
s <- wide("cordonier_2026_cmq"); e <- wide("cordonier_2026_cmq_experiment")
perm <- function(v) if (length(v) < 2) list(v) else do.call(c, lapply(seq_along(v), function(i) lapply(perm(v[-i]), function(p) c(v[i], p))))
P <- perm(1:5); Rs <- cor(s); Re <- cor(e); lt <- lower.tri(Re)
loss <- sapply(P, function(p) sum((scale(colMeans(s)[p]) - scale(colMeans(e)))^2) + sum((Rs[p, p][lt] - Re[lt])^2))
o <- order(loss)
cat("CMQ best order:", P[[o[1]]], sprintf("(loss %.3f; next %.3f)\n", loss[o[1]], loss[o[2]]))
ok["cmq"] <- identical(P[[o[1]]], 1:5)

print(ok)
cat(if (all(ok)) "VERDICT: PASS\n" else "VERDICT: FAIL\n")
