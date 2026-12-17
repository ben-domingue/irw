# IRW recipe: tran_2026_motherhood_esm_affect
#
# Source:  Tran, C. B., Stavrova, O., Ivanova, K., Reitz, A. K. (2026),
#          "Changes in psychological well-being across the transition to
#          motherhood: combining longitudinal and experience sampling
#          methods", Journal of Personality and Social Psychology,
#          doi:10.1037/pspp0000573.
#          Data: OSF project jpqzr, "esmdt.csv". https://osf.io/jpqzr/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  161 women across the transition to motherhood, in three
#          experience-sampling bursts (wave 1-3, up to 21 prompts each).
#          Twelve momentary affect items, 1-5 as answered: pa_happy, pa_calm,
#          pa_proud, pa_loving, pa_grateful, na_guilty, na_ashamed,
#          na_gloomy, na_nervous, na_irritable, na_tired, na_stressed.
#          id = the file's eid. date = the prompt's scheduled time, in
#          seconds since the earliest scheduled prompt in the study.
#          trial_prompt = the prompt number within the burst (snum).
# Left out: calendar dates and times, durations, the PA/NA means, and three
#          items asked only at some prompts (life satisfaction, relationship
#          satisfaction, meaning). The second file (qualdt.csv) is not used.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/jpqzr/esmdt.csv", sha256 = "0cec03f617389d6ce516b2081a59e30e603bbcafa767ae560b68cc9424564846", url = osf_url("pwmr9"))

d <- utils::read.csv(raw)
sched <- as.numeric(as.POSIXct(paste(d$schdate, d$schtime), format = "%Y-%m-%d %H:%M:%S", tz = "UTC"))
items <- c("pa_happy", "pa_calm", "pa_proud", "pa_loving", "pa_grateful", "na_guilty", "na_ashamed",
           "na_gloomy", "na_nervous", "na_irritable", "na_tired", "na_stressed")
extra <- data.frame(wave = d$wave, date = sched - min(sched), trial_prompt = d$snum)

expect <- list(
  "tran_2026_motherhood_esm_affect" = list(rows = 97086, ids = 161, items = 12, resp_sum = 257954, resp_na = 0,
    sha256 = "ea105cf2c9090def8aebb8b93a4d24d265add3403e874ee37c8fcd832bfd9e7a")
)

recipe_output(recipe_melt(d, items, d$eid, extra = extra), "tran_2026_motherhood_esm_affect", expect$tran_2026_motherhood_esm_affect)
