# Usage: Rscript validate_items.R <table> <path/to/table__items.csv>
#            [--resp-csv <path/to/response.csv>] [--table-sets]
#            [--provenance <path/to/provenance.csv>]
#
# --provenance names the CSV holding the table's `public_note` (default:
# provenance.csv next to the items CSV, when there is one). It is read only for
# the documented-gap exit: option rows with `option_text` and no `resp` or
# `raw_resp` are a WARN when the public_note says so, and a FAIL otherwise
# (documented_gap.R).
#
# --table-sets takes the item and resp sets from irw::irw_table_sets(), which
# answers with server-side aggregates and does NOT export the table. Prefer it
# for any large published table: this script only ever compares SETS, so the
# route loses nothing, and the standing rule is never to irw_fetch() merely to
# satisfy a gate (181.8GB corpus, 200GB/30-day cap). The two flags are mutually
# exclusive -- --resp-csv is for a table that is not live yet.
#
# --resp-csv checks against a local IRW response CSV instead of live Redivis
# data. Use it for a table that is not published yet -- the automated_finding
# pipeline generates item text at processing time from the CSV staged in
# irw_output/, before either table is uploaded (see automated_finding
# SKILL.md Step 3.5). Without the flag the behaviour is unchanged: live data.
#
# Same non-negotiable gate as itemtext/join.R (item-set and resp-set must
# match live response data exactly), but reports exactly which values differ
# instead of just TRUE/FALSE, and tolerates a `raw_resp` column in place of
# `resp` for tables where the scoring key can't be recovered (see
# references/itemtext_standard.md). Run this on the merged CSV before it is
# treated as valid output -- do not skip straight to writing/uploading.

args <- commandArgs(trailingOnly = TRUE)

# --resp-csv <path>, stripped out before the positional args are read so the
# existing two-argument call keeps working untouched.
resp_csv <- NA_character_
i <- match("--resp-csv", args)
if (!is.na(i)) {
    if (length(args) < i + 1) stop("--resp-csv needs a path")
    resp_csv <- args[i + 1]
    args <- args[-c(i, i + 1)]
}

provenance_csv <- NA_character_
i <- match("--provenance", args)
if (!is.na(i)) {
    if (length(args) < i + 1) stop("--provenance needs a path")
    provenance_csv <- args[i + 1]
    args <- args[-c(i, i + 1)]
}

use_sets <- "--table-sets" %in% args
args <- args[args != "--table-sets"]
if (use_sets && !is.na(resp_csv)) {
    stop("--table-sets and --resp-csv are mutually exclusive: one reads the live\n",
         "  table's sets server-side, the other a local CSV. Pick the one that matches\n",
         "  whether this table is published yet.", call. = FALSE)
}

if (length(args) < 2) {
    stop("Usage: Rscript validate_items.R <table> <items_csv> [--resp-csv <response_csv>] [--table-sets] [--provenance <provenance_csv>]")
}
table <- args[1]
items_path <- args[2]

# Resolve the helper next to this script, however the script was invoked.
script_dir <- {
    a <- commandArgs(trailingOnly = FALSE)
    f <- sub("^--file=", "", a[grep("^--file=", a)])
    if (length(f)) dirname(normalizePath(f[1])) else "."
}
source(file.path(script_dir, "fetch_resp.R"))
source(file.path(script_dir, "documented_gap.R"))
if (is.na(provenance_csv)) provenance_csv <- default_provenance(items_path)

items <- read.csv(items_path, stringsAsFactors = FALSE)
df <- if (use_sets) get_resp_sets(table) else get_resp(table, resp_csv)
cat("Response data source: ",
    if (use_sets) "live sets via irw::irw_table_sets() -- server-side, no export"
    else if (is.na(resp_csv)) "live (irw::irw_fetch) -- EXPORTS THE WHOLE TABLE; --table-sets avoids this"
    else paste0("local CSV ", resp_csv),
    "\n", sep = "")
if (use_sets) {
    cat("  NOTE: this route supplies the item and resp SETS only, which is all the\n",
        "  checks below compare. It carries no per-row or per-item counts.\n", sep = "")
}
cat("\n")

cat("=== Column check ===\n")
required <- c("table", "section_id", "item", "instrument", "instructions",
              "section_prompt", "item_text", "correct_response", "option_text")
