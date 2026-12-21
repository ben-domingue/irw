# IRW recipe: baez_2025_premenstrual_daily
#
# Source:  Baez, L. M., Heller, A. S. (2025), "Using Natural Spline Models to
#          Explore the Trajectories of Empirically Derived Domains of
#          Premenstrual Symptoms", Psychological Assessment
#          (doi:10.1037/pas0001356; preprint doi:10.2196/preprints.56971).
#          Data: OSF project fpu49, "cycle_spline_data.csv".
#          https://osf.io/fpu49/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  one intensive-longitudinal table: 85 people rating 13 premenstrual
#          symptoms (depressed, concentration, anxiety, appetite, sleep,
#          energy, tenderness, bloating, headache, pain, lability,
#          sensitivity, conflict) daily over up to three menstrual cycles,
#          0-5 as answered (3469 diary days; median 39 per person).
#          id = the file's subjectids. date = the diary's start time in
#          Unix seconds (the file gives minutes). cov_cycle (1-3),
#          cov_cycle_day (the file's standardised day relative to menses
#          onset, stdtimeline).
# Left out: the days counter and the symptom total.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/fpu49/cycle_spline_data.csv", sha256 = "8f4e2476bb45dea085c2d05293fb047d42f40bb576aada4a6b21205b633940e5", url = osf_url("3jvwc"))

d <- utils::read.csv(raw)
d$date <- as.numeric(as.POSIXct(d$StartDate, format = "%m/%d/%y %H:%M", tz = "UTC"))
stopifnot(!anyNA(d$date))
items <- c("depressed", "concentration", "anxiety", "appetite", "sleep", "energy", "tenderness",
           "bloating", "headache", "pain", "lability", "sensitivity", "conflict")
long <- do.call(rbind, lapply(items, function(i)
  data.frame(id = d$subjectids, item = i, resp = d[[i]], date = d$date,
             cov_cycle = d$cycle_num, cov_cycle_day = d$stdtimeline)))

expect <- list(
  "baez_2025_premenstrual_daily" = list(rows = 45097, ids = 85, items = 13, resp_sum = 33658, resp_na = 0,
    sha256 = "12b38361ba80f3a8f9edff805a66b167362365842b87af123f292e3f0e32dc79")
)

recipe_output(long[!is.na(long$resp), ], "baez_2025_premenstrual_daily", expect$baez_2025_premenstrual_daily)
