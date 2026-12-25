##Collections: labelled groupings of IRW tables (issue #1633).
##
##Reads a version-controlled registry (../collections/registry.csv), executes
##each row's rule against metadata.csv / tags.csv, unions in any hand-curated
##members, and writes two CSVs for upload to the irw_meta Redivis dataset:
##
##  collections.csv         one row per collection  (the registry, plus derived
##                          coverage / n_tables / basis)
##  collection_members.csv  one row per (table, collection) membership, HOSTED
##                          tables only (ones irw_fetch() can download)
##  recipe_collection_members.csv  the same, for build-it-yourself tables:
##                          ones IRW cannot repost but publishes a recipe for
##                          (../recipes/manifest.csv)
##  recipes.csv             that manifest, republished to irw_meta as `recipes`
##
##WHY RECIPE MEMBERS ARE A SEPARATE FILE: neither package filters
##collection_members to live tables -- both return it as published. A recipe
##table listed there would come back from irw_collection() in every client
##already installed, and irw_fetch() on it would fail. Keeping it out of
##collection_members means old clients see nothing new, and `n_tables` still
##counts what you can download. New clients and the site read both files.
##A curated file may name either kind of table; this script sorts them.
##
##Adding a collection is a DATA change: one line in registry.csv, optionally one
##file in ../collections/curated/. No code change here, and none in the R or
##Python packages or the site. That is the whole point of the long format --
##do not "improve" this by adding per-collection branches.
##
##NO credentials and NO Redivis access: everything is read off disk. This is the
##only pipeline stage a reviewer can run end to end without a token.
##
##It also never opens the tags Google Sheet. The `cname:` rules read the already
##published tags.csv, whose "construct name" is column 3 of 03_tags.R's
##positional KEEP_COLS. Column 4 ("Context Text", verbatim paper excerpts) is
##structurally unreachable from here. Do not add a sheet read to this script.

suppressPackageStartupMessages(library(readr))

COLL_DIR   <- "../collections"
REGISTRY   <- file.path(COLL_DIR, "registry.csv")
CURATED    <- file.path(COLL_DIR, "curated")
EXCLUDED   <- file.path(COLL_DIR, "excluded")
OUT_COLL   <- "collections.csv"
OUT_MEM    <- "collection_members.csv"
OUT_REPORT <- "collections_report.txt"
RECIPES    <- "../recipes/manifest.csv"
WITHDRAWALS <- "../itemtext/withdrawals.csv"
##Tables built through the automated path, staged before they are released.
BUILT      <- "../automated_finding/dictionary_auto.csv"
OUT_RMEM   <- "recipe_collection_members.csv"
OUT_RECIPES <- "recipes.csv"

##Rule prefixes that read metadata.csv, and so see every documented table.
##`cname:` reads tags.csv, which covers only part of the warehouse; `curated`
##is whatever a human put in the file. Coverage is DERIVED from this, never
##authored, so it cannot drift from the rule that produced the membership.
META_RULES <- c("var", "var_any", "var_prefix", "meta")

stop_if <- function(cond, ...) if (isTRUE(cond)) stop(..., call. = FALSE)

##Both outputs are tracked CRLF, and `readr::write_csv` writes LF, so a plain
##write converts every line and puts all 3,222 memberships in the diff --
##which buries the handful of rows that actually moved. Same failure and the
##same fix as `refresh_rows.R` (#3239): detect the ending from the existing
##file's bytes and write back the one it found. Never assume an ending per
##repository, only per file.
write_keeping_eol <- function(df, path) {
    eol <- "\n"
    if (file.exists(path)) {
        first <- readLines(path, n = 1, warn = FALSE)
        raw1 <- readBin(path, "raw", n = nchar(first, type = "bytes") + 2L)
        if (length(raw1) && any(raw1 == as.raw(13))) eol <- "\r\n"
    }
    readr::write_csv(df, path, eol = eol)
}

##---- inputs -------------------------------------------------------------

