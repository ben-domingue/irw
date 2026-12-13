# irw#3861. Rebuild four live __items tables from the published copies, changing only the cells named below.
# Usage: Rscript build_3861.R <output dir>   (needs a Redivis read token; pinned to irw_text v45.0)
suppressMessages(library(redivis))
out <- commandArgs(TRUE)[1]
ds <- redivis$organization("datapages")$dataset("irw_text", version = "45.0")
get <- function(t) {
  d <- as.data.frame(ds$table(paste0(t, "__items"))$to_tibble())
  for (v in names(d)) if (is.character(d[[v]])) d[[v]][d[[v]] == "NA"] <- NA  # live copies store the text "NA"
  d
}
put <- function(d, old, t, changed, dropped = character()) {
  stopifnot(nrow(d) == nrow(old), setequal(setdiff(names(old), names(d)), dropped))
  diff <- names(d)[!mapply(identical, d, old[names(d)])]
  stopifnot(setequal(diff, changed))
  write.csv(d, file.path(out, paste0(t, "__items.csv")), row.names = FALSE, na = "")
  cat(sprintf("%-22s rows %d items %d changed: %s dropped: %s\n", t, nrow(d), length(unique(d$item)),
              paste(changed, collapse = ","), paste(dropped, collapse = ",")))
}

# The instructions were our own description, and had the response direction wrong for NPI2, 5, 8, 9, 11.
# option_text matches the deposit's codebook for all 13 pairs (see verify_3861.R). The codebook publishes no instructions.
t <- "eammi_grahe_2018_npi"; old <- get(t); d <- old
d$instructions <- NA_character_
d$instrument <- "Narcissistic Personality Inventory, 13-item forced-choice short form (NPI-13)"
put(d, old, t, c("instructions", "instrument"))

# The instrument name was sitting in the instructions column. Separately, the deposit stores the MMRP items already
# reverse coded (3 = positive on every item; see data/gilbert_hte/il_hte_10_11_12.R), but 16 items shipped with the
# labels of the printed order, so resp 1 and 3 were swapped. Items 2, 3, 6 and 12 were right.
t <- "gilbert_meta_10"; old <- get(t); d <- old
for (i in paste0("s_mmrp", c(1, 4, 5, 7:11, 13:20))) {
  a <- which(d$item == i & d$resp == 1); b <- which(d$item == i & d$resp == 3)
  stopifnot(length(a) == 1, length(b) == 1)
  d$option_text[c(a, b)] <- old$option_text[c(b, a)]
}
d$instrument <- old$instructions
d$instructions <- NA_character_
put(d, old, t, c("instructions", "instrument", "option_text"))

# Stray columns: a source label read as a header, and response-scale labels that belong to no item.
t <- "gilbert_meta_82"; old <- get(t); d <- old[setdiff(names(old), "WJ_SS__1__toothbrush")]
put(d, old, t, character(), "WJ_SS__1__toothbrush")
t <- "fisher_temperment"; old <- get(t); d <- old[setdiff(names(old), "___6")]
put(d, old, t, character(), "___6")
