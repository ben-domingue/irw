##Discrete choice experiment on mask-wearing in a hypothetical bird flu outbreak (study 1), from
##Lacasse, K. (2025). A discrete choice experiment to explore drivers of mask-wearing [Data set]. OSF.
##https://osf.io/hv2dx/ (no DOI minted; no publication as of 2026-12-16).
##LICENCE: CC BY 4.0, set on the OSF node by the depositor (OSF API node_license "CC-By Attribution 4.0
##International", rechecked 2026-12-16). Original License = Derived License = CC BY 4.0. The node was private from
##about 2026-12 while a manuscript was under review and is public again (2026-12-16).
##Files read: long_dataset.csv (osf.io/download/2fz7b), and as TEXT only Study1_RScript_Manuscript.R, the
##preregistration (MaskDCE - OSF Preregistration - 12_12_2025.docx), "Example side-by-side question - all 5 factors
##differ.docx" and the survey screens in "Full Survey from Survey Engine - Block 2 Example" (PDFs). No deposited
##code is run. Study 2 (child node 5qz7h) is a between-subjects image manipulation, not a conjoint, and is not built.
##Usage: Rscript lacasse_2025.R <dir holding long_dataset.csv> <output dir>
##
##DESIGN. US adults on Prolific (18+, living in the US; prereg), fielded on SurveyEngine 2025-10-10/11 (START).
##Each respondent read an imaginary bird flu outbreak scenario, then answered 7 side-by-side questions: "In which
##scenario are you most likely to wear a mask?", Scenario 1 (left) or Scenario 2 (right), forced choice. Five
##two-level factors, from a fixed D-efficient NGene design of 21 pairs in 3 blocks of 7 (prereg); each respondent
##was assigned one block (`block`, kept as cov_block) and saw its 7 pairs in design order (SEQ = DESIGN_ROW -
##design_offset on every row, checked), so the design row is kept as trial_design_row.
##ATTRIBUTES. The deposit stores each factor three ways, x<k>_index (1/2), x<k>_dummy (0/1) and x<k>_value (-1/+1),
##with _dummy = _index - 1 on every row (checked). Which factor is x1..x5, and that 0 = low / 1 = high, comes from
##the depositor's coding table (sent to the IRW 2026-12-16) and the preregistration's design section, which list
##the factors in the same order: x1 presence of vulnerable children, x2 social norm, x3 infection rate,
##x4 mortality rate, x5 mask mandate. Checked independently against the two deposited survey screens: block 2
##questions 8 and 10 are design rows 8 and 10, and all four profiles match the coded rows exactly
##(Q8: 11111 v 00111; Q10: 11100 v 11011). Those screens cannot by themselves tell x1 from x2 or x4 from x5,
##which move together in both; the coding table and the prereg settle it.
##Level text is the wording of the survey screens (pdftotext). Each level was shown with an icon (crowd, faces
##with or without masks, a gauge, a gravestone bar, a regulation sheet), not kept. Two wordings differ in the
##example-question document and the coding table ("50 out of every 10,000 people"), but the fielded screen reads
##"50 in 10,000 people"; the screen is used. Rows had no attribute labels on screen, and their order was fixed.
##OUTCOME choice: `choice`, 1 = chosen; exactly one per task (checked). Profile = `alt` (1 = Scenario 1, left;
##screens). The deposit's choice is not copied across tasks: it varies within respondent (checked).
##RESPONDENTS. 551; 550 answered all 7 pairs. RID 325 has 5 pairs (design rows 1-5), SurveyEngine STATUS 10, and
##no answer after the conjoint (every later question #NULL!), so they left during the task block; pairs 6-7 are
##not in the deposit and not rebuilt from the design. The prereg drops respondents with 3 or fewer answered pairs;
##no one is affected. No other exclusion is applied (data/conjoint/README.md).
##COVARIATES ("#NULL!" -> NA). Codes are mapped to text only where a source gives the mapping:
##* cov_age: Age_ToUse, years (Age is a code; Age_ToUse = Age + 16 on every row, checked; 19-83).
##* cov_gender_code: Gender_ToUse as deposited. The authors' code labels 1 = Women and 2 = Men; codes 3-8 (7
##  respondents) are unlabelled, so the reserved cov_gender is not used. The five gender-identity checkboxes are
##  kept as cov_gender_identity_<woman|man|nonbinary|trans|another>_code (1/2 as deposited; Gender_ToUse 1 has
##  _woman = 2 on every row, so 2 is the ticked box). The race/ethnicity question likewise: cov_race_ethnicity_code
##  (Race_Ethnicity_ToUse; authors' code: 6 = White) and seven checkbox codes. The demographics page with these
##  questions is not in the deposit. Free-text fill-ins (GenderIdentity_FillIn, Race_Ethnicity_FillIn) dropped.
##* cov_political_code (Political, 1-7) and cov_monthly_expenses_code (MonthlyExpenses, 1-4): the screen (Pg20)
##  lists "Very liberal ... Very conservative" and "It is always difficult ... It is very easy to pay for living
##  expenses" in that order, but no source says the codes follow it.
##* cov_perceived_vulnerability_<1-7>_code, cov_face_masks_<1-4>_code: 7-point agreement items (Pg17, Pg18),
##  item order as on screen; the authors' _reversed columns are 8 - code. Item text:
##  PV1 My past experiences make me believe I am not likely to get sick even when my friends are sick. PV2 My immune
##  system protects me from most illnesses that other people get. PV3 I am unlikely to catch a cold, flu, or other
##  illness, even if it is going around. PV4 If an illness is 'going around', I will get it. PV5 I am more likely
##  than the people around me to catch an infectious disease. PV6 I have a history of susceptibility to infectious
##  disease. PV7 In general, I am very susceptible to colds, flu, and other infectious diseases. FM1 Face masks are
##  unsafe because they force you to touch your face. FM2 Face masks just provide a false sense of security. FM3 Face
##  masks are effective. FM4 Face masks provide many health benefits.
##* cov_reading_check_<1-4>_code: Scen_Quiz1-4, the reading checks on Pg7 (spread: bird-to-human / human-to-human;
##  symptom: nausea / cough; greater risk of death: bird flu / COVID-19; greater risk: children / adults).
##  cov_imaginary_check2_code: ImaginaryCheck2 (wording not in the deposit). Codes as deposited.
##* cov_duration_sec: SurveyEngine DURATION (whole survey; seconds, fractional). cov_survey_version (VERSION 18/22),
##  cov_status_code (STATUS 7/10; meaning not documented).
##Dropped: the authors' derived columns (_reversed items, PercVulnerabilityTotal, FaceMaskPerceptionTotal, x_index,
##x_value, x_dummy), SESSION (platform session hash), START (timestamp), SRC and InformedConsent and ImaginaryCheck1
##(constant), EXTID (empty), chid/SCENARIO (= task).
##Respondent ids are re-keyed 1..n in order of RID.
library(data.table)
a <- commandArgs(TRUE); raw <- a[1]; out <- a[2]