read_registry <- function() {
    stop_if(!file.exists(REGISTRY), "Missing ", REGISTRY)
    reg <- read.csv(REGISTRY, stringsAsFactors = FALSE, check.names = FALSE)
    need <- c("collection", "label", "kind", "definition", "rule", "maintainer", "added")
    missing <- setdiff(need, names(reg))
    stop_if(length(missing) > 0, "registry.csv is missing column(s): ",
            paste(missing, collapse = ", "))
    stop_if(anyDuplicated(reg$collection) > 0, "Duplicate collection slug(s): ",
            paste(unique(reg$collection[duplicated(reg$collection)]), collapse = ", "))
    bad <- reg$collection[!grepl("^[a-z][a-z0-9_]*$", reg$collection)]
    stop_if(length(bad) > 0, "Collection slugs must be lower-case snake_case: ",
            paste(bad, collapse = ", "))
    stop_if(!all(reg$kind %in% c("design", "instrument", "construct")),
            "Unknown kind(s): ",
            paste(unique(reg$kind[!reg$kind %in% c("design","instrument","construct")]),
                  collapse = ", "))
    reg
}

##Tables a `cname:` (or any) rule matches that do not belong (#4090): the
##rule's word in another sense ("attachment anxiety"), an acronym collision,
##a construct name that is really the study's title. One file per collection,
##columns table, reason. A name absent from metadata.csv is ignored, not an
##error, so withdrawing a table never stops this stage on an exclusion.
read_excluded <- function(slug) {
    f <- file.path(EXCLUDED, paste0(slug, ".csv"))
    if (!file.exists(f)) return(character(0))
    ex <- read.csv(f, stringsAsFactors = FALSE, check.names = FALSE)
    stop_if(!"table" %in% names(ex), f, ": needs a `table` column.")
    tolower(ex$table)
}

##Which rows of metadata.csv are withdrawn tables (#4090). metadata.csv can
##keep a withdrawn table's row, so without this a rule still makes it a member
##and irw_collection() returns a name that no longer has a page.
##
##A ledger row counts when the whole table was withdrawn from the dataset
##metadata.csv has it in (a name reused in another shard is a different table)
##and it has no `reinstated` date: a table rebuilt and re-released under its
##old name is live, so its ledger row MUST carry that date or it is dropped
##here. A missing ledger is an error; treating it as empty would put every
##withdrawn table back.
is_withdrawn <- function(meta) {
    stop_if(!file.exists(WITHDRAWALS), WITHDRAWALS, " not found (run from metadata/).")
    w <- read.csv(WITHDRAWALS, stringsAsFactors = FALSE, check.names = FALSE,
                  colClasses = "character", na.strings = character(0))
    need <- c("table", "dataset", "kind", "reinstated")
    stop_if(!all(need %in% names(w)), WITHDRAWALS, ": needs columns ",
            paste(need, collapse = ", "), ".")
    w <- w[trimws(w$kind) == "whole" & !nzchar(trimws(w$reinstated)), ]
    paste(tolower(meta$table), meta$dataset) %in%
        paste(tolower(trimws(w$table)), trimws(w$dataset))
}

##Curated names that are built but not released yet. The table-building step adds
##a table to its collections in the same PR as its script, weeks before
##metadata.csv can know it, so these are held back and reported, and join by
##themselves once released. A name nobody staged (a typo) or a withdrawn table
##is not pending, and still stops the run.
pending_names <- function(unknown) {
    if (length(unknown) == 0 || !file.exists(BUILT)) return(character(0))
    b <- read.csv(BUILT, stringsAsFactors = FALSE, check.names = FALSE,
                  colClasses = "character")
    stop_if(!"table" %in% names(b), BUILT, ": needs a `table` column.")
    w <- read.csv(WITHDRAWALS, stringsAsFactors = FALSE, check.names = FALSE,
                  colClasses = "character", na.strings = character(0))
    w <- w$table[trimws(w$kind) == "whole" & !nzchar(trimws(w$reinstated))]
    unknown[tolower(unknown) %in% tolower(trimws(b$table)) &
            !tolower(unknown) %in% tolower(trimws(w))]
}

