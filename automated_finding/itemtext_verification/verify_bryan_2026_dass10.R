# Codes dass_1-dass_10 are the source's; the wording is numbered as on NovoPsych's form of Halford & Frost (2021).
# That form scores items 2, 3, 5, 10 as depression. Test: which four items average to the deposit's own dass_depression?
# Usage: Rscript verify_bryan_2026_dass10.R <smartphone_vmhrv_data.csv from the Zenodo record named in data/bryan_2026_smartphone_distress.py>
d <- read.csv(commandArgs(TRUE)[1])
hits <- list()
for (k in 2:8) for (s in combn(10, k, simplify = FALSE))
    if (max(abs(rowMeans(d[paste0("dass_", s)]) - d$dass_depression), na.rm = TRUE) < .006) hits <- c(hits, list(s))
print(hits)
cat("This pins the depression items as a set, not their order.\n")
cat(if (length(hits) == 1 && identical(as.numeric(hits[[1]]), c(2, 3, 5, 10))) "VERDICT: PASS\n" else "VERDICT: FAIL\n")
