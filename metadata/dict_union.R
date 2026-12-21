##Union the automated dictionary rows into the Data Dictionary sheet export.
##Issue #1732 (roadmap item 6b) -- the dictionary half of what #1723 did for
##tags. Sourced by 02_biblio.R before getrows(); nothing here touches the
##network, so tests/test_dict_union.R can exercise it offline.
##
##The rule, and it differs from 03_tags.R on purpose:
##
##  A HUMAN CELL WINS THE CELL IT OCCUPIES. An automated cell fills a cell the
##  human left empty. The whole automated row is never dropped.
##
##03_tags.R supersedes at ROW level -- one human row discards the entire
##automated row, including columns the human left blank -- which strands 19-76
##tables per column (#1863). For tags that is a residual. For the dictionary a
##sparse-but-present row is the common case, so row-level supersede would mean
##an automated writer could only ever reach a table with no dictionary row at
##all. Ben's ruling on #1732, 2026-09-03: build this column-wise from the start.

##The layout of dictionary_auto.csv. Names are OURS, so we can demand an exact
##match rather than counting columns -- that is what makes a name-keyed merge
##safe here where 03_tags.R had to select positionally.
##
##The two `Custom License` columns are given distinct names on our side because
##the sheet has the SAME name twice (positions 8 and 11) and a name-keyed union
##is ambiguous against that. resolve_dict_cols() below maps these onto whatever
##the sheet currently calls them.
DICT_AUTO_COLS <- c(
    "table", "table.lower", "Description", "URL (for data)", "Reference",
    "DOI (for paper)", "DOI (for data)", "Original License",
    "Custom License (source)", "Public Reshare?", "Derived License",
    "Custom License (derived)", "Notes", "Contributor", "Date", "Source via"
)

##A dictionary with no sheet behind it: zero rows in the sheet's own layout
##(core's column names, so normalize_dict_layout() has nothing to do). For a
##source that runs from its automated file alone -- conj, by Ben's call on
##2026-10-07, and rank since its registration on 2026-10-15 -- union_dict() then turns every automated row into a dictionary
##row, exactly as it adds a table the sheet lacks for the other sources.
empty_sheet_dict <- function() {
    cols <- setdiff(DICT_AUTO_COLS, c("DOI (for data)", "Source via"))
    d <- as.data.frame(setNames(replicate(length(cols), character(0), simplify = FALSE), cols),
                       check.names = FALSE, stringsAsFactors = FALSE)
    d
}

##Columns that exist HERE and not in the sheet.
##
##`DOI (for data)` is the #1690 schema change, and it deliberately never becomes
##a sheet column. 979 dictionary rows put a *deposit* DOI (Dataverse, Mendeley,
##figshare, Zenodo, Dryad, OSF, ICPSR) in `DOI (for paper)`, which is a different
##object from the paper: its year is a deposit year, and resolving it gets the
##depositor rather than the authors. Splitting the two needed either a sheet
##column plus a 979-cell paste, or this. Ben chose this on 2026-09-06 --
##the automated file carries the new column, `union_dict()` creates it in the
##merged frame, and nobody edits the sheet.
DICT_AUTO_ONLY_COLS <- c("DOI (for data)", "Source via")

##Every row in an automated file must be machine-written, for the same reason
##03_tags.R forces Rater: a human row placed here would be outranked by the
##sheet on every cell it shares, so refuse it rather than lose it.
DICT_AUTO_CONTRIBUTOR <- "automated"

##Columns a merge must never touch. The key identifies the row; Contributor and
##Date describe who wrote the SHEET row, and letting an automated file overwrite
##them would erase the human's authorship of a row it merely topped up.
DICT_KEY_COLS <- c("table", "table.lower")
DICT_NEVER_FILL <- c(DICT_KEY_COLS, "Contributor", "Date")

##A cell is blank if it is NA, empty, or the literal string "NA" -- the sheet
##stores all three and means the same thing by each (#1863's guard, restated).
dict_blank <- function(x) {
    x <- trimws(as.character(x))
    is.na(x) | x == "" | toupper(x) == "NA"
}

##Strip R's make.unique suffix: "Custom License...11" -> "Custom License".
dict_base_names <- function(x) sub("\\.\\.\\.[0-9]+$", "", x)

##Map each DICT_AUTO_COLS name onto the column the sheet actually uses.
##
##Twelve of the fourteen match by name. The two `Custom License` columns do not,
##because the sheet names them identically and gsheet2tbl/readr disambiguate
##them to "Custom License...8" and "Custom License...11". Resolved by ORDER
##among the columns whose base name is "Custom License": first is the source's
##terms (it follows `Original License`), second is what IRW redistributes under
##(it follows `Derived License`). metadata/hotfixes/fix-licenses.R read
##the second one by its mangled name for exactly that reason, before this change
##retired it.
##
##Once the sheet is renamed to two distinct names (#1732 step 1), this resolves
##by name instead and the ORDER branch stops being reached. Do not delete either
##column: 20 rows carry source terms and 4 carry derived terms, all on Public
##tables (verified 2026-09-06).
resolve_dict_cols <- function(dict, label = "dictionary") {
    nm <- names(dict)
    out <- setNames(rep(NA_character_, length(DICT_AUTO_COLS)), DICT_AUTO_COLS)

    plain <- setdiff(DICT_AUTO_COLS, c("Custom License (source)", "Custom License (derived)"))
    for (cl in plain) {
        hit <- which(nm == cl)
        ##An auto-only column is absent from the sheet by design, so NA is the
        ##right answer rather than an error. union_dict() calls
        ##ensure_dict_auto_cols() first, so by the time IT resolves, the column
        ##is there; other callers (tests/manual_dict_test.R reads the raw sheet)
        ##get NA and must not use it.
        if (length(hit) == 0L && cl %in% DICT_AUTO_ONLY_COLS) next
        if (length(hit) != 1L) {
            stop(label, ": expected exactly one column named '", cl, "', found ",
                 length(hit), ". The dictionary layout has changed -- re-check ",
                 "DICT_AUTO_COLS before proceeding.")
        }
        out[[cl]] <- nm[hit]
    }

    ##Post-rename: distinct names, matched directly.
    src <- which(nm == "Custom License (source)")
    drv <- which(nm == "Custom License (derived)")
    if (length(src) == 1L && length(drv) == 1L) {
        out[["Custom License (source)"]]  <- nm[src]
        out[["Custom License (derived)"]] <- nm[drv]
        return(out)
    }

    ##Pre-rename: two columns sharing the base name, resolved by order.
    cust <- which(dict_base_names(nm) == "Custom License")
    if (length(cust) != 2L) {
        stop(label, ": expected two `Custom License` columns (or one each of ",
             "'Custom License (source)' and 'Custom License (derived)' after the ",
             "#1732 rename), found ", length(cust), ": ",
             paste(nm[cust], collapse = ", "), ".")
    }
    out[["Custom License (source)"]]  <- nm[cust[1]]
    out[["Custom License (derived)"]] <- nm[cust[2]]
    out
}

##The join key. Case-insensitive on purpose: 307 table names in this corpus are
##not all-lowercase, and a case-sensitive join silently drops every one of them.
dict_key <- function(x) tolower(trimws(as.character(x)))

##Read one automated dictionary file. Returns NULL when the source has none
##configured, or the file is missing or empty, so an absent file degrades to the
##previous sheet-only behaviour instead of failing the pipeline -- the same
##contract read_auto_tags() has in 03_tags.R.
read_dict_auto <- function(path, label) {
    if (is.null(path)) return(NULL)
    if (!file.exists(path)) {
        message(label, ": no automated dictionary file at ", path, " -- sheet only")
        return(NULL)
    }

    ##Every column as character: these are free-text metadata fields, and type
    ##guessing would turn a numeric-looking license year or DOI suffix into a
    ##double. trim_ws = FALSE so a value is stored as it was staged.
    auto <- readr::read_csv(path,
                            col_types = readr::cols(.default = readr::col_character()),
                            trim_ws = FALSE, progress = FALSE)
    if (!nrow(auto)) return(NULL)

    if (!identical(names(auto), DICT_AUTO_COLS)) {
        stop(label, ": ", path, " header does not match the expected ",
             length(DICT_AUTO_COLS), "-column layout. Expected: ",
             paste(DICT_AUTO_COLS, collapse = ", "), ". Found: ",
             paste(names(auto), collapse = ", "))
    }

    contrib <- trimws(as.character(auto[["Contributor"]]))
    bad <- is.na(contrib) | contrib != DICT_AUTO_CONTRIBUTOR
    if (any(bad)) {
        stop(label, ": ", path, " has ", sum(bad), " row(s) whose Contributor is ",
             "not '", DICT_AUTO_CONTRIBUTOR, "' (row ",
             paste(which(bad), collapse = ", "),
             "). Human-entered rows belong in the sheet, which wins every cell ",
             "it fills -- a human row placed here would be silently outranked.")
    }

    ##`Public Reshare?` is not decoration: 02_biblio.R drops every non-Public row
    ##before biblio is built, so a row that leaves it blank vanishes from the
    ##published table with no error and no diff. Refuse it here instead.
    reshare <- trimws(as.character(auto[["Public Reshare?"]]))
    missing <- dict_blank(reshare)
    if (any(missing)) {
        stop(label, ": ", path, " has ", sum(missing), " row(s) with a blank ",
             "`Public Reshare?` (row ", paste(which(missing), collapse = ", "),
             "). 02_biblio.R drops non-Public rows, so a blank one would ",
             "silently never reach biblio.")
    }
    ##Same failure, other spelling: 02_biblio.R keeps only an exact "Public",
    ##so a "Yes" row is dropped as silently as a blank one. 237 rows went in
    ##that way (2026-10-30 PLOS batch, #3326) and missed biblio. Yes/No are
    ##mapped onto the vocabulary; anything else stops the run.
    low <- tolower(reshare)
    mapped <- c(public = "Public", yes = "Public", private = "Private", no = "Private")[low]
    unknown <- is.na(mapped)
    if (any(unknown)) {
        stop(label, ": ", path, " has ", sum(unknown), " row(s) whose ",
             "`Public Reshare?` is not Public or Private (row ",
             paste(which(unknown), collapse = ", "), ": ",
             paste(unique(reshare[unknown]), collapse = ", "), ").")
    }
    respelled <- mapped != reshare
    if (any(respelled)) {
        message(label, ": read ", sum(respelled), " `Public Reshare?` cell(s) as ",
                "Public/Private (they said ", paste(unique(reshare[respelled]), collapse = ", "),
                ") -- fix them in ", path)
    }
    auto[["Public Reshare?"]] <- unname(mapped)

    key <- dict_key(auto[["table.lower"]])
    key[dict_blank(key)] <- dict_key(auto[["table"]])[dict_blank(key)]
    if (any(dict_blank(key))) {
        stop(label, ": ", path, " has ", sum(dict_blank(key)),
             " row(s) with no table name.")
    }
    if (anyDuplicated(key)) {
        dup <- unique(key[duplicated(key)])
        stop(label, ": ", path, " names ", length(dup), " table(s) more than ",
             "once: ", paste(dup, collapse = ", "))
    }
    auto
}

##Drop automated rows for tables the IRW does not publish, using metadata.csv as
##the liveness oracle the way 03_tags.R's drop_retired_tables() does. 01 runs
##before 02, so the file is current.
##
##Returns `auto` unchanged, loudly, if the oracle is missing or implausibly
##small: a truncated metadata.csv must never be able to silently empty a staged
##batch.
##`pending.file`, when given, records the rows held back. They are HELD, not
##discarded: the row stays in dictionary_auto.csv and lands on the first run
##after the table is published.
##
##That window is the normal case, not an edge case. A batch's order is: clean
##the dataset, upload the table to a Redivis DRAFT, add the dictionary row,
##publish. 01_metadata.R lists tables from the RELEASED dataset version, so
##between the upload and the publish click every one of that batch's rows names
##a table metadata.csv has never heard of. Without this file the only trace is a
##message in a long pipeline log -- which is the silent-failure shape this whole
##change exists to end.
##
##Not every absent table is waiting on a publish. A table withdrawn whole
##(`withdrawals.file`, itemtext/withdrawals.csv) or marked `Public Reshare? =
##Private` never will be, and holding its row made biblio_pending.csv a list
##nobody could empty (33 rows on 2026-10-05, none of them waiting on anything).
##Those rows are still dropped from the union, and named once in the log, but
##they are not written to the pending file.
drop_dead_dict_rows <- function(auto, live.file, label, min_oracle_rows = 1000,
                                pending.file = NULL, withdrawals.file = NULL) {
    if (is.null(auto) || is.null(live.file)) {
        write_dict_pending(NULL, pending.file)
        return(auto)
    }
    if (!file.exists(live.file)) {
        warning(label, ": ", live.file, " not found; unioning ", nrow(auto),
                " automated row(s) without a liveness check. Run 01_metadata.R ",
                "first.", call. = FALSE)
        write_dict_pending(NULL, pending.file)
        return(auto)
    }
    live <- readr::read_csv(live.file, show_col_types = FALSE, progress = FALSE)
    if (!"table" %in% names(live) || nrow(live) < min_oracle_rows) {
        warning(label, ": ", live.file, " has ", nrow(live), " row(s); too few ",
                "to trust as a liveness oracle. Unioning without the check.",
                call. = FALSE)
        write_dict_pending(NULL, pending.file)
        return(auto)
    }
    key  <- dict_key(auto[["table.lower"]])
    key[dict_blank(key)] <- dict_key(auto[["table"]])[dict_blank(key)]
    keep <- key %in% dict_key(live$table)
    settled <- !keep & (key %in% withdrawn_whole(withdrawals.file) |
                        tolower(trimws(as.character(auto[["Public Reshare?"]]))) == "private")
    settled[is.na(settled)] <- FALSE
    if (any(settled)) {
        message(label, ": not holding ", sum(settled), " automated row(s) for ",
                "tables withdrawn whole or marked Private (they will never publish): ",
                paste(auto[["table"]][settled], collapse = ", "))
    }
    held <- !keep & !settled
    if (any(held)) {
        message(label, ": holding ", sum(held), " automated row(s) naming a ",
                "table absent from ", live.file,
                " (publish the table and they land next run): ",
                paste(auto[["table"]][held], collapse = ", "))
    }
    write_dict_pending(auto[held, , drop = FALSE], pending.file)
    auto[keep, , drop = FALSE]
}

##Keys of tables withdrawn whole in itemtext/withdrawals.csv. A missing file
##yields none, so the hold falls back to its old behaviour rather than failing.
withdrawn_whole <- function(withdrawals.file) {
    if (is.null(withdrawals.file) || !file.exists(withdrawals.file)) return(character(0))
    w <- readr::read_csv(withdrawals.file, show_col_types = FALSE, progress = FALSE,
                         col_types = readr::cols(.default = readr::col_character()))
    if (!all(c("table", "kind") %in% names(w))) return(character(0))
    dict_key(w$table[!is.na(w$kind) & w$kind == "whole"])
}

