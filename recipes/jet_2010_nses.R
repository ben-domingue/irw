# IRW recipe: jet_2010_nses_literacy, jet_2010_nses_numeracy
#
# Source:  JET Education Services (2010), National Schools Effectiveness Study
#          2007-2009 (NSES), Version 1. Cape Town: DataFirst [distributor].
#          doi:10.25828/kwb8-cp19.
#          https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/694
# What:    a longitudinal study of a nationally representative sample of 268
#          South African schools in eight provinces (all but Gauteng),
#          following one cohort from grade 3 (2007) to grade 4 (2008) and
#          grade 5 (2009). The same paper literacy test (40 items) and
#          numeracy test (53 items), in English, were given in all three years
#          to every learner in the grade.
# Licence: CC BY 4.0, with DataFirst's download conditions: no attempt to
#          re-identify anyone, and send DataFirst a link to publications
#          based on the data. Cite JET Education Services and DataFirst.
# Why a recipe: the conditions bind whoever downloads from DataFirst, and an
#          IRW copy would pass the data on without them; the raw files also
#          carry learners' full dates of birth (left out here).
# Raw file: log in at DataFirst (free), open catalogue 694, "Get Microdata",
#          accept the terms, download the SPSS zip and put
#          nses-2007-2009-spss.zip in raw/nses/ (unzipping is not needed).
# Needs:   haven; about 1 GB of RAM.
# Output:  one table per subject, wave = 1 (2007, grade 3), 2 (2008, grade
#          4), 3 (2009, grade 5). id = JET's learner_id, which links the same
#          learner across waves (8,383 learners are in all three).
#            Multiple-choice items (4 options): resp 1 when the chosen option
#              is the key, else 0. Codes outside 1-4 (0, 5-9, 33, 66, 77, 99;
#              undocumented, mostly "not answered" or "invalid") score 0.
#            Open-ended items: resp is JET's marker score (0-1; 0-2 for
#              l27-l29 and l38-l40; 0-5 for l16-l18). Codes 6 and 8 score 1
#              and other codes above the maximum score 0, as JET scored them.
#            n45 and n46 in 2008 were recorded as right/wrong only, so
#              resp_raw is the score there and the chosen option elsewhere.
#            resp_raw is always the code recorded in the source.
#            Empty cells (not presented) have no row.
#          cluster_id = school_id; cov_female (gender; 99 = missing);
#          cov_province.
# Left out: l37 and n12 (their published key, 3, is contradicted by the data
#          in all three waves), dates of birth, the principal and teacher
#          questionnaires, weights and JET's scores.
# Verified: identical, cell by cell, to the package Santiago Rivadeneira
#          Quintero built for the IRW national exams collection (irw#3498)
#          from DataFirst's Stata files of the same release.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/nses/nses-2007-2009-spss.zip",
  sha256 = "0dae9119426525d4515c9c52a973d4b4bb93d22f2e630d9883fe3647682d8f81",
  how = paste("Log in at https://www.datafirst.uct.ac.za/dataportal/index.php/catalog/694,",
              "Get Microdata, download the SPSS zip, and put nses-2007-2009-spss.zip in raw/nses/."))

if (!requireNamespace("haven", quietly = TRUE)) stop("This recipe needs the haven package.", call. = FALSE)

# Keys for the multiple-choice items (the same in all waves); every other
# item is open-ended, with its maximum score below.
key <- c(l1 = 2, l2 = 1, l3 = 3, l4 = 3, l5 = 1, l6 = 2, l7 = 1, l8 = 2, l9 = 2, l10 = 4,
         l11 = 2, l14 = 4, l15 = 1, l19 = 2, l20 = 3, l21 = 2, l22 = 4, l23 = 3, l24 = 2,
         l30 = 3, l31 = 3, l32 = 4, l33 = 2, l34 = 3, l35 = 1, l36 = 3,
         n11 = 4, n13 = 2, n14 = 2, n16 = 3, n17 = 3, n44 = 2, n45 = 1, n46 = 1, n50 = 3,
         n53 = 2)
max_score <- c(l16 = 5, l17 = 5, l18 = 5, l27 = 2, l28 = 2, l29 = 2, l38 = 2, l39 = 2, l40 = 2)
items <- list(literacy = setdiff(paste0("l", 1:40), "l37"),
              numeracy = setdiff(paste0("n", 1:53), "n12"))

files <- c(`2007` = "RNE2007learner-principal_21022018.sav",
           `2008` = "RNE2008learner-principal-teacher_21022018.sav",
           `2009` = "RNE2009learner-principal-teacher_21022018.sav")
tmp <- tempfile("nses"); dir.create(tmp)
on.exit(unlink(tmp, recursive = TRUE), add = TRUE)
utils::unzip(raw, files = file.path("nses-2007-2009-spss", files), exdir = tmp, junkpaths = TRUE)

score <- function(item, code, year) {
  if (item %in% names(key)) {
    if (year == 2008 && item %in% c("n45", "n46")) return(code)  # recorded right/wrong
    return(as.numeric(code == key[[item]]))
  }
  m <- if (item %in% names(max_score)) max_score[[item]] else 1
  ifelse(code <= m, code, ifelse(code %in% c(6, 8), 1, 0))
}

long <- list(literacy = list(), numeracy = list())
for (w in 1:3) {
  y <- 2006 + w
  cols <- c("learner_id", paste0(c("school_id_", "gender_", "province_"), y),
            paste0(unlist(items), "_", y))
  d <- haven::zap_labels(haven::read_sav(file.path(tmp, files[[as.character(y)]]),
                                         encoding = "latin1", col_select = tidyselect::all_of(cols)))
  stopifnot(!anyDuplicated(d$learner_id))
  sex <- as.numeric(d[[paste0("gender_", y)]])
  stopifnot(all(sex %in% c(1, 2, 99, NA)))
  female <- ifelse(sex == 99, NA, as.integer(sex == 2))
  prov <- d[[paste0("province_", y)]]
  prov <- factor(prov, levels = unique(prov), labels = tools::toTitleCase(tolower(unique(prov))))
  for (subj in names(items)) {
    long[[subj]][[w]] <- do.call(rbind, lapply(items[[subj]], function(it) {
      code <- as.numeric(d[[paste0(it, "_", y)]])
      keep <- !is.na(code)
      data.frame(id = d$learner_id[keep], item = it,
                 resp = score(it, code[keep], y), resp_raw = code[keep], wave = w,
                 cluster_id = d[[paste0("school_id_", y)]][keep],
                 cov_female = female[keep], cov_province = as.character(prov[keep]),
                 stringsAsFactors = FALSE)
    }))
  }
}

expect <- list(
  "jet_2010_nses_literacy" = list(rows = 1763699, ids = 23203, items = 39, resp_sum = 703532, resp_na = 0,
    sha256 = "61ba53bdb756ba5b144c4893d71873b9539dba79e2eb4b912149c44278ff8609"),
  "jet_2010_nses_numeracy" = list(rows = 2351535, ids = 23203, items = 52, resp_sum = 836293, resp_na = 0,
    sha256 = "3f53a975eecb59ef74b7087cbcbe9157ac2865827f8048aec84107e99e6de8ee")
)

for (subj in names(items)) {
  table <- paste0("jet_2010_nses_", subj)
  recipe_output(do.call(rbind, long[[subj]]), table, expect[[table]])
}
