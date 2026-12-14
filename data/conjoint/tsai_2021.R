##Choice between two hypothetical local officials (anticorruption punishment, elections, welfare, growth, and in Studies 2-3
##moral and competence cues), three conjoint studies in China, from
##Tsai, L. L., Trinh, M. D., & Liu, S. (2021). What makes anticorruption punishment popular? Individual-level evidence from
##China. The Journal of Politics, 84(1). https://doi.org/10.1086/715252
##Data: Tsai, L., Trinh, M., & Liu, S. (2020). Replication Data for: What Makes Anticorruption Punishment Popular?
##Harvard Dataverse. https://doi.org/10.7910/DVN/XTRWKG (CC0 1.0; no terms, no restricted files).
##Files read: TsaiTrinhLiu_Replication.RData (objects fujian = Study 1, beijing = Study 2, online = Study 3).
##replication_code.R and helper_functions.R were read as text only (never run).
##Usage: Rscript tsai_2021.R <dir holding the .RData> <output dir>
##
##Tables (separate samples and attribute sets, analysed separately by the authors -> one table per study):
##  tsai_2021_anticorruption_fujian  Study 1, rural Fujian face-to-face survey, 4 attributes, 5 rounds.
##  tsai_2021_anticorruption_beijing Study 2, rural Beijing face-to-face survey, 6 attributes, 6 rounds.
##  tsai_2021_anticorruption_online  Study 3, online national sample, 6 attributes, 6 rounds.
##task = `round` ("Round number"), profile = `candidate` a -> 1, b -> 2 ("Candidate number (1/A vs. 2/B)"), both recorded.
##
##CODED ATTRIBUTES (#3474). The deposit has no README or codebook. The article (pp. 2-3) says what each attribute signals, and that
##it was shown as a "predefined statement" with a cartoon; the exact text is in online appendix B, not consulted. Every attribute is a 0/1 variable with exactly two values and the authors analyse each one as a
##single binary treatment (replication_code.R: amce.sub(... variables = c("punishment","growth","dibao","election"),
##labels = c("Punishment","Growth","Welfare","Election")); mediators "moral", "competence"), so the codes stand
##one-to-one for two displayed levels. Kept as deposited, named after the deposit's variables:
##  attr_punishment_code (authors' label "Punishment"; the omitted-attribute rating calls it "Supervision"),
##  attr_election_code ("Election"), attr_dibao_code ("Welfare"; dibao = minimum livelihood guarantee),
##  attr_growth_code ("Growth"), attr_moral_code, attr_competence_code (Studies 2-3 only).
##  1 = the cue is present / favourable by the variable name and the authors' treatment coding; the exact text of
##  either level is unknown.
##REPEATED PROFILES (Studies 2-3). The article: "Instead of rerandomizing the profiles, we presented each respondent with the same
##profiles in all six rounds, but at each round we hid some of the attributes and shuffled the remaining ones". The deposit agrees:
##every attribute keeps its value across rounds for the same respondent and candidate (Study 2 all; Study 3 over 99%). So rounds 2-6
##are NOT independent tasks: task-order, consistency and heterogeneity analyses should use round 1 only. trial_repeat_of is not
##used, because the later rounds show fewer attributes and respondents were not told they were repeats. Study 1 drew new profiles
##every round.
##Mediation design (Studies 2-3): by round, attributes are left off the profile by design -- round 1 all six shown;
##round 2 one of punishment/election/dibao/growth omitted; rounds 3-4 moral or competence omitted; round 5 two of
##the first four omitted; round 6 moral and competence both omitted (the authors' "4-attribute round",
##exp_id_joint). Evidence: the omitted attribute is NA in the deposit, and for it the respondent was asked a guess
##(variables rate_<attr>, labelled "Score for <attr> when <attr> is omitted"). An omitted attribute is stored as
##"(not shown)". Tasks dropped as inconsistent with that design (counted below): an attribute with a stored value
##whose "when omitted" score is also filled; a round whose number of NA attributes does not match the round's design;
##tasks with every attribute NA. Exception: 109 Study-3 round-1 tasks have a vote but no attribute values. Round 1 shows all six
##attributes and the profiles are the same in every round, so their levels are filled from the respondent's later rounds where
##all six are known and constant there (count printed); the rest stay out.
##Outcome: choice = `vote` ("Voted for", 1 = this profile chosen); exactly one profile chosen per task (checked);
##opt_out = no; question wording: asked "who they would prefer to have serving in their own township" (article p. 2, paraphrase).
##Unanswered tasks (#3681): kept with choice = NA when their attributes are stored and the respondent answered a later round; the
##others (no later answer, or attributes not stored) are left out, as the source does not show that they were seen or what was in them.
##Dropped outcomes: `rate` ("Rating"; 1-5 in Study 1, 1-10 in Studies 2-3) and rate_<attr> (1-4) -- no source gives
##their wording, anchors or direction, and the authors' code never uses them.
##Covariates (as deposited; refusals/labels as in the source): cov_age (ages < 16 set to NA: Study 2 has e.g. 3), cov_gender (female/male), cov_education
##(answer text, "0 - " style prefixes as deposited), cov_marital, cov_hukou_vil, cov_hukou_type, cov_ethnic,
##cov_ccp_member (CCP membership; not party identification), cov_consume_hhold, cov_hhold_size, cov_township
##(face-to-face studies), cov_consume_ind (Study 1), cov_province_code (Study 3, unlabelled code).
##Dropped: village and province_city (finer location), age_cat and education_cat (derived), exp_id_* (analysis
##flags derivable from the round), resp_cand (key). resp_id is a study-specific integer (not a platform id),
##re-keyed to 1..N. No exclusions applied; the authors' code applies none either.
##Counts vs the article: Study 1 n = 320 and "six different rounds"; the deposit has 319 respondents with an id and five rounds.
##Study 2 n = 892; the deposit has 897. Study 3 is in the online appendix; the deposit has 1,169.
library(data.table)
a <- commandArgs(TRUE); raw <- a[1]; out <- a[2]
e <- new.env(); stopifnot(setequal(load(file.path(raw, "TsaiTrinhLiu_Replication.RData"), envir = e),
                                   c("beijing", "online", "fujian")))
