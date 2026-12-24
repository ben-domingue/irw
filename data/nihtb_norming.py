#!/usr/bin/env python3
# Source: Harvard Dataverse, "NIH Toolbox Norming Study" (Gershon, 2016).
#   https://doi.org/10.7910/DVN/FF4DI7  (CognitionItems, EmotionItems,
#   EmotionScores, OtherItems, SensoryItems as the original SPSS .sav files;
#   the five "<domain> Data Dictionary.xlsx"; "NIH Toolbox Normative Data Read
#   Me.docx"; "NIH Toolbox Norming Administration Plan.xlsx")
# Data DOI: 10.7910/DVN/FF4DI7
# License: CC0 1.0, no terms of use, no restricted files (Dataverse dataset API,
#   checked 2026-12-16). The download is behind a Dataverse guestbook (contact
#   details only), so this script does NOT fetch: run it on the folder of
#   unzipped files, downloaded under the Harvard Dataverse terms (see
#   data/README.md):  python3 data/nihtb_norming.py <folder>
#   Approved for IRW by Ben, 2026-12-16.
# Study (Read Me): the 2011 NIH Toolbox norming study, 4,859 community-dwelling
#   people aged 3-85 recruited at 10 U.S. sites, stratified by age, gender and
#   preferred language (English or Spanish). Some people took a second
#   assessment for test-retest reliability (assmnt 2 -> wave 2). Parents
#   reported on children aged 3-12 ("proxy" tables; id is the CHILD).
#
# id: the deposit's login, renumbered 1..N in sorted login order across all five
#   item files, so one person has the same id in every nihtbnorm_ table. The
#   parent's proxlogin is not carried.
#
# Which items make a table. The emotion item file is one column per bank item,
#   with forms that differ by age band, and its dictionary does not say which
#   items each scored measure uses. EmotionScores does carry every measure's
#   score, so membership was read off the deposit itself (scratch analysis,
#   2026-12-16): within the measure's age band, an item belongs to the measure
#   whose score its responses determine. For the sum-scored parent-report
#   measures (peer rejection, parental relationships, social withdrawal, ...)
#   the item sum reproduces the deposit's score exactly; for theta-scored fixed
#   forms the items listed below are those with nonzero leave-one-out
#   contribution to the score (R^2 of the score on the items 0.96-1.00).
#   Adult Anger-Affect, Fear-Affect, Sadness and Positive Affect were
#   computer-adaptive (items reach 100-700 of the ~1,590 adult records), so
#   their tables take every item of the bank the deposit codes them under
#   (Anger30-58, Anxiety items other than the six Fear-Somatic Arousal ones,
#   Depression*, PA001-PA044); the other adult measures are fixed forms.
#   Rechecked 2026-12-23 (#4084) with a stricter test: among people who
#   gave identical answers to a measure's listed items, the deposit's score
#   must be identical too. 49 of the 52 fixed-form measures passed. Three
#   failed, and one more item each made them pass, so those items were added:
#   SC006 (Perceived Stress 13-17), SCPxy006m (Perceived Stress parent report
#   8-12) and PedPxySD11m (Sibling Rejection parent report 3-12). The same
#   test shows the Positive Affect parent-report 3-7 score ignores PAPxy022:
#   the item is kept (the same parents answered it and the 8-12 score uses
#   it) and the table's dictionary note says so.
#   Age band = the band in the score's name (e.g. 8_12); an item answered by a
#   person outside it belongs to another form.
#   Item names are the deposit's variable names.
#
# Cognition: item-level accuracy (0/1) of the Picture Vocabulary and Oral
#   Reading Recognition CATs (English and Spanish), the Flanker and Dimensional
#   Change Card Sort test trials (with per-trial response time, ms -> s; the
#   deposit records some trials as exactly 10000 ms, probably a no-response
#   timeout though the dictionary does not say; kept as recorded, 10 s), and
#   Pattern Comparison (speeded; people reach different numbers of items).
#   Practice, instruction and sample items are not built.
#
# Other / Sensory: PROMIS-29 (seven 4-item domains; each table's item sum is
#   checked against the deposit's raw score), Lawton-style IADL (adults),
#   Test Anxiety Scale, pediatric FACIT-F (self and parent), PROMIS pediatric
#   mobility and upper-extremity CAT items, Neuro-QoL pediatric cognition
#   (self and parent), PROMIS Applied Cognition (general concerns, abilities;
#   split by the deposit's response scale), Hearing Handicap Inventory
#   screening items, NIH Toolbox Odor Identification, UPSIT, and the tactile
#   discrimination test (item = stimulus level x trial).
#
# Responses are RAW as collected; no reverse scoring. Codes the value labels
#   name as non-responses ("Prefer not to answer", "Don't know", "Not
#   applicable", "Do not do this activity", "I have not seen or talked to my
#   mother in the last month", "N/A - child does not have brothers or sisters",
#   "... because of another reason") are dropped; every other observed value is
#   checked against the item's labelled codes (or its labelled 1-7 endpoints).
#
# HELD, not built (listed in the PR): the Social Network Index (counts and free
#   text), emotion bank items no scored measure uses (e.g. SC051-060, PA099-
#   PA125, PAPxy095-137, Anger29, PA045/049/068/072), Domain-Specific Life
#   Satisfaction (PA077-089, no score in the deposit), List Sorting and Picture
#   Sequence Memory (trial scores whose scoring the deposit does not document),
#   Oral Symbol Digit, RAVLT and Words-in-Noise (bitwise-packed), Spanish Word
#   Accentuation (meaning of Yes/No not documented), Vision PRO (subscale
#   structure not in the deposit), pain items (intensity ratings mixed with
#   location checklists), Short FES-I (58 people), motor and audiometry
#   measurements (performance measures, not item responses), HeightWeight,
#   all *Scores files.
#
# Covariates (the person's assmnt-1 record in the file the table comes from):
#   age in years as deposited, gender, hispanic (the deposit's recoded
#   variable), language of administration (its four labels). NOT carried:
#   site, study day, year, race, education, sample weights, health history.
#
# Item text: NOT extracted (NIH Toolbox, PROMIS and Neuro-QoL wording is
#   HealthMeasures'; UPSIT, TAS, FACIT and the HHIA are copyrighted).

