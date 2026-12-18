# IRW recipe: galupo_2026_{mgdm,gc,tp,gdt,na,it,ne,tcs,bis,sp,dass,tnc,ge}
#
# Source:  Galupo, M. P., Lindley, L., Clements, Z. A. et al. (2026), "An
#          integrated framework for conceptualizing and measuring gender
#          dysphoria: development and psychometric evaluation of the
#          Multidimensional Gender Dysphoria Measure", American Psychologist,
#          doi:10.1037/amp0001604.
#          Data: OSF project hpzcs, "Data.sav". https://osf.io/hpzcs/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  599 transgender and gender-diverse US adults. One table per item
#          set, named by the file's column prefix; items as answered, with
#          each set's "N/A" option set to NA:
#            _mgdm  g1-g83, the item pool of the Multidimensional Gender
#                   Dysphoria Measure, 1-6 (N/A = 0 dropped)
#            _gc    gc14-gc30, how often felt in relation to gender, 1-5
#                   (N/A = 0 dropped)
#            _tp    tp1-tp20, positive identity items, 1-7
#            _gdt   gdt1-gdt12, situations that bring on dysphoria, 1-5
#            _na, _it, _ne  three agreement sets (4, 8 and 7 items), 0-4
#            _tcs   Transgender Congruence Scale, 12 items, 1-5
#            _bis   satisfaction with 33 body parts, 1-5 (N/A = 0 dropped)
#            _sp    three social anxiety items, 0-4
#            _dass  DASS-21, 0-3
#            _tnc   28 coping items, 2-6 (N/A = 1 dropped)
#            _ge    six gender-congruence items, 1-7 (N/A = 0 dropped)
#          id = row number. cov_age.
# Left out: every other personal item (gender identity, sex assigned at
#          birth, intersex status, sexual identity, race, ethnicity, class,
#          place of residence, education), the transition-step questions,
#          eight unlabelled items (pred*) and the eating questions (ed1-ed12).

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/hpzcs/Data.sav", sha256 = "7236208f4e94aedf929e1c8e7f898af3dacac56be13632be50ae683ef4dc6385", url = osf_url("vbt9h"))

d <- haven::read_sav(raw)
id <- seq_len(nrow(d))
sets <- list(mgdm = c("g", 0), gc = c("gc", 0), tp = c("tp", NA), gdt = c("gdt", NA), na = c("na", NA),
             it = c("it", NA), ne = c("ne", NA), tcs = c("tcs", NA), bis = c("bis", 0), sp = c("sp", NA),
             dass = c("dass", NA), tnc = c("tnc", 1), ge = c("ge", 0))

expect <- list(
  "galupo_2026_mgdm" = list(rows = 48009, ids = 599, items = 83, resp_sum = 198256, resp_na = 0,
    sha256 = "7e13768f9becdc319960d4fd66e588745e9deee4e1206a0081457cce798b228d"),
  "galupo_2026_gc" = list(rows = 9836, ids = 599, items = 17, resp_sum = 26174, resp_na = 0,
    sha256 = "352b81a84b7e9895e8be9115e81c0200b3ff0c2fbd09c191eba901635683ce1f"),
  "galupo_2026_tp" = list(rows = 11934, ids = 599, items = 20, resp_sum = 61374, resp_na = 0,
    sha256 = "af4bcb47232705a51ee21d6faf16db8e6955800bc7d8d61f427d257b5adfcc70"),
  "galupo_2026_gdt" = list(rows = 7170, ids = 599, items = 12, resp_sum = 16420, resp_na = 0,
    sha256 = "14eff852e175a684dd156c00b0e86cf58ffe77ed71ae38461828a51167d61afd"),
  "galupo_2026_na" = list(rows = 2390, ids = 599, items = 4, resp_sum = 5561, resp_na = 0,
    sha256 = "e58789f4bff06eb363c92617e7fb1229a991db3d9f188fb65478e090287fec3a"),
  "galupo_2026_it" = list(rows = 4779, ids = 599, items = 8, resp_sum = 7495, resp_na = 0,
    sha256 = "924a0e0fe9e9f74261950f296eee09829d42b1492e605a8c5666c8cd8f889c9b"),
  "galupo_2026_ne" = list(rows = 4186, ids = 599, items = 7, resp_sum = 8885, resp_na = 0,
    sha256 = "c9c5cde5711754b38eb8666af4279867838987293834e1589b975fd6c0a5e1b4"),
  "galupo_2026_tcs" = list(rows = 7158, ids = 598, items = 12, resp_sum = 22862, resp_na = 0,
    sha256 = "165f22898e925495039a60d7211348afdc63b62f75cb201bb69676bed5b58091"),
  "galupo_2026_bis" = list(rows = 17583, ids = 598, items = 33, resp_sum = 51404, resp_na = 0,
    sha256 = "c93e0008c6b1140a8829fcdf3204ad4f91c10e5835f2ba42e7648289a25f2e9c"),
  "galupo_2026_sp" = list(rows = 1793, ids = 598, items = 3, resp_sum = 3906, resp_na = 0,
    sha256 = "67ada86aedb520e84acb9618537869e65607bf33affa051b2aeef5e905ec7b65"),
  "galupo_2026_dass" = list(rows = 12525, ids = 598, items = 21, resp_sum = 14041, resp_na = 0,
    sha256 = "f66d7f8f2c713cf4f9f2f95bad54ab3568a43282dc68014a4f76881452466e89"),
  "galupo_2026_tnc" = list(rows = 15932, ids = 596, items = 28, resp_sum = 61061, resp_na = 0,
    sha256 = "40f2c711f208745297bec64426cf954a639f258525dbd2cfc9af4d7cbd70116e"),
  "galupo_2026_ge" = list(rows = 3567, ids = 597, items = 6, resp_sum = 15808, resp_na = 0,
    sha256 = "dd7a9880ce01597fb181733a2f3aa56715f9f1ead67253136e59bade6f9de172")
)

for (t in names(sets)) {
  cols <- grep(paste0("^", sets[[t]][1], "[0-9]+$"), names(d), value = TRUE)
  x <- d
  for (v in cols) { y <- as.numeric(x[[v]]); y[y %in% as.numeric(sets[[t]][2])] <- NA; x[[v]] <- y }
  tab <- paste0("galupo_2026_", t)
  recipe_output(recipe_melt(x, cols, id, c(cov_age = "age")), tab, expect[[tab]])
}
