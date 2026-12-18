# IRW recipe: hartsough_2024_legal_{verdict,prob}
#
# Source:  Hartsough, L. E. S., Ginther, M. R., Cheng, R., Marois, R. (2024),
#          "A psychometric approach to decision-making thresholds across
#          legal and societal domains", PNAS Nexus, doi:10.1093/pnasnexus/pgae592.
#          Data: OSF project gr97n, "Outcomes_Long.csv" (Experiment 3).
#          https://osf.io/gr97n/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically.
# Output:  4,006 US adults, each judging four of 12 scenarios (three per
#          domain); one row per judgement. item = scenario (1-12).
#            _verdict  the decision, 0/1 (e.g. convict or not)
#            _prob     the person's estimate of the probability that the
#                      accused did it, 0-100
#          Each trial's randomised features: treat = the instruction level
#          (1-3, the standard of proof the person was told to apply);
#          trial_given_prob, trial_cost and trial_evidence as coded in the
#          file. itemcov_domain = the scenario's domain (1-4).
#          cov_age, cov_gender, cov_education (HighEd) as coded in the file.
# Left out: race, Hispanic origin, the Condition code, and the file's
#          difference score. Experiments 1 and 2 are not built: Experiment 1's
#          file has no participant id, and Experiment 2's dot-judgement file
#          has 30 people.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/gr97n/Outcomes_Long.csv", sha256 = "86077975c54abf4fce6e311b082fcd9bbeed85f5c50987fcacf31e140354f842",
                    url = osf_url("670d80d9cd542197ed01501d"))

d <- utils::read.csv(raw)
build <- function(resp) data.frame(
  id = d$Subject_Number, item = d$Scenario, resp = resp, treat = d$Instruction_Level,
  trial_given_prob = d$Given_Probability, trial_cost = d$Cost, trial_evidence = d$Evidence,
  itemcov_domain = d$Domain, cov_age = d$Age, cov_gender = d$Gender, cov_education = d$HighEd)

expect <- list(
  "hartsough_2024_legal_verdict" = list(rows = 15660, ids = 4006, items = 12, resp_sum = 8769, resp_na = 0,
    sha256 = "8fb50f6594f3f15c07cc1171e70367fefeb0f55f6c83017b1938c327a034bf0a"),
  "hartsough_2024_legal_prob" = list(rows = 15660, ids = 4006, items = 12, resp_sum = 943276, resp_na = 0,
    sha256 = "dc89bd662d7435d52b7fdcf46c0fb65bfda4d09f2b8d5c6ead76efcd8d623651")
)

recipe_output(build(d$Verdict), "hartsough_2024_legal_verdict", expect$hartsough_2024_legal_verdict)
recipe_output(build(d$Estimated_Probability), "hartsough_2024_legal_prob", expect$hartsough_2024_legal_prob)