import re
import sys
from pathlib import Path

import pandas as pd
import pyreadstat

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
PREFIX = "nihtbnorm_"
FILES = ["CognitionItems", "EmotionItems", "OtherItems", "SensoryItems"]
NONRESP = re.compile(r"prefer not|don.?t know|not applicable|^n/?a\b|does not apply|"
                     r"do not do this|have not seen or talked|another reason|not been in school", re.I)


def r(*nums, p=""):
    return [f"{p}{n}" for n in nums]


# ---- emotion: (table stem, construct, score column, items | ("bank", regex)) ----
ANX_SOMATIC = r("13", "24", "25", "28", "31", "34", p="Anxiety")
EMOTION = [
    # adults 18-85
    ("anger_affect", "NIH Toolbox Anger-Affect (CAT)", "AngerAffect18_85", ("bank", r"Anger(3\d|4\d|5\d)")),
    ("anger_hostility", "NIH Toolbox Anger-Hostility", "AngerHostility18_85", r("22", "23", "24", "25", "28", p="Anger")),
    ("anger_phys_aggression", "NIH Toolbox Anger-Physical Aggression", "AngerPhysAggress18_85",
     ["Anger02m", "Anger04", "Anger06", "Anger08", "Anger09"]),
    ("fear_affect", "NIH Toolbox Fear-Affect (CAT)", "FearAffect18_85", ("bank", r"Anxiety\d+")),
    ("fear_somatic", "NIH Toolbox Fear-Somatic Arousal", "FearSomatArous18_85", ANX_SOMATIC),
    ("sadness", "NIH Toolbox Sadness (CAT)", "Sad18_85", ("bank", r"Depression\d+")),
    ("positive_affect", "NIH Toolbox Positive Affect (CAT)", "PositiveAffect18_85", ("bank", r"PA0([0-3]\d|4[0-4])")),
    ("life_satisfaction", "NIH Toolbox General Life Satisfaction", "LifeSatisfaction18_85",
     ["PA045m", "PA046", "PA047", "PA048", "PA049m", "PA066", "PA067", "PA069", "PA070", "PA071"]),
    ("meaning", "NIH Toolbox Meaning and Purpose", "Meaning18_85", r("051", "053", "057", "059", "061", "063", "065", p="PA")),
    ("friendship", "NIH Toolbox Friendship", "Friendship18_85", r(230, 231, 232, 233, 237, 239, 246, 247, p="SOC")),
    ("loneliness", "NIH Toolbox Loneliness", "Loneliness18_85", r(253, 254, 255, 260, 261, p="SOC")),
    ("emotional_support", "NIH Toolbox Emotional Support", "EmotionSupport18_85", r(200, 203, 204, 205, 206, 207, 222, 229, p="SOC")),
    ("instrumental_support", "NIH Toolbox Instrumental Support", "InstrumSupport18_85", r(210, 212, 213, 214, 215, 216, 217, 218, p="SOC")),
    ("perceived_hostility", "NIH Toolbox Perceived Hostility", "PercHostility18_85", r(262, 263, 264, 267, 268, 270, 271, 288, p="SOC")),
    ("perceived_rejection", "NIH Toolbox Perceived Rejection", "PercRejection18_85", r(275, 276, 277, 279, 280, 281, 282, 286, p="SOC")),
    ("perceived_stress", "NIH Toolbox Perceived Stress", "PercStress18_85", r("001", "002", "003", "006", "007", "008", "009", "010", "011", "014", p="SC")),
    ("self_efficacy", "NIH Toolbox Self-Efficacy", "SelfEfficacy18_85",
     ["GSE01", "GSE02", "GSE03", "GSE04", "GSE05m", "GSE06m", "GSE07m", "GSE08m", "GSE09", "GSE10"]),
    ("apathy", "NIH Toolbox Apathy", "Apathy18_85", r("01", "02", "03", "08", "09", "16", "18", p="Apathy")),
    # teens 13-17
    ("positive_affect_13_17", "NIH Toolbox Positive Affect, ages 13-17", "PositiveAffect13_17",
     r("001", "002", "006", "014", "018", "019", "021", "030", "037", "044", p="PA")),
    ("life_satisfaction_13_17", "NIH Toolbox General Life Satisfaction, ages 13-17", "LifeSatisfaction13_17",
     ["PA045m", "PA046", "PA047", "PA048", "PA049m", "PA066", "PA067", "PA069", "PA070", "PA071"]),
    ("perceived_stress_13_17", "NIH Toolbox Perceived Stress, ages 13-17", "PercStress13_17",
     ["SC001", "SC002", "SC003", "SC006", "SC007", "SC008m", "SC009", "SC010", "SC011", "SC014"]),
    ("self_efficacy_13_17", "NIH Toolbox Self-Efficacy, ages 13-17", "SelfEfficacy13_17",
     ["GSE01", "GSE02m", "GSE03m", "GSE04m", "GSE05m", "GSE06m", "GSE07m", "GSE08m", "GSE09", "GSE10"]),
    # children 8-17 / 8-12, self-report
    ("anger_8_17", "NIH Toolbox Anger, ages 8-17", "Anger8_17", r(13, 14, 15, 16, 17, 18, p="PedRepAng")),
    ("fear_8_17", "NIH Toolbox Fear, ages 8-17", "Fear8_17", r(*range(42, 50), p="PedRepAnx")),
    ("sadness_8_17", "NIH Toolbox Sadness, ages 8-17", "Sadness8_17", r(*range(34, 42), p="PedRepDep")),
    ("friendship_8_17", "NIH Toolbox Friendship, ages 8-17", "Friendship8_17", r(230, 233, 237, 239, 247, p="SOC")),
    ("loneliness_8_17", "NIH Toolbox Loneliness, ages 8-17", "Loneliness8_17", r(252, 253, 254, 258, 259, 260, 261, p="SOC")),
    ("emotional_support_8_17", "NIH Toolbox Emotional Support, ages 8-17", "EmotionSupport8_17",
     r(200, 203, 205, 216, 222, 225, 226, p="SOC")),
    ("perceived_hostility_8_17", "NIH Toolbox Perceived Hostility, ages 8-17", "PercHostility8_17", r(262, 263, 267, 268, 270, p="SOC")),
    ("perceived_rejection_8_17", "NIH Toolbox Perceived Rejection, ages 8-17", "PercRejection8_17", r(276, 279, 281, 283, 287, p="SOC")),
    ("emotion_control_8_17", "NIH Toolbox Emotional Control, ages 8-17", "EmotionControl8_17", [f"HIF{i:02d}" for i in range(3, 31, 3)]),
    ("maternal_relation_8_17", "NIH Toolbox Maternal Relationship, ages 8-17", "MaternalRelation8_17", ["PedsSS06", "PedsSS07", "PedsSS08"]),
    ("paternal_relation_8_17", "NIH Toolbox Paternal Relationship, ages 8-17", "PaternalRelation8_17", ["PedsSS15", "PedsSS16", "PedsSS17"]),
    ("positive_affect_8_12", "NIH Toolbox Positive Affect, ages 8-12", "PositiveAffect8_12",
     r("002", "006", "009", "018", "019", "021", "022", "023", "024", p="PA")),
    ("life_satisfaction_8_12", "NIH Toolbox General Life Satisfaction, ages 8-12", "LifeSatisfaction8_12",
     r("066", "067", "069", "070", "071", p="PA")),
    ("self_efficacy_8_12", "NIH Toolbox Self-Efficacy, ages 8-12", "SelfEfficacy8_12",
     ["GSE01", "GSE02m", "GSE03m", "GSE04m", "GSE05m", "GSE06m", "GSE07m", "GSE08m", "GSE09", "GSE10"]),
    # parent report on children
    ("anger_proxy_3_7", "NIH Toolbox Anger, parent report, ages 3-7", "AngerProx3_7",
     ["PedProxAng01", "PedProxAng02", "PedProxAng03", "PedProxAng05", "PedProxAng06", "PedProxAng07",
      "PedProxAng08", "PedProxAng09m", "PedProxAng11"]),
    ("anger_proxy_8_12", "NIH Toolbox Anger, parent report, ages 8-12", "AngerProx8_12",
     r(20, 21, 23, 24, 25, 26, 27, 29, 30, 31, p="PedProxAng")),
    ("fear_overanxious_proxy_3_7", "NIH Toolbox Fear (over-anxious), parent report, ages 3-7", "FearOverAnxProx3_7",
     r(29, 31, 32, 35, 36, 37, p="PedProxAnx")),
    ("fear_separation_proxy_3_7", "NIH Toolbox Fear (separation anxiety), parent report, ages 3-7", "FearSepAnxProx3_7",
     r(38, 39, 40, 43, 44, 45, 47, p="PedProxAnx")),
    ("fear_proxy_8_12", "NIH Toolbox Fear, parent report, ages 8-12", "FearProx8_12",
     r(55, 57, 64, 67, 71, 73, 78, 83, 85, 87, p="PedProxAnx")),
    ("sadness_proxy_3_7", "NIH Toolbox Sadness, parent report, ages 3-7", "SadnessProx3_7",
     r("02", "03", "04", "05", "06", "07", "13", p="PedProxDep")),
    ("sadness_proxy_8_12", "NIH Toolbox Sadness, parent report, ages 8-12", "SadnessProx8_12",
     r(14, 15, 18, 19, 20, 21, 22, 23, 24, 25, 26, p="PedProxDep")),
    ("positive_affect_proxy_3_7", "NIH Toolbox Positive Affect, parent report, ages 3-7", "PositiveAffectProx3_7",
     r("001", "006", "007", "010", "011", "014", "019", "021", "022", p="PAPxy")),
    ("positive_affect_proxy_8_12", "NIH Toolbox Positive Affect, parent report, ages 8-12", "PositiveAffectProx8_12",
     r("001", "002", "006", "007", "010", "011", "014", "015", "016", "019", "021", "022", p="PAPxy")),
    ("life_satisfaction_proxy_3_12", "NIH Toolbox General Life Satisfaction, parent report, ages 3-12", "LifeSatisfacProx3_12",
     r("066", "067", "069", "070", "071", p="PAPxy")),
    ("perceived_stress_proxy_8_12", "NIH Toolbox Perceived Stress, parent report, ages 8-12", "PercStressProx8_12",
     ["SCPxy001m", "SCPxy002m", "SCPxy003", "SCPxy006m", "SCPxy007m", "SCPxy008m", "SCPxy009m", "SCPxy010m", "SCPxy011m", "SCPxy014m"]),
    ("self_efficacy_proxy_8_12", "NIH Toolbox Self-Efficacy, parent report, ages 8-12", "SelfEfficacyProx8_12",
     ["PxyGSE01", "PxyGSE02m", "PxyGSE03m", "PxyGSE04m", "PxyGSE05m", "PxyGSE06m", "PxyGSE07m", "PxyGSE08m", "PxyGSE09", "PxyGSE10"]),
    ("emotion_control_proxy_8_12", "NIH Toolbox Emotional Control, parent report, ages 8-12", "EmotionControlProx8_12",
     [f"PxyHIF{i:02d}" for i in range(3, 31, 3)]),
    ("empathic_behavior_proxy_3_12", "NIH Toolbox Empathic Behaviors, parent report, ages 3-12", "EmpathicBehavProx3_12",
     r(1, 3, 4, 6, 10, 11, 12, 13, 15, 18, p="PedPxyPSD")),
    ("peer_rejection_proxy_3_12", "NIH Toolbox Peer Rejection, parent report, ages 3-12", "PeerRejectProx3_12",
     [f"PedPxySD{i:02d}" for i in range(1, 10)]),
    ("sibling_rejection_proxy_3_12", "NIH Toolbox Sibling Rejection, parent report, ages 3-12", "SibRejectProx3_12",
     [f"PedPxySD{i}m" for i in range(11, 20)]),
    ("neg_parent_rel_proxy_3_12", "NIH Toolbox Negative Parental Relationship, parent report, ages 3-12", "NegParentRelProx3_12",
     r(21, 22, 23, 24, p="PedPxySD")),
    ("pos_parent_rel_proxy_3_12", "NIH Toolbox Positive Parental Relationship, parent report, ages 3-12", "PosParentRelProx3_12",
     [f"PedPxySS{i:02d}" for i in range(1, 6)]),
    ("pos_peer_interact_proxy_3_12", "NIH Toolbox Positive Peer Interactions, parent report, ages 3-12", "PosPeerInteractProx3_12",
     [f"PedPxySS{i:02d}" for i in range(8, 12)]),
    ("social_withdrawal_proxy_3_12", "NIH Toolbox Social Withdrawal, parent report, ages 3-12", "SocialWithdrawalProx3_12",
     ["PedPxyLon01", "PedPxyLon04", "PedPxyLon05", "PedPxyLon06"]),
]
# sum-scored measures whose item sum must equal the deposit's score exactly
SUM_EXACT = {"EmotionControl8_17", "EmotionControlProx8_12", "PeerRejectProx3_12", "NegParentRelProx3_12",
             "PosParentRelProx3_12", "PosPeerInteractProx3_12", "SocialWithdrawalProx3_12",
             "MaternalRelation8_17", "PaternalRelation8_17"}

