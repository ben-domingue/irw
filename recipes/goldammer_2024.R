# IRW recipe: goldammer_2024_bfi2_s{1,2,3,4,5}
#
# Source:  Goldammer, P., Stöckli, P. L., Escher, Y. A., Annen, H., Jonas, K.
#          (2024), "Careless responding detection revisited: Accuracy of
#          direct and indirect measures", Behavior Research Methods,
#          doi:10.3758/s13428-024-02484-3.
#          Data: a public ETH Zurich polybox share (no licence stated),
#          https://polybox.ethz.ch/index.php/s/88QNfcknKt9JHQm , files
#          Study_1.csv, Study_2.csv, Study_3.csv, Study_4_wide.csv,
#          Study_5_wide.csv.
# Why a recipe: the data are public but carry no licence, so IRW may link
#          to them but not repost them. The share link is the authors'; if
#          it stops working, the recipe cannot run.
# Raw files: downloaded automatically (0.9-1.8 MB each).
# Design:  German-language BFI-2 (60 items, 1-6; item names are the file's
#          facet codes, e.g. e_gs1 = extraversion/sociability item 1).
#          Participants were randomly assigned to answer carefully or to
#          respond carelessly to part or all of the questionnaire; the
#          assignment is kept as cov_condition, coded as in each file:
#            Studies 1-3: 0 = careful, 1 = 33% careless, 2 = 100% careless
#            Studies 4-5: 1 = honest/careful, 2 = honest/careful with
#                         incentive, 3 = 100% careless, 4 = 33% careless
#                         (the files label these "at t2")
#          So these tables contain deliberately careless answers by design.
#          Studies 3-5 have two measurement occasions (wave 1, 2). Study 2's
#          file uses a different set of facet item codes for some facets.
# Output:  _s1 (357 people), _s2 (341), _s3 (590), _s4 (481), _s5 (481).
#          Items as answered (the files' reverse-scored *R copies are not
#          used). id = the file's id (id2 in Studies 4-5). cov_age, cov_sex
#          (codes as in the files).
# Left out: dates, durations, per-item click timing, bogus items, education,
#          work, and the careless-responding indices.

source("irw_recipe_helpers.R", local = TRUE)

share <- "https://polybox.ethz.ch/public.php/webdav/"
src <- list(s1 = c("Study_1.csv", "Study%201/Study_1.csv", "4bb17aa32779b88951fd3a0344ba75a3e07aa50fc65caae8f1aae399fd99fd4e"),
            s2 = c("Study_2.csv", "Study%202/Study_2.csv", "5ef2b514d5f74e6469069d0af55a8a17b68dc7f4b01303fb5e181552cd2bfb00"),
            s3 = c("Study_3.csv", "Study%203/Study_3.csv", "5bfb9c65f761d0b821404ccdeb0f4cc38e13fdb35be516f1cfad80acdedc116c"),
            s4 = c("Study_4_wide.csv", "Study%204/Study_4_wide.csv", "30235185c4b537e5e76f4b4f826fa6127bd1bd8089413c8aaa34fcccc592da38"),
            s5 = c("Study_5_wide.csv", "Study%205/Study_5_wide.csv", "e70bfb852014ce50702e22473dc629591f44316dc5500c68ea84556d6fadb333"))
# polybox serves public shares over WebDAV with the share token as user name
fetch <- function(path, dest) {
  dir.create(dirname(dest), showWarnings = FALSE, recursive = TRUE)
  h <- curl::new_handle(userpwd = "88QNfcknKt9JHQm:")
  curl::curl_download(paste0(share, path), dest, handle = h)
}
bfi_pat <- "^[eacno]_[a-z]+[1-4]$"

expect <- list(
  "goldammer_2024_bfi2_s1" = list(rows = 21306, ids = 357, items = 60, resp_sum = 76066, resp_na = 0,
    sha256 = "0ef349afca67067ad251b9aa686295b9a7b8edcad0e6d671625627d157340931"),
  "goldammer_2024_bfi2_s2" = list(rows = 20315, ids = 341, items = 60, resp_sum = 79909, resp_na = 0,
    sha256 = "d61743f846dd772f0dce4ea4f098846f5d8d0a100ff706c27ae774d3f8ed6afe"),
  "goldammer_2024_bfi2_s3" = list(rows = 70605, ids = 590, items = 60, resp_sum = 285132, resp_na = 0,
    sha256 = "851711171871e09e461ed5d0ef16cd795c2892443e267b0736f438625a52c2f9"),
  "goldammer_2024_bfi2_s4" = list(rows = 57522, ids = 481, items = 60, resp_sum = 211761, resp_na = 0,
    sha256 = "2d02847f1b4c0e6f36bcfb435c3bd69751b2778bfb8463236eefd65cfcb6b15c"),
  "goldammer_2024_bfi2_s5" = list(rows = 57612, ids = 481, items = 60, resp_sum = 212698, resp_na = 0,
    sha256 = "053eda90b5bfb06bf7b294d187d9802aee6a50992d1bb2b82ab290c13a7817d2")
)

for (s in names(src)) {
  dest <- file.path("raw/goldammer", src[[s]][1])
  if (!file.exists(dest)) fetch(src[[s]][2], dest)
  raw <- recipe_input(dest, sha256 = src[[s]][3], url = paste0(share, src[[s]][2]))
  d <- utils::read.csv(raw)
  id <- if ("id2" %in% names(d)) d$id2 else d$id
  if (s %in% c("s1", "s2")) {
    items <- grep(bfi_pat, names(d), value = TRUE)
    long <- recipe_melt(d, items, id, c(cov_condition = "condition", cov_age = "age", cov_sex = "sex"))
  } else {
    covs <- if (s == "s3") c(cov_condition = "condition", cov_age = "age_t1", cov_sex = "sex_t1")
            else c(cov_condition = "condition", cov_age = "age", cov_sex = "sex")
    long <- do.call(rbind, lapply(1:2, function(w) {
      items <- grep(paste0("^[eacno]_[a-z]+[1-4]_t", w, "$"), names(d), value = TRUE)
      recipe_melt(d, items, id, covs, item_names = sub("_t[12]$", "", items), extra = data.frame(wave = w))
    }))
  }
  stopifnot(length(unique(long$item)) == 60)
  tab <- paste0("goldammer_2024_bfi2_", s)
  recipe_output(long, tab, expect[[tab]])
}
