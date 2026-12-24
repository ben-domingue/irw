## Source: https://zenodo.org/records/22286336
## DOI: 10.5281/zenodo.22286336 (data)
##   Corbelli G, Caprara M, Contreras Felipe A, Caprara GV (2026). Configurations of Positivity: A Latent Profile Analysis
##   of Life Satisfaction, Self-Esteem, and Optimism [Data set]. Zenodo.
## License: CC BY 4.0
## Data: 1,375 adults (19-71), from a study approved at the Universidad Nacional de Educacion a Distancia, Spain.
##   corbelli_2026_optimism -- 9 items COP_1 to COP_9, 1-5.
##   corbelli_2026_self_esteem -- 10 items AUT_1 to AUT_10, 1-4.
##   corbelli_2026_life_satisfaction -- 5 items, 1-5, numbered 2, 9, 10, 11 and 12 at source.
## Shipped as stored. The file's scale scores are the plain means of these columns and all self-esteem items correlate
##   positively, so the source has already reversed any negatively worded ones. No cell is missing.
## Repeated rows: 14 rows match another person's 24 answers, all of them at or next to the top of every scale and from people
##   of different ages or genders, so they are kept.
## Left out: the three scale means and the single ratings of mental and physical health.
## Covariates: age, gender. PII: none.
## Item text: not shipped; the deposit has no wording.
## Usage: Rscript data/corbelli_2026_positivity.R   (from the repository root)
url <- "https://zenodo.org/records/22286336/files/dataset_confpos.rds?download=1"
f <- tempfile(fileext = ".rds")
download.file(url, f, mode = "wb", quiet = TRUE)
x <- readRDS(f)
stopifnot(nrow(x) == 1375, !anyDuplicated(x$id))
gender <- as.character(x[[max(which(names(x) == "gender"))]])  # the name occurs twice; the last is labelled
blocks <- list(
  corbelli_2026_optimism = list(paste0("COP_", 1:9), 1:5, "OPT"),
  corbelli_2026_self_esteem = list(paste0("AUT_", 1:10), 1:4, "SE"),
  corbelli_2026_life_satisfaction = list(paste0("PLS_", c(2, 9:12)), 1:5, "LS"))
out <- file.path("automated_finding", "irw_output")
dir.create(out, recursive = TRUE, showWarnings = FALSE)
for (n in names(blocks)) {
  b <- blocks[[n]]
  m <- sapply(b[[1]], function(i) as.numeric(x[[i]]))
  stopifnot(!anyNA(m), m %in% b[[2]], isTRUE(all.equal(unname(rowMeans(m)), as.numeric(x[[b[[3]]]]))))
  d <- data.frame(id = rep(x$id, each = ncol(m)), item = rep(b[[1]], nrow(m)), resp = as.integer(t(m)),
                  cov_age = rep(as.numeric(x$age), each = ncol(m)), cov_gender = tolower(rep(gender, each = ncol(m))))
  write.csv(d, file.path(out, paste0(n, ".csv")), row.names = FALSE, na = "NA", quote = FALSE)
  cat(n, nrow(d), length(unique(d$id)), ncol(m), "\n")
}