read_curated <- function(slug) {
    f <- file.path(CURATED, paste0(slug, ".csv"))
    if (!file.exists(f)) return(NULL)
    cur <- read.csv(f, stringsAsFactors = FALSE, check.names = FALSE)
    stop_if(!"table" %in% names(cur), f, ": needs a `table` column.")
    if (!"basis" %in% names(cur)) cur$basis <- "curated"
    cur$basis[is.na(cur$basis) | !nzchar(cur$basis)] <- "curated"
    ##`note` is for the human reviewer and is deliberately NOT published:
    ##review material stays on disk, only membership goes to Redivis.
    cur[, c("table", "basis"), drop = FALSE]
}

##---- rule evaluation ----------------------------------------------------
##Every evaluator returns table names as spelled in metadata.csv.

split_rule <- function(rule) {
    i <- regexpr(":", rule, fixed = TRUE)
    if (i < 0) return(list(type = rule, arg = ""))
    list(type = substr(rule, 1, i - 1), arg = substr(rule, i + 1, nchar(rule)))
}

eval_rule <- function(rule, meta, tags) {
    p <- split_rule(rule)
    vars <- strsplit(p$arg, "|", fixed = TRUE)[[1]]

    switch(p$type,
        ##presence of every named variable
        "var" = {
            want <- strsplit(p$arg, "+", fixed = TRUE)[[1]]
            meta$table[vapply(meta$var_list, function(v) all(want %in% v), logical(1))]
        },
        ##presence of any named variable
        "var_any" = meta$table[vapply(meta$var_list, function(v) any(vars %in% v), logical(1))],
        ##any variable starting with any named prefix
        "var_prefix" = meta$table[vapply(meta$var_list, function(v)
            any(vapply(vars, function(p_) any(startsWith(v, p_)), logical(1))), logical(1))],
        ##a logical column of metadata.csv, reused rather than recomputed so
        ##irw_filter(longitudinal=TRUE) and collection="longitudinal" agree
        "meta" = {
            stop_if(!p$arg %in% names(meta), "meta: rule names no such metadata column: ", p$arg)
            col <- meta[[p$arg]]
            meta$table[!is.na(col) & (col %in% c(TRUE, "TRUE", "True", "true"))]
        },
        ##regex over the tags sheet's free-text construct name
        "cname" = {
            hit <- grepl(p$arg, tags$construct_name, ignore.case = TRUE, perl = TRUE)
            tags$meta_table[hit & !is.na(tags$meta_table)]
        },
        "curated" = character(0),
        stop("Unknown rule type '", p$type, "' in rule '", rule,
             "'. Known: var, var_any, var_prefix, meta, cname, curated.", call. = FALSE)
    )
}

##---- main ---------------------------------------------------------------

