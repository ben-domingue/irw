# Shared helpers for IRW "recipes": scripts that rebuild an IRW-format table
# from a public source that IRW may link to but not redistribute.
#
# A recipe never ships data. It (1) fetches or locates the raw file the user
# obtained from the source, (2) checks that file against the hash of the copy
# IRW processed, (3) transforms it, and (4) checks the result against the
# counts and hash of IRW's own copy, so the user knows they hold the same table.

# sha256 of the file's bytes. (openssl::sha256(file()) is wrong here: file()
# silently decompresses gzip, so .RData files hash as their decompressed bytes.)
recipe_sha256 <- function(path) {
  if (getRversion() >= "4.5.0") return(unname(tools::sha256sum(path)))
  if (requireNamespace("digest", quietly = TRUE))
    return(digest::digest(file = path, algo = "sha256"))
  stop("Needs R >= 4.5, or the digest package, to check file hashes.", call. = FALSE)
}

# Locate the raw file. If `url` is given and the file is missing, download it
# (only for sources that allow anonymous download). Otherwise tell the user
# where to get it.
recipe_input <- function(path, sha256, url = NULL, how = NULL) {
  if (!file.exists(path)) {
    if (!is.null(url)) {
      dir.create(dirname(path), showWarnings = FALSE, recursive = TRUE)
      message("Downloading ", url)
      utils::download.file(url, path, mode = "wb", quiet = TRUE)
    } else {
      stop("Raw file not found: ", path, "\n", how, call. = FALSE)
    }
  }
  got <- recipe_sha256(path)
  if (!identical(got, sha256)) {
    warning("Raw file differs from the copy IRW processed.\n  expected ", sha256,
            "\n  got      ", got,
            "\nThe source may have been updated; the output may not match IRW's.",
            call. = FALSE)
  } else {
    message("Raw file matches the copy IRW processed (sha256 ", substr(got, 1, 12), "...)")
  }
  invisible(path)
}

# Put a long table in canonical form: standard column order, plain vectors,
# rows sorted, so the same content always gives the same hash.
recipe_canonical <- function(df) {
  df <- as.data.frame(df, stringsAsFactors = FALSE)
  df[] <- lapply(df, function(v) { attributes(v) <- NULL; v })
  resp_level <- intersect(c("resp_raw", "wave", "treat", "rt", "date"), names(df))
  rest <- setdiff(names(df), c("id", "item", "resp", resp_level))
  df <- df[, c("id", "item", "resp", resp_level, sort(rest, method = "radix"))]
  # method = "radix" sorts strings bytewise (C locale) whatever the machine's
  # locale, so the hash is the same everywhere. The default method follows
  # LC_COLLATE and gave different orders in C and en_US.UTF-8.
  keys <- unname(as.list(df[, intersect(c("id", "item", "date", "wave"), names(df)), drop = FALSE]))
  ord <- do.call(order, c(keys, method = "radix"))
  df <- df[ord, ]
  rownames(df) <- NULL
  df
}

recipe_summary <- function(df) {
  list(rows = nrow(df),
       ids = length(unique(df$id)),
       items = length(unique(df$item)),
       resp_sum = sum(as.numeric(df$resp), na.rm = TRUE),
       resp_na = sum(is.na(df$resp)))
}

# The canonical CSV. Written through a binary connection so lines end in "\n"
# on every platform: a text-mode file on Windows gets "\r\n" and a different
# hash.
recipe_write_csv <- function(df, path) {
  con <- file(path, open = "wb")
  on.exit(close(con))
  utils::write.csv(df, con, row.names = FALSE, na = "")
  invisible(path)
}

recipe_hash <- function(df) {
  f <- tempfile(fileext = ".csv")
  on.exit(unlink(f))
  recipe_write_csv(df, f)
  recipe_sha256(f)
}

# The irw R package's irw_build() sets options(irw.recipe_log) to an
# environment and collects each table from it, with whether it matched.
recipe_log <- function(table, df, matched, got, out) {
  log <- getOption("irw.recipe_log")
  if (is.environment(log))
    assign(table, list(data = df, matched = matched, got = got, path = out), envir = log)
}

# Canonicalise, compare with IRW's copy, write the CSV.
recipe_output <- function(df, table, expect, out_dir = ".") {
  df <- recipe_canonical(df)
  got <- recipe_summary(df)
  got$sha256 <- recipe_hash(df)
  if (length(expect) == 0) {
    # Nothing pinned yet (a recipe being written): report, claim nothing.
    message(table, " (not yet pinned): ",
            paste(names(got), vapply(got, function(v) format(v, scientific = FALSE), ""),
                  sep = " = ", collapse = ", "))
    out <- file.path(out_dir, paste0(table, ".csv"))
    recipe_write_csv(df, out)
    recipe_log(table, df, FALSE, got, out)
    return(invisible(df))
  }
  ok <- mapply(function(a, b) isTRUE(all.equal(a, b)), got[names(expect)], expect)
  for (k in names(expect))
    message(sprintf("  %-8s %s  %s", k, if (ok[[k]]) "ok      " else "MISMATCH",
                    format(got[[k]], scientific = FALSE)))
  if (all(ok)) message(table, ": matches the published fingerprint.")
  else warning(table, ": differs from the published fingerprint (see MISMATCH above).", call. = FALSE)
  out <- file.path(out_dir, paste0(table, ".csv"))
  recipe_write_csv(df, out)
  message("Wrote ", out)
  recipe_log(table, df, all(ok), got, out)
  invisible(df)
}

# Wide to long for the common case: one row per person, one column per item.
# `items` are the source column names; `item_names` (same length) what to call
# them in the table. `covs` is a named vector: names are the cov_* names, values
# the source columns. `extra` is a data frame of further per-person columns
# (e.g. wave) to carry as they are. Rows with a missing response are dropped,
# as the data standard asks.
recipe_melt <- function(d, items, id, covs = character(), item_names = items, extra = NULL) {
  stopifnot(length(items) == length(item_names), all(items %in% names(d)))
  num <- function(v) as.numeric(unclass(v))
  long <- do.call(rbind, lapply(seq_along(items), function(j) {
    out <- data.frame(id = id, item = item_names[j], resp = num(d[[items[j]]]),
                      stringsAsFactors = FALSE)
    if (!is.null(extra)) out <- cbind(out, extra)
    for (k in names(covs)) out[[k]] <- unclass(d[[covs[[k]]]])
    out
  }))
  for (k in names(covs)) attributes(long[[k]]) <- NULL
  long[!is.na(long$resp), ]
}

# Download link for an OSF file id (the 5-character id in osf.io/download/<id>/).
osf_url <- function(file_id) paste0("https://osf.io/download/", file_id, "/")