# ---- cognition / other / sensory: (stem, construct, file, item regex, rt?) ----
OTHER = [
    ("vocab_english", "NIH Toolbox Picture Vocabulary, English (CAT)", "CognitionItems", r"LAVOC\d+", False),
    ("vocab_spanish", "NIH Toolbox Picture Vocabulary, Spanish (CAT)", "CognitionItems", r"SPLAVOC\d+", False),
    ("reading_english", "NIH Toolbox Oral Reading Recognition, English (CAT)", "CognitionItems", r"LARE(SC|BR|PR)?\d+", False),
    ("reading_spanish", "NIH Toolbox Oral Reading Recognition, Spanish (CAT)", "CognitionItems", r"LASP(RE|SCR)\d+", False),
    ("flanker", "NIH Toolbox Flanker Inhibitory Control and Attention", "CognitionItems",
     r"FLANKER_(FISH|ARROW)_(CONGRUENT|INCONGRUENT)\d+", True),
    ("dccs", "NIH Toolbox Dimensional Change Card Sort", "CognitionItems",
     r"DCCS_COLOR_PRESWITCH\d+|DCCS_SHAPE_POSTSWITCH\d+|DCCSMIXED_(SHAPE_REPEAT|COLOR_SWITCH)\d+", True),
    ("pattern_comparison", "NIH Toolbox Pattern Comparison Processing Speed", "CognitionItems", r"PSPAC\d+", False),
    ("promis29_physfunc", "PROMIS-29 Physical Function", "OtherItems", r"PFA\d+", False),
    ("promis29_anxiety", "PROMIS-29 Anxiety", "OtherItems", r"EDANX\d+", False),
    ("promis29_depression", "PROMIS-29 Depression", "OtherItems", r"EDDEP\d+", False),
    ("promis29_fatigue", "PROMIS-29 Fatigue", "OtherItems", r"An3|HI7|FATEXP4[01]", False),
    ("promis29_sleep", "PROMIS-29 Sleep Disturbance", "OtherItems", r"Sleep\d+", False),
    ("promis29_social", "PROMIS-29 Ability to Participate in Social Roles", "OtherItems", r"SRPSAT\d+", False),
    ("promis29_pain_interf", "PROMIS-29 Pain Interference", "OtherItems", r"PAININ\d+", False),
    ("iadl", "Instrumental Activities of Daily Living (adults)", "OtherItems", r"IADL\d+", False),
    ("test_anxiety", "Test Anxiety Scale", "OtherItems", r"TAS\d+", False),
    ("ped_fatigue", "Pediatric FACIT-F, self report", "OtherItems", r"Self_pF\d+", False),
    ("ped_fatigue_proxy", "Pediatric FACIT-F, parent report", "OtherItems", r"proxypF\d+", False),
    ("ped_mobility", "PROMIS Pediatric Physical Function - Mobility (CAT)", "OtherItems", r"PROMISPFPed\w+", False),
    ("ped_upper_extremity", "PROMIS Pediatric Upper Extremity (CAT)", "OtherItems", r"PROMISUpExPed\w+", False),
    ("ped_cognition", "Neuro-QoL Pediatric Cognitive Function, self report", "OtherItems", r"NQCOGped\w+C2", False),
    ("ped_cognition_proxy", "Neuro-QoL Pediatric Cognitive Function, parent report", "OtherItems", r"NQCOGped\w+A2", False),
    ("applied_cog_concerns", "PROMIS Applied Cognition - General Concerns (CAT)", "OtherItems", ("scale", "Never"), False),
    ("applied_cog_abilities", "PROMIS Applied Cognition - Abilities (CAT)", "OtherItems", ("scale", "Not at all"), False),
    ("hearing_handicap", "Hearing Handicap Inventory, screening items", "SensoryItems", r"hhi[ae]_s[es]_\d+_\d+", False),
    ("odor_id", "NIH Toolbox Odor Identification", "SensoryItems", r"ol\d\dn[a-z]+", False),
    ("upsit", "University of Pennsylvania Smell Identification Test", "SensoryItems", r"upsit\d+", False),
    ("tactile_discrim", "NIH Toolbox tactile discrimination", "SensoryItems", r"sotddominanthand\d+t\d", False),
]
PROMIS29_RAW = {"promis29_physfunc": "PhysFunc_raw", "promis29_anxiety": "Anxiety_raw",
                "promis29_depression": "Depression_raw", "promis29_fatigue": "Fatigue_raw",
                "promis29_sleep": "Sleep_raw", "promis29_social": "Social_raw",
                "promis29_pain_interf": "Pain_raw"}