x <- fread(file.path(raw, "long_dataset.csv"), colClasses = "character", na.strings = NULL)
stopifnot(nrow(x) == 7710L, uniqueN(x$RID) == 551L)
for (v in names(x)) set(x, i = which(x[[v]] %in% c("#NULL!", "NA", "")), j = v, value = NA_character_)

## design checks
stopifnot(x[, all(as.integer(DESIGN_ROW) - as.integer(design_offset) == as.integer(SEQ))],
          x[, all(SCENARIO == SEQ)], x[, all(alt %in% c("1", "2"))], x[, all(choice %in% c("0", "1"))])
for (k in 1:5) stopifnot(all(as.integer(x[[sprintf("x%d_dummy", k)]]) == as.integer(x[[sprintf("x%d_index", k)]]) - 1L))
x[, chk := paste0(x1_dummy, x2_dummy, x3_dummy, x4_dummy, x5_dummy)]
## survey screens, block 2 questions 8 and 10
stopifnot(x[block == "2" & DESIGN_ROW == "8" & alt == "1", all(chk == "11111")],
          x[block == "2" & DESIGN_ROW == "8" & alt == "2", all(chk == "00111")],
          x[block == "2" & DESIGN_ROW == "10" & alt == "1", all(chk == "11100")],
          x[block == "2" & DESIGN_ROW == "10" & alt == "2", all(chk == "11011")])
stopifnot(x[, uniqueN(chk), .(DESIGN_ROW, alt)][, all(V1 == 1L)])

lv <- list(
  attr_vulnerable_children = c("You are attending an adult-only event: Adults are less likely to die from bird flu than children",
                               "You are attending an adult & children event: Children are more likely to die from bird flu than adults"),
  attr_social_norm = c("When you arrive, most other people are not wearing a mask",
                       "When you arrive, most other people are wearing a mask"),
  attr_infection_rate = c("Bird flu infection rate is low: 50 in 10,000 people are sick this week",
                          "Bird flu infection rate is high: 500 out of every 10,000 people are sick this week"),
  attr_mortality_rate = c("Mortality rate is low (Beta strain): 2% of those who get sick will die",
                          "Mortality rate is high (Alpha strain): 50% of those who get sick will die"),
  attr_mask_mandate = c("There is not an indoor medical mask requirement in your community",
                        "There is an indoor medical mask requirement in your community"))

