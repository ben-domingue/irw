##Carbon dioxide storage plans: conjoint in Switzerland and China, from
##Joon, K., Wang, Z., Patt, A., & Troendle, T. (2026). Data related to manuscript [Data set]. Zenodo.
##https://doi.org/10.5281/zenodo.24825148, CC BY 4.0. Files read: ccs_conjoint_CH_240225_1004.csv, ccs_conjoint_CN_240225_1752.csv;
##wording from survey-instrument-ch-eng.pdf and survey-instrument-cn-chi.pdf.
##Usage: Rscript joon_2026.R <dir with the files> <output dir>
##
##6 tasks x 2 plans. choice = "Suppose you had to decide between the two plans" (forced, no opt-out). rating = "If Plan 1 [2] were
##to be implemented today, would you be opposed or in favor of it?" (0 opposed, 1 in favor), asked of each plan.
##ONE TABLE PER COUNTRY: other languages and levels (municipality / canton; city / province).
##LEVEL TEXT as displayed, from the Qualtrics fields c<task>_atr<row>_*: German, French or English (CH, cov_language), Chinese (CN).
##The attribute label was the beginning of a sentence that the level completes ("CCS wird angewendet bei" + "Gasbefeuerten
##Kraftwerken").
##SEVEN attributes, SIX rows: each respondent saw either the source of the carbon dioxide or the purpose of the project, never
##both, in all six tasks; the other is "(not shown)". Row order is one random order per respondent (attrpos_*).
##One Chinese respondent has no recorded levels in any task and is left out (1,495 of 1,496).
##The deposit holds complete, valid responses only: everyone passed the three attention checks, so no cov_attention_pass.
##Canton / province, income and exact dates are in the deposit and not kept.
##cov_language uses SelectedLanguage. Chinese levels: city = "your city", province = "your province".
suppressMessages(library(data.table))
a <- commandArgs(TRUE)
key <- list(
  industry = c("CCS wird angewendet bei", "Le CSC est appliqu\u00e9 aux", "CCS is applied to", "\u78b3\u6355\u96c6\u4e0e\u5c01\u5b58\u88ab\u5e94\u7528\u5728"),
  storage_location = c("Das Kohlendioxid wird gespeichert in", "Le dioxyde de carbone est stock\u00e9 dans", "The carbon dioxide is stored in", "\u4e8c\u6c27\u5316\u78b3\u88ab\u50a8\u5b58\u5728"),
  location_reason = c("Dieser Standort wurde gew\u00e4hlt, weil er", "Cet endroit a \u00e9t\u00e9 choisi parce qu\u2019il", "This location was chosen because it", "\u9009\u62e9\u50a8\u5b58\u5728\u8fd9\u91cc\u662f\u56e0\u4e3a"),
  co2_source = c("Das gespeicherte Kohlendioxid stammt aus", "Le dioxyde de carbone stock\u00e9 proviendra", "The carbon dioxide stored will come from", "\u50a8\u5b58\u7684\u4e8c\u6c27\u5316\u78b3\u6765\u81ea"),
  purpose = c("Der Zweck des Kohlendioxid-Speicherprojekts ist", "L\u2019objectif du projet de stockage du dioxyde de carbone est", "The purpose of carbon dioxide storage project is", "\u50a8\u5b58\u4e8c\u6c27\u5316\u78b3\u7684\u76ee\u7684\u662f"),
  cost_bearer = c("Die Kosten f\u00fcr die Lagerung tr\u00e4gt", "Les frais de stockage seront \u00e0 la charge de", "The cost of storage will be borne by", "\u50a8\u5b58\u8d39\u7528\u7531\u8c01\u6765\u627f\u62c5"),
  public_involvement = c("Bei Entscheidungen \u00fcber Speicherprojekte werden Sie", "Dans les d\u00e9cisions concernant les projets de stockage, vous allez", "In decisions about storage projects, you will", "\u5728\u50a8\u5b58\u9879\u76ee\u7684\u51b3\u7b56\u4e2d\uff0c\u60a8\u5c06"))
