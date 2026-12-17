# IRW recipe: vidalarenas_2025_* (DSM-5 severity measures, four waves)
#
# Source:  Vidal-Arenas, V., Bravo, A., Ortet-Walker, J., Ortet, G., Ibáñez,
#          M. I., Mezquita, L. (2025), "Longitudinal Measurement Invariance of
#          the DSM-5 Anxiety and Depression Severity Measures", European
#          Journal of Psychological Assessment, doi:10.1027/1015-5759/a000791.
#          Data: OSF project jz4ge, "data_set_final_osf.sav".
#          https://osf.io/jz4ge/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  564 Spanish young adults, up to four waves (wave 1-4; 564, 359,
#          289 and about 275 people). One table per measure, items it1...:
#            _depression           9 items, 0-3 (PHQ-9 format)
#            _separation_anxiety, _specific_phobia, _social_anxiety, _panic,
#            _agoraphobia, _generalized_anxiety   10 items each, 0-4
#          (the DSM-5 dimensional anxiety scales). id = the file's ID, the
#          same person across waves. cov_sex (1 = male, 2 = female, wave 1),
#          cov_age (age at that wave).

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/jz4ge/data_set_final_osf.sav", sha256 = "206e9abd58110a7ccc22f41fe122e500fbd4a7f0a1b807553d6396daaaa1757f", url = osf_url("c49g8"))

d <- haven::read_sav(raw)
d[] <- lapply(d, haven::zap_labels)
scales <- c("depression", "separation_anxiety", "specific_phobia", "social_anxiety",
            "panic", "agoraphobia", "generalized_anxiety")

expect <- list(
  "vidalarenas_2025_depression" = list(rows = 13392, ids = 564, items = 9, resp_sum = 9721, resp_na = 0,
    sha256 = "5dc17dc90ef6d7060f0c7d3f5b15deb1323e5cf0eb6c389bfab2ba4e0aa59cc7"),
  "vidalarenas_2025_separation_anxiety" = list(rows = 14860, ids = 564, items = 10, resp_sum = 5266, resp_na = 0,
    sha256 = "f24dcf5b93310e2af87878f5a0119740278468c78d3d11606d2dc7780ede3b17"),
  "vidalarenas_2025_specific_phobia" = list(rows = 14860, ids = 564, items = 10, resp_sum = 11083, resp_na = 0,
    sha256 = "a12a607973cf93847df4845a0334afa5f23da0124b98d795a8580a506e9cec95"),
  "vidalarenas_2025_social_anxiety" = list(rows = 14860, ids = 564, items = 10, resp_sum = 8213, resp_na = 0,
    sha256 = "12563074cc7b50100d9a50300647461a78b10aa61d53f3ce72f48b62b55e809b"),
  "vidalarenas_2025_panic" = list(rows = 14860, ids = 564, items = 10, resp_sum = 4242, resp_na = 0,
    sha256 = "3435bf52390d39c449e0ede87d5a53a5197ff5d2ea92d972f071c80a6d2be6d8"),
  "vidalarenas_2025_agoraphobia" = list(rows = 14860, ids = 564, items = 10, resp_sum = 5190, resp_na = 0,
    sha256 = "ad9b1f191aeab9b44271d0f195c34dd96d6712b8bb0f62ff8c2ecec4ab396756"),
  "vidalarenas_2025_generalized_anxiety" = list(rows = 14860, ids = 564, items = 10, resp_sum = 9193, resp_na = 0,
    sha256 = "02e1c3ef7d736014fe3929c092a1366473320839d32c701f2ece7ffe3856cca6")
)

for (s in scales) {
  long <- do.call(rbind, lapply(1:4, function(w) {
    items <- grep(paste0("^W", w, "_", s, "_it[0-9]+$"), names(d), value = TRUE)
    recipe_melt(d, items, d$ID, c(cov_sex = "W1_sex_r", cov_age = paste0("W", w, "_age_r")),
                item_names = sub("^W[1-4]_.*_(it[0-9]+)$", "\\1", items), extra = data.frame(wave = w))
  }))
  tab <- paste0("vidalarenas_2025_", s)
  recipe_output(long, tab, expect[[tab]])
}