##Biblio carries LIVE tables only, for sources with `drop.retired` (#2767).
##
##02_biblio.R reads biblio back from Redivis and only ever appended to it, so a
##renamed or retired table kept its row for good: after the #2453 rename, 70 of
##nominal_biblio's 136 rows named pre-rename tables, published beside their
##`_nom` replacements, where get_citation and every other client read them.
##
##Liveness is the source's `file.live` (*metadata.csv), which stages 05-07
##rebuild from Redivis earlier in the same run. The dictionary does NOT decide:
##a row for a retired table may stay in the Sheet or dictionary_auto_*.csv for
##good and simply never reaches biblio, so retiring a table needs no dictionary
##edit (Ben, 10-02). A table that is drafted but not yet released is not live
##either; its biblio row arrives on the first run after the release, the same
##week-long lag every new table already has.
##
##This can never drop a live table, which is the su_2024_* failure (live tables
##that lost their provenance; see irw-orphan-biblio-deletion-trap).
##
##Returns NULL -- "do not filter" -- when the oracle is missing or under the
##source's plausibility floor, so a truncated listing can never empty biblio.
read_live_tables <- function(live.file, label, min_oracle_rows = 1000) {
    if (is.null(live.file) || !file.exists(live.file)) {
        warning(label, ": no liveness oracle (", live.file, "); biblio is not ",
                "filtered to live tables this run.", call. = FALSE)
        return(NULL)
    }
    live <- readr::read_csv(live.file, show_col_types = FALSE, progress = FALSE)
    if (!"table" %in% names(live) || nrow(live) < min_oracle_rows) {
        warning(label, ": ", live.file, " has ", nrow(live), " row(s); too few ",
                "to trust as a liveness oracle. Biblio is not filtered this run.",
                call. = FALSE)
        return(NULL)
    }
    dict_key(live$table)
}

##Keep the rows of `df` whose table is live; NULL `live` keeps everything.
##`log.file`, when given, is always written (empty when nothing went), with a
##`why` column so one log can carry both the dictionary rows held back and the
##biblio rows dropped.
keep_live_rows <- function(df, live, label, why, log.file = NULL, append = FALSE) {
    ##02_biblio.R strips a stray ".csv" from names only after this runs
    key <- sub("\\.csv$", "", dict_key(df$table))
    gone <- if (is.null(live)) rep(FALSE, nrow(df)) else !key %in% live
    if (any(gone)) {
        message(label, ": ", why, ": ", sum(gone), " row(s): ",
                paste(df$table[gone], collapse = ", "))
    }
    if (!is.null(log.file)) {
        cols <- intersect(c("table", "Reference_x", "URL__for_data_"), names(df))
        out <- data.frame(why = rep(why, sum(gone)), df[gone, cols, drop = FALSE],
                          check.names = FALSE, stringsAsFactors = FALSE)
        if (!"table" %in% names(out)) out$table <- character(0)
        dir.create(dirname(log.file), showWarnings = FALSE, recursive = TRUE)
        if (append && file.exists(log.file)) {
            prev <- readr::read_csv(log.file, col_types = readr::cols(.default = "c"))
            out <- dplyr::bind_rows(prev, dplyr::mutate(out, dplyr::across(dplyr::everything(), as.character)))
        }
        readr::write_csv(out, log.file)
    }
    df[!gone, , drop = FALSE]
}

##Always written, even when empty: an empty file says "nothing is waiting",
##which is a different and more useful statement than a missing file.
write_dict_pending <- function(pending, pending.file) {
    if (is.null(pending.file)) return(invisible(NULL))
    if (is.null(pending) || !nrow(pending)) {
        pending <- as.data.frame(
            setNames(replicate(length(DICT_AUTO_COLS), character(0), simplify = FALSE),
                     DICT_AUTO_COLS),
            check.names = FALSE)
    }
    readr::write_csv(pending, pending.file)
    if (nrow(pending)) {
        message("  wrote ", nrow(pending), " pending row(s) to ", pending.file)
    }
    invisible(NULL)
}

##Add any auto-only column the sheet does not carry, as all-blank, so the merge
##and everything after it can treat the frame as having the full layout.
##Appended at the end rather than inserted: 02_biblio.R selects by name, but the
##two `Custom License` columns are resolved by ORDER, and inserting a column
##between them would silently swap source terms for derived ones.
ensure_dict_auto_cols <- function(dict) {
    for (cl in DICT_AUTO_ONLY_COLS) {
        if (!cl %in% names(dict)) dict[[cl]] <- rep(NA_character_, nrow(dict))  # rep(): also safe on a zero-row dict
    }
    dict
}

##Bring a comps/nominal/simsyn sheet export onto core's column names, so the
##one DICT_AUTO_COLS contract serves all four sources (#2628).
##
##Those three sheets were copied from core long ago and drifted: `table lower`
##(space), `Derived_License` (underscore), and ONE `Custom License` column where
##core has two. Renaming here, in the export only, is what lets resolve_dict_cols()
##match them by name; the sheets themselves are untouched.
##
##The single `Custom License` column becomes `Custom License (source)` -- it sits
##where core's source-terms column does, after `Original License` -- and a blank
##`Custom License (derived)` is appended, never inserted (see
##ensure_dict_auto_cols()). All three sheets had that column blank when this was
##written (2026-10-01), so no published Custom_License_Terms moved.
##
##A no-op on core, whose names already match.
normalize_dict_layout <- function(dict, label = "dictionary") {
    nm <- names(dict)
    if (!"table.lower" %in% nm && "table lower" %in% nm) {
        names(dict)[nm == "table lower"] <- "table.lower"
    }
    nm <- names(dict)
    if (!"Derived License" %in% nm && "Derived_License" %in% nm) {
        names(dict)[nm == "Derived_License"] <- "Derived License"
    }
    nm <- names(dict)
    cust <- which(dict_base_names(nm) == "Custom License")
    if (length(cust) == 1L && !any(c("Custom License (source)",
                                    "Custom License (derived)") %in% nm)) {
        names(dict)[cust] <- "Custom License (source)"
        dict[["Custom License (derived)"]] <- NA_character_
        message(label, ": normalized the sheet layout onto core's column names")
    }
    dict
}

##Normalise a DOI for COMPARISON only. Mirrors normalize() in
##automated_finding/doi_hygiene.py, which is the definition; the two are pinned
##together by a parity test in tests/test_dict_union.R rather than by this file
##shelling out to python on every pipeline run.
dict_norm_doi <- function(x) {
    x <- trimws(ifelse(is.na(x), "", as.character(x)))
    x <- trimws(sub("(?i)^\\s*(data\\s+doi|doi)\\s*:\\s*", "", x, perl = TRUE))
    x <- trimws(sub("(?i)^https?://(dx\\.)?doi\\.org/", "", x, perl = TRUE))
    x <- trimws(sub("\\.s[0-9]{3}$", "", x))
    trimws(sub("\\.$", "", x))
}

##Merge the automated rows into the sheet export, column-wise.
##
##Returns a list: `dict` (the merged frame, in the sheet's own column order and
##names, so everything downstream in 02_biblio.R is unchanged) and `provenance`
##(one row per table an automated cell reached, naming which cells).
union_dict <- function(dict, auto, label = "dictionary") {
    if (is.null(auto) || !nrow(auto)) {
        return(list(dict = ensure_dict_auto_cols(dict),
                    provenance = dict_provenance_frame()))
    }
    dict <- ensure_dict_auto_cols(dict)
    map <- resolve_dict_cols(dict, label)

    ##Columns eligible to be filled: everything but the key and the human's own
    ##authorship fields.
    fillable <- setdiff(DICT_AUTO_COLS, DICT_NEVER_FILL)

    dkey <- dict_key(dict[[map[["table.lower"]]]])
    dkey[dict_blank(dkey)] <- dict_key(dict[[map[["table"]]]])[dict_blank(dkey)]
    akey <- dict_key(auto[["table.lower"]])
    akey[dict_blank(akey)] <- dict_key(auto[["table"]])[dict_blank(akey)]

    idx <- match(akey, dkey)
    hit <- !is.na(idx)

    filled <- character(0)   ##"table\tcolumn;column"
    nfill  <- 0L
    ncleared <- 0L

    ##(a) tables the sheet already has: fill only the cells the human left blank.
    for (i in which(hit)) {
        row <- idx[i]
        got <- character(0)

        ##THE ONE EXCEPTION to "a human cell wins the cell it occupies", and it
        ##is narrow on purpose (#1690, Ben 2026-09-06). When the automated file
        ##says a table's `DOI (for data)` is exactly the value the sheet holds in
        ##`DOI (for paper)`, the sheet is citing a data deposit as the paper. The
        ##paper cell is cleared IN THE EXPORT so the site and the packages stop
        ##publishing it; the sheet itself is untouched, and every cleared cell is
        ##named in biblio_provenance.csv.
        ##
        ##Equality, not "the sheet's value looks like a deposit DOI": this may
        ##only ever remove a value the automated file has demonstrably preserved
        ##in the other column. Anything wider could silently drop the only
        ##citation a row has.
        ddoi <- auto[["DOI (for data)"]][i]
        pcol <- map[["DOI (for paper)"]]
        if (!dict_blank(ddoi) &&
            !dict_blank(dict[[pcol]][row]) &&
            identical(dict_norm_doi(dict[[pcol]][row]), dict_norm_doi(ddoi))) {
            dict[[pcol]][row] <- NA_character_
            got <- c(got, "-DOI (for paper)")
            ncleared <- ncleared + 1L
        }

        for (cl in fillable) {
            dcol <- map[[cl]]
            if (!dict_blank(dict[[dcol]][row])) next        ##human wins this cell
            val <- auto[[cl]][i]
            if (dict_blank(val)) next
            dict[[dcol]][row] <- val
            got <- c(got, cl)
        }
        if (length(got)) {
            filled <- c(filled, paste0(auto[["table"]][i], "\t",
                                       paste(got, collapse = "; ")))
            nfill <- nfill + 1L
        }
    }

    ##(b) tables the sheet does not have at all: the automated row is the row.
    add <- which(!hit)
    if (length(add)) {
        blankrow <- dict[0, , drop = FALSE]
        blankrow[seq_along(add), ] <- NA_character_
        for (cl in DICT_AUTO_COLS) blankrow[[map[[cl]]]] <- auto[[cl]][add]
        dict <- rbind(dict, blankrow)
        for (i in add) {
            got <- DICT_AUTO_COLS[vapply(DICT_AUTO_COLS,
                                         function(cl) !dict_blank(auto[[cl]][i]),
                                         logical(1))]
            got <- setdiff(got, DICT_KEY_COLS)
            filled <- c(filled, paste0(auto[["table"]][i], "\t",
                                       paste(got, collapse = "; ")))
        }
    }

    message(label, ": unioned ", nrow(auto), " automated row(s) -- ",
            length(add), " new table(s), ", nfill,
            " existing row(s) topped up, ",
            sum(hit) - nfill, " already complete")
    if (ncleared) {
        message(label, ": cleared `DOI (for paper)` on ", ncleared,
                " row(s) where it held the deposit DOI now carried by ",
                "`DOI (for data)` (#1690). The sheet is unchanged; see the ",
                "provenance file for the list.")
    }

    list(dict = dict, provenance = dict_provenance_frame(filled))
}

dict_provenance_frame <- function(filled = character(0), today = Sys.Date()) {
    if (!length(filled)) {
        return(data.frame(table = character(0), columns = character(0),
                          contributor = character(0), generated = character(0),
                          stringsAsFactors = FALSE))
    }
    parts <- strsplit(filled, "\t", fixed = TRUE)
    data.frame(table       = vapply(parts, `[`, character(1), 1L),
               columns     = vapply(parts, `[`, character(1), 2L),
               contributor = DICT_AUTO_CONTRIBUTOR,
               generated   = format(today, "%Y-%m-%d"),
               stringsAsFactors = FALSE)
}

##Sidecar rather than a column in biblio.csv: the published schema is read by
##Rpkg, Python-pkg and the site, and none of them should have to change to gain
##an audit trail. Committed, unlike 03_tags.R's -- see .gitignore.
##
##`generated` is when a (table, columns) pair first appeared, not when the file
##was last written (#3680): a pair already in the sidecar keeps its date, so a
##run that fills nothing new rewrites the file byte for byte. Only the pairs in
##`prov` are written. A table whose filled columns changed is a new pair and
##takes the new date; a table no longer in the dictionary drops out.
write_dict_provenance <- function(prov, out) {
    if (file.exists(out) && nrow(prov)) {
        old <- readr::read_csv(out, col_types = readr::cols(.default = "c"),
                               progress = FALSE)
        if (all(c("table", "columns", "generated") %in% names(old))) {
            i <- match(paste(prov$table, prov$columns, sep = "\t"),
                       paste(old$table, old$columns, sep = "\t"))
            kept <- old$generated[i]
            prov$generated <- ifelse(is.na(kept), prov$generated, kept)
        }
    }
    readr::write_csv(prov, out)
    message("  wrote ", nrow(prov), " provenance row(s) to ", out)
    invisible(NULL)
}

##The custom licence terms, under one stable name, whatever the sheet calls
##them. Tolerant across all four dictionary layouts by design: core carries two
##`Custom License` columns and the second is the operative one (it follows
##`Derived License`, and is what IRW redistributes under); comps/nominal/simsyn
##carry one. Returns NA for a sheet with none rather than failing -- an absent
##licence-terms column is not an error, it is a sheet that has never needed one.
##
##Why this exists: 238 Public tables publish `Derived_License = "Custom"` -- the
##bare word, with no terms attached anywhere a user can reach. The terms were
##added to biblio.csv once by metadata/hotfixes/fix-licenses.R (Rpkg#93, retired
##2026-09-06), and the next 02_biblio.R run erased them by rewriting from a
##fixed column list.
##Carrying the column here is what stops that cycle.
dict_terms_column <- function(dict) {
    nm <- names(dict)
    if ("Custom License (derived)" %in% nm) return(as.character(dict[["Custom License (derived)"]]))
    cust <- which(dict_base_names(nm) == "Custom License")
    if (length(cust) >= 2L) return(as.character(dict[[nm[cust[2]]]]))
    if (length(cust) == 1L) return(as.character(dict[[nm[cust[1]]]]))
    rep(NA_character_, nrow(dict))
}

