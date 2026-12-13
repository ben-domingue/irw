# irw#3861. Adds the optional `subscale` column to two live __items tables; nothing else changes
# except that blanks stored as the text "NA" become null.
# Usage: Rscript add_subscale.R <output dir>   (needs a Redivis read token; pinned to irw_text v45.0)
suppressMessages(library(redivis))
out <- commandArgs(TRUE)[1]
ds <- redivis$organization("datapages")$dataset("irw_text", version = "45.0")
maps <- list(
  # ?psychTools::bfi: "The first 25 items are organized by five putative factors"
  psychtools_bfi = list(strip = "[0-9]+$", key = c(A = "Agreeableness", C = "Conscientiousness", E = "Extraversion",
                                                   N = "Neuroticism", O = "Openness"), n = 5),
  # The study's own column names; foundations named as in the MFQ-2 (Atari et al.)
  mft_validationandreplication = list(strip = "[0-9]+$", key = c(MFQ_Care = "Care", MFQ_Equal = "Equality",
    MFQ_Prop = "Proportionality", MFQ_Loyal = "Loyalty", MFQ_Auth = "Authority", MFQ_Pur = "Purity"), n = 6))
for (t in names(maps)) {
  m <- maps[[t]]
  old <- as.data.frame(ds$table(paste0(t, "__items"))$to_tibble())
  for (v in names(old)) if (is.character(old[[v]])) old[[v]][old[[v]] == "NA"] <- NA
  s <- unname(m$key[sub(m$strip, "", old$item)])
  stopifnot(!anyNA(s), all(table(s[!duplicated(old$item)]) == m$n))
  i <- match("section_id", names(old))
  d <- cbind(old[seq_len(i)], subscale = s, old[-seq_len(i)])
  stopifnot(identical(d[names(old)], old))
  write.csv(d, file.path(out, paste0(t, "__items.csv")), row.names = FALSE, na = "")
  cat(t, nrow(d), "rows", length(unique(d$item)), "items\n"); print(table(d$subscale[!duplicated(d$item)]))
}