EXPECT_ITEMS = {"flanker": 40, "dccs": 40, "odor_id": 10, "upsit": 40, "tactile_discrim": 12,
                "hearing_handicap": 12, "iadl": 11, "test_anxiety": 12, "ped_fatigue": 13,
                "ped_fatigue_proxy": 13, "ped_cognition": 13, "ped_cognition_proxy": 13}
for k in PROMIS29_RAW:
    EXPECT_ITEMS[k] = 4

LANG = {1: "English only", 2: "Spanish only", 3: "Bilingual, English primary", 4: "Bilingual, Spanish primary"}


def read(folder: Path, name: str):
    d, meta = pyreadstat.read_sav(str(folder / f"{name}.sav"))
    d = d.drop_duplicates()
    d["login"] = d["login"].astype(str).str.strip()
    assert not d.duplicated(["login", "assmnt"]).any(), name
    return d, meta.variable_value_labels


def allowed_codes(col, labels, x):
    """The item's valid ordinal codes, from its value labels; non-response codes excluded."""
    vl = labels.get(col)
    if not vl:
        return None
    keep = {int(k) for k, v in vl.items() if not NONRESP.search(str(v))}
    if len(vl) == 2 and set(vl) == {1.0, 7.0}:  # endpoint-labelled 1-7 scale
        keep = set(range(1, 8))
    return keep