##Attach `DOI__for_data_` to every biblio row, and retire the deposit DOI from
##`DOI__for_paper_` where the dictionary has split the two (#1690).
##
##Across ALL rows, for the same reason apply_custom_license_terms() is: 02
##builds biblio.csv incrementally and only `new_data_rows` reads the dictionary,
##so a change to a long-published row reaches nobody otherwise. Every one of the
##979 rows this is for was published months ago.
##
##The clear is conditional on three things agreeing, not one: the dictionary
##must now hold the deposit DOI in `DOI (for data)`, it must have no paper DOI
##for that row, and the value biblio is carrying must BE that deposit DOI. A row
##whose paper DOI is something else keeps it.
apply_data_doi <- function(biblio, dict, label = "core") {
    if (!"DOI (for data)" %in% names(dict)) {
        biblio$DOI__for_data_ <- NA_character_
        return(biblio)
    }
    src <- data.frame(.key  = dict_key(dict$table),
                      ddoi  = as.character(dict[["DOI (for data)"]]),
                      pdoi  = as.character(dict[["DOI (for paper)"]]),
                      stringsAsFactors = FALSE)
    src <- src[!duplicated(src$.key), ]
    i <- match(dict_key(biblio$table), src$.key)

    biblio$DOI__for_data_ <- ifelse(is.na(i) | dict_blank(src$ddoi[i]),
                                    NA_character_, src$ddoi[i])

    clear <- !is.na(i) &
             !dict_blank(src$ddoi[i]) &
             dict_blank(src$pdoi[i]) &
             !dict_blank(biblio$DOI__for_paper_) &
             dict_norm_doi(biblio$DOI__for_paper_) == dict_norm_doi(src$ddoi[i])
    clear[is.na(clear)] <- FALSE
    biblio$DOI__for_paper_[clear] <- NA_character_

    message(label, ": ", sum(!is.na(biblio$DOI__for_data_)),
            " row(s) carry a data DOI; cleared `DOI__for_paper_` on ",
            sum(clear), " row(s) that were citing the deposit as the paper")
    biblio
}

##Carry the dictionary's `Source via` (the aggregator a table was found through,
##a key into metadata/aggregators.csv) onto every biblio row, as `Source_via`:
##biblio's column names are Redivis-safe, like `DOI__for_data_` above (#2421).
##Joined across ALL rows, like apply_data_doi, so a backfill on an
##already-published table reaches it.
##`aggregators.file` is metadata/aggregators.csv, whose `key` column is the
##closed vocabulary: a value that is not one of its keys is not an intermediary
##collection and is dropped here with a message. Seven `euls_2022_*` rows reached
##the released biblio carrying `repos_weekly_2026-10-12`, an ingest BATCH name,
##and the clients print it to users as "was found via repos_weekly_2026-10-12".
##The batch a table was ingested in is recorded in automated_finding's ledgers,
##which is where it belongs; this column answers a different question. Entry is
##also guarded in automated_finding/stage_dict_row.py, so a bad value normally
##never gets this far.
apply_source_via <- function(biblio, dict, label = "core",
                             aggregators.file = NULL) {
    if (!"Source via" %in% names(dict)) {
        biblio$Source_via <- NA_character_
        return(biblio)
    }
    src <- data.frame(.key       = dict_key(dict$table),
                      source_via = as.character(dict[["Source via"]]),
                      stringsAsFactors = FALSE)
    src <- src[!duplicated(src$.key), ]
    i <- match(dict_key(biblio$table), src$.key)

    biblio$Source_via <- ifelse(is.na(i) | dict_blank(src$source_via[i]),
                                NA_character_, src$source_via[i])

    known <- source_via_keys(aggregators.file)
    if (!is.null(known)) {
        bad <- !is.na(biblio$Source_via) & !biblio$Source_via %in% known
        if (any(bad)) {
            message(label, ": dropped ", sum(bad), " `Source via` value(s) that ",
                    "name no aggregator in ", basename(aggregators.file), ": ",
                    paste(sort(unique(biblio$Source_via[bad])), collapse = ", "))
            biblio$Source_via[bad] <- NA_character_
        }
    }

    message(label, ": ", sum(!is.na(biblio$Source_via)),
            " row(s) carry a Source via")
    biblio
}

##The `key` column of metadata/aggregators.csv, or NULL when the file is not
##given or not readable -- in which case nothing is dropped, because an
##unreadable vocabulary is no reason to strip a column that is already right.
source_via_keys <- function(aggregators.file) {
    if (is.null(aggregators.file) || !file.exists(aggregators.file)) {
        if (!is.null(aggregators.file)) {
            warning(aggregators.file, " not found; `Source via` values not ",
                    "checked against the aggregator list.", call. = FALSE)
        }
        return(NULL)
    }
    keys <- tryCatch({
        a <- readr::read_csv(aggregators.file, show_col_types = FALSE,
                             progress = FALSE)
        if (!"key" %in% names(a)) NULL else trimws(as.character(a$key))
    }, error = function(e) NULL)
    if (is.null(keys)) {
        warning(aggregators.file, " has no readable `key` column; `Source via` ",
                "values not checked.", call. = FALSE)
        return(NULL)
    }
    keys[nzchar(keys)]
}

##Attach the custom licence terms to every biblio row.
##
##Extracted from 02_biblio.R so it can be replayed offline against the real
##biblio.csv without a Redivis read or a BibTeX call -- see
##tests/manual_dict_test.sh, which is how this gets exercised on production data
##before a batch goes anywhere near the sheet.
##
##Joined across ALL rows on purpose. The tables carrying custom terms are
##long-published, so they never appear in `new_data_rows`, and a carry-through
##on new rows alone would deliver the terms to nobody.
apply_custom_license_terms <- function(biblio, dict, label = "core") {
    terms <- data.frame(.key = dict_key(dict$table),
                        Custom_License_Terms = dict_terms_column(dict),
                        stringsAsFactors = FALSE)
    terms <- terms[!duplicated(terms$.key) & !dict_blank(terms$Custom_License_Terms), ]
    biblio$Custom_License_Terms <- terms$Custom_License_Terms[match(dict_key(biblio$table),
                                                                   terms$.key)]
    message(label, ": ", sum(!is.na(biblio$Custom_License_Terms)),
            " row(s) carry custom licence terms")
    biblio
}

##---------------------------------------------------------------------------
##Refresh published biblio rows from the dictionary (issue #2001).
##
##getrows() builds `new_data_rows` as the dictionary rows ABSENT from the live
##Redivis biblio table (or lacking BibTeX) and binds them on. A dictionary row
##that already has a biblio row is never re-read, so a correction typed into the
##sheet for an already-published table reaches nobody. Measured 2026-09-05: 226
##of 4,261 rows disagree on at least one of the five columns below -- 62 pure
##fills, 163 genuine conflicts.
##
##The rule:
##
##  FILL BLANKS, PREFER THE DICTIONARY ON CONFLICT, AND NEVER BLANK A BIBLIO
##  VALUE FROM AN EMPTY DICTIONARY CELL.
##
##That last clause is not hypothetical -- `cdm_timss03` holds a paper DOI in
##biblio that the dictionary lacks -- and without it this repeats the pattern
##that removed provenance for four live su_2024_* tables.
##
##BibTeX is deliberately NOT refreshed: seed_from_local() caches it because
##regenerating costs a DOI fetch plus a Claude call per row, and the model does
##not return byte-identical BibTeX twice.
##
##Note on a truncated sheet: this cannot damage biblio. A short read yields
##FEWER matches, and a blank dictionary cell is skipped rather than written, so
##the failure mode is "no change", not "wrong change". That is why there is no
##minimum-rows oracle here, unlike drop_dead_dict_rows().

##biblio's column name -> the dictionary's, most-preferred spelling first. The
##four dictionary sheets have drifted on the licence column: core spells it
##`Derived License`, comps/nom/sim `Derived_License` (confirmed 2026-08-02).
BIBLIO_REFRESH_COLS <- list(
    Description     = "Description",
    Reference_x     = "Reference",
    DOI__for_paper_ = "DOI (for paper)",
    URL__for_data_  = "URL (for data)",
    ##The source deposit's licence, distinct from the one IRW redistributes
    ##under (#2032). Sparse: most rows have never had it recorded, and a blank
    ##here means "not recorded", never "unlicensed".
    Original_License = c("Original License", "Original_License"),
    Derived_License = c("Derived License", "Derived_License")
)

##Comparison normalisation, per column. Two values that differ only here are
##treated as equal, so the first run rewrites 226 rows rather than 4,261.
##
##  DOI      -- dict_norm_doi(), the repo's one definition, pinned to
##              doi_hygiene.py by a parity test. A resolver prefix is not a
##              different DOI.
##  licence  -- "CC BY 4.0" / "cc by 4.0" is a spelling difference, not a
##              relicensing.
##  the rest -- whitespace only. Case IS significant in a Description; an
##              instrument name that changed case changed.
biblio_norm <- function(x, col) {
    if (identical(col, "DOI__for_paper_")) return(dict_norm_doi(x))
    x <- gsub("\\s+", " ", trimws(as.character(x)))
    if (col %in% c("Derived_License", "Original_License")) x <- tolower(x)
    x
}

##Strip the .csv some dictionary rows still carry, so the key matches biblio's
##(getrows() strips it from biblio before writing).
biblio_key <- function(x) sub("\\.csv$", "", dict_key(x))

##The dictionary column backing one biblio column, or NULL when the sheet has
##none. Returning NULL rather than failing: comps/nom/sim are independently
##maintained and a sheet that has never had a column is not an error.
dict_source_column <- function(dict, candidates) {
    for (cl in candidates) if (cl %in% names(dict)) return(as.character(dict[[cl]]))
    NULL
}

refresh_biblio_from_dict <- function(biblio, dict, label = "core", log.file = NULL) {
    key <- biblio_key(dict$table)
    keep <- !dict_blank(key) & !duplicated(key)
    if (sum(!keep) > 0) {
        message(label, ": ", sum(!keep), " duplicate/nameless dictionary row(s) ",
                "ignored for the refresh (first occurrence wins)")
    }
    dict <- dict[keep, , drop = FALSE]
    key  <- key[keep]

    idx <- match(biblio_key(biblio$table), key)

    changes <- list()
    for (bcol in names(BIBLIO_REFRESH_COLS)) {
        if (!bcol %in% names(biblio)) next
        dvals <- dict_source_column(dict, BIBLIO_REFRESH_COLS[[bcol]])
        if (is.null(dvals)) next

        new <- dvals[idx]                      ##NA where the dictionary has no row
        old <- as.character(biblio[[bcol]])
        ##A blank dictionary cell never wins -- including for a table the
        ##dictionary does not mention at all, which is the same case here.
        move <- !dict_blank(new) &
                (dict_blank(old) | biblio_norm(old, bcol) != biblio_norm(new, bcol))
        move[is.na(move)] <- FALSE
        if (!any(move)) next

        changes[[bcol]] <- data.frame(
            table  = biblio$table[move],
            column = bcol,
            kind   = ifelse(dict_blank(old[move]), "fill", "conflict"),
            was    = old[move],
            now    = new[move],
            stringsAsFactors = FALSE)
        biblio[[bcol]][move] <- new[move]
    }

    log <- if (length(changes)) do.call(rbind, changes) else
        data.frame(table = character(0), column = character(0), kind = character(0),
                   was = character(0), now = character(0), stringsAsFactors = FALSE)
    log <- log[order(log$table, log$column), , drop = FALSE]
    message(label, ": refreshed ", nrow(log), " cell(s) across ",
            length(unique(log$table)), " table(s) from the dictionary (",
            sum(log$kind == "fill"), " fill, ", sum(log$kind == "conflict"),
            " conflict)")
    ##Always written, even when empty -- "nothing drifted" is a useful statement,
    ##and it makes the first run reviewable as a list rather than only as a
    ##226-row diff of biblio.csv.
    if (!is.null(log.file)) {
        readr::write_csv(log, log.file)
        message("  wrote ", nrow(log), " refresh row(s) to ", log.file)
    }
    list(biblio = biblio, log = log)
}

