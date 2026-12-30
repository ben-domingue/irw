# Two count tables from figumem, a figural memory test whose items are generated
# automatically. An item shows 20 emblems, each in a frame, for 1 minute; the person
# then picks each emblem's frame from four. resp = number correct, 0-20, so
# exposure_n = 20. Built for the `count` collection (irw#4135).
#
# jendryczko_2020_figumem: 208 people, nine items, the SAME nine for everyone.
#   Source: "Data.rda" in the supplement of Jendryczko, Berkemeyer & Holling 2020,
#   Frontiers in Psychology 11, 945, doi:10.3389/fpsyg.2020.00945 (CC BY 4.0). The
#   same scores are in https://osf.io/ern58/ (mpdatcc.dat, CC BY 4.0); asserted equal
#   below. Item r_1_i_2 = visual load level 1, incidental set 2 (the source's names).
#   cov_order_group = which of three presentation orders the person had (the
#   source's `latinrandom`).
#
# jahn_2026_figumem: 204 other people, three items (visual load levels) x three
#   trials. Source: mpdattl.dat in https://osf.io/ern58/ (CC BY 4.0), for Jahn,
#   Jendryczko & Nussbeck 2026, Applied Psychological Measurement 50(8), 478-502,
#   doi:10.1177/01466216261453386. Column meanings are in the deposit's twolevel.inp.
#   Here every person got their OWN nine generated items, so trial 1 of one person is
#   not the same stimulus as trial 1 of another. That is why `item` is the visual
#   load level, the part people share, and the source's incidental number is
#   `trial_number`. It numbers a person's three items within a level; the deposit
#   does not say that it is the order they were shown in. One score is missing
#   (code 999, a technical error) and its row is dropped.
#
# itemcov_visual_load: 1 low, 2 medium, 3 high.
# exposure_sec is not given: the minute is study time, and the paper states no limit
#   for answering.
#
# The two samples are separate people. Their ids overlap in number only.

args <- commandArgs(FALSE)
here <- dirname(normalizePath(sub("^--file=", "", grep("^--file=", args, value = TRUE))))
out_dir <- file.path(here, "..", "automated_finding", "irw_output")
dir.create(out_dir, showWarnings = FALSE, recursive = TRUE)
tmp <- tempfile("figumem"); dir.create(tmp)
get <- function(url, name) {
  p <- file.path(tmp, name)
  download.file(url, p, mode = "wb", quiet = TRUE)
  p
}
save_table <- function(d, name) {
  write.csv(d, file.path(out_dir, paste0(name, ".csv")), row.names = FALSE, quote = FALSE)
  cat(sprintf("%s: rows=%d ids=%d items=%d resp=%d-%d\n", name, nrow(d),
              length(unique(d$id)), length(unique(d$item)), min(d$resp), max(d$resp)))
}
read_mplus <- function(path)
  read.table(path, col.names = c("pid", "iid", "y1", "y2", "y3"))

# ---- 2020 sample ----
zip <- get("https://pmc-oa-opendata.s3.amazonaws.com/PMC7298330.1/Data_Sheet_1.ZIP", "s.zip")
unzip(zip, exdir = tmp)
e <- new.env()
load(file.path(tmp, "supplementary_material", "Data.rda"), envir = e)
l <- e$data_long
stopifnot(nrow(l) == 1872, !anyNA(l), length(unique(as.character(l$lfdn))) == 208,
          !any(duplicated(l[c("lfdn", "fitem")])),
          as.character(l$fitem) == paste0("r_", l$radical, "_i_", l$incidental))
a <- data.frame(id = as.integer(as.character(l$lfdn)), item = as.character(l$fitem),
                resp = as.integer(l$score), exposure_n = 20L,
                cov_order_group = as.integer(as.character(l$latinrandom)),
                itemcov_visual_load = as.integer(as.character(l$radical)))
a$item_family <- paste0("visual_load_", a$itemcov_visual_load)
a <- a[order(a$id, a$item), ]
stopifnot(a$resp %in% 0:20, a$cov_order_group %in% 1:3,
          tapply(a$cov_order_group, a$id, function(x) length(unique(x))) == 1)

# the OSF copy holds the same nine-score profiles
cc <- read_mplus(get("https://osf.io/download/d429u/", "cc.dat"))
prof_osf <- sapply(split(cc, cc$pid), function(x) {
  x <- x[order(x$iid), ]; paste(c(x$y1, x$y2, x$y3), collapse = " ") })
prof_rda <- tapply(a$resp, a$id, paste, collapse = " ")
stopifnot(length(prof_osf) == 208, sort(unname(prof_osf)) == sort(as.vector(prof_rda)))
save_table(a, "jendryczko_2020_figumem")

# ---- 2026 sample ----
w <- read_mplus(get("https://osf.io/download/68b53cbdddcff928cb96b08c/", "tl.dat"))
stopifnot(nrow(w) == 612, length(unique(w$pid)) == 204, table(w$pid) == 3, w$iid %in% 1:3)
b <- do.call(rbind, lapply(1:3, function(k)
  data.frame(id = w$pid, item = paste0("visual_load_", k), resp = w[[paste0("y", k)]],
             exposure_n = 20L, trial_number = w$iid, itemcov_visual_load = k)))
stopifnot(sum(b$resp == 999) == 1, b$item[b$resp == 999] == "visual_load_2")
b <- b[b$resp != 999, ]
b <- b[order(b$id, b$item, b$trial_number), ]
stopifnot(b$resp %in% 0:20, !any(duplicated(b[c("id", "item", "trial_number")])))
save_table(b, "jahn_2026_figumem")