rid <- sort(unique(as.integer(x$RID)))
x[, id := match(as.integer(RID), rid)]
d <- x[, .(id, task = as.integer(SEQ), profile = as.integer(alt), choice = as.integer(choice),
           trial_design_row = as.integer(DESIGN_ROW))]
for (k in 1:5) set(d, j = names(lv)[k], value = lv[[k]][as.integer(x[[sprintf("x%d_dummy", k)]]) + 1L])

## one choice per task; choices vary within respondent (no copied answers)
stopifnot(d[, sum(choice), .(id, task)][, all(V1 == 1L)],
          d[profile == 1, uniqueN(choice), id][, sum(V1 == 1L)] == 2L)
tk <- d[, uniqueN(task), id]; stopifnot(sum(tk$V1 == 7L) == 550L, tk[V1 != 7L, V1] == 5L,
                                        x[RID == "325", all(is.na(Political) & is.na(Age_ToUse))])

## respondent covariates
r <- x[!duplicated(id)]
stopifnot(r[, all(InformedConsent == "1" & ImaginaryCheck1 == "1" & SRC == "Anonymous Invitations" & is.na(EXTID))])
stopifnot(r[!is.na(Age), all(as.integer(Age_ToUse) == as.integer(Age) + 16L)],
          r[Gender_ToUse == "1", all(GenderIdentity_1Woman == "2")], r[Gender_ToUse == "2", all(GenderIdentity_2Man == "2")])
int <- function(v) as.integer(v)
cv <- r[, .(id, cov_block = int(block), cov_age = int(Age_ToUse), cov_gender_code = int(Gender_ToUse),
            cov_gender_identity_woman_code = int(GenderIdentity_1Woman), cov_gender_identity_man_code = int(GenderIdentity_2Man),
            cov_gender_identity_nonbinary_code = int(GenderIdentity_3Nonbinary), cov_gender_identity_trans_code = int(GenderIdentity_4Trans),
            cov_gender_identity_another_code = int(GenderIdentity_5Another),
            cov_race_ethnicity_code = int(Race_Ethnicity_ToUse),
            cov_race_ethnicity_amind_code = int(Race_Ethnicity_1AmInd), cov_race_ethnicity_asian_code = int(Race_Ethnicity_2Asian),
            cov_race_ethnicity_black_code = int(Race_Ethnicity_3Black), cov_race_ethnicity_hisp_code = int(Race_Ethnicity_4Hisp),
            cov_race_ethnicity_hawpacisl_code = int(Race_Ethnicity_5HawPacIsl), cov_race_ethnicity_white_code = int(Race_Ethnicity_6White),
            cov_race_ethnicity_another_code = int(Race_Ethnicity_7Another),
            cov_political_code = int(Political), cov_monthly_expenses_code = int(MonthlyExpenses))]
for (i in 1:7) set(cv, j = sprintf("cov_perceived_vulnerability_%d_code", i), value = int(r[[sprintf("PerceivedVulnerability_%d", i)]]))
for (i in 1:4) set(cv, j = sprintf("cov_face_masks_%d_code", i), value = int(r[[sprintf("FaceMasks_%d", i)]]))
for (i in 1:4) set(cv, j = sprintf("cov_reading_check_%d_code", i), value = int(r[[sprintf("Scen_Quiz%d", i)]]))
cv[, `:=`(cov_imaginary_check2_code = int(r$ImaginaryCheck2), cov_duration_sec = as.numeric(r$DURATION),
          cov_survey_version = int(r$VERSION), cov_status_code = int(r$STATUS))]
stopifnot(all(cv$cov_political_code %in% c(1:7, NA)), all(cv$cov_monthly_expenses_code %in% c(1:4, NA)),
          all(unlist(cv[, grep("perceived_vulnerability|face_masks", names(cv)), with = FALSE]) %in% c(1:7, NA)),
          !anyNA(cv$cov_duration_sec), !anyNA(cv$cov_block))

d <- merge(d, cv, by = "id")
stopifnot(!anyNA(d[, grep("^attr_", names(d)), with = FALSE]), uniqueN(d$id) == 551L,
          !anyDuplicated(d[, .(id, task, profile)]), nrow(d) == 7710L)
setcolorder(d, c("id", "task", "profile", "choice", "trial_design_row", names(lv)))
setorder(d, id, task, profile)
fwrite(d, file.path(out, "lacasse_2025_mask_dce.csv"))