##---------------------------------------------------------------------------
##Description corrections (#1898, #1925, #1929, #1951, #1972).
##
##THE PROBLEM THIS SOLVES. union_dict() above fills only the cells a human left
##blank -- "a human cell wins the cell it occupies". That is right for a sparse
##row being topped up, and it means a dictionary Description that is *wrong* has
##no route to a fix at all: dictionary_auto.csv cannot reach an occupied cell,
##and refresh_biblio_from_dict() re-asserts the sheet's value onto every biblio
##row on every run. Five tables were shipping the name of an instrument they do
##not contain.
##
##Ben will not hand-edit the sheet to land a fix (#1690, 2026-09-06), so this is
##the same shape as the `DOI (for paper)` clear in union_dict() and as
##tag_normalize.R: the correction is applied to the EXPORT and the sheet is left
##alone. This table is the audit trail -- each entry carries the issue that
##established it and the evidence in one line, which is more reviewable than a
##provenance CSV row.
##
##THE GUARD. `superseded` must match the sheet's current Description exactly
##(whitespace-normalised). This is deliberately narrower than "the Description
##looks wrong":
##
##  * it can only ever replace a value we have demonstrably read and judged, and
##  * it DISARMS ITSELF. The moment someone corrects the sheet cell by hand, the
##    strings stop matching, the override stops firing, and the human's text
##    wins -- which is the rule this is an exception to, restored automatically.
##
##A non-matching entry is a warning, not a silent no-op and not a stopped run:
##stale entries must be visible (they mean "delete me"), but a weekly pipeline
##should not fail because someone improved a sentence in the sheet.
DESCRIPTION_OVERRIDES <- list(
    list(
        table      = "li_2024_bdyz",
        issue      = "#2113",
        superseded = "4-item body-image scale subset (items 1/2/6/9 only, 1-7 Likert), same sample as li_2024_fa",
        corrected  = paste("4-item Expressive Suppression subscale of the ERQ (Gross & John,",
                           "2003; 1-7 Likert; deposit ships the items labelled 1/2/6/9),",
                           "same sample as li_2024_fa"),
        ##Not an inference from the code name: the paper says it outright --
        ##"The Expressive Suppression Scale is one of the subscales of the
        ##Emotion Regulation Strategies Scale ... This subscale has four items
        ##(e.g., item 9, 'I don't express sadness and anger when I feel it')".
        ##Re-derived from the live table against the paper's Table 1: mean
        ##14.6603 vs published 14.66, SD 5.6147 vs 5.61, N 1,151 vs 1,151, alpha
        ##0.8336 on 4 items over a 1-7 range. The study's body-image measure is
        ##the separate 15-item Social Physique Anxiety block, already shipped as
        ##li_2024_spa -- so the superseded text pointed at a different scale in
        ##the same study. availability_audit_full.csv already had this right,
        ##which is how two IRW records came to disagree.
        why = "the paper names it the ERQ expressive-suppression subscale; mean/SD/N/alpha reproduce exactly"
    ),
    list(
        table      = "cdm_timss07",
        issue      = "#1898",
        superseded = "Subsample of TIMSS items from Australia with Q matrix",
        corrected  = paste("Subsample of TIMSS 2007 grade 4 mathematics items from Austria",
                           "(booklets 4 and 5) with Q matrix"),
        ##CDM's own docs for data.timss07.G4.lee: "a sample of 698 Austrian
        ##students ... booklets 4 and 5". The live table is 25 items over n=698,
        ##which is the 14 block-M04 plus 11 block-M05 items exactly. Not
        ##cosmetic: the booklets were the German translation, so "Australia"
        ##also implies the wrong administered language. cdm_timss11 already says
        ##Austria and needs nothing.
        why = "CDM documents the Austrian sample; 25 items over n=698 matches booklets 4+5"
    ),
    list(
        table      = "COACH_Chen_2022_CSQ",
        issue      = "#1925",
        superseded = "Client Satisfaction Questionnaire 8-item",
        corrected  = paste("Consultation Satisfaction Questionnaire short form (CSQ-9),",
                           "items 1-8, 5-point agree-disagree"),
        ##Larsen's CSQ-8 is a 4-point service-satisfaction scale. The live table
        ##is 8 items over 5 categories and the deposit's codebook gives
        ##doctor-consultation statements matching Baker's CSQ-9 items 1-8 word
        ##for word, item 9 not administered. The study's own codebook also
        ##mislabels the block, so the sheet is repeating an upstream error.
        why = "8 items x 5 categories; Larsen's CSQ-8 has no 5-point form"
    ),
    list(
        table      = "conner_2017_vitality",
        issue      = "#1929",
        superseded = "Subjective Vitality Scale (4 items, 0-100 continuous), baseline/follow-up, N=171.",
        corrected  = paste("SF-36 Vitality (energy/fatigue) subscale, 4 items scored 0-100",
                           "in steps of 20 (6 ordinal levels), baseline/follow-up, N=171.",
                           "The 'worn out' and 'tired' items are stored already reverse-scored."),
        ##The superseded text is internally inconsistent on its own terms: the
        ##SVS is a 6- or 7-item 1-7 Likert scale, so "4 items" cannot be it. The
        ##study's S1 Dataset labels these vital1-4 as SF-36 Vitality. metadata
        ##independently gives 4 items over 6 discrete levels, which is SF-36
        ##scoring (0/20/40/60/80/100) and also makes "0-100 continuous" wrong.
        ##wolf_2017_study1_vitality (6 items) is the corpus's genuine SVS.
        why = "4 items x 6 ordinal levels = SF-36 scoring; the SVS is 6-7 items on 1-7"
    ),
    list(
        table      = "cordova2019_clinical_edu_environment",
        issue      = "#1951",
        superseded = "Perception of clinical educational environment by physiotherapy interns (DREEM-based, Chile)",
        corrected  = paste("Perception of clinical educational environment by physiotherapy",
                           "interns (PHEEM, 40 items, Chile)"),
        ##Different instruments by different authors: DREEM is 50 items
        ##(undergraduate learning environment), PHEEM is 40 (postgraduate /
        ##clinical). The companion paper's Methods says PHEEM and reproduces the
        ##40 items; the live table is item_01..item_40. The corpus's real DREEM,
        ##agarwal_2023_dreem, has 50 -- so the mislabel made this look like a
        ##sibling of a table measuring something else.
        why = "40 items = PHEEM; the corpus's genuine DREEM (agarwal_2023_dreem) has 50"
    ),
    list(
        table      = "evpromisi_stone_2021_cdiag",
        issue      = "#1972",
        superseded = "PROMIS fatigue",
        corrected  = paste("Study's own 12-item chronic-diagnosis checklist (3 response levels).",
                           "Not a PROMIS instrument, despite the evpromisi_ prefix."),
        ##Corroborated independently of the codebook, which is the thing under
        ##suspicion: every PROMIS fatigue short form is scored on 5 points and
        ##this table has 3 response levels. Its four evpromisi_ siblings ARE
        ##PROMIS (anxiety 7 items, depression 8, pain intensity 6, global 10 over
        ##11 levels) and are correctly described, so this is one row not a
        ##family. Fixing it also fixes the bad `promis` collection membership,
        ##which comes from rule:cname:promis -- the construct name derived from
        ##this Description -- and so self-corrects on the next 10_collections.R.
        why = "3 response levels; every PROMIS fatigue short form is 5-point"
    ),
    list(
        table      = "opladen2025_fks",
        issue      = "#2334",
        superseded = "Body schema questionnaire FKS (17 items); German clinical sample BN/BDD/IAD N≈211; 0-5",
        corrected  = paste("Fragebogen körperdysmorpher Symptome (FKS; Buhlmann et al., 2009),",
                           "a German self-report screener for body dysmorphic disorder",
                           "(17 of 18 items; FKS_2 absent from the deposit); German clinical",
                           "sample BN/BDD/IAD N=217; 1-5"),
        ##The deposit's SPSS syntax (Data - Codes.pdf, osf.io/58xb9) heads the
        ##block "*recoding Questionnaire of bodydysmorphic symptoms (FKS)*" and
        ##scores mean_specific_BDD / mean_assoc_BDD from it; the item wording is
        ##appearance preoccupation, mirror checking and reassurance seeking. The
        ##"0-5" came from three corrupt 0 cells on one participant, removed by
        ##the same fix, which also takes N from 211 to 210. #2380 then restored
        ##seven participants a false duplicate-vpcode dedupe had dropped: N=217,
        ##which is the N the deposit's own mean_FKS reports.
        why = "the deposit's syntax names the block bodydysmorphic symptoms (FKS) and scores BDD subscales from it"
    ),
    list(
        table      = "opladen2025_edeq",
        issue      = "#2380",
        superseded = "Eating Disorder Examination Questionnaire (EDE-Q; 28 items); German clinical sample BN/BDD/IAD N≈211; 0-6 (items 13-18 are frequency counts 0-28+)",
        corrected  = paste("Eating Disorder Examination Questionnaire (EDE-Q; 28 items); German",
                           "clinical sample BN/BDD/IAD N=217; 1-7 as deposited (the deposit's",
                           "syntax recodes to the usual 0-6); items 13-18 are frequency counts 0-112"),
        ##The table ships the deposit's raw 1-7 on the 22 attitude items (every
        ##one has observed min 1, max 7); only the deposit's SPSS syntax recodes
        ##them to 0-6. The data is left as deposited and the Description says so.
        ##N: seven participants restored from a false duplicate-vpcode dedupe,
        ##and SGNXX's corrupt row (two garbage 0 counts) removed.
        why = "every attitude item is observed 1-7; 0-6 is the syntax's recode, not the table"
    ),
    list(
        table      = "opladen2025_wi",
        issue      = "#2380",
        superseded = "Body image scale WI (14 items, binary 1-2); German clinical sample BN/BDD/IAD N≈210",
        corrected  = paste("Whiteley Index (WI; 14 items, binary 1-2), a health-anxiety",
                           "(hypochondriasis) screener; German clinical sample BN/BDD/IAD N=217"),
        ##The deposit's SPSS syntax scores the WI's three subscales (bodily
        ##preoccupation, disease phobia, disease conviction); nothing in it is a
        ##body-image scale.
        why = "the deposit's syntax scores the Whiteley Index subscales from WI_1..WI_14"
    ),
    list(
        table      = "opladen2025_fkg",
        issue      = "#2380",
        superseded = "Body feelings questionnaire FKG (20 items); German clinical sample BN/BDD/IAD N≈210; 1-4",
        corrected  = paste("Health/illness-cognition items FKG (20 items, 1-4), probably the",
                           "Fragebogen zu Körper und Gesundheit (Hiller et al., 1997) -- the deposit",
                           "never names it; German clinical sample BN/BDD/IAD N=217"),
        ##The deposit neither names nor scores FKG. The wording (dysfunctional
        ##health cognitions) points to Hiller et al.'s FKG, so the name is hedged
        ##as an inference rather than asserted.
        why = "item wording is health cognitions, not body feelings; the deposit never names the scale"
    ),
    list(
        table      = "jeilani_2024_social_outcomes",
        issue      = "#2426",
        superseded = "Social outcomes scale (SO, 4 items, 1-5); Somali university students N=663",
        corrected  = paste("Perceived social support from a significant other: the MSPSS",
                           "Significant Other subscale (SO1-SO4 = MSPSS items 10, 5, 1, 2; 4 items,",
                           "1-5); Somali university students N=663"),
        ##The deposit's .sav labels all four SO items as MSPSS "special person"
        ##items, and the paper's social-support factor loads on SO1-SO4. The
        ##table name is kept because its item text is published under it.
        why = "the four .sav labels are the MSPSS Significant Other items"
    ),
    list(
        table      = "jeilani_2024_social_support",
        issue      = "#2426",
        superseded = "Social support scale (SS, 2 items, 1-5); Somali university students N=663",
        corrected  = paste("Perceived social support from friends: the MSPSS Friends subscale",
                           "(4 items, 1-5; the deposit exports two of them under SSF-prefixed codes,",
                           "SSF2 and SSF2_002); Somali university students N=663"),
        ##SS1, SS4, SSF2 and SSF2_002 are adjacent in the .xlsx and correlate
        ##0.56-0.69 with each other against 0.28-0.58 with the family and
        ##significant-other quartets. No item carries wording in the deposit.
        why = "the four friends-quartet columns, by file position and correlation"
    ),
    list(
        table      = "jeilani_2024_social_support_family",
        issue      = "#2426",
        superseded = "Social support from family scale (SSF, 4 items, 1-5); Somali university students N=663",
        corrected  = paste("Perceived social support from family: the MSPSS Family subscale",
                           "(SSF1, SSF2_001, SSF3, SSF4; 4 items, 1-5); Somali university students N=663"),
        ##SSF2 was a friends item and moved to jeilani_2024_social_support;
        ##SSF2_001, dropped before as an "aggregate", is the fourth family item.
        why = "family quartet by file position and correlation; SSF1's .sav label is MSPSS item 4"
    ),
    ##Not a correction of a wrong instrument: a cross-note appended to a sheet
    ##Description that is right as far as it goes (#3834). These two tables are
    ##sheet rows, so the note cannot live in dictionary_auto.csv the way it does
    ##for their twins dussel_2022_hads and dussel_2022_pcl, and the refresh
    ##would strip it from biblio.csv on every run. Same guard, same disarming.
    list(
        table      = "dussel_2022_hads14",
        issue      = "#3834",
        superseded = "14-item Hospital Anxiety and Depression Scale (HADS-14, 0-3 scale, anxiety and depression subscales combined), from a survey of N=780 French hospital workers during the first COVID-19 wave.",
        corrected  = paste("14-item Hospital Anxiety and Depression Scale (HADS-14, 0-3 scale, anxiety and depression subscales combined), from a survey of N=780 French hospital workers during the first COVID-19 wave.",
                           "Same 780 respondents and responses as dussel_2022_hads, which was built from",
                           "the Frontiers workbook (figshare 36142158); this table was built from",
                           "the PLOS ONE deposit (pone.0267032.s003). This version has work location",
                           "and a 6-level profession grouping; the twin has years in service, years",
                           "since diploma, depression history, hospital site and the 21-level",
                           "profession variable. Anyone pooling across tables should use only one of",
                           "each pair."),
        why = "kept as a version pair with dussel_2022_hads (Ben, 2026-12-18); same ids, 0 differing resp"
    ),
    list(
        table      = "dussel_2022_pcl17",
        issue      = "#3834",
        superseded = "17-item PTSD Checklist (PCL-17, 1-5 scale), from a survey of N=780 French hospital workers during the first COVID-19 wave.",
        corrected  = paste("17-item PTSD Checklist (PCL-17, 1-5 scale), from a survey of N=780 French hospital workers during the first COVID-19 wave.",
                           "Same 780 respondents and responses as dussel_2022_pcl, which was built from",
                           "the Frontiers workbook (figshare 36142158); this table was built from",
                           "the PLOS ONE deposit (pone.0267032.s003). This version has work location",
                           "and a 6-level profession grouping; the twin has years in service, years",
                           "since diploma, depression history, hospital site and the 21-level",
                           "profession variable. Anyone pooling across tables should use only one of",
                           "each pair."),
        why = "kept as a version pair with dussel_2022_pcl (Ben, 2026-12-18); same ids, 0 differing resp"
    )
)

##Whitespace-normalised comparison. The sheet stores stray double spaces and
##trailing blanks that carry no meaning, and an override should not miss because
##of one.
desc_norm <- function(x) {
    x <- trimws(as.character(ifelse(is.na(x), "", x)))
    gsub("[[:space:]]+", " ", x)
}

##Apply the corrections to biblio's Description, by exact match on `superseded`.
##
##Runs on EVERY row rather than only new ones, and must run AFTER
##refresh_biblio_from_dict() -- that is what re-asserts the sheet's value, so an
##override placed before it would be overwritten on every run.
apply_description_overrides <- function(biblio, label = "core",
                                        overrides = DESCRIPTION_OVERRIDES) {
    if (!length(overrides) || !"Description" %in% names(biblio)) return(biblio)
    applied <- character(0)
    stale   <- character(0)
    for (ov in overrides) {
        row <- which(dict_key(biblio$table) == dict_key(ov$table))
        if (!length(row)) next                    ##not in this source's biblio
        row <- row[1]
        if (identical(desc_norm(biblio$Description[row]), desc_norm(ov$superseded))) {
            biblio$Description[row] <- ov$corrected
            applied <- c(applied, ov$table)
        } else if (identical(desc_norm(biblio$Description[row]), desc_norm(ov$corrected))) {
            ##Already correct in the sheet: the human got there first. The entry
            ##has done its job and should be deleted, but this is not a problem.
            stale <- c(stale, paste0(ov$table, " (sheet now matches the correction)"))
        } else {
            stale <- c(stale, paste0(ov$table, " (", ov$issue, ": sheet says something else)"))
        }
    }
    message(label, ": applied ", length(applied), " of ", length(overrides),
            " Description override(s)")
    if (length(stale)) {
        warning(label, ": ", length(stale), " Description override(s) did not match and were ",
                "skipped -- delete the entry in DESCRIPTION_OVERRIDES if the sheet is now ",
                "right: ", paste(stale, collapse = "; "), call. = FALSE)
    }
    biblio
}