main <- function() {
    stop_if(!file.exists("metadata.csv"), "metadata.csv not found -- run 01_metadata.R first (and run this from metadata/).")
    stop_if(!file.exists("tags.csv"), "tags.csv not found -- run 03_tags.R first.")

    meta <- read.csv("metadata.csv", stringsAsFactors = FALSE, check.names = FALSE)
    tags <- read.csv("tags.csv", stringsAsFactors = FALSE, check.names = FALSE)
    reg  <- read_registry()

    ##Withdrawn tables leave before any rule runs, so they are in no collection
    ##and in no denominator. Their tags rows go too, or each would be reported
    ##below as a tags row naming no table.
    gone <- is_withdrawn(meta)
    withdrawn <- meta$table[gone]
    meta <- meta[!gone, , drop = FALSE]
    tags <- tags[!tolower(tags$table) %in% setdiff(tolower(withdrawn), tolower(meta$table)), ,
                 drop = FALSE]

    meta$var_list <- strsplit(tolower(meta$variables), "\\|\\s*")
    meta$var_list <- lapply(meta$var_list, trimws)

    ##THE case trap: metadata.csv preserves original table-name case (307 rows
    ##are not lower-case) while 03_tags.R lower-cases every tags row. Joining
    ##these case-sensitively silently loses those 307 tables and understates
    ##tag coverage as 53% instead of 62%. Always map through lower case.
    key <- setNames(meta$table, tolower(meta$table))
    names(tags)[names(tags) == "construct name"] <- "construct_name"
    stop_if(!"construct_name" %in% names(tags), "tags.csv has no `construct name` column.")
    tags$meta_table <- unname(key[tolower(tags$table)])

    ##Build-it-yourself tables. Missing manifest is an error, not "no recipes":
    ##publishing an empty recipes table would silently unlist every one.
    stop_if(!file.exists(RECIPES), RECIPES, " not found (run from metadata/).")
    recipes <- read.csv(RECIPES, stringsAsFactors = FALSE, check.names = FALSE,
                        colClasses = "character")
    stop_if(!"table" %in% names(recipes), RECIPES, ": needs a `table` column.")
    stop_if(anyDuplicated(tolower(recipes$table)) > 0, RECIPES, ": duplicate table(s): ",
            paste(unique(recipes$table[duplicated(tolower(recipes$table))]), collapse = ", "))
    ##A table is hosted or a recipe, never both: if it is both, the recipe row
    ##is stale and the table should come off the manifest.
    both <- recipes$table[tolower(recipes$table) %in% names(key)]
    stop_if(length(both) > 0, "Table(s) both hosted (metadata.csv) and in ", RECIPES, ": ",
            paste(both, collapse = ", "), ". Remove them from the manifest.")
    rkey <- setNames(recipes$table, tolower(recipes$table))

    dangling <- sum(is.na(tags$meta_table))
    ##What a `cname` rule actually searches: tables whose tags row has a
    ##construct name, not every tagged table. #1704 filled the other tag columns
    ##for ~1,450 tables and Construct Name for almost none of them, so "tagged"
    ##reached ~98% while this stayed near half (irw#1719, 17.3).
    has_cname <- !is.na(tags$meta_table) & !is.na(tags$construct_name) &
                 nzchar(trimws(tags$construct_name))
    n_searched <- length(unique(tags$meta_table[has_cname]))

    ##Warn (do not fail) when metadata.csv is missing configured warehouses --
    ##"metadata-complete" is complete over irw_metadata(), not over the live
    ##warehouse, and this is where that gap becomes visible.
    if (file.exists("redivis_config.R")) {
        cfg <- new.env(); sys.source("redivis_config.R", envir = cfg)
        if (!is.null(cfg$IRW_CORE_DATASETS)) {
            absent <- setdiff(cfg$IRW_CORE_DATASETS, unique(meta$dataset))
            if (length(absent) > 0)
                warning("metadata.csv has no rows for configured core dataset(s): ",
                        paste(absent, collapse = ", "),
                        ". 'metadata-complete' coverage excludes them.", call. = FALSE)
        }
    }

    members <- list(); rmembers <- list(); report <- character()
    for (i in seq_len(nrow(reg))) {
        slug <- reg$collection[i]; rule <- reg$rule[i]
        derived <- unique(eval_rule(rule, meta, tags))
        excl <- read_excluded(slug)
        n_excl <- sum(tolower(derived) %in% excl)
        derived <- derived[!tolower(derived) %in% excl]
        cur <- read_curated(slug)
        ##A curated file naming a withdrawn table is reported, not an error,
        ##while metadata.csv still has its row; once the row goes, the check for
        ##unknown names below stops the run until the file is cleaned up. One
        ##that became a build-it-yourself table stays, as a recipe member.
        if (!is.null(cur)) {
            cur_gone <- tolower(cur$table) %in% setdiff(tolower(withdrawn), names(key)) &
                        !tolower(cur$table) %in% names(rkey)
            if (any(cur_gone))
                report <- c(report, sprintf("  %-24s %4d curated row(s) dropped as withdrawn, remove from curated/%s.csv: %s",
                                            slug, sum(cur_gone), slug,
                                            paste(cur$table[cur_gone], collapse = ", ")))
            cur <- cur[!cur_gone, , drop = FALSE]
        }
        stop_if(!is.null(cur) && any(tolower(cur$table) %in% excl),
                slug, ": table(s) both in curated/ and in excluded/: ",
                paste(cur$table[tolower(cur$table) %in% excl], collapse = ", "))
        if (n_excl > 0)
            report <- c(report, sprintf("  %-24s %4d rule match(es) dropped by excluded/%s.csv",
                                        slug, n_excl, slug))

        rtype <- split_rule(rule)$type
        stop_if(rtype == "curated" && is.null(cur),
                slug, ": rule is `curated` but ", file.path(CURATED, paste0(slug, ".csv")),
                " does not exist. A curated collection with no member file would publish zero rows.")

        cur_tables <- character(0); cur_basis <- character(0)
        if (!is.null(cur)) {
            mapped <- unname(key[tolower(cur$table)])
            rmapped <- unname(rkey[tolower(cur$table)])
            unknown <- cur$table[is.na(mapped) & is.na(rmapped)]
            pend <- pending_names(unknown)
            if (length(pend) > 0) {
                report <- c(report, sprintf("  %-24s %4d curated row(s) waiting for release: %s",
                                            slug, length(pend), paste(pend, collapse = ", ")))
                held <- cur$table %in% pend
                cur <- cur[!held, , drop = FALSE]
                mapped <- mapped[!held]; rmapped <- rmapped[!held]
                unknown <- setdiff(unknown, pend)
            }
            stop_if(length(unknown) > 0, slug, ": curated file names table(s) absent from metadata.csv ",
                    "and from ", RECIPES, ": ", paste(unknown, collapse = ", "))
            is_r <- !is.na(rmapped)
            if (any(is_r))
                rmembers[[slug]] <- data.frame(table = rmapped[is_r], collection = slug,
                                               basis = cur$basis[is_r], stringsAsFactors = FALSE)
            cur <- cur[!is_r, , drop = FALSE]; mapped <- mapped[!is_r]
            keep <- !mapped %in% derived          # rule wins; do not double-count
            cur_tables <- mapped[keep]; cur_basis <- cur$basis[keep]
        }

        tbl <- c(derived, cur_tables)
        bas <- c(rep(paste0("rule:", rule), length(derived)), cur_basis)
        stop_if(length(tbl) == 0, slug, ": produced zero members. Refusing to publish an empty collection.")

        members[[slug]] <- data.frame(table = tbl, collection = slug, basis = bas,
                                      stringsAsFactors = FALSE)

        reg$coverage[i] <- if (rtype %in% META_RULES) "metadata-complete"
                           else if (rtype == "cname") "tagged-subset-only"
                           else "curated-only"
        reg$n_tables[i] <- length(tbl)
        reg$basis[i]    <- if (length(derived) && length(cur_tables)) "rule+curated"
                           else if (length(cur_tables)) "curated" else "rule"

        ##How many tags rows this rule matched but could not publish, because
        ##the table they name is not in metadata.csv. Reported, not hidden.
        if (rtype == "cname") {
            lost <- sum(grepl(split_rule(rule)$arg, tags$construct_name,
                              ignore.case = TRUE, perl = TRUE) & is.na(tags$meta_table))
            if (lost > 0)
                report <- c(report, sprintf("  %-24s %4d matching tags row(s) dropped: no such table in metadata.csv",
                                            slug, lost))
        }
    }

    mem <- do.call(rbind, members)
    mem <- mem[order(mem$collection, mem$table), ]        # deterministic: re-runs must diff empty
    rownames(mem) <- NULL

    ##(table, collection) is the identity of a membership row and must be unique.
    ##A curated file listing the same table twice is the way this happens. The
    ##differ keys on this pair, so a duplicate here would be silently dropped
    ##from every future diff rather than reported.
    dup <- duplicated(mem[, c("table", "collection")])
    stop_if(any(dup), "Duplicate (table, collection) row(s): ",
            paste(sprintf("%s/%s", mem$table[dup], mem$collection[dup]), collapse = ", "),
            ". Check the curated file for repeats.")

    ##Denominator belongs in the definition -- `coverage` alone is an opaque
    ##token, and "63 tables" means nothing without "of the 2,467 searched".
    ##irw_site/collections.qmd parses the two numbers out of this string, so
    ##keep the "(searched the N of M tables" shape if you reword it.
    tagged_note <- sprintf(" (searched the %s of %s tables that have a construct name; coverage incomplete)",
                           format(n_searched, big.mark = ","), format(nrow(meta), big.mark = ","))
    reg$definition <- ifelse(reg$coverage == "tagged-subset-only",
                             paste0(reg$definition, tagged_note), reg$definition)

    ##Recency belongs in the definition for the same reason the denominator
    ##does. `curated-only` says a human chose the members and says nothing
    ##about WHEN, so a list frozen in September reads exactly like one checked
    ##this morning, while `tagged-subset-only` has carried its caveat all
    ##along (review R-28, ben-domingue/irw#3225).
    ##
    ##The date is the member file's last revision taken from git, not a cell a
    ##maintainer has to remember to bump: an unbumped date is worse than no
    ##date, because a stale one reads as information rather than as age. Where
    ##git is not available -- a tarball, a reviewer's copy, and this is the one
    ##stage that must run without credentials -- the note drops the date and
    ##keeps the claim, which is still the part a reader needs.
    curated_file <- file.path(CURATED, paste0(reg$collection, ".csv"))
    file_revised <- function(path) {
        d <- tryCatch(suppressWarnings(
            system2("git", c("log", "-1", "--format=%ad", "--date=short",
                             "--", shQuote(path)),
                    stdout = TRUE, stderr = FALSE)),
            error = function(e) character(0))
        if (!length(d) || is.na(d[1]) || !nzchar(d[1])) NA_character_ else d[1]
    }
    is_curated <- reg$coverage == "curated-only" & file.exists(curated_file)
    for (i in which(is_curated)) {
        d <- file_revised(curated_file[i])
        reg$definition[i] <- paste0(
            reg$definition[i],
            if (is.na(d))
                " (hand-curated; the member list is not re-checked against tables added since)"
            else sprintf(paste0(" (hand-curated; member list last revised %s,",
                                " not re-checked against tables added since)"), d))
    }

    reg <- reg[, c("collection", "label", "kind", "definition", "rule",
                   "coverage", "basis", "n_tables", "maintainer", "added")]

    ##Same shape as collection_members, written even when empty so the site
    ##and packages can always read it.
    rmem <- if (length(rmembers)) do.call(rbind, rmembers)
            else data.frame(table = character(), collection = character(),
                            basis = character(), stringsAsFactors = FALSE)
    rmem <- rmem[order(rmem$collection, rmem$table), , drop = FALSE]
    rownames(rmem) <- NULL
    rdup <- duplicated(rmem[, c("table", "collection")])
    stop_if(any(rdup), "Duplicate recipe (table, collection) row(s): ",
            paste(sprintf("%s/%s", rmem$table[rdup], rmem$collection[rdup]), collapse = ", "))

    write_keeping_eol(reg, OUT_COLL)
    write_keeping_eol(mem, OUT_MEM)
    write_keeping_eol(rmem, OUT_RMEM)
    write_keeping_eol(recipes, OUT_RECIPES)

    per_table <- table(table(mem$table))
    lines <- c(
        sprintf("collections            : %d", nrow(reg)),
        sprintf("membership rows        : %d", nrow(mem)),
        sprintf("tables reached         : %d of %d", length(unique(mem$table)), nrow(meta)),
        sprintf("in >1 collection       : %d", sum(per_table[as.integer(names(per_table)) > 1])),
        sprintf("tags rows w/o a table  : %d", dangling),
        sprintf("withdrawn, left out    : %d", length(withdrawn)),
        sprintf("cname rules searched   : %d of %d", n_searched, nrow(meta)),
        sprintf("recipe tables          : %d (%d membership rows, in %s)", nrow(recipes),
                nrow(rmem), OUT_RMEM),
        "", "by coverage:",
        paste0("  ", names(table(reg$coverage)), ": ", as.integer(table(reg$coverage))),
        "", "counts by collection:",
        sprintf("  %-24s %-20s %5d", reg$collection, reg$coverage, reg$n_tables)
    )
    if (length(report)) lines <- c(lines, "", "dropped:", report)
    writeLines(lines, OUT_REPORT)
    cat(paste(lines, collapse = "\n"), "\n")
    cat("\nwrote", OUT_COLL, OUT_MEM, OUT_RMEM, OUT_RECIPES, "and", OUT_REPORT, "\n")
}

main()