def covariates(d):
    base = d.sort_values("assmnt").drop_duplicates("login").set_index("login")
    c = pd.DataFrame(index=base.index)
    c["cov_age"] = base["age"].astype("Int64")
    c["cov_gender"] = base["gender"].map({1: "male", 2: "female"})
    c["cov_hispanic"] = base["hispanic_rc"].map({0: "no", 1: "yes"})
    c["cov_language"] = base["lang"].map(LANG)
    return c


def melt(d, items, labels, construct, rt=False):
    parts, pv, cl = [], {}, {}
    for col in items:
        x = pd.DataFrame({"login": d["login"], "wave": d["assmnt"].astype(int), "resp": d[col]})
        if rt:
            x["rt"] = d[f"{col}_t"] / 1000.0
        x = x.dropna(subset=["resp"])
        if x.empty:
            continue
        assert (x["resp"] == x["resp"].round()).all(), col
        ok = allowed_codes(col, labels, x)
        if ok is None:  # unlabelled 0-4 pediatric PROMIS items and NQCOGped 1-5
            ok = set(range(0, 5)) if col.startswith("PROMIS") else set(range(1, 6))
        bad = set(x["resp"].astype(int)) - ok - {int(k) for k, v in labels.get(col, {}).items() if NONRESP.search(str(v))}
        assert not bad, (col, bad, ok)
        x = x[x["resp"].astype(int).isin(ok)]
        x["item"] = col
        parts.append(x)
        pv[col], cl[col] = sorted(ok), construct
    t = pd.concat(parts, ignore_index=True)
    t["resp"] = t["resp"].astype(int)
    return t, pv, cl