##---------------------------------------------------------------------------
##Second-source attribution (#1694).
##
##A table can be built from more than one deposit, and biblio carries exactly
##one licence and one reference. `project_kids_*` is the case that surfaced it:
##all 23 tables take every `resp` from the item-level deposit (CC BY 4.0,
##10.33009/ldbase.1620837890.bcf8), and take two covariates -- `treat` and
##`cov_project` -- from PK_FullData.csv in a SECOND LDbase deposit released
##under ODC-By (10.33009/ldbase.1620844399.85a0). See data/project_kids_items.R.
##
##Ruling (Ben, 2026-09-07): record both, change neither. ODC-By and CC BY 4.0
##are both attribution-only -- neither is share-alike, NC or ND -- so there is
##no licence conflict to resolve and `Derived_License` stays CC BY 4.0, which is
##what governs the response data. What was wrong is that the record named one
##source when the tables draw on two, so a reuser attributing from biblio alone
##would under-attribute.
##
##This fills `Custom_License_Terms`, which 02_biblio.R already carries for every
##row, rather than overriding anything: the cell is blank on all 23. It is kept
##separate from DESCRIPTION_OVERRIDES because it is not a correction -- nothing
##here supersedes a value a human wrote -- and so it needs no exact-match guard.
##A non-blank cell is left alone, on the same "a human cell wins" rule.
LICENSE_ATTRIBUTION <- list(
    list(
        tables = "^project_kids_",
        issue  = "#1694",
        terms  = paste(
            "Response data: Project KIDS Item level Data (LDbase,",
            "doi:10.33009/ldbase.1620837890.bcf8), CC BY 4.0.",
            "The `treat` and `cov_project` columns are derived from",
            "PK_FullData.csv in Project KIDS Total Scores data (LDbase,",
            "doi:10.33009/ldbase.1620844399.85a0), which is released under",
            "ODC-By 1.0 and must be attributed separately.")
    )
)

##Attach second-source attribution where a table has more than one deposit.
##Runs after apply_custom_license_terms(), which sets the column from the sheet.
apply_license_attribution <- function(biblio, label = "core",
                                      spec = LICENSE_ATTRIBUTION) {
    if (!length(spec)) return(biblio)
    if (!"Custom_License_Terms" %in% names(biblio)) {
        biblio$Custom_License_Terms <- NA_character_
    }
    n <- 0L
    for (s in spec) {
        hit <- grepl(s$tables, biblio$table) & dict_blank(biblio$Custom_License_Terms)
        hit[is.na(hit)] <- FALSE
        biblio$Custom_License_Terms[hit] <- s$terms
        n <- n + sum(hit)
    }
    message(label, ": attached second-source attribution to ", n, " row(s)")
    biblio
}

##---------------------------------------------------------------------------
##Licence of record for the OSF deposits that state none.
##
##115 published tables across 23 OSF projects carry a blank `Derived_License`.
##OSF makes setting a licence optional and defaults to none, so a blank here
##means the DEPOSIT is silent rather than that nobody checked -- confirmed
##directly for osf.io/3xvys, which the OSF API reports as `license: NONE SET`.
##
##RULING (Ben, 2026-09-07): these reached IRW under emailed permission from the
##depositors; record them as such. That is HIS ruling written down, not
##something this repo established -- no correspondence is cited or held here.
##The value belongs in the Data Dictionary sheet, and this is a stopgap so that
##users stop seeing a blank licence in the meantime.
##
##KEYED ON THE OSF PROJECT, not the 115 table names. A table added later from
##the same deposit arrived under the same permission, so it should inherit it;
##115 names would also go stale the moment one is renamed.
##
##BLANK-ONLY. A licence recorded in the sheet always wins, so this can never
##overwrite a real one. When a depositor later sets a licence, record it in
##dictionary_auto.csv and delete the project here.
##
##That happened first for osf.io/3xvys (parenting_anunciacao_2025_*, 6 tables),
##listed here until the depositor set CC BY 4.0 on 2026-09-08 (#2058).
##
##THE PREMISE IS "THE DEPOSIT IS SILENT", AND IT MUST BE CHECKED AGAINST THE OSF
##API, NOT ASSUMED. Eleven projects were listed here whose node-level licence
##field was set all along, so 61 rows published `Permission via Email` over an
##explicit CC BY / CC BY-SA / CC0 / MIT grant (#2302, all 245 OSF deposits in
##biblio queried 2026-09-19). Every one already carried the right value in the
##dictionary's `Original License`; only `Derived License` was blank, which is
##all it takes for this stopgap to fire. They now come from dictionary_auto.csv.
##
##The three NC deposits from the same sweep (4fdw9, t3a9r, g8dvj, 21 rows) were
##held here for a ruling and are now gone too. RULED BY BEN, 2026-09-20 on
###2302: mirror the deposit, `CC BY-NC 4.0`. The argument for keeping the
##interim value was that an emailed grant might be broader than the public NC
##terms -- but no email for any of the three is on file in licenseinfo/emails/,
##so the interim value asserted a permission nobody could produce, and the NC
##binds whoever downloads the IRW table rather than IRW (the
##bicb-j_ishiguro_2025 shape, #2002).
##
##Two more came off by running that checker: osf.io/c6rqy (christensen_2018_*,
##CC0) and osf.io/twgcu (schoen_2019_to_2022_mkt, CC BY 4.0) publish a licence
##and the sheet already records it, so the fill never fired on them -- stale
##entries rather than a defect, removed so the check can run clean.
##
##BEFORE ADDING AN ENTRY, run metadata/check_osf_permission_projects.py -- it
##asks the OSF API whether each listed project publishes a licence and exits
##non-zero if one does.
##
##69nwe (smpi_lorenzoluaces_2020_*, 4) and snmqt (mclaughlin_samuel_2025_*, 2)
##came off on 2026-10-28: both depositors answered the standard letter without
##countering, so the letter default governs and they are CC BY 4.0 in
##LICENSE_OVERRIDES. Leaving them here would have had this fill
##`Permission via Email` for the override to immediately replace.
##
##The list is 4 projects, 19 tables.
OSF_PERMISSION_PROJECTS <- c(
    "75crd",  # 15  parentalempathy_gonzalez_2021_*
    "kqxd5",  #  2  west_2021_aggnet_*
    "9cm75",  #  1  steinberg_2023_mentalizing_momentary
    "mbywd"   #  1  west_2022_psychnet_pclsv
)
OSF_PERMISSION_VALUE <- "Permission via Email"

apply_osf_permission <- function(biblio, label = "core",
                                 projects = OSF_PERMISSION_PROJECTS,
                                 value = OSF_PERMISSION_VALUE) {
    if (!length(projects) ||
        !all(c("URL__for_data_", "Derived_License") %in% names(biblio))) {
        return(biblio)
    }
    ##`\\b` would not anchor here: OSF ids are alphanumeric, so "qtqpb" could
    ##match a longer id starting with it. Require the id to end the path
    ##segment instead.
    pat <- paste0("osf\\.io/(", paste(projects, collapse = "|"), ")(/|$|[?#])")
    hit <- grepl(pat, biblio$URL__for_data_) & dict_blank(biblio$Derived_License)
    hit[is.na(hit)] <- FALSE
    biblio$Derived_License[hit] <- value
    message(label, ": set `", value, "` on ", sum(hit),
            " OSF row(s) that had no licence")
    biblio
}

