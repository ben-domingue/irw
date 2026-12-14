##Naganuma (Hokkaido) residents' choices among green-infrastructure plans for the Maizuru flood-control basin
##(red-crowned crane habitat), discrete choice experiment, from
##Kim, H., Shoji, Y., Tsuge, T., Kubo, T., & Nakamura, F. (2021). Relational values help explain green infrastructure preferences: The case of
##managing crane habitat in Hokkaido, Japan. People and Nature, 3(4), 861-871. https://doi.org/10.1002/pan3.10231
##Data: Kim et al. (2021). Relational values help explain green infrastructure preferences [Data set]. Zenodo.
##https://doi.org/10.5281/zenodo.4876535 (CC0 1.0, record licence cc-zero).
##Files read: Kim_et_al_2021_NLOGIT_data.lpj (LIMDEP/NLOGIT project file, read as raw binary: 25 little-endian doubles
##per row, row-major, data block starting at byte 17337 after the variable-name table; 6,237 rows x 25 variables, which
##matches the README exactly) and Kim_et_al_2021_NLOGIT_data_README.txt (variable list).
##Usage: Rscript kim_2021.R <dir holding the .lpj> <output dir>
##
##Design (README + checks): 459 respondents, 7 versions (VERSION) of 5 choice sets, 3 alternatives per set (CHOICES =
##1, 2, 3; ASC = 1 on alternative 3). Some respondents answered fewer than 5 sets (README "- missing data"; 80 resp);
##PANEL equals the number of sets kept. Exactly one alternative chosen per set (checked).
##Alternative 3 carries constant levels in every set (crane status = reference, 25 ha, no bird-watching station,
##donation 0): the status quo / current state, modelled by the authors with its levels and an ASC. It is kept as
##profile 3 with those levels; whether the questionnaire showed it as a card with levels is not deposited (BEN: could
##instead be an opt-out). task = order of sets within respondent in the file (INFERRED: no set number is deposited;
##display order unknown); profile = CHOICES (recorded). trial_version = VERSION.
##CODED ATTRIBUTES (#3474). The Japanese questionnaire is not deposited (README: raw data on request) and the
##article was not reachable, so no displayed text is available; every attribute keeps the deposit's codes:
##  attr_crane_status_code: the README's effect coding ES1/ES2/ES3 collapsed to one column holding the name of the
##    dummy that is 1 ("ES1" = occasional occupancy, "ES2" = permanent occupancy, "ES3" = permanent occupancy +
##    breeding, per the README) or "ref" for the effect-coding reference (-1 on all three; the README does not name it;
##    it is the status-quo level and also occurs on designed alternatives).
##  attr_marsh_code: MARSH, wetland area in ha per the README (25/50/75/100/125).
##  attr_bws_code: BWS, establishment of a bird-watching station, effect-coded 1 = yes / -1 = no (README).
##  attr_donation_code: DONATION as deposited (0.1/0.5/1/2/5; status quo 0), "Amount of donation request (10-3)" --
##    i.e. in thousands; currency not stated.
##Outcome: choice (CHOICE, 1 = chosen), opt_out = no (status quo is a profile); question wording not deposited.
##Covariates: cov_q13_1..cov_q13_6 and cov_q14_1..cov_q14_6, 0/1 statements about green infrastructure benefits and
##harms (wording in the README; 1 = yes). Dropped: ID (row key), CHOICES/PANEL/ASC (structure). No exclusions applied
##(the deposit already holds the authors' 459 of 473 respondents; the 14 others are not deposited).
library(data.table)
a <- commandArgs(TRUE); raw <- a[1]; out <- a[2]
f <- file.path(raw, "Kim_et_al_2021_NLOGIT_data.lpj"); n <- 6237L; nv <- 25L
stopifnot(file.size(f) == 17337 + n * nv * 8)
con <- file(f, "rb"); invisible(readBin(con, "raw", 17337)); v <- readBin(con, "double", n * nv, size = 8, endian = "little"); close(con)
nm <- c("ID", "RID", "VERSION", "CHOICE", "CHOICES", "PANEL", "ASC", "ES1", "ES2", "ES3", "MARSH", "BWS", "DONATION",
        paste0("Q13_", 1:6), paste0("Q14_", 1:6))
d <- as.data.table(matrix(v, ncol = nv, byrow = TRUE, dimnames = list(NULL, nm)))
stopifnot(all(d$CHOICES == rep(1:3, n / 3)), all((d$ASC == 1) == (d$CHOICES == 3)), uniqueN(d$RID) == 459L)
d[, set := rep(seq_len(n / 3), each = 3)]
stopifnot(d[, uniqueN(RID), set][, all(V1 == 1L)], d[, sum(CHOICE), set][, all(V1 == 1)])
d[CHOICES == 3, stopifnot(all(ES1 == -1 & ES2 == -1 & ES3 == -1 & MARSH == 25 & BWS == -1 & DONATION == 0))]
es <- d[, .(ES1, ES2, ES3)]
d[, crane := fcase(ES1 == 1 & ES2 == 0 & ES3 == 0, "ES1", ES1 == 0 & ES2 == 1 & ES3 == 0, "ES2",
                   ES1 == 0 & ES2 == 0 & ES3 == 1, "ES3", ES1 == -1 & ES2 == -1 & ES3 == -1, "ref")]
stopifnot(!anyNA(d$crane), all(d$BWS %in% c(-1, 1)))
d[, id := match(RID, sort(unique(RID)))]
d[, task := frank(set, ties.method = "dense"), id]
stopifnot(d[, max(task), id][, all(V1 <= 5L)], d[, .(p = PANEL[1], k = max(task)), id][, all(p == k)])
o <- d[, .(id, task, profile = as.integer(CHOICES), choice = as.integer(CHOICE), attr_crane_status_code = crane,
           attr_marsh_code = as.integer(MARSH), attr_bws_code = as.integer(BWS), attr_donation_code = DONATION,
           trial_version = as.integer(VERSION))]
for (k in c(paste0("Q13_", 1:6), paste0("Q14_", 1:6))) { stopifnot(d[, uniqueN(get(k)), id][, all(V1 == 1L)]); set(o, j = paste0("cov_", tolower(k)), value = as.integer(d[[k]])) }
setorder(o, id, task, profile)
fwrite(o, file.path(out, "kim_2021_crane_habitat.csv"))
cat(nrow(o), uniqueN(o$id), o[choice == 1, table(profile)], "\n")
