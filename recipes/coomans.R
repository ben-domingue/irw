# IRW recipe: coomansaddition, coomansdivision, coomansletterchaos,
#             coomansmultiplication, coomansset, coomanssubtraction
#
# Source:  Coomans, F., Hofman, A., Brinkhuis, M., van der Maas, H. L. J., &
#          Maris, G. (2016). Distinguishing fast and slow processes in
#          accuracy-response time data. PLoS ONE 11(5): e0155149.
#          Data: https://osf.io/pbuvj/ (Math Garden / Rekentuin logs).
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost a reformatted copy.
# Raw files: six .RData files, 85 MB in all (downloaded automatically).
# Needs:   R >= 4.5 (or the digest package).
# Output:  six IRW-format CSVs. One row per child x item: the first attempt
#          only (by day; ties keep the source's row order). resp = correct
#          (0/1); rt in seconds; date = seconds since the first day in that
#          game's data (relative, day resolution).

source("irw_recipe_helpers.R", local = TRUE)

games <- list(
  addition       = list(osf = "a9vr8", sha256 = "e95bdd7c0fad5f5aff2fd70eaf3b1bb3fa83c04128b3ec2a67947359433839ac"),
  division       = list(osf = "pxtuw", sha256 = "cf75457cafe0b7e0ac11382c1508f1d496f6b65e94bcc4a694f2f9ccc5da0b50"),
  letterchaos    = list(osf = "y2kdm", sha256 = "18cc8a8ee450d660c909ca4c80a66ce7af3d94351ca884342127775c18627393"),
  multiplication = list(osf = "u4k2v", sha256 = "4fccbfe7fb832ce68a9a5054917ef8e2f6e1ac15f8fbbd1de774558436ef233d"),
  set            = list(osf = "zfj5y", sha256 = "19e1ad206b03cedef8891ce1c44fe055d09aedae08be3c1ca8d38e3c367d7201"),
  subtraction    = list(osf = "sj5a3", sha256 = "b3605efe9bc1c99f609ff8c39bcb61c2e010ceb400f2644dd88fd4895deac89e")
)

expect <- list(
  addition = list(rows = 881994, ids = 83297, items = 30, resp_sum = 706192, resp_na = 0,
    sha256 = "ad963d51838f109321faed3b0a8763efcb7b3f1954e2059e834cbf657caf5515"),
  division = list(rows = 777527, ids = 76181, items = 30, resp_sum = 571717, resp_na = 0,
    sha256 = "de9d832976c489af842ceccca2f098997ae7bb579b811761a2a2c928173c52da"),
  letterchaos = list(rows = 52463, ids = 12159, items = 10, resp_sum = 45499, resp_na = 0,
    sha256 = "323ae60e7a00646c4d11d83085cc48b2d80189b89e6ddaf3b8b42b634ec37651"),
  multiplication = list(rows = 1233024, ids = 97842, items = 30, resp_sum = 925394, resp_na = 0,
    sha256 = "bf23fdfdc8db3b1be2cb868d5a85f63f41792ee364405df0155436107eef95fd"),
  set = list(rows = 264094, ids = 57895, items = 10, resp_sum = 207756, resp_na = 0,
    sha256 = "9123f82b14118b7f19c318f0448b821fa1a2dd90aa95344c81ee84bccbbbe667"),
  subtraction = list(rows = 954423, ids = 84954, items = 30, resp_sum = 738144, resp_na = 0,
    sha256 = "e98b0ecf49f80c4da09ce5442c2b39a8bf2b56ea69a19c368511743f095dec48")
)

for (g in names(games)) {
  raw <- recipe_input(file.path("raw/pbuvj", paste0(g, ".RData")),
                      sha256 = games[[g]]$sha256,
                      url = paste0("https://osf.io/download/", games[[g]]$osf, "/"))
  e <- new.env()
  load(raw, envir = e)                 # data only; nothing in the file is run
  x <- e$res_max2
  x <- x[order(x$days), ]
  x <- x[!duplicated(paste(x$user_id, x$item_id)), ]      # first attempt
  long <- data.frame(id   = x$user_id,
                     item = x$item_id,
                     resp = x$correct_answered,
                     rt   = x$response_in_milliseconds / 1000,
                     date = (x$days - min(x$days, na.rm = TRUE)) * 86400)
  recipe_output(long, paste0("coomans", g), expect[[g]])
}
