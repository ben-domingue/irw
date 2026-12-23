# Documented-gap exit for validate_items.R and audit_batch.R (ruled 2026-12-22,
# ben-domingue/irw#3564).
#
# A table whose option rows carry `option_text` but no `resp` and no
# `raw_resp`/`resp_raw` ships wording with no handle to join it to responses.
# That is a FAIL -- unless the table's provenance row carries a `public_note`
# that says so, in which case it is a WARN. The exit exists so that nobody has
# to invent filler score rows to pass the resp-set check.
#
# The note has to name the gap: a `public_note` written for another reason (a
# translation, a withdrawal) does not open the exit. That is checked by
# keyword, so it is a floor, not a reading of the note.
GAP_NOTE_RE <- "option|respons|scor"

# Default provenance file: the batch's own, next to the items CSV.
default_provenance <- function(items_path) {
    p <- file.path(dirname(items_path), "provenance.csv")
    if (file.exists(p)) p else NA_character_
}

# The table's public_note if it documents the gap, else NA.
gap_public_note <- function(table, provenance_csv) {
    if (is.na(provenance_csv) || !nzchar(provenance_csv)) return(NA_character_)
    if (!file.exists(provenance_csv)) stop("provenance CSV not found: ", provenance_csv)
    p <- read.csv(provenance_csv, stringsAsFactors = FALSE)
    if (!all(c("table", "public_note") %in% names(p))) return(NA_character_)
    pn <- trimws(as.character(p$public_note[p$table == table]))
    pn <- pn[!is.na(pn) & pn != "" & pn != "NA"]
    pn <- pn[grepl(GAP_NOTE_RE, pn, ignore.case = TRUE)]
    if (length(pn)) pn[1] else NA_character_
}

# TRUE when some row has option_text and neither a resp nor a raw resp value.
has_unscored_options <- function(items) {
    blank <- function(x) is.na(x) | trimws(as.character(x)) %in% c("", "NA")
    if (!("option_text" %in% names(items))) return(FALSE)
    scored <- rep(FALSE, nrow(items))
    for (cn in intersect(c("resp", "raw_resp", "resp_raw"), names(items)))
        scored <- scored | !blank(items[[cn]])
    any(!blank(items$option_text) & !scored)
}
