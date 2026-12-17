# IRW recipe: mccarron_2021_art
#
# Source:  McCarron, S. P., Kuperman, V. (2021), "Is the author recognition
#          test a useful metric for native and non-native English speakers?
#          An item response theory analysis", Behavior Research Methods,
#          doi:10.3758/s13428-021-01556-y. Data: OSF project xacbt,
#          "mac_art_17_18_19.rda" and "moh_art.rda". https://osf.io/xacbt/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw files: downloaded automatically (R data files, read with load()).
# Output:  one table: Author Recognition Test, 50 real author names (item =
#          the author's name as in the file), 1 = checked as a known
#          author, 0 = not. Five samples, cov_sample:
#            mac_native (465), mac_nonnative (258), mac_meld (177;
#            the file's "meld" group), moh_native (283), moh_nonnative
#            (219) - McMaster University and Mohawk College students.
#          id = sample number * 10000 + row number. The files hold only the
#          50 real-author items (no foils) and no covariates.

source("irw_recipe_helpers.R", local = TRUE)

r1 <- recipe_input("raw/xacbt/mac_art_17_18_19.rda", sha256 = "06b3966c15baddf9440c539202313414009a248168f73d10be774f4ef499ff1b", url = osf_url("szx8n"))
r2 <- recipe_input("raw/xacbt/moh_art.rda", sha256 = "b04bd1a8d619a0aa31f93888a8f1b650e6d8348bb6273b0e0c62fc4fa5f27e2f", url = osf_url("yfxh3"))
e <- new.env(); load(r1, e); load(r2, e)
objs <- c(mac_native = "irt_native", mac_nonnative = "irt_nonnative", mac_meld = "irt_meld",
          moh_native = "irt_native_moh", moh_nonnative = "irt_nonnative_moh")
items <- colnames(e$irt_native)
stopifnot(length(items) == 50, all(sapply(objs, function(o) setequal(colnames(get(o, e)), items))))

long <- do.call(rbind, lapply(seq_along(objs), function(i) {
  d <- as.data.frame(get(objs[[i]], e), check.names = FALSE)
  recipe_melt(d, items, i * 10000 + seq_len(nrow(d)), extra = data.frame(cov_sample = names(objs)[i]))
}))

expect <- list(
  "mccarron_2021_art" = list(rows = 70100, ids = 1402, items = 50, resp_sum = 18982, resp_na = 0,
    sha256 = "e06e603f733b888dd994b65ab9319b19add4c6b623aa744150d93dee400f1f27")
)

recipe_output(long, "mccarron_2021_art", expect$mccarron_2021_art)
