# Step 4: humans vs model runs on one table -> data/<table>__page_data.json
#
#   Rscript scripts/04_analyse.R psychotools_conspiracist
#
# Likert tables: unidimensional GRM on all humans (binary tables: 2PL). Model
# replicates are scored with the human parameters fixed (EAP), so they land on
# the human theta scale. Nothing here refits on model data.
suppressPackageStartupMessages({ library(mirt); library(jsonlite) })

args <- commandArgs(trailingOnly = TRUE)
tab <- args[1]
root <- normalizePath(file.path(dirname(sub("--file=", "", grep("--file=", commandArgs(FALSE), value = TRUE))), ".."))
dd <- function(x) file.path(root, "data", paste0(tab, "__", x))

form  <- fromJSON(dd("form.json"))
suite <- read.csv(file.path(root, "suite.csv"), colClasses = "character")
resp_type <- suite$resp_type[suite$table == tab]
human <- read.csv(dd("human.csv"), colClasses = c(id = "character", item = "character"))
llm   <- read.csv(dd("llm.csv"),   colClasses = c(id = "character", item = "character"))
models <- read.csv(file.path(root, "models.csv"))
items <- form$items

wide <- function(d) {
  ids <- unique(d$id)
  m <- matrix(NA_real_, length(ids), length(items), dimnames = list(ids, items))
  m[cbind(match(d$id, ids), match(d$item, items))] <- d$resp
  m
}

# ---- human calibration --------------------------------------------------
H <- wide(human)
set.seed(20260930)
mod <- mirt(as.data.frame(H), 1, itemtype = if (resp_type == "binary") "2PL" else "graded",
            verbose = FALSE, technical = list(NCYCLES = 2000))
stopifnot(extract.mirt(mod, "converged"))
pars <- coef(mod, IRTpars = TRUE, simplify = TRUE)$items
th_h <- fscores(mod, method = "EAP")[, 1]

score <- function(M) {
  keep <- rowSums(!is.na(M)) > 0
  out <- rep(NA_real_, nrow(M))
  if (any(keep)) out[keep] <- fscores(mod, method = "EAP", response.pattern = as.data.frame(M[keep, , drop = FALSE]))[, "F1"]
  setNames(out, rownames(M))
}

arms <- unique(llm$cov_arm)
runs <- do.call(rbind, lapply(arms, function(a) {
  d <- llm[llm$cov_arm == a, ]
  M <- wide(d)
  th <- score(M)
  meta <- unique(d[, c("id", "cov_model", "cov_replicate")])
  meta <- meta[match(names(th), meta$id), ]
  data.frame(arm = a, id = names(th), model = meta$cov_model, replicate = meta$cov_replicate,
             theta = unname(th), n_answered = rowSums(!is.na(M)),
             pattern = apply(M, 1, function(r) paste(ifelse(is.na(r), "x", r), collapse = "")))
}))
runs$pct_human <- sapply(runs$theta, function(t) if (is.na(t)) NA else mean(th_h <= t))

# ---- summaries ----------------------------------------------------------
label <- setNames(models$label, models$model_id)
cats <- sort(unique(human$resp))
dist_rows <- function(d, group, arm) do.call(rbind, lapply(items, function(i) {
  r <- d$resp[d$item == i]
  data.frame(group = group, arm = arm, item = i, cat = c(cats, NA),
             p = c(sapply(cats, function(k) mean(r == k & !is.na(r))), mean(is.na(r))))
}))
dist <- rbind(dist_rows(human, "human", "human"),
              do.call(rbind, lapply(arms, function(a) do.call(rbind, lapply(models$model_id, function(m)
                dist_rows(llm[llm$cov_arm == a & llm$cov_model == m, ], label[[m]], a))))))

means <- do.call(rbind, c(
  list(data.frame(group = "human", arm = "human", item = items,
                  mean = sapply(items, function(i) mean(human$resp[human$item == i], na.rm = TRUE)),
                  na = 0)),
  lapply(arms, function(a) do.call(rbind, lapply(models$model_id, function(m) {
    d <- llm[llm$cov_arm == a & llm$cov_model == m, ]
    data.frame(group = label[[m]], arm = a, item = items,
               mean = sapply(items, function(i) { x <- d$resp[d$item == i]; if (all(is.na(x))) NA else mean(x, na.rm = TRUE) }),
               na = sapply(items, function(i) mean(is.na(d$resp[d$item == i]))))
  })))))
rownames(means) <- NULL

summ <- do.call(rbind, lapply(split(runs, list(runs$arm, runs$model), drop = TRUE), function(r) data.frame(
  arm = r$arm[1], model = label[[r$model[1]]], n = nrow(r),
  n_scored = sum(!is.na(r$theta)), mean_theta = mean(r$theta, na.rm = TRUE),
  sd_theta = sd(r$theta, na.rm = TRUE), pct_of_mean = mean(th_h <= mean(r$theta, na.rm = TRUE)),
  unique_patterns = length(unique(r$pattern)), modal_share = max(table(r$pattern)) / nrow(r),
  na_rate = 1 - sum(r$n_answered) / (nrow(r) * length(items)))))
rownames(summ) <- NULL

# human density on a fixed grid, for the placement figure
grid <- seq(-3.5, 3.5, by = 0.05)
dens <- density(th_h, from = min(grid), to = max(grid), n = length(grid))

cor_items <- do.call(rbind, lapply(split(means[means$group != "human", ], list(means$group[means$group != "human"], means$arm[means$group != "human"]), drop = TRUE),
  function(d) data.frame(model = d$group[1], arm = d$arm[1],
                         r = suppressWarnings(cor(d$mean, means$mean[means$group == "human"][match(d$item, items)], use = "complete.obs")))))
rownames(cor_items) <- NULL

out <- list(
  meta = list(table = tab, irw_version = form$irw_version, date = format(Sys.Date()),
              n_humans = nrow(H), human_sd_theta = sd(th_h), items = items,
              item_text = unname(unlist(form$item_text[items])), options = form$options[[items[1]]],
              cats = cats, models = models, mirt = as.character(packageVersion("mirt")),
              loglik = extract.mirt(mod, "logLik")),
  pars = data.frame(item = items, pars, check.names = FALSE, row.names = NULL),
  human_density = data.frame(x = dens$x, y = dens$y),
  runs = runs, summary = summ, dist = dist, means = means, cor_items = cor_items)
write_json(out, dd("page_data.json"), digits = 5, auto_unbox = TRUE, na = "null", pretty = FALSE)
print(summ, digits = 3)
print(cor_items, digits = 3)
cat("GRM slopes:", round(pars[, "a"], 2), "\n")
