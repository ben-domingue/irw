# IRW recipe: ackerman_2015_{npi_fc,npi_binary,npi_rating,swls}
#
# Source:  Ackerman, R. A., Donnellan, M. B., Roberts, B. W., & Fraley, R. C.
#          (2015), "The Effect of Response Format on the Psychometric
#          Properties of the Narcissistic Personality Inventory", Assessment,
#          doi:10.1177/1073191114568113. Data: OSF component 3mpdx of project
#          y9pg4, "Raw_Data_with_Everyone_Included.sav". https://osf.io/3mpdx/
# Why a recipe: the OSF project is public but carries no licence, so IRW may
#          link to it but not repost the data.
# Raw file: downloaded automatically (3.3 MB).
# Design:  online respondents were randomly given the NPI in one of three
#          formats; each format is its own table:
#            _npi_fc      original forced choice: 40 pairs (va01-va40), resp =
#                         which statement was chosen (1 or 2, as in the file;
#                         which one is the narcissistic option varies by item)
#            _npi_binary  the 80 statements one at a time, 0 = disagree,
#                         1 = agree (vc01-vc80)
#            _npi_rating  the 80 statements rated 1-5 (vc01-vc80)
#            _swls        Satisfaction With Life Scale, 5 items, 1-7, for the
#                         respondents who were given it (any format)
#          This is the authors' file with everyone included, before their
#          exclusions (e.g. people who had taken the NPI before), so counts are
#          larger than the paper's analysis samples; cov_takenbefore (1 = yes)
#          lets a user apply that exclusion.
#          id = row number (the file's own id repeats across some rows).
#          cov_sex (0 = female, 1 = male), cov_age (years; values outside
#          10-100 set to missing), cov_country (as typed by the respondent).
# Left out: relationship, politics, religion, education and SES questions, and
#          all scale scores.

source("irw_recipe_helpers.R", local = TRUE)

raw <- recipe_input("raw/3mpdx/Raw_Data_with_Everyone_Included.sav",
                    sha256 = "7f6a7b2b30cf44b4b8aceee572e9f8a124e470a37edaf53d6e8cd4cf71bb3ef9",
                    url = osf_url("ryjpq"))

d <- haven::read_sav(raw)
d[] <- lapply(d, haven::zap_labels)
d$age[!is.na(d$age) & (d$age < 10 | d$age > 100)] <- NA
d$rowid <- seq_len(nrow(d))
covs <- c(cov_sex = "sex", cov_age = "age", cov_country = "country", cov_takenbefore = "takenbefore")
va <- sprintf("va%02d", 1:40)
vc <- sprintf("vc%02d", 1:80)
fmt <- function(cond, items) { s <- d[d$condition == cond, ]; recipe_melt(s, items, s$rowid, covs) }
sw <- d[rowSums(!is.na(d[sprintf("vswls%02d", 1:5)])) > 0, ]

expect <- list(
  "ackerman_2015_npi_fc" = list(rows = 164447, ids = 4113, items = 40, resp_sum = 249581, resp_na = 0,
    sha256 = "750a23c369ed47b3dfce8c36c701eb006fd03ecec0452e999ca0c71f34a41563"),
  "ackerman_2015_npi_binary" = list(rows = 270092, ids = 3378, items = 80, resp_sum = 162695, resp_na = 0,
    sha256 = "efd63dfdfb8932302102aafa01e055564bb2a6c54ed9f3cc47c09b9c5bcab44d"),
  "ackerman_2015_npi_rating" = list(rows = 251278, ids = 3141, items = 80, resp_sum = 827919, resp_na = 0,
    sha256 = "66502417cdc48abf7ca7e91d0499b044ac7f09e2d88206438a9dcf0f49580138"),
  "ackerman_2015_swls" = list(rows = 20460, ids = 4105, items = 5, resp_sum = 86987, resp_na = 0,
    sha256 = "73686955b0a41095f8bfb025d00f8bf281619fac1b8b32fba1acb4ae36ab67ef")
)

recipe_output(fmt("forcedchoice", va), "ackerman_2015_npi_fc", expect$ackerman_2015_npi_fc)
recipe_output(fmt("individbinary", vc), "ackerman_2015_npi_binary", expect$ackerman_2015_npi_binary)
recipe_output(fmt("individratings", vc), "ackerman_2015_npi_rating", expect$ackerman_2015_npi_rating)
recipe_output(recipe_melt(sw, sprintf("vswls%02d", 1:5), sw$rowid, covs, item_names = paste0("swls", 1:5)),
              "ackerman_2015_swls", expect$ackerman_2015_swls)
