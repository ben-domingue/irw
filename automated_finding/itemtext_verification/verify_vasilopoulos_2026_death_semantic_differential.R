# Q1..Q12 are taken to be the 12 word pairs in questionnaire order (figshare 28404638, files 05 and 06);
# the questionnaire prints no numbers. Check: the three pairs that name a plainly good and a plainly bad pole
# under that order (Q1 pleasant-unpleasant, Q4 good-bad, Q7 sweet-sour) should agree with each other more than
# they agree with the pairs that carry no such pole (Q2 big-small, Q3 fast-slow, Q9 noisy-calm).
TABLE <- "vasilopoulos_2026_death_semantic_differential"
staged <- file.path("..", "irw_output", paste0(TABLE, ".csv"))
if (!file.exists(staged)) staged <- file.path("irw_output", paste0(TABLE, ".csv"))
d <- if (file.exists(staged)) read.csv(staged) else as.data.frame(irw::irw_fetch(TABLE))
w <- tapply(d$resp, list(d$id, d$item), mean)
r <- cor(w, use = "pairwise.complete.obs")
print(round(r[paste0("Q", 1:12), c("Q1", "Q4", "Q7")], 2))
good <- c("Q1", "Q4", "Q7"); other <- c("Q2", "Q3", "Q9")
within <- r[good, good][lower.tri(diag(3))]
across <- r[good, other]
cat(sprintf("within the three good-bad pairs: lowest r = %.2f\n", min(within)))
cat(sprintf("with big-small, fast-slow, noisy-calm: highest r = %.2f\n", max(across)))
cat("Note: this ties three pairs as a group; it does not separate them from each other or order the other nine.\n")
cat(if (min(within) > max(across)) "VERDICT: PASS\n" else "VERDICT: FAIL\n")