##---------------------------------------------------------------------------
##`Permission via Email` where no permission was ever given (#3226, R-37).
##
##140 rows published the literal string `Permission via Email` in
##`Derived_License`. That is not a licence: a user who downloads the table
##receives no grant at all, and the string asserts a bespoke permission to IRW
##on top. For 113 of them the assertion is also untrue -- read the
##correspondence and all three national statistics agencies were answering a
##question about their PUBLISHED terms, not granting IRW anything.
##
##  INEGI (Mexico, 62: encig 2023 x28, ensu x34). No email exists or was
##  needed. INEGI publishes the Terminos de Libre Uso de la Informacion del
##  INEGI, which already permit reproduction, distribution, adaptation and
##  commercial use with attribution -- broader than the standard IRW letter
##  asks for.
##
##  DANE (Colombia, 34). Radicado 202610013472, 2026-02-27, signed F. Buitrago
##  Hoyos, answering Samuel Camacho's question of 2026-02-26 which named public,
##  free and reusable access: "Toda la informacion dispuesta en la pagina
##  oficial del Dane www.dane.gov.co es de uso publico y podra ser consultada y
##  utilizada." Note the verbs: consulted and used. The letter does not say
##  redistributed, so the terms below claim no more than it does.
##
##  INE Guatemala (17). Lcda. Maria Rossell, info@ine.gob.gt, 2026-02-10, with
##  Ben on CC: ENCASBA is "publica, gratuita y de libre reutilizacion, tal como
##  se indica en el sitio web", and "estos datos pueden utilizarse con fines de
##  analisis e investigacion academica". That last clause is reported here as
##  INE reported it rather than narrowed into an academic-only restriction
##  (Ben, 2026-10-28: "nothing wrong with telling others what they told us").
##
##The remaining 24 are the ordinary case the standard letter covers. Licensing.txt
##shows the grantor the CC BY 4.0 plan and invites a counter-offer, so silence is
##assent to CC BY 4.0 and the rows that DON'T convert are the ones needing a
##reason (Ben, 2026-10-28). Each of the three has a reply on file: Anunciacao
##2024-12-13 "You can modify the dataset with no problem"; Lorenzo-Luaces
##2026-02-11 "feel free to use any and all data we made available";
##McLaughlin 2025-06-25 "happy for the images from my project to be part of the
##IRW project ... supposed to be open use without restriction".
##
##NOT CONVERTED, and deliberately: sel_marca_2025_* (3) is still waiting on Luis
##(#1849), and the 13 mexico_2023_mobility_* rows are CEEY's EMOVI survey, a
##private foundation with its own terms -- a separate source, handled with the
##rest of R-36.
##
##KEYED ON THE SOURCE URL, not on 113 table names, for the reason
##apply_osf_permission() gives: a table added later from the same deposit
##arrived under the same terms, and a name list goes stale on the first rename.
##
##EXACT-MATCH AND SELF-DISARMING, the apply_description_overrides() shape: an
##entry fires only where the row still holds the value it was written against,
##and warns instead of firing when the sheet has moved on. The sheet is never
##written.
LICENSE_OVERRIDES <- list(
    list(
        url        = "inegi\\.org\\.mx/programas/encig/",
        issue      = "#3226",
        superseded = "Permission via Email",
        derived    = "Custom",
        terms      = paste(
            "Source: INEGI (Instituto Nacional de Estadistica y Geografia,",
            "Mexico), Encuesta Nacional de Calidad e Impacto Gubernamental",
            "(ENCIG) 2023. Released under the Terminos de Libre Uso de la",
            "Informacion del INEGI",
            "(https://www.inegi.org.mx/contenidos/inegi/doc/terminos_info.pdf),",
            "which permit reproduction, distribution, adaptation and commercial",
            "use with credit to INEGI. This IRW table reformats that information",
            "into the IRW data standard; the transformation is the IRW's, not",
            "INEGI's, and its publication here does not imply INEGI endorsement.",
            "Cite the source as \"Fuente: INEGI, ENCIG 2023\"."),
        why = "INEGI publishes free-use terms; no permission was sought or needed"
    ),
    list(
        url        = "inegi\\.org\\.mx/programas/ensu",
        issue      = "#3226",
        superseded = "Permission via Email",
        derived    = "Custom",
        terms      = paste(
            "Source: INEGI (Instituto Nacional de Estadistica y Geografia,",
            "Mexico), Encuesta Nacional de Seguridad Publica Urbana (ENSU).",
            "Released under the Terminos de Libre Uso de la Informacion del",
            "INEGI",
            "(https://www.inegi.org.mx/contenidos/inegi/doc/terminos_info.pdf),",
            "which permit reproduction, distribution, adaptation and commercial",
            "use with credit to INEGI. This IRW table reformats that information",
            "into the IRW data standard; the transformation is the IRW's, not",
            "INEGI's, and its publication here does not imply INEGI endorsement.",
            "Cite the source as \"Fuente: INEGI, ENSU\"."),
        why = "INEGI publishes free-use terms; no permission was sought or needed"
    ),
    list(
        url        = "microdatos\\.dane\\.gov\\.co/index\\.php/catalog/822",
        issue      = "#3226",
        superseded = "Permission via Email",
        derived    = "Custom",
        terms      = paste(
            "Source: DANE (Departamento Administrativo Nacional de Estadistica,",
            "Colombia), Encuesta de Cultura Politica 2023, anonymised microdata",
            "catalog 822 (https://microdatos.dane.gov.co/index.php/catalog/822).",
            "DANE confirmed in writing (radicado 202610013472, 27 February 2026,",
            "in reply to a question naming public, free and reusable access)",
            "that all information published on www.dane.gov.co is of public use",
            "and may be consulted and used. This IRW table reformats that",
            "information into the IRW data standard; cite DANE as the source of",
            "the original data."),
        why = "DANE's written reply confirms public use of everything it publishes"
    ),
    list(
        url        = "ine\\.gob\\.gt/encasba",
        issue      = "#3226",
        superseded = "Permission via Email",
        derived    = "Custom",
        terms      = paste(
            "Source: INE Guatemala (Instituto Nacional de Estadistica), Encuesta",
            "Nacional de Calidad de los Servicios Publicos Basicos (ENCASBA)",
            "2024 (https://www.ine.gob.gt/encasba-2/). INE confirmed in writing",
            "(10 February 2026) that ENCASBA is public, free of charge and",
            "freely reusable, and may be used for analysis and academic",
            "research. This IRW table reformats that information into the IRW",
            "data standard; cite INE Guatemala as the source of the original",
            "data."),
        why = "INE's written reply confirms ENCASBA is public and freely reusable"
    ),
    ##The letter default, Licensing.txt: the grantor was shown CC BY 4.0 and did
    ##not counter. Terms stay NULL -- CC BY 4.0 needs none.
    list(
        url        = "osf\\.io/(wkzan|9dps4)(/|$|[?#])",
        issue      = "#3226",
        superseded = "Permission via Email",
        derived    = "CC BY 4.0",
        terms      = NULL,
        why = "Anunciacao, 2024-12-13: 'You can modify the dataset with no problem'"
    ),
    list(
        url        = "osf\\.io/69nwe(/|$|[?#])",
        issue      = "#3226",
        ##Blank in the sheet, but biblio carries the value the retired OSF
        ##stopgap wrote there, and the refresh never blanks a biblio cell from
        ##an empty dictionary one -- so both spellings have to be accepted.
        superseded = c("Permission via Email", ""),
        derived    = "CC BY 4.0",
        terms      = NULL,
        why = "Lorenzo-Luaces, 2026-02-11: 'feel free to use any and all data we made available'"
    ),
    ##R-36, the terms half: 293 live `spain_*` rows publish the bare word
    ##`Custom` with no terms a user can reach. CIS states its conditions
    ##institution-wide at cis.es/es/condiciones-reutilizacion-datos-del-cis, so
    ##this is one string for 35 studies rather than 35 decisions -- the study
    ##itself is already named in `Reference`.
    ##
    ##`superseded` and `derived` are both `Custom`: this entry only ever fills
    ##the terms. A row that has moved to a real licence stops matching and is
    ##reported instead, as everywhere else here.
    list(
        url        = "cis\\.es/",
        issue      = "#3226",
        superseded = "Custom",
        derived    = "Custom",
        terms      = paste(
            "Source: Centro de Investigaciones Sociologicas (CIS), Spain",
            "(https://www.cis.es). CIS data are freely reusable under Ley",
            "37/2007, de 16 de noviembre, sobre reutilizacion de la informacion",
            "del sector publico, subject to CIS's general conditions for reuse:",
            "the sense of the information must not be distorted; the source must",
            "be cited, in the form \"Origen de los datos: Centro de",
            "Investigaciones Sociologicas\"; the date of last update must be",
            "given where the original document states one; it must not be",
            "indicated, implied or suggested that CIS participates in, sponsors",
            "or endorses the reuse; and metadata on the update date and the",
            "applicable reuse conditions must be preserved. This IRW table",
            "reformats the study's microdata into the IRW data standard; the",
            "transformation is the IRW's, not CIS's."),
        why = "CIS publishes institution-wide reuse conditions under Ley 37/2007"
    ),
    list(
        url        = "osf\\.io/snmqt(/|$|[?#])",
        issue      = "#3226",
        superseded = c("Permission via Email", ""),
        derived    = "CC BY 4.0",
        terms      = NULL,
        why = "McLaughlin, 2025-06-25: 'open use without restriction'"
    ),
    ##EAMMi2 (#3229, the review's "like cases diverge within one OSF deposit").
    ##19 tables come from osf.io/qtqpb and 18 of them publish `CC0 1.0`.
    ##`eammi_grahe_2018_marriage_timing` alone says `Permission via Email`,
    ##which is not a licence and is not what the deposit says: the OSF API
    ##reports node licence "CC0 1.0 Universal" for qtqpb (checked 2026-10-28).
    ##One wrong cell among 18 right ones, then, not a ruling. The 18 siblings
    ##disarm nothing -- they already hold `derived`, so they are neither
    ##changed nor reported stale.
    list(
        url        = "osf\\.io/qtqpb(/|$|[?#])",
        issue      = "#3229",
        superseded = "Permission via Email",
        derived    = "CC0 1.0",
        terms      = NULL,
        why = "OSF qtqpb declares CC0 1.0 Universal; 18 of the 19 rows say so"
    ),
    ##Data shipped inside a GPL R package, published under CC BY 4.0 (#3229).
    ##Ben, 2026-10-28: "sounds like the license applied to the package should
    ##apply". Two rows, and both are the package's OWN data rather than the
    ##output of its simulator:
    ##
    ##  `heller2013_probability` runs `data(probability)` from pks -- 504 real
    ##  respondents, Heller & Wickelmaier's own, in a GPL (>= 2) package. The
    ##  corpus already licences this exact deposit correctly one family away:
    ##  core's `pks_probability` reads `GPL-2.0, GPL-3.0` / `GPL-3.0`, which is
    ##  the convention for every one of the ~100 CRAN-sourced core rows, so the
    ##  pair below is a copy of our own settled treatment, not a new choice.
    ##
    ##  `dmirt_forsberg_2024` is D3mirt's `anes0809offwaves`; D3mirt is
    ##  GPL (>= 3) and the row already records `GPL-3.0` as the source licence,
    ##  so only the outbound cell was wrong.
    ##
    ##CC BY on GPL material is a relicensing claim IRW is not in a position to
    ##make, which is why these are a ruling and the dual-licensed Debian rows
    ##(`MIT (Expat) or GPL-2+` -> `MIT`, 33 of them) are not: choosing one of
    ##two offered licences is what a dual licence is for.
    list(
        url        = "cran\\.r-project\\.org/web/packages/pks(/|$)",
        issue      = "#3229",
        superseded = "CC BY 4.0",
        original   = "GPL-2.0, GPL-3.0",
        derived    = "GPL-3.0",
        terms      = NULL,
        why = "pks is GPL (>= 2) and `probability` is its shipped data, not a simulation"
    ),
    list(
        url        = "cran\\.r-project\\.org/web/packages/D3mirt/",
        issue      = "#3229",
        superseded = "CC BY 4.0",
        original   = "GPL-3.0",
        derived    = "GPL-3.0",
        terms      = NULL,
        why = "D3mirt is GPL (>= 3) and anes0809offwaves is its shipped data"
    ),
    ##CC0 at source, CC BY 4.0 outbound (#3229). Lawful -- CC0 waives
    ##attribution and permits relicensing a derivative -- but 2,144 rows mirror
    ##CC0 outbound and these 6 did not, so the corpus answered "may I use this
    ##without attributing anyone?" two ways for the same kind of material.
    ##Reshaping into the IRW standard adds no copyrightable authorship, so
    ##there is nothing of ours for an attribution clause to protect.
    list(
        url        = "osf\\.io/52qxl(/|$|[?#])",
        issue      = "#3229",
        superseded = "CC BY 4.0",
        derived    = "CC0 1.0",
        terms      = NULL,
        why = "iat_difference / iat_poverty: the deposit is CC0 1.0"
    ),
    list(
        url        = "doi:10\\.7910/DVN/(AD9RVY|A8ZWLF|SD7SVE)",
        issue      = "#3229",
        superseded = "CC BY 4.0",
        derived    = "CC0 1.0",
        terms      = NULL,
        why = "icar_sapa / number_pattern_game / sapa_personality: CC0 1.0 at Dataverse"
    ),
    list(
        url        = "openpsychologydata\\.metajnl\\.com/articles/10\\.5334/jopd\\.ab",
        issue      = "#3229",
        superseded = "CC BY 4.0",
        derived    = "CC0 1.0",
        terms      = NULL,
        why = "test_taking_patterns_over_time: the deposit is CC0 1.0"
    ),
    ##---------------------------------------------------------------------
    ##A ShareAlike the source never had (#3226, R-09).
    ##
    ##The review recorded these 14 rows as a restriction silently dropped on the
    ##way out: `personalitychange_kramer_2025_*` (7) going CC BY-SA 4.0 ->
    ##CC BY 4.0 and `transyouth_leshin_2026_*` (7) going CC BY-NC-SA 4.0 ->
    ##CC BY-NC 4.0, where 80 comparable rows kept their SA. Asking the deposits
    ##reverses it. The OSF API reports osf.io/zevcs as "CC-By Attribution 4.0
    ##International" and osf.io/t3a9r as "CC-BY Attribution-NonCommercial 4.0
    ##International" (checked 2026-10-28, and on 2026-10-26 before that).
    ##Neither carries ShareAlike, so the OUTBOUND licences were right all along
    ##and it is `Original_License` that invented the clause.
    ##
    ##That is why both entries leave `derived` at the value the rows already
    ##hold and correct `original` only -- the no-op guard takes `original` into
    ##account for exactly this shape, so the entry fires once and then disarms.
    ##
    ##Acceptance, measurable on the export: no row in the corpus records a
    ##ShareAlike source licence under a non-ShareAlike derived one. These 14 are
    ##all 14 of them.
    list(
        url        = "osf\\.io/zevcs(/|$|[?#])",
        issue      = "#3226",
        superseded = "CC BY 4.0",
        original   = "CC BY 4.0",
        derived    = "CC BY 4.0",
        terms      = NULL,
        why = "OSF zevcs declares CC BY 4.0, not CC BY-SA 4.0 (Kramer 2025)"
    ),
    list(
        url        = "osf\\.io/t3a9r(/|$|[?#])",
        issue      = "#3226",
        superseded = "CC BY-NC 4.0",
        original   = "CC BY-NC 4.0",
        derived    = "CC BY-NC 4.0",
        terms      = NULL,
        why = "OSF t3a9r declares CC BY-NC 4.0, not CC BY-NC-SA 4.0 (Leshin 2026)"
    ),
    ##---------------------------------------------------------------------
    ##The last 15 `Custom` rows with no terms (#3226, R-36) -- and they are not
    ##the missing-string problem the other 294 were.
    ##
    ##R-36 counted 309 `Custom` rows with an empty `Custom_License_Terms`, an
    ##uninterpretable licence. 294 were CIS and resolved to one terms string
    ##(#3267). These 15 are the remainder, and asking their sources turns the
    ##finding into a different one: NEITHER SOURCE DECLARES ANY LICENCE AT ALL.
    ##
    ##  friedman_2018_risks_* (2). The Dataverse API reports `license: null` for
    ##  doi:10.7910/DVN/ZSJA25 and a `termsOfUse` that is Dataverse's own
    ##  placeholder for a deposit that set none (checked 2026-10-28).
    ##
    ##  mexico_2023_mobility_* (13). CEEY publishes the ESRU-EMOVI databases for
    ##  open download from its own page and states no licence and no terms; the
    ##  only rights statement on the site is a copyright notice (checked
    ##  2026-10-28).
    ##
    ##So the terms below RECORD WHAT THE SOURCE SAYS, which for these two is
    ##that it says nothing. That is what R-36 asked for -- a `Custom` row a
    ##reader can interpret -- and it deliberately asserts no grant: both rows
    ##belong to R-38's class (an outbound licence over a source licence nobody
    ##recorded), and the answer there is an ask to the depositor, not a string.
    ##Deleting these entries when a licence or a permission arrives is the
    ##intended end state.
    list(
        url        = "doi:10\\.7910/DVN/ZSJA25",
        issue      = "#3226",
        superseded = "Custom",
        derived    = "Custom",
        terms      = paste(
            "Source: Friedman, Jeffrey (2018), Replication Data for:",
            "Priorities for Preventive Action: Explaining Americans' Divergent",
            "Reactions to 100 Public Risks, Harvard Dataverse,",
            "doi:10.7910/DVN/ZSJA25. The deposit declares NO licence. Its",
            "stated terms of use are Dataverse's own text for a deposit that",
            "set none -- \"This dataset is made available with limited",
            "information on how it can be used. You may wish to communicate",
            "with the Contact(s) specified before use.\" -- and the AJPS",
            "Dataverse adds that the journal and the Odum Institute are not",
            "responsible for the use of the data. IRW records this rather than",
            "naming a licence: nothing here grants redistribution, so contact",
            "the depositor before relying on it. Checked against the Dataverse",
            "API on 2026-10-28."),
        why = "R-36: the deposit's own terms are that it declares none"
    ),
    list(
        url        = "ceey\\.org\\.mx/contenido/que-hacemos/emovi",
        issue      = "#3226",
        superseded = "Custom",
        derived    = "Custom",
        terms      = paste(
            "Source: CEEY (Centro de Estudios Espinosa Yglesias), Encuesta ESRU",
            "de Movilidad Social en Mexico (ESRU-EMOVI) 2023, published at",
            "https://ceey.org.mx/contenido/que-hacemos/emovi/. CEEY offers the",
            "EMOVI databases for open download from that page and declares no",
            "licence and no terms of use; the only rights statement on the site",
            "is a copyright notice. IRW records that position rather than",
            "naming a licence: nothing there grants redistribution, so contact",
            "CEEY before relying on it. Checked on 2026-10-28."),
        why = "R-36: CEEY publishes EMOVI openly and declares no terms"
    ),

    ## #3316 (2026-11-02): rows that published `Permission via Email` as the
    ## OUTBOUND licence, which no reuser can act on. Ten rest on a CC BY 4.0 OSF
    ## node, read from the API; nine on a reply to the standard letter, read
    ## from the mail itself. NOT converted, deliberately: the 15
    ## parentalempathy_gonzalez_2021_* rows (osf.io/75crd declares no licence
    ## and no grant is on file, so the recorded CC BY 4.0 source is unverified),
    ## imps2025_hf (workshop data from the Obradovic lab; its terms are not the
    ## standard letter's) and sel_marca_2025_* (still waiting on Luis, #1849).
    list(
        url        = "osf\\.io/rjbx2",
        issue      = "#3316",
        superseded = "Permission via Email",
        derived    = "CC BY 4.0",
        why        = "OSF node rjbx2 is CC BY 4.0 (API, 2026-11-02); the source licence already said so, so no permission was needed and the outbound licence mirrors the deposit"
    ),
    list(
        url        = "osf\\.io/3w6ap",
        issue      = "#3316",
        superseded = "Permission via Email",
        derived    = "CC BY 4.0",
        original   = "CC BY 4.0",
        why        = "OSF node 3w6ap is CC BY 4.0 (API, 2026-11-02); the source cell was blank"
    ),
    list(
        url        = "osf\\.io/6nm2s",
        issue      = "#3316",
        superseded = "Permission via Email",
        derived    = "CC BY 4.0",
        original   = "CC BY 4.0",
        why        = "OSF node 6nm2s is CC BY 4.0 (API, 2026-11-02); the source cell was blank"
    ),
    list(
        url        = "osf\\.io/3cgbt",
        issue      = "#3316",
        superseded = "Permission via Email, CC BY 4.0",
        derived    = "CC BY 4.0",
        why        = "Jovanovic replied 2026-05-27 to the standard letter (which states the CC BY 4.0 plan and invites a counter): 'Please feel free to modify the data in accordance with your needs.' No counter, so CC BY 4.0; the cell held two answers"
    ),
    list(
        url        = "osf\\.io/kqxd5",
        issue      = "#3316",
        superseded = "Permission via Email",
        derived    = "CC BY 4.0",
        original   = "Permission via Email",
        why        = "West replied 2026-02-04 to the standard letter, naming osf.io/kqxd5: 'welcome to use my data so long as it is properly cited'. The node declares no licence, so the source right is the email"
    ),
    list(
        url        = "osf\\.io/mbywd",
        issue      = "#3316",
        superseded = "Permission via Email",
        derived    = "CC BY 4.0",
        original   = "Permission via Email",
        why        = "West's 2026-02-04 reply also names osf.io/mbywd, with the same terms. The node declares no licence, so the source right is the email"
    ),
    ## #3316 part 2 (R-38): the outbound CC BY 4.0 was right; the SOURCE cell
    ## said Missing (NA), so a reader could not see what licensed it. Open
    ## Psychometrics' site states no licence; Eric Jorgenson replied "Yes, that
    ## is fine" on 2023-08-25 to a letter stating the CC BY 4.0 plan
    ## (licenseinfo/emails/Gmail - Request to modify and reshare data.pdf).
    list(
        url        = "openpsychometrics\\.org",
        issue      = "#3316",
        superseded = "CC BY 4.0",
        derived    = "CC BY 4.0",
        original   = "Permission via Email",
        why        = "Jorgenson (openpsychometrics.org), 2023-08-25: 'Yes, that is fine', replying to a letter that states the CC BY 4.0 plan"
    ),
    list(
        url        = "osf\\.io/k2453",
        issue      = "#3316",
        superseded = "CC BY 4.0",
        derived    = "CC BY 4.0",
        original   = "Permission via Email",
        why        = "Siwiak, 2024-09-29, replying to the standard letter: 'you are, of course, welcome to take them, transform them, and add them to your database' (licenseinfo/emails, SSUB thread)"
    ),
    list(
        url        = "osf\\.io/psgk8",
        issue      = "#3316",
        superseded = "CC BY 4.0",
        derived    = "CC BY 4.0",
        original   = "Permission via Email",
        why        = "Sonmez, 2024-09-17, replying to the standard letter: 'I grant the permission; please proceed.' (licenseinfo/emails, Aspiration Index thread)"
    ),
    list(
        url        = "github\\.com/ashleyaedwards/SpellingToPronunciationTransparencyRatings",
        issue      = "#3316",
        superseded = "CC BY 4.0",
        derived    = "CC BY 4.0",
        original   = "Permission via Email",
        why        = "Edwards, 2024-09-17, replying to the standard letter: 'You are welcome to include my data in your IRW.' (licenseinfo/emails/spelling2pronounce_edwards2023.Rdata.pdf)"
    ),
    ## #3316 part 2 (R-38), INEP (Brazil): 52 ENEM + 56 ENCCEJA rows published
    ## CC BY 4.0 over a source cell of Missing (NA). INEP's microdata pages sit
    ## on gov.br, whose footer places the site's content under CC BY-ND 3.0, and
    ## INEP grants nothing broader. Ruled 2026-11-05 (Ben, with Mateus): IRW's
    ## tables are INEP's data reformatted to long, not changed, so they may be
    ## hosted -- but on that same reading they carry INEP's terms, and an
    ## outbound CC BY 4.0 would offer reusers adaptation rights INEP never gave.
    ## Both cells therefore say CC BY-ND 3.0.
    list(
        url        = "gov\\.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/enem",
        issue      = "#3316",
        superseded = "CC BY 4.0",
        derived    = "CC BY-ND 3.0",
        original   = "CC BY-ND 3.0",
        why        = "ENEM microdata, INEP via gov.br: site content is CC BY-ND 3.0 (gov.br footer); ruled 2026-11-05 that IRW's long-format tables are the same data and carry INEP's terms"
    ),
    list(
        url        = "download\\.inep\\.gov\\.br/microdados/microdados_encceja_",
        issue      = "#3316",
        superseded = "CC BY 4.0",
        derived    = "CC BY-ND 3.0",
        original   = "CC BY-ND 3.0",
        why        = "ENCCEJA microdata, INEP, published from gov.br/inep: site content is CC BY-ND 3.0 (gov.br footer); ruled 2026-11-05 that IRW's long-format tables are the same data and carry INEP's terms"
    ),
    ## #3316 part 2 (R-38), the per-deposit read of 2026-11-15. Each of these
    ## published CC BY 4.0 over a source cell of Missing (NA) or NA; the deposit
    ## itself turns out to say CC BY 4.0, so only the source cell changes. The
    ## six hexaco_ashton_2014_* rows are not here: their data URL was wrong
    ## (see DATA_URL_OVERRIDES) and the openpsychometrics entry above covers
    ## them once it is right.
    list(
        url        = "github\\.com/IanEisenberg/Self_Regulation_Ontology",
        issue      = "#3316",
        superseded = "CC BY 4.0",
        derived    = "CC BY 4.0",
        original   = "CC BY 4.0",
        why        = "Self_Regulation_Ontology README, 'License' section: 'The data in this repository are made available under ... CC-BY 4.0' (added by Eisenberg 2026-07-18; read 2026-11-15)"
    ),
    list(
        url        = "figshare\\.com/articles/dataset/31837640",
        issue      = "#3316",
        superseded = "CC BY 4.0",
        derived    = "CC BY 4.0",
        original   = "CC BY 4.0",
        why        = "figshare 31837640 (PLOS ONE supplement, pone.0345759.s002) is CC BY 4.0 (figshare API, 2026-11-15)"
    ),
    list(
        url        = "plos\\.figshare\\.com/articles/dataset/31091356",
        issue      = "#3316",
        superseded = "CC BY 4.0",
        derived    = "CC BY 4.0",
        original   = "CC BY 4.0",
        why        = "figshare 31091356 (PLOS ONE supplement, pone.0340806.s001) is CC BY 4.0 (figshare API, 2026-11-15)"
    ),
    list(
        url        = "su\\.figshare\\.com/articles/dataset/Data_and_code_for_-_Personality_and_Team_Identifi",
        issue      = "#3316",
        superseded = "CC BY 4.0",
        derived    = "CC BY 4.0",
        original   = "CC BY 4.0",
        why        = "Stockholm University figshare 14980251 is CC BY 4.0 (figshare API, 2026-11-15)"
    ),
    list(
        url        = "peerj\\.com/articles/18709",
        issue      = "#3316",
        superseded = "CC BY 4.0",
        derived    = "CC BY 4.0",
        original   = "CC BY 4.0",
        why        = "PeerJ 10.7717/peerj.18709 is published CC BY 4.0 (Crossref licence), which covers its supplementary data"
    ),
    ## joreskog_moustaki_2001: Ben rebuilt the response patterns from the
    ## frequency table (Table 3) of the paper, which is a subscription article
    ## with no licence. Both cells said Missing (NA). The paper's empirical
    ## example appears to be the USA sample of the Political Action Survey
    ## (unconfirmed; full text not reachable here). Ruled 2026-11-15 (Ben): keep
    ## it -- the table is not sensitive -- and publish it as what it is, a
    ## transcription of a published table, with the paper to cite.
    list(
        url        = "researchgate\\.net/profile/Ir-Moustaki/publication/255572793",
        issue      = "#3316",
        superseded = "Missing (NA)",
        derived    = "Custom",
        original   = "Transcribed from a published table (no data licence)",
        terms      = paste(
            "Response patterns and their frequencies transcribed from Table 3 of",
            "Joreskog, K. G., & Moustaki, I. (2001). Factor analysis of ordinal",
            "variables: A comparison of three approaches. Multivariate Behavioral",
            "Research, 36(3), 347-387 (https://doi.org/10.1207/S15327906347-387).",
            "The article carries no open licence and IRW holds no grant; the table",
            "is published here as factual data reconstructed from it. Cite the",
            "article."),
        why        = "Ben, 2026-11-15: keep; the rebuilt table is not sensitive"
    )
)