lab <- setNames(rep(names(key), lengths(key)), unlist(key))
for (iso in c("ch", "cn")) {
  p <- list.files(a[1], paste0("^ccs_conjoint_", toupper(iso)), full.names = TRUE); stopifnot(length(p) == 1)
  x <- fread(p, encoding = "UTF-8", colClasses = "character", na.strings = "")[-1]; x <- x[!startsWith(StartDate, "{")]; x[, id := .I]
  stopifnot(nrow(x) == c(ch = 1456, cn = 1496)[[iso]], all(x$Finished == "True"))
  o <- if (iso == "ch") 5L else 0L
  y <- rbindlist(lapply(1:6, function(t) rbindlist(lapply(1:2, function(k) rbindlist(lapply(1:6, function(r)
    data.table(id = x$id, task = t, profile = k, pos = r, name = x[[sprintf("c%d_atr%d_name", t, r)]], level = trimws(x[[sprintf("c%d_atr%d_p%d", t, r, k)]]),
      pick = x[[sprintf("%d_conjoint_choose12", t + o)]], fav = x[[sprintf("%d_conjoint_plan%d", t + o, k)]])))))))
  none <- y[, all(is.na(level)), id][V1 == TRUE, id]; stopifnot(length(none) == c(ch = 0, cn = 1)[[iso]]); y <- y[!id %in% none]
  y[, attr := lab[name]]; stopifnot(!anyNA(y$attr), !anyNA(y$level), !anyNA(y$pick), !anyNA(y$fav))
  w <- dcast(y, id + task + profile + pick + fav ~ attr, value.var = "level"); q <- dcast(y, id + task + profile ~ attr, value.var = "pos")
  stopifnot(w[, all(is.na(co2_source) != is.na(purpose))], w[, uniqueN(is.na(purpose)), id][, all(V1 == 1)], identical(w$id, q$id))
  for (k in c("co2_source", "purpose")) set(w, which(is.na(w[[k]])), k, "(not shown)")
  n <- names(key); r <- x[match(w$id, id)]
  d <- cbind(w[, .(id = match(id, sort(unique(id))), task, profile, choice = as.integer(pick == paste("Plan", profile)), rating = as.integer(fav == "In favor"))],
    setnames(w[, ..n], paste0("attr_", n)), setnames(q[, ..n], paste0("attrpos_", n)),
    r[, .(cov_gender = c(Male = "male", Female = "female", "Non-binary / third gender" = "other")[gender], cov_age_group = age,
      cov_education = trimws(if (iso == "ch") education_degree else education), cov_duration_sec = as.integer(`Duration (in seconds)`), cov_living_area = living_area,
      cov_ccs_heard = ccs_heard, cov_ccs_support = ccs_support, cov_ccs_important = ccs_important, cov_community_over_climate = community_interest,
      cov_global_benefit_over_local_risk = global_interest, cov_climate_changing = climate_heard, cov_climate_worried = climate_worried, cov_net_zero_target_sufficient = net_zero_question,
      cov_immigration_threat = galtan_1, cov_jobs_men_first = galtan_2, cov_benefits_too_costly = lreco_1, cov_differences_should_be_small = lreco_2,
      cov_state_reduce_income_gap = lreco_3, cov_give_income_against_pollution = socio_ecological_1, cov_man_dominates_nature = socio_ecological_2)])
  if (iso == "ch") d[, `:=`(cov_language = tolower(r$SelectedLanguage), cov_language_region = r$language_region, cov_citizen = r$swiss_citizen, cov_left_right = as.integer(r$political_position_1))]
  stopifnot(d[, sum(choice), .(id, task)][, all(V1 == 1)], !anyNA(d$rating), !anyNA(d$cov_gender))
  setorder(d, id, task, profile); fwrite(d, file.path(a[2], sprintf("joon_2026_co2_storage_%s.csv", iso)))
}
