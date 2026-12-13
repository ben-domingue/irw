##COVID-19 intensive-care triage conjoint (patient pairs) from
##Stoetzer, L. F., Munzert, S., Lowe, W., Cali, B., Gohdes, A. R., Helbling, M., Maxwell, R., &
##Traunmueller, R. (2023). Affective partisan polarization and moral dilemmas during the COVID-19
##pandemic. Political Science Research and Methods, 11(2), 429-436.
##https://doi.org/10.1017/psrm.2022.13
##Replication data: Harvard Dataverse doi:10.7910/DVN/SURAOE, CC0 1.0. File read: dat_cnj.RDS
##(long conjoint file). Read as text: README.text, 03_analyse-cnj.R, 02_descriptives.R; dat_wide.RDS
##inspected only for the interview language per country (Q_Language; it has no key to dat_cnj).
##Design facts from the OSF preprint (doi:10.31219/osf.io/r32fa), pp. 4-6.
##Usage: Rscript stoetzer_2023.R <raw dir> <output dir>
##
##6,415 respondents from a commercial access panel (Respondi) with age/gender/education quotas,
##August 2020: USA 1,078, Germany 2,044, Italy 1,103, Poland 1,097, Brazil 1,093.
##SPLIT BY COUNTRY (#3536, 2026-11-15): one table per country, stoetzer_2023_covid_triage_<iso2> (de, us, pl,
##it, br), replacing the pooled stoetzer_2023_covid_triage (the authors pool the five countries, "Countries
##combined"), because the level text differs by country: attr_partisanship names each country's own two
##parties (US Republican/Democrat, Germany AfD/Greens, Italy Lega/Italia Viva, Poland PiS/PO, Brazil PSL/PT).
##Respondents with an answered pair: de 1,936, us 1,042, pl 1,034, it 1,020, br 1,015. dat_cnj.RDS
##stacks every row twice (once under its country, once under "Countries combined"); only the
##country rows are kept. Interview language (dat_wide Q_Language): EN, DE, IT, PL, PT-BR.
##Task: respondents imagine COVID-19 overwhelms intensive care and choose which of two patients to
##prioritize (choice = y; preprint p.5: "asks them which of the two they would prioritize"; exact
##wording not deposited), 4 pairs (task = time, profile = cand a/b, both recorded). Forced choice:
##2,053 of 25,660 pairs have no answer (y NA on both). Those the respondent is known to have reached are kept with
##choice NA (#3681; all were omitted until 2026-12-13): a later pair was answered, or the attention check about the
##conjoint (cjattcheck), asked after it, was. The others may not have been shown and are left out (the script prints both counts).
##Respondents who answered no pair are numbered after the others, so existing ids are unchanged.
##Attributes (level text = the deposit's English labels, not the translated screen text): age
##(27/42/61/76; the preprint says 21, the data say 27), gender, children, job, arrival at the
##hospital, survival chance, partisanship (authors' labels "Left PID (Democrat)", "Right PID
##(AfD)", "No PID"). Restriction: arrival is randomized for patient A only and patient B's level
##follows (First <-> Second, Same time <-> Same time; preprint fn 5, verified in the data).
##Attribute order randomized per respondent, constant across tasks, not recorded.
##Covariates: cov_party_id (resp_pid: the respondent's party identification in the authors' coding
##relative to the country's two conjoint parties, e.g. "Left PID (Democrat)", "Right PID (PiS)",
##"No PID", "No/Other PID"; text as deposited); cov_age (age_resp, age in years, 18-80; the
##authors' variable, presumably from dat_wide's coded birthyear item "What is your year of birth?");
##cov_gender_code (male, 0/1, kept as codes: 1 = male, verified against dat_wide.RDS gender, value
##labels 1 = Male, 2 = Female, 3 = Other, whose per-country Male counts equal male == 1 exactly;
##0 pools Female and Other (14 respondents), so it cannot be mapped to female/other);
##cov_children_household; cov_attention_pass (cjattcheck, 1 = passed; the authors' 02_descriptives.R
##tabulates it as "Passed Attention Check" (appendix table 4); a check on the conjoint's survival-rate
##attribute; NA for 289 respondents). Dropped: `weight` (constant within country: a country-size weight for the pooled
##estimate, not a survey weight), partisanship1/2 and resp_pid1/2 (dummies), affective_pol and
##resp_pview1/2 (derived/ambiguous: their variable labels name the German CDU/CSU for every
##country), and ResponseId (re-keyed; it was already a country_n index).
library(data.table)
a <- commandArgs(TRUE); raw <- a[1]; out <- a[2]
x <- as.data.table(readRDS(file.path(raw, "dat_cnj.RDS")))
x <- x[Cntry != "Countries combined"]
x[, last := max(0, time[!is.na(y)]), ResponseId]
keep <- x[, !is.na(y) | time < last | !is.na(cjattcheck)]
cat("unanswered pairs kept:", sum(keep & is.na(x$y)) / 2, " left out:", sum(!keep) / 2, "\n")
x <- x[keep]
d <- data.table(rid = x$ResponseId, task = as.integer(x$time), profile = match(x$cand, c("a", "b")),
                choice = as.integer(x$y), attr_age = x$age, attr_gender = x$gender, attr_children = x$child,
                attr_job = x$job, attr_arrival = x$arrival, attr_survival_chance = x$chance,
                attr_partisanship = as.character(x$partisanship),
                cov_country = x$Cntry, cov_party_id = x$resp_pid, cov_age = as.integer(x$age_resp),
                cov_gender_code = as.integer(x$male), cov_children_household = as.integer(x$children_household),
                cov_attention_pass = as.integer(x$cjattcheck))
stopifnot(d[, .(s = sum(choice), n = .N), .(rid, task)][, all((is.na(s) | s == 1) & n == 2)], !anyNA(d[, .SD, .SDcols = patterns("^attr_")]))
ctry <- c(USA = 1, Germany = 2, Italy = 3, Poland = 4, Brazil = 5)
d[, k1 := ctry[cov_country]][, k2 := as.integer(sub(".*_", "", rid))]
d[, none := all(is.na(choice)), rid]
setorder(d, none, k1, k2, task, profile)
d[, id := rleid(rid)][, c("rid", "k1", "k2", "none") := NULL]
setcolorder(d, c("id", "task", "profile"))
iso <- c(Germany = "de", USA = "us", Poland = "pl", Italy = "it", Brazil = "br")
stopifnot(all(d$cov_country %in% names(iso)), all(names(iso) %in% d$cov_country))
nw <- sum(vapply(names(iso), function(cn) { x <- d[cov_country == cn]
  fwrite(x, file.path(out, paste0("stoetzer_2023_covid_triage_", iso[[cn]], ".csv"))); nrow(x) }, 0L))
stopifnot(nw == nrow(d))
