# Source: https://doi.org/10.5061/dryad.z612jm6kj
# DOI: 10.5061/dryad.z612jm6kj
# Pritchard, A., & Bliss-Moreau, E. (2024). Data from: Personality trait structures across three species of Macaca, using survey ratings of responses to conspecifics and humans [Data set]. Dryad. https://doi.org/10.5061/dryad.z612jm6kj
# Data: Pritchard_General_Data.rds, Pritchard_Human_Data.rds
# License: CC0 1.0 (stated on the deposit)
# Codebook: README.md of the deposit
# id is a monkey: 77 bonnet (Bonn), 101 long-tailed (Long) and 150 rhesus (Rhes) macaques at the California National
# Primate Research Center. People who know the animals rated each one on adjectives, 1 to 7; rater is the column of the
# file, so the raters of the three species are different people. The first table holds the ratings of behaviour in
# general, the second those of behaviour towards humans. Item codes are the adjectives in lower case, with an
# underscore for every other character. The animals' own numbers and groups are not kept.
# Item text: shipped (the adjectives)
# PII: none in the files.
# Run from the repository root; Dryad needs an API token in DRYAD_TOKEN.

files <- list(
  list(file = "Pritchard_General_Data.rds", id = "https://datadryad.org/api/v2/files/3453832/download", sha = "20a253f4ec0c82b7c3cc23fef1a7337c05cb7581c365909c9890e3f4618eefaa", table = "pritchard_2024_macaque_general", items = 51),
  list(file = "Pritchard_Human_Data.rds", id = "https://datadryad.org/api/v2/files/3453833/download", sha = "62631b1932f5161a122c182dbea8333e9ae0972ee69a836c92c4635a0c68ff24", table = "pritchard_2024_macaque_to_humans", items = 43)
)
cache <- "automated_finding/runs/raw_cache/pritchard_2024_macaque_personality"
dir.create(cache, recursive = TRUE, showWarnings = FALSE)
species <- c(Bonn = "bonnet macaque", Long = "long-tailed macaque", Rhes = "rhesus macaque")

for (f in files) {
  path <- file.path(cache, f$file)
  if (!file.exists(path)) {
    download.file(f$id, path, mode = "wb", headers = c(Authorization = paste("Bearer", Sys.getenv("DRYAD_TOKEN"))))
  }
  stopifnot(strsplit(system2("sha256sum", shQuote(path), stdout = TRUE), " ")[[1]][1] == f$sha)
  x <- readRDS(path)
  long <- do.call(rbind, lapply(names(species), function(s) {
    d <- x[[s]]
    raters <- grep("_Rater[0-9]+$", names(d), value = TRUE)
    do.call(rbind, lapply(raters, function(r) data.frame(
      animal = paste(s, d[["Monkey Name"]]), rater = r, item = d[["Adjective"]], resp = d[[r]],
      cov_species = species[[s]], cov_sex = ifelse(d[["Sex"]] %in% c("Female", "F", "AF"), "female", "male"))))
  }))
  # the same list of animals is used in both tables, so id names the same animal
  animals <- unlist(lapply(names(species), function(s) paste(s, sort(unique(x[[s]][["Monkey Name"]])))))
  stopifnot(length(animals) == 328)
  long$id <- match(long$animal, animals)
  long$item <- gsub("[^a-z]+", "_", tolower(long$item))
  long <- long[!is.na(long$resp), c("id", "item", "resp", "rater", "cov_species", "cov_sex")]
  stopifnot(all(long$resp %in% 1:7), length(unique(long$item)) == f$items, !anyDuplicated(long[, c("id", "item", "rater")]))
  long <- long[order(long$id, long$item, long$rater), ]
  write.csv(long, file.path("automated_finding/irw_output", paste0(f$table, ".csv")), row.names = FALSE, quote = FALSE)
  cat(f$table, length(unique(long$id)), "ids", length(unique(long$item)), "items", nrow(long), "rows\n")
}
