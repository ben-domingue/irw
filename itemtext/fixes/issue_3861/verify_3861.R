# irw#3861. Checks eammi_grahe_2018_npi option_text against the deposit's codebook, and the keying against the responses.
# Usage: Rscript verify_3861.R <dir holding the rebuilt csv>   (codebook: https://osf.io/download/xgk3m/)
suppressMessages({library(readxl); library(irw)})
f <- tempfile(fileext = ".xlsx"); download.file("https://osf.io/download/xgk3m/", f, quiet = TRUE, mode = "wb")
cb <- suppressMessages(as.data.frame(read_excel(f, 1, col_names = FALSE, col_types = "text")))
row <- apply(cb, 1, function(r) paste(na.omit(r), collapse = " "))
norm <- function(x) gsub("[^a-z]", "", tolower(x))
x <- read.csv(file.path(commandArgs(TRUE)[1], "eammi_grahe_2018_npi__items.csv"))
ok <- mapply(function(i, r, o) {
  s <- row[grepl(paste0("^", i, " "), row)]
  s <- sub(paste0("^", i, " ", i, " "), "", s)
  p <- strsplit(s, "\\([12]\\)")[[1]][r]
  norm(p) == norm(o)
}, x$item, x$resp, x$option_text)
cat("codebook matches:", sum(ok), "of", length(ok), "\n")
d <- as.data.frame(irw_fetch("eammi_grahe_2018_npi"))
w <- reshape(d[c("id", "item", "resp")], idvar = "id", timevar = "item", direction = "wide")[-1]
names(w) <- sub("resp.", "", names(w), fixed = TRUE)
e <- eigen(cor(w, use = "pair"))$vectors[, 1]; names(e) <- names(w)
rev <- c("NPI2", "NPI5", "NPI8", "NPI9", "NPI11"); s <- sign(e["NPI2"])
good <- setequal(names(e)[sign(e) == s], rev)
cat("items loading opposite to the rest:", names(e)[sign(e) == s], "\n")
# gilbert_meta_10 against content_literacy_intervention_g1: the same children's MMRP responses, items 1-20 = s_mmrp1-20,
# whose labels were checked against the printed form and the data when it was extracted (batch_016).
g <- read.csv(file.path(commandArgs(TRUE)[1], "gilbert_meta_10__items.csv"))
h <- as.data.frame(irw_itemtext("content_literacy_intervention_g1"))
h$item <- paste0("s_mmrp", h$item)
m <- merge(g[c("item", "resp", "option_text")], h[c("item", "resp", "option_text")], by = c("item", "resp"))
# the sibling words item 12's options as whole phrases ("None of my time reading books")
same <- mapply(function(a, b) startsWith(norm(b), norm(a)), m$option_text.x, m$option_text.y)
cat("MMRP labels agreeing with the sibling table:", sum(same), "of", nrow(m), "\n")
if (any(!same)) print(m[!same, ])
good <- good && nrow(m) == 60 && all(same)
cat("VERDICT:", if (all(ok) && good) "PASS" else "FAIL", "\n")
