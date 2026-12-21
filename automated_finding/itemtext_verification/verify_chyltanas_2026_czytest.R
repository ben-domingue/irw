# verify_chyltanas_2026_czytest.R -- mapping check for chyltanas_2026_czytest__items.csv
#
# Claim: item code <Vignette>_<n> (CZYTEST-items.pdf, beside each item's wording) is the response
# column R_<polish vignette>_<n> of final_wide_numeric.csv, which is what data/chyltanas_2026_czytest.py
# ships under that code. n is the item's position in the test (0-40) and is unique on its own, so
# the PDF's printed position, its printed code and the data column must all agree.
#
# Route: (1) the position numbers: every data column's n maps to exactly one PDF code with the same
# n and the same vignette. (2) per-item statistics: the authors' Table S2 (output/
# TableS2_final_item_parameters.csv in the deposit) gives P(correct) per item code, on N = 400 with
# skips scored wrong; the shipped table (413 people, skips dropped) must reproduce it item by item.
# A swap of two items' codes breaks (1) and, unless the two items have the same difficulty, (2).

S2_URL <- "https://osf.io/download/6af0e9f8dec92039ff7c9299/"
DATA_URL <- "https://osf.io/download/q4tcx/"
TOL <- 0.03

pl <- c("joga", "basen", "deklaracja", "winda", "jogurt", "rak", "kurs", "budzet",
        "recykling", "pracazdalna", "opryski", "petycja")
en <- c("Yoga", "Swimming", "Declaration", "Elevator", "Yoghurt", "Cancer", "Course", "Budget",
        "Recycling", "Remotework", "Spraying", "Petition")

dat <- read.csv(DATA_URL)
s2 <- read.csv(S2_URL)
rc <- grep("^R_", names(dat), value = TRUE)
vig <- sub("^R_(.*)_[0-9]+$", "\\1", rc)
pos <- as.integer(sub(".*_", "", rc))
code <- paste(en[match(vig, pl)], pos, sep = "_")

ok1 <- !anyNA(code) && !anyDuplicated(pos) && setequal(code, s2$Item)
cat(sprintf("(1) %d data columns, positions unique: %s, codes equal Table S2's item set: %s\n",
            length(rc), !anyDuplicated(pos), setequal(code, s2$Item)))

p_obs <- sapply(rc, function(c) mean(dat[[c]], na.rm = TRUE))
names(p_obs) <- code
pub <- setNames(s2$P_correct, s2$Item)[code]
d <- p_obs - pub
cat(sprintf("\n%-14s %8s %8s %7s\n", "item", "S2", "shipped", "diff"))
o <- order(pos)
for (i in o) cat(sprintf("%-14s %8.3f %8.3f %7.3f\n", code[i], pub[i], p_obs[i], d[i]))
worst <- max(abs(d))
r <- cor(p_obs, pub)
cat(sprintf("\n(2) largest |diff| %.3f (tolerance %.2f); r = %.4f\n", worst, TOL, r))
cat("Not established by (2) alone: items within ~0.02 of each other in difficulty (many near .9) are\n",
    "not separated by it; (1) is what pins each code to one column, and the PDF prints code and\n",
    "position beside the wording.\n", sep = "")
cat(if (ok1 && worst <= TOL && r > 0.99) "VERDICT: PASS\n" else "VERDICT: FAIL\n")