##---------------------------------------------------------------------------
##Data URLs the sheet has wrong (#3316, 2026-11-15).
##
##Same shape and guard as DESCRIPTION_OVERRIDES: keyed on the table, fires only
##where the sheet still holds `superseded` exactly, and disarms itself the
##moment someone corrects the sheet by hand. The sheet is never written.
##
##MUST run before apply_license_overrides(), which is keyed on the data URL:
##hexaco_ashton_2014_* picks up the openpsychometrics entry only once its URL
##names openpsychometrics.
DATA_URL_OVERRIDES <- list(
    list(
        tables     = paste0("hexaco_ashton_2014_", c("a", "c", "e", "h", "o", "x")),
        issue      = "#3316",
        superseded = "https://ipip.ori.org/newhexaco_pi_key.htm",
        corrected  = "http://openpsychometrics.org/_rawdata/",
        why        = "data/hexaco_ashton_2014.r reads the Open Psychometrics HEXACO raw data; the IPIP page is the scoring key, not the data"
    ),
    list(
        tables     = c("MEFSIRODGAS_Nileksela_2023_freq", "MEFSIRODGAS_Nileksela_2023_severity"),
        issue      = "#3316",
        superseded = "https://osf.io/khwzy/?view_only=",
        corrected  = "https://osf.io/khwzy/",
        why        = "the project is public (OSF API, 2026-11-15); the empty view_only link is a leftover"
    )
)

apply_data_url_overrides <- function(biblio, label = "core",
                                     overrides = DATA_URL_OVERRIDES) {
    if (!length(overrides) || !all(c("table", "URL__for_data_") %in% names(biblio))) {
        return(biblio)
    }
    url_norm <- function(x) trimws(as.character(x))
    applied <- character(0)
    stale   <- character(0)
    for (ov in overrides) {
        rows <- which(dict_key(biblio$table) %in% dict_key(ov$tables))
        for (row in rows) {
            have <- url_norm(biblio$URL__for_data_[row])
            if (identical(have, url_norm(ov$superseded))) {
                biblio$URL__for_data_[row] <- ov$corrected
                applied <- c(applied, biblio$table[row])
            } else if (!identical(have, url_norm(ov$corrected))) {
                stale <- c(stale, paste0(biblio$table[row], " (", ov$issue,
                                         ": sheet says something else)"))
            }
        }
    }
    message(label, ": corrected the data URL on ", length(applied), " row(s)")
    if (length(stale)) {
        warning(label, ": ", length(stale), " data-URL override(s) did not match and were ",
                "skipped -- delete the entry in DATA_URL_OVERRIDES if the sheet is now ",
                "right: ", paste(stale, collapse = "; "), call. = FALSE)
    }
    biblio
}

apply_license_overrides <- function(biblio, label = "core",
                                    overrides = LICENSE_OVERRIDES,
                                    log.file = NULL) {
    empty_log <- data.frame(table = character(0), url = character(0),
                            from = character(0), to = character(0),
                            issue = character(0), stringsAsFactors = FALSE)
    if (!length(overrides) ||
        !all(c("URL__for_data_", "Derived_License") %in% names(biblio))) {
        if (!is.null(log.file)) readr::write_csv(empty_log, log.file)
        return(list(biblio = biblio, log = empty_log))
    }
    if (!"Custom_License_Terms" %in% names(biblio)) {
        biblio$Custom_License_Terms <- NA_character_
    }

    ##Same normalisation biblio_norm() uses: spelling and case are not
    ##relicensing, and a blank is a blank however it is spelled.
    lic <- tolower(gsub("\\s+", " ", trimws(as.character(biblio$Derived_License))))
    lic[is.na(lic)] <- ""
    log <- empty_log
    stale <- character(0)

    for (ov in overrides) {
        on_url <- grepl(ov$url, biblio$URL__for_data_)
        on_url[is.na(on_url)] <- FALSE
        if (!any(on_url)) next                   ##not in this source's biblio
        want <- tolower(gsub("\\s+", " ", trimws(ov$superseded)))
        hit  <- on_url & lic %in% want
        ##An entry whose `superseded` and `derived` are the same value -- one
        ##that only fills terms -- would otherwise match its own output and
        ##re-log it on every run. Drop the rows where nothing would change, so
        ##a second pass is a true no-op and the log counts real changes only.
        same_terms <- if (is.null(ov$terms)) {
            rep(TRUE, nrow(biblio))
        } else {
            !is.na(biblio$Custom_License_Terms) &
                biblio$Custom_License_Terms == ov$terms
        }
        ##`original` is the same idea for the SOURCE licence cell, which is
        ##published too (02_biblio.R writes it into biblio.csv). It takes part
        ##in the no-op guard for the same reason `terms` does: an entry that
        ##only corrects the source cell would otherwise never fire, because its
        ##`derived` already matches.
        same_original <- if (is.null(ov$original) ||
                             !"Original_License" %in% names(biblio)) {
            rep(TRUE, nrow(biblio))
        } else {
            !is.na(biblio$Original_License) &
                biblio$Original_License == ov$original
        }
        hit <- hit & !(lic == tolower(ov$derived) & same_terms & same_original)
        ##A row on the same deposit holding something else: the sheet has moved
        ##on, or a second licence crept in. Report it rather than overwrite it.
        other <- on_url & !(lic %in% want) & lic != tolower(ov$derived)
        if (any(other)) {
            stale <- c(stale, paste0(ov$issue, " ", ov$url, ": ", sum(other),
                                     " row(s) say ",
                                     paste(unique(biblio$Derived_License[other]),
                                           collapse = "/")))
        }
        if (!any(hit)) next
        log <- rbind(log, data.frame(
            table = biblio$table[hit],
            url   = ov$url,
            from  = ifelse(nzchar(biblio$Derived_License[hit]) &
                               !is.na(biblio$Derived_License[hit]),
                           biblio$Derived_License[hit], "(blank)"),
            to    = ov$derived,
            issue = ov$issue,
            stringsAsFactors = FALSE))
        biblio$Derived_License[hit] <- ov$derived
        if (!is.null(ov$terms)) biblio$Custom_License_Terms[hit] <- ov$terms
        if (!is.null(ov$original) && "Original_License" %in% names(biblio)) {
            biblio$Original_License[hit] <- ov$original
        }
        lic[hit] <- tolower(ov$derived)
    }

    log <- log[order(log$table), , drop = FALSE]
    message(label, ": re-licensed ", nrow(log), " row(s) from ",
            length(overrides), " override(s)")
    if (length(stale)) {
        warning(label, ": ", length(stale), " licence override(s) matched rows ",
                "holding a different value -- delete the entry in ",
                "LICENSE_OVERRIDES if the sheet is now right: ",
                paste(stale, collapse = "; "), call. = FALSE)
    }
    if (!is.null(log.file)) {
        readr::write_csv(log, log.file)
        message("  wrote ", nrow(log), " licence override row(s) to ", log.file)
    }
    list(biblio = biblio, log = log)
}

##---------------------------------------------------------------------------
##One licence, spelled two ways (#3229, R-35's "silently excluded by both
##packages' exact-match filters").
##
##`irw_filter(license=)` in R, `filter(license=)` in Python and the MCP
##`rights` object all match `Derived_License` EXACTLY. A table whose cell
##reads `CC0 1.0 (repository LICENSE file)` is therefore invisible to
##`license = "CC0 1.0"` while being, in fact, CC0 1.0 -- the parenthetical
##records how the licence was determined, which belongs in the dictionary's
##notes (where it already is) and not in the value a client filters on. Same
##for `MIT License` beside 42 rows that say `MIT`, and `CC0` beside 2,144
##that say `CC0 1.0`.
##
##WHAT THIS DOES NOT DO. It maps a spelling to the spelling the rest of the
##corpus already uses for THE SAME licence. It does not supply a version
##nobody recorded: `CC BY`, `CC-BY (unspecified)` and `CC BY-NC-ND` are left
##exactly as they are, because "which CC BY?" is a question about the source,
##and answering it here would invent a fact. Those are logged as leads by
##check_license_vocabulary() below instead.
##
##Runs over both licence columns and every family, after the overrides: an
##override's `derived` is written in canonical form already, so order only
##matters in that a superseded value is matched before it is renamed.
LICENSE_SPELLINGS <- c(
    "CC0 1.0 (repository LICENSE file)" = "CC0 1.0",
    "CC0"                              = "CC0 1.0",
    "MIT License"                      = "MIT")

canonicalise_license_spelling <- function(biblio, label = "core",
                                          spellings = LICENSE_SPELLINGS,
                                          columns = c("Derived_License",
                                                      "Original_License")) {
    columns <- intersect(columns, names(biblio))
    if (!length(columns) || !length(spellings)) return(biblio)
    ##Case and internal spacing are not a different licence, so match on the
    ##same normalisation the overrides use. The REPLACEMENT is the canonical
    ##spelling, not the row's own.
    key <- function(v) tolower(gsub("\\s+", " ", trimws(as.character(v))))
    want <- setNames(as.character(spellings), key(names(spellings)))
    n <- 0L
    for (col in columns) {
        k <- key(biblio[[col]])
        hit <- !is.na(k) & k %in% names(want)
        if (!any(hit)) next
        biblio[[col]][hit] <- unname(want[k[hit]])
        n <- n + sum(hit)
    }
    message(label, ": canonicalised ", n, " licence spelling(s) over ",
            length(columns), " column(s)")
    biblio
}

