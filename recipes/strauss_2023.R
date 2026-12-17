# IRW recipe: strauss_2023_microproms
#
# Source:  Strauss, H., Reiche, S., Dick, M., Zentner, M. (2023), "Online
#          assessment of musical ability in 10 minutes: Development and
#          validation of the Micro-PROMS", Behavior Research Methods,
#          doi:10.3758/s13428-023-02130-4.
#          Data: OSF project au6m5, "MicroPROMS_data_S1.sav".
#          https://osf.io/au6m5/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically. Only Study 1 is used: the Study 2 and
#          Study 3 files on the project hold participants' IP addresses (and,
#          in Study 2, e-mail addresses), so IRW does not point users at them.
# Output:  one table: 280 adults, 32 PROMS trials (M = melody, Ti = timbre,
#          B = beat, TU = tuning, R = rhythm, TE = tempo, P = pitch; names as
#          in the file). Each trial was answered on a five-option
#          same/different scale with confidence; the file's own scoring
#          (*_cod: 1 = correct and sure, 0.5 = correct but unsure, 0 = wrong or
#          "don't know") is recoded 2 / 1 / 0. Participants were assigned one of
#          four versions (cov_version: 1 = Fixed5, 2 = Random5, 3 = Fixed7,
#          4 = Random7), so each answered a subset of trials.
#          id = row number. cov_gender (1 = male, 2 = female), cov_age,
#          cov_music_training (the file's composite training score).
# Left out: completion dates, instrument and degree details, and the
#          signal-detection and total scores.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/au6m5/MicroPROMS_data_S1.sav", sha256 = "0ba7442f8b0cf2835ab6f96f19d6db258b5a876eb3d523c6233faf52eeb72122", url = osf_url("5ke28"))

d <- haven::read_sav(raw)
d[] <- lapply(d, haven::zap_labels)
cod <- grep("_cod$", names(d), value = TRUE)
d[cod] <- lapply(d[cod], function(v) as.numeric(v) * 2)
covs <- c(cov_version = "version", cov_gender = "Gender", cov_age = "Age", cov_music_training = "music_training")

expect <- list(
  "strauss_2023_microproms" = list(rows = 6001, ids = 280, items = 32, resp_sum = 8575, resp_na = 0,
    sha256 = "da954f5af3a4aa49a389a31cb2d333e3dcab223c81b4b4b92a78ece1e4faeff0")
)

recipe_output(recipe_melt(d, cod, seq_len(nrow(d)), covs, item_names = sub("_cod$", "", cod)),
              "strauss_2023_microproms", expect$strauss_2023_microproms)