def build(folder: Path):
    data = {f: read(folder, f) for f in FILES}
    logins = sorted(set().union(*(set(d["login"]) for d, _ in data.values())), key=lambda s: (len(s), s))
    idmap = {lg: i + 1 for i, lg in enumerate(logins)}
    covs = {f: covariates(d) for f, (d, _) in data.items()}
    tables = {}

    # emotion
    d, labels = data["EmotionItems"]
    s, _ = read(folder, "EmotionScores")
    m = d.merge(s[["login", "assmnt"] + [e[2] for e in EMOTION]], on=["login", "assmnt"],
                how="left", validate="one_to_one")
    for stem, construct, score, items in EMOTION:
        lo, hi = map(int, re.search(r"(\d+)_(\d+)$", score).groups())
        if isinstance(items, tuple):
            items = [c for c in d.columns if re.fullmatch(items[1], c)
                     and c not in (ANX_SOMATIC if score == "FearAffect18_85" else [])]
        missing = [c for c in items if c not in d.columns]
        assert not missing, (stem, missing)
        band = m[m["age"].between(lo, hi)]
        # the band's responders are the score's sample (checked, not assumed)
        answered = band[items].notna().any(axis=1)
        if score == "SibRejectProx3_12":
            # PedPxySD11m opens the block: 0 = "N/A - child does not have
            # brothers or sisters" ends it (no score), and melt() drops the code
            answered = band[items].where(band[items] != 0).notna().any(axis=1)
        cover = band.loc[answered, score].notna().mean()
        # PositiveAffectProx3_7 is missing from EmotionScores for 541 of the 1,276
        # children who have all nine responses (mostly two sites); the
        # responses are kept, so its coverage floor is lower
        assert cover > (0.55 if score == "PositiveAffectProx3_7" else 0.95), (stem, cover)
        if score in SUM_EXACT:
            P = m[m[score].notna()]
            x = P[items]
            # non-response codes the deposit's own sum counts are filtered later
            assert (x.sum(axis=1) == P[score]).mean() > 0.999, stem
        t, pv, cl = melt(band, items, labels, construct)
        tables[stem] = (t, pv, cl, "EmotionItems")

    # cognition / other / sensory
    for stem, construct, f, pattern, rt in OTHER:
        d, labels = data[f]
        if isinstance(pattern, tuple):
            items = [c for c in d.columns if re.fullmatch(r"PC\d+(_2)?|PC_CaPS\d+", c)
                     and str(labels.get(c, {}).get(1.0, "")).startswith(pattern[1])]
        else:
            items = [c for c in d.columns if re.fullmatch(pattern, c)]
        assert items, stem
        if stem in EXPECT_ITEMS:
            assert len(items) == EXPECT_ITEMS[stem], (stem, len(items))
        if stem in PROMIS29_RAW:
            raw = d[PROMIS29_RAW[stem]]
            ok = raw.notna() & d[items].notna().all(axis=1)
            assert (d.loc[ok, items].sum(axis=1) == raw[ok]).all(), stem
        t, pv, cl = melt(d, items, labels, construct, rt=rt)
        tables[stem] = (t, pv, cl, f)

    out = {}
    for stem, (t, pv, cl, f) in tables.items():
        t = t.merge(covs[f], left_on="login", right_index=True, how="left", validate="many_to_one")
        t["id"] = t["login"].map(idmap)
        cols = ["id", "item", "resp", "wave"] + (["rt"] if "rt" in t.columns else [])
        t = t[cols + [c for c in t.columns if c.startswith("cov_")]]
        out[PREFIX + stem] = (t, pv, cl)
    return out