##The leads the map deliberately does not touch: a published licence value
##that no other row in the corpus agrees with, or that names no version where
##a versioned sibling exists. Reported, never changed -- each one is a
##question for the source deposit.
LICENSE_UNVERSIONED <- c("CC BY", "CC-BY (unspecified)", "CC BY-NC-ND",
                         "CC BY-SA", "CC BY-NC")

check_license_vocabulary <- function(biblio, label = "core",
                                     unversioned = LICENSE_UNVERSIONED) {
    if (!"Derived_License" %in% names(biblio)) return(invisible(NULL))
    v <- trimws(as.character(biblio$Derived_License))
    hit <- !is.na(v) & v %in% unversioned
    if (any(hit)) {
        message(label, ": ", sum(hit), " row(s) publish a licence with no ",
                "version (", paste(sort(unique(v[hit])), collapse = ", "),
                ") -- a filter for the versioned name will not find them")
    }
    invisible(sort(unique(v[hit])))
}

##---------------------------------------------------------------------------
##Material IRW generated: there is no upstream licence to record (#3229).
##
##THE RULE, and where it comes from. Rochelle Lundy (Stanford), 2026-03-16,
##answering Ben's question about simulated and synthetic data in the IRW: "the
##original license doesn't need to carry over to the newly generated synthetic
##data because you aren't reproducing and resharing the original licensed
##work." She named two cautions, and NEITHER reaches these 14 rows:
##
##  (a) a ShareAlike/copyleft input, because SA binds an "adaptation" and
##      whether synthetic data is an adaptation is unsettled. The inputs here
##      are GPL *programs*, not SA-licensed data, and the GPL does not cover a
##      program's output (GPLv3 s0: output is covered only if it is itself a
##      covered work). Each script's own header says what it is: "IRW's own
##      seeded draw from aberrance::sim", "from LNIRT::simLNIRT", and so on.
##  (b) synthetic data nearly identical to the input. There is no input
##      dataset. Every one of the 14 takes parameters and a seed; not one
##      reads a row of anyone's data.
##
##She also notes that every CC licence but CC0 bites only so far as the
##content is copyright-protected, and machine-generated output is protected
##only to the extent of human creative contribution -- which is a second
##reason `CC0 1.0` is the honest outbound value here rather than CC BY 4.0.
##
##WHAT WAS WRONG. The 14 were one case recorded two ways. Seven ran a CRAN
##package's simulator and claimed `Original_License = CC0 1.0` where the
##package is in fact GPL -- an invented upstream licence, and the exact thing
##the review warned about. Seven generate outright and said `NA` -- honest but
##silent. Outbound split `CC BY 4.0` (5) and `CC0 1.0` (2) with nothing
##distinguishing them.
##
##THE LINE THIS DRAWS, which is the durable part: data DISTRIBUTED by a
##source carries that source's licence, whether it is real (`pks`'s
##`probability`, GPL, #3229) or simulated by the source and shipped
##(`dtmr_sim`, dcmdata, MIT -- correct as it stands and deliberately not in
##the list below). Data GENERATED HERE by running code carries none.
GENERATED_LICENSE_ORIGINAL <- "Generated (no upstream data licence)"
GENERATED_LICENSE_DERIVED <- "CC0 1.0"
##The value each row held when this was ruled. A row holding anything else is
##reported and left alone -- the apply_license_overrides() discipline: an
##entry that has outlived the state it was written against should say so
##rather than overwrite whatever replaced it.
GENERATED_TABLES <- c(
    ##our script runs a CRAN package's simulator
    "aberrance_pk_sim", "aberrance_speeded_sim", "hmcdm_learning_sim",
    "hrm_rater_sim", "ising_network_sim", "lnirt_sim", "raschmix_rost2_sim",
    ##our script generates it outright
    "estcrm", "mirt_ggum", "mirt_mixed", "mirt_nonlin", "mudfoldsim",
    "nbashots_sim", "tirt_sim_trt")
GENERATED_SUPERSEDED <- c("CC0 1.0", "CC BY 4.0")

apply_generated_license <- function(biblio, label = "core",
                                    tables = GENERATED_TABLES,
                                    superseded = GENERATED_SUPERSEDED,
                                    original = GENERATED_LICENSE_ORIGINAL,
                                    derived = GENERATED_LICENSE_DERIVED) {
    if (!length(tables) || !"table" %in% names(biblio) ||
        !"Derived_License" %in% names(biblio)) {
        return(biblio)
    }
    named <- biblio$table %in% tables
    if (!any(named)) return(biblio)                ##not in this family's biblio
    lic <- trimws(as.character(biblio$Derived_License))
    lic[is.na(lic)] <- ""
    moved <- named & !(lic %in% c(superseded, derived))
    if (any(moved)) {
        warning(label, ": ", sum(moved), " generated table(s) now publish ",
                paste(unique(lic[moved]), collapse = "/"),
                " -- someone has ruled since #3229; remove them from ",
                "GENERATED_TABLES: ",
                paste(biblio$table[moved], collapse = ", "), call. = FALSE)
    }
    hit <- named & lic %in% superseded
    ##`original` is half the point, so a row whose outbound licence is already
    ##CC0 1.0 still needs the source cell written -- hence no no-op guard on
    ##`derived` alone.
    if ("Original_License" %in% names(biblio)) {
        same <- !is.na(biblio$Original_License) &
            biblio$Original_License == original
        hit <- hit & !(lic == derived & same)
    } else {
        hit <- hit & lic != derived
    }
    if (!any(hit)) return(biblio)
    message(label, ": ", sum(hit), " generated table(s) recorded as ",
            "generated material, published ", derived)
    if ("Original_License" %in% names(biblio)) {
        biblio$Original_License[hit] <- original
    }
    biblio$Derived_License[hit] <- derived
    biblio
}

##---------------------------------------------------------------------------
##Derived_License from Original_License, where the sheet records the source
##licence and nobody has said what IRW redistributes under (#2040).
##
##THE PROBLEM. `Derived_License` is the only licence column that reaches
##biblio.csv and the Redivis `biblio` table (#2032), and the site emits no
##landing page for a table whose `Derived_License` is blank
##(irw_site/landing/page_rules.R:10-12, queued as #2266). Measured against the
##live sheet 2026-09-20: 117 rows marked `Public Reshare? = Public` have a blank
##`Derived License` and 111 of them record an `Original License`. The information
##exists; it just never reaches the column every client reads, so
##`irw_explore()`, `irw_filter(license=)` and the MCP `rights` object all report
##silence for data IRW is actively redistributing.
##
##WHY HERE AND NOT IN THE SHEET. 117 hand-edited cells is not the fix; per #1690
##the sheet is the human entry surface, not a deployment target. This is the same
##export-time shape as apply_data_doi(), apply_osf_permission() and
##apply_description_overrides(): the sheet is never written, and a human value
##always wins the cell it occupies.
##
##THE MAPPING IS NOT A JUDGEMENT CALL, AND IS DELIBERATELY NARROW.
##datastandard.md:17-33 is the authority. Only licences that permit
##redistribution and carry forward unchanged are derived. Everything that would
##require deciding what a depositor actually granted is left blank on purpose, so
##it stays visible as a question:
##
##  * NC -- ben-domingue's call only, never automatic. Where he approves, the
##    restriction propagates rather than disappears, so the value that belongs
##    here is a decision, not a copy.
##  * ND and unlicensed -- hard stops with no judgement call. Reshaping to long
##    format is a modification, which neither permits.
##  * `Custom` and `Permission via Email` -- the derived terms are a reading of
##    a specific grant. Note that `Permission via Email` in this column is
##    sometimes the OSF_PERMISSION_PROJECTS stopgap rather than evidence of an
##    email at all (#2302), which is exactly why it cannot be copied forward.
##
##`CC-BY (unspecified)` is the one entry that asserts something the source did
##not: it names no version. Reading it as 4.0 was ruled by ben-domingue
##2026-09-20 (3 rows), and it is logged as `assumed` rather than `derived` so the
##assumption stays auditable instead of blending into the mechanical set.
##
##ORDERING. This runs AFTER apply_osf_permission(). That list is a checked
##assertion about deposits that publish no licence, with its own verification
##script, and #2302 corrected it nine days ago; running first would silently
##pre-empt a live decision. Filling only what is still blank afterwards is the
##smaller and reversible choice.
DERIVED_LICENSE_MECHANICAL <- c(
    ##Explicitly open per datastandard.md:17.
    "cc0 1.0"        = "CC0 1.0",
    "cc by 4.0"      = "CC BY 4.0",
    "cc by-sa 4.0"   = "CC BY-SA 4.0",
    ##Open code/data licences. Not named in datastandard.md, which is about
    ##dataset intake, but all five already appear as published Derived_License
    ##values in biblio.csv (GPL-3.0 on 92 rows, ODbL 1.0 on 23, GPL-2.0 on 18,
    ##ODC-By on 6, MIT on 3), so deriving them asserts nothing new about the
    ##corpus. Ruled by ben-domingue 2026-09-20.
    "mit"            = "MIT",
    "gpl-2.0"        = "GPL-2.0",
    "gpl-3.0"        = "GPL-3.0",
    "lgpl-3.0"       = "LGPL-3.0",
    "odbl 1.0"       = "ODbL 1.0",
    "odc-by"         = "ODC-By"
)

##Kept separate from the mechanical table so the log can say which rows rest on
##an assumed version. See the note above.
DERIVED_LICENSE_ASSUMED <- c("cc-by (unspecified)" = "CC BY 4.0")

apply_derived_license <- function(biblio, label = "core", log.file = NULL) {
    empty_log <- data.frame(table = character(0), original = character(0),
                            derived = character(0), basis = character(0),
                            stringsAsFactors = FALSE)
    if (!all(c("Original_License", "Derived_License") %in% names(biblio))) {
        if (!is.null(log.file)) readr::write_csv(empty_log, log.file)
        return(list(biblio = biblio, log = empty_log))
    }

    ##Spelling and case are not relicensing -- the same normalisation
    ##biblio_norm() uses for this column.
    key <- tolower(gsub("\\s+", " ", trimws(as.character(biblio$Original_License))))
    open_hit    <- match(key, names(DERIVED_LICENSE_MECHANICAL))
    assumed_hit <- match(key, names(DERIVED_LICENSE_ASSUMED))

    blank_derived <- dict_blank(biblio$Derived_License)
    value <- rep(NA_character_, nrow(biblio))
    basis <- rep(NA_character_, nrow(biblio))
    value[!is.na(open_hit)]    <- unname(DERIVED_LICENSE_MECHANICAL[open_hit[!is.na(open_hit)]])
    basis[!is.na(open_hit)]    <- "derived"
    value[!is.na(assumed_hit)] <- unname(DERIVED_LICENSE_ASSUMED[assumed_hit[!is.na(assumed_hit)]])
    basis[!is.na(assumed_hit)] <- "assumed-version"

    move <- blank_derived & !is.na(value)
    move[is.na(move)] <- FALSE

    log <- data.frame(table    = biblio$table[move],
                      original = as.character(biblio$Original_License)[move],
                      derived  = value[move],
                      basis    = basis[move],
                      stringsAsFactors = FALSE)
    log <- log[order(log$table), , drop = FALSE]
    biblio$Derived_License[move] <- value[move]

    ##What was NOT derived is the point of the message: it is the queue that
    ##needs a human, and reporting only the successes would hide it.
    held <- dict_blank(biblio$Derived_License)
    message(label, ": derived Derived_License on ", sum(move), " row(s) (",
            sum(log$basis == "derived"), " mechanical, ",
            sum(log$basis == "assumed-version"), " assumed version); ",
            sum(held), " row(s) still have none and need a rights decision")
    if (!is.null(log.file)) {
        readr::write_csv(log, log.file)
        message("  wrote ", nrow(log), " derivation row(s) to ", log.file)
    }
    list(biblio = biblio, log = log)
}

##---------------------------------------------------------------------------
##The shape of a table name (#2079).
##
##Nothing in the dictionary path ever asserted that `table` holds a table NAME.
##dict_key() is tolower(trimws()), which is happy to key a row on a sentence, so
##a citation string typed into the wrong column travelled from the sheet to
##dictionary_auto.csv to biblio.csv on main and asserted a licence and a DOI for
##a table that does not exist. One cell, one phantom biblio row, no error
##anywhere along the way.
##
##The pattern is the repo's existing convention for a machine-readable name (cf.
##`_TERM_OK_RE` in automated_finding/irw_lint_covariates.py), widened to the
##cases table names actually use: 307 names in this corpus are not all-lowercase,
##and names carry `.`, `-` and a trailing `.csv` in some dictionary rows. Checked
##against all 4,238 rows of metadata.csv and all 4,273 of biblio.csv on
##2026-09-08: zero false positives, one true positive.
DICT_NAME_RE <- "^[A-Za-z0-9][A-Za-z0-9._-]{1,80}$"

##Blank is NOT unshaped: a blank key is a different defect with its own handling
##(refresh_biblio_from_dict() already reports duplicate/nameless rows), and
##folding the two would make this message lie about what is wrong with the cell.
dict_name_ok <- function(x) {
    x <- trimws(as.character(x))
    dict_blank(x) | grepl(DICT_NAME_RE, x)
}

##Drop rows whose `table` cell is not a name, and SAY SO. Reports rather than
##fails on purpose: the sheet is the human surface, and a whole metadata run
##must not stop because someone typed in the wrong column. Per #1732 this must
##not write to the sheet either -- reject at export, name the cell in the log,
##and leave a human to clean it.
##
##Applied to both the dictionary and biblio, because they are two doors on the
##same room: the dictionary gate stops the row being created, and the biblio gate
##removes the one already sitting on main. The second is not redundant -- biblio
##is read back from Redivis at the top of every run, so a row that got in once
##survives every later run unless something takes it out.
drop_unshaped_dict_rows <- function(df, label, what = "dictionary") {
    if (is.null(df) || !nrow(df) || !"table" %in% names(df)) return(df)
    keep <- dict_name_ok(df[["table"]])
    keep[is.na(keep)] <- TRUE
    ##A Private row never publishes, so naming it every run is noise: the ten
    ##`Tests of vocabulary_*` sheet rows logged on every run from #2079 to
    ##2026-11-06. They are still dropped, just not listed.
    private <- if ("Public Reshare?" %in% names(df))
        trimws(as.character(df[["Public Reshare?"]])) %in% "Private" else rep(FALSE, nrow(df))
    loud <- !keep & !private
    if (any(loud)) {
        message(label, ": dropping ", sum(loud), " ", what, " row(s) whose ",
                "`table` cell is not a table name (#2079) -- fix the cell at ",
                "the source; nothing here edits the sheet:")
        for (v in df[["table"]][loud]) {
            message("    ", substr(gsub("\\s+", " ", v), 1L, 120L))
        }
    }
    df[keep, , drop = FALSE]
}
