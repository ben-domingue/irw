# IRW recipe: correll_2024_face_recognition
#
# Source:  Correll, J., Quarenta, J., Palma, T., Singh, B. et al. (2024),
#          "Nonlinear relationships between eye gaze and recognition accuracy
#          for ethnic ingroup and outgroup faces", Journal of Personality and
#          Social Psychology, doi:10.1037/pspa0000395.
#          Data: OSF component fe3yg (Study 3) of project x59sw,
#          "OSF_study3data_10_2023.csv". https://osf.io/fe3yg/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically. Study 1 (component f9pxy) has 41
#          participants, under IRW's floor, and is not used.
# Output:  one table: 150 participants' recognition ratings of the studied
#          faces (64 Chicago Face Database models; item = model, e.g.
#          CFD-BF-034). The file centres the 6-point old/new confidence
#          rating at 0 (rec6, -2.5 to 2.5); resp = rec6 + 3.5, so 1-6 with 6
#          = most confident the face was seen before. Each participant rated
#          25-32 faces. id = order of first appearance of the file's
#          ResponseId. Person covariates: cov_age, cov_race (participant race
#          codes as in the file). Trial covariates: cov_face_race (B, W),
#          cov_set (a-d), cov_eye_exposure (eye_ex), cov_encode_time
#          (encode_time; the manipulated study duration level).
# Left out: the analysis contrasts and the lure-rating summary.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/fe3yg/OSF_study3data_10_2023.csv", sha256 = "095bb8e937770e485bd6a3d873f8f9f8a89323358cb3edd6e41f7eeadba9e925", url = osf_url("r75ym"))

d <- utils::read.csv(raw, stringsAsFactors = FALSE)
out <- data.frame(id = match(d$ResponseId, unique(d$ResponseId)), item = d$model, resp = d$rec6 + 3.5,
                  cov_age = d$age, cov_race = d$prace, cov_face_race = d$trace, cov_set = d$set,
                  cov_eye_exposure = d$eye_ex, cov_encode_time = d$encode_time, stringsAsFactors = FALSE)

expect <- list(
  "correll_2024_face_recognition" = list(rows = 4294, ids = 150, items = 64, resp_sum = 15716, resp_na = 0,
    sha256 = "32da1d5159d16ea900aab8e867d98aee58ec02ac95765da33a819d2f37f3732a")
)

recipe_output(out[!is.na(out$resp), ], "correll_2024_face_recognition", expect$correll_2024_face_recognition)