tx <- function(x) if (is.factor(x)) as.character(x) else x
build <- function(obj, at, design, tab, covs) {
  d <- as.data.table(lapply(e[[obj]], function(x) { attributes(x) <- attributes(x)[intersect(names(attributes(x)), c("levels", "class"))]; tx(x) }))
  d <- d[!is.na(resp_id)]
  n0 <- uniqueN(d[, .(resp_id, round)])
  d[, nna := rowSums(is.na(.SD)), .SDcols = at]
  rx <- intersect(paste0("rate_", at), names(d))
  d[, clash := 0L]
  for (k in at) if (paste0("rate_", k) %in% rx) d[!is.na(get(k)) & !is.na(get(paste0("rate_", k))), clash := 1L]
  d[, pat := do.call(paste0, lapply(.SD, function(x) ifelse(is.na(x), "N", "x"))), .SDcols = at]
  ## Study 3, round 1: fill attributes from the same respondent's later rounds (same profiles; see header)
  if (length(at) == 6L) {
    kn <- melt(d[nna < 6L, c("resp_id", "candidate", at), with = FALSE], id.vars = 1:2, variable.name = "k", variable.factor = FALSE)[!is.na(value)]
    kn <- kn[, .(n = uniqueN(value), value = value[1]), .(resp_id, candidate, k)]
    ok <- kn[, .(good = .N == 12L && all(n == 1L)), resp_id][good == TRUE, resp_id]
    r1 <- d[, all(nna == 6L) && !anyNA(vote) && round[1] == 1, .(resp_id, round)][V1 == TRUE & resp_id %in% ok, resp_id]
    w <- dcast(kn[resp_id %in% r1], resp_id + candidate ~ k, value.var = "value")
    for (k in at) d[round == 1 & resp_id %in% r1, (k) := w[.SD, on = .(resp_id, candidate), get(k)], .SDcols = c("resp_id", "candidate")]
    d[round == 1 & resp_id %in% r1, nna := 0L]
    cat(tab, ": round-1 tasks filled from later rounds", length(r1), "\n")
  }
  d[, last := if (all(is.na(vote))) -Inf else max(round[!is.na(vote)]), resp_id]
  bad <- d[, .(bad = uniqueN(is.na(vote)) > 1L || (anyNA(vote) && round[1] > last[1]) || any(nna == length(at)) || any(clash == 1L) || uniqueN(pat) > 1L ||
                 !(pat[1] %in% design[[as.character(round[1])]])), .(resp_id, round)]
  cat(tab, ": tasks", n0, "dropped", sum(bad$bad), "\n")
  d <- d[bad[bad == FALSE, .(resp_id, round)], on = .(resp_id, round)]
  stopifnot(d[, .N, .(resp_id, round)][, all(N == 2L)], d[, sum(vote), .(resp_id, round)][, all(is.na(V1) | V1 == 1L)],
            all(d$candidate %in% c("a", "b")))
  o <- d[, .(id = match(resp_id, sort(unique(resp_id))), task = as.integer(round),
             profile = match(candidate, c("a", "b")), choice = as.integer(vote))]
  for (k in at) { v <- d[[k]]; stopifnot(all(v %in% c(0, 1, NA))); set(o, j = paste0("attr_", k, "_code"), value = ifelse(is.na(v), "(not shown)", as.character(as.integer(v)))) }
  for (k in names(covs)) set(o, j = k, value = covs[[k]](d))
  setorder(o, id, task, profile)
  fwrite(o, file.path(out, paste0(tab, ".csv")))
  cat(tab, nrow(o), uniqueN(o$id), "unanswered tasks kept", o[profile == 1L, sum(is.na(choice))], "\n")
}
g <- function(x) tolower(x)
base <- list(cov_age = function(d) { x <- as.integer(d$age); ifelse(x >= 16L & x <= 110L, x, NA_integer_) }, cov_gender = function(d) g(d$gender),
             cov_education = function(d) d$education, cov_ccp_member = function(d) d$party,
             cov_consume_hhold = function(d) d$consume_hhold)
f2f <- c(base, list(cov_marital = function(d) d$marital, cov_hukou_vil = function(d) d$hukou_vil,
                    cov_hukou_type = function(d) d$hukou_type, cov_ethnic = function(d) d$ethnic,
                    cov_hhold_size = function(d) d$hhold_size, cov_township = function(d) d$township))
a4 <- c("punishment", "election", "dibao", "growth"); a6 <- c(a4, "moral", "competence")
p6 <- function(na) { s <- rep("x", 6); s[na] <- "N"; paste(s, collapse = "") }
d6 <- list("1" = p6(integer()), "2" = sapply(1:4, p6), "3" = c(p6(5), p6(6)), "4" = c(p6(5), p6(6)),
           "5" = apply(combn(4, 2), 2, p6), "6" = p6(5:6))
build("fujian", a4, setNames(rep(list("xxxx"), 5), 1:5), "tsai_2021_anticorruption_fujian",
      c(f2f, list(cov_consume_ind = function(d) d$consume_ind)))
build("beijing", a6, d6, "tsai_2021_anticorruption_beijing", f2f)
build("online", a6, d6, "tsai_2021_anticorruption_online",
      c(base, list(cov_province_code = function(d) d$province)))