missing_cols <- setdiff(required, names(items))
if (length(missing_cols)) {
    cat("Missing:", paste(missing_cols, collapse = ", "),
        "-- confirm each is genuinely not applicable (e.g. no section grouping), not just omitted.\n")
} else {
    cat("All standard columns present.\n")
}
has_resp <- "resp" %in% names(items) && any(!is.na(items$resp) & items$resp != "")
raw_resp_col <- if ("raw_resp" %in% names(items)) "raw_resp" else if ("resp_raw" %in% names(items)) "resp_raw" else NA
if (!has_resp && is.na(raw_resp_col)) {
    cat("No resp or raw_resp/resp_raw column found at all -- output is incomplete.\n")
}

if ("subscale" %in% names(items)) {
    cat("\n=== Subscale check ===\n")
    sc <- trimws(ifelse(is.na(items$subscale), "", as.character(items$subscale)))
    per_item <- tapply(sc, items$item, function(v) length(unique(v)))
    uneven <- names(per_item)[per_item > 1]
    if (length(uneven)) {
        cat("FAIL: subscale differs between rows of the same item: ", paste(uneven, collapse = ", "), "\n", sep = "")
    } else if (all(sc %in% c("", "NA"))) {
        cat("FAIL: subscale is blank on every row -- leave the column out instead.\n")
    } else {
        n <- table(sc[!duplicated(items$item)])
        cat("PASS: one subscale value per item (", paste0(ifelse(names(n) == "", "<blank>", names(n)), " ", n, collapse = ", "), ").\n", sep = "")
    }
}

cat("\n=== Item set check ===\n")
missing_from_items <- setdiff(unique(df$item), unique(items$item))
extra_in_items <- setdiff(unique(items$item), unique(df$item))
if (length(missing_from_items) == 0 && length(extra_in_items) == 0) {
    cat("PASS: item sets match exactly (", length(unique(df$item)), " items).\n", sep = "")
} else {
    cat("FAIL: item sets differ.\n")
    if (length(missing_from_items)) {
        cat("  In response data but missing from items csv (", length(missing_from_items), "): ",
            paste(missing_from_items, collapse = ", "), "\n", sep = "")
    }
    if (length(extra_in_items)) {
        cat("  In items csv but not in response data (", length(extra_in_items), "): ",
            paste(extra_in_items, collapse = ", "), "\n", sep = "")
    }
}

cat("\n=== Bare-integer item check ===\n")
item_vals <- unique(df$item)
looks_bare_integer <- length(item_vals) > 0 && all(grepl("^[0-9]+$", trimws(as.character(item_vals))))
if (looks_bare_integer) {
    cat("CAUTION: this table's `item` values are bare integers (e.g. \"",
        item_vals[1], "\") rather than named codes. An exact item-set match (above) only ",
        "confirms the *set* of integers is right, not that each integer's item_text was ",
        "mapped to the correct paper item -- resp type/range plausibility is not enough ",
        "evidence either, since multiple items typically share the same range. Manually ",
        "confirm the item order/count against the paper (position in the instrument, ",
        "subscale grouping, reverse-scored markers) before treating this as validated. ",
        "See SKILL.md Step 4.\n", sep = "")
} else {
    cat("Item identifiers are not bare integers -- no extra reconstruction caution needed.\n")
}

cat("\n=== Resp set check ===\n")
if (!has_resp) {
    if (!is.na(raw_resp_col)) {
        cat("No populated `resp` column -- using `", raw_resp_col,
            "` (scoring key not recoverable). Resp-value match against live data is not expected here; ",
            "confirm this is a deliberate call, not a shortcut.\n", sep = "")
    } else if (has_unscored_options(items) &&
               !is.na(gap_note <- gap_public_note(table, provenance_csv))) {
        cat("WARN: option rows carry option_text but no resp or raw_resp. Documented gap, ",
            "per the table's public_note: \"", gap_note, "\"\n", sep = "")
    } else {
        cat("FAIL: no resp values at all.\n")
        if (has_unscored_options(items)) {
            cat("  Option rows carry option_text but no resp or raw_resp. Do not add filler\n",
                "  score rows: recover the key, or carry the option codes in raw_resp, or\n",
                "  state the gap in the table's public_note (--provenance) -- then this is a WARN.\n",
                sep = "")
        }
    }
} else {
    i1 <- sort(unique(items$resp))
    i2 <- sort(unique(df$resp))
    missing_resp <- setdiff(i2, i1)
    extra_resp <- setdiff(i1, i2)
    if (length(missing_resp) == 0 && length(extra_resp) == 0) {
        cat("PASS: resp sets match exactly.\n")
    } else {
        cat("FAIL: resp sets differ.\n")
        if (length(missing_resp)) cat("  In response data but missing from items csv:", paste(missing_resp, collapse = ", "), "\n")
        if (length(extra_resp)) cat("  In items csv but not in response data:", paste(extra_resp, collapse = ", "), "\n")
    }
}