def finish(name, t, pv, cl):
    assert len(name) <= 40, name
    t = t.sort_values(["id", "wave", "item"]).reset_index(drop=True)
    assert not t.duplicated(["id", "wave", "item"]).any(), name
    if t["id"].nunique() < 100:
        return f"{name}: SKIPPED, {t['id'].nunique()} ids (< 100)"
    if t["item"].nunique() < 3:
        return f"{name}: SKIPPED, {t['item'].nunique()} items (< 3)"
    checks = run_qc(t, permitted_values=pv, item_constructs=cl)
    fails = [(c.name, c.detail) for c in checks if c.status == "fail"]
    assert not fails, (name, fails)
    report = irw_validate.validate_frame(
        t, label=name, profile="upload",
        context={"permitted_values": pv, "item_constructs": cl})
    assert report.conforms and not report.errors, \
        (name, [(f.check, f.message) for f in report.errors])
    for f in report.findings:
        print(f"    [{f.severity}] {name} {f.check}: {f.message}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t.to_csv(OUT_DIR / f"{name}.csv", index=False)
    return (f"{name}.csv: rows={len(t)} ids={t['id'].nunique()} "
            f"items={t['item'].nunique()} resp={t['resp'].min()}-{t['resp'].max()}")


def convert(argv) -> None:
    if len(argv) != 1:
        sys.exit("usage: nihtb_norming.py <folder with the unzipped FF4DI7 files>")
    tables = build(Path(argv[0]))
    for name in sorted(tables):
        print(finish(name, *tables[name]))


if __name__ == "__main__":
    convert(sys.argv[1:])
