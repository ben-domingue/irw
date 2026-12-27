#!/usr/bin/env python3
"""Item text for seven tables of the third 2026-12-26 sweep whose instruments are cleared in the rights register.

The English form stands in for the wording that was given (irw#2121): `language` names the language of the survey and
the _translated columns stay empty. Codes are the deposits' own item numbers; verify_sweep_2026_12_26d.py tests the order.

  martineztorres_2026_phq9, _cuba_phq9, _gad7, _cuba_gad7   Spanish; the deposits do not name the version used
  esmero_2026_dass21      Brazilian Portuguese; item numbers only
  gaspodini_2023_dass21   Brazilian Portuguese; the column headings carry the wording (questions 109-129), read one by
                          one against the English form. Stored 1-4 without labels, so option_text is blank.
  esmero_2026_saq         Brazilian Portuguese; item numbers only. SAQ short form: 36 items, 24-28 asked about two
                          levels of management. The file does not say which level is which. option_text is blank for
                          the reverse-worded items 11 and 36: the file does not say whether they were recoded.

Not built: carreterobermejo_2025_rses (see itemtext_provenance.csv).
Usage: make_itemtext_sweep_2026_12_26d.py RESPDIR OUTDIR      then normalize_nulls.R
"""
import csv
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_itemtext_phq_gad_2026_11_08 import (  # noqa: E402
    COLS, EN_OPTS, GAD7_EN, GAD7_EN_INSTR, PHQ9_EN, PHQ9_EN_INSTR)

DASS_INSTR = ("Please read each statement and circle a number 0, 1, 2 or 3 which indicates how much the statement applied "
              "to you over the past week. There are no right or wrong answers. Do not spend too much time on any "
              "statement.")
DASS_OPTS = ["Did not apply to me at all", "Applied to me to some degree, or some of the time",
             "Applied to me to a considerable degree, or a good part of time",
             "Applied to me very much, or most of the time"]
DASS = """I found it hard to wind down
I was aware of dryness of my mouth
I couldn't seem to experience any positive feeling at all
I experienced breathing difficulty (eg, excessively rapid breathing, breathlessness in the absence of physical exertion)
I found it difficult to work up the initiative to do things
I tended to over-react to situations
I experienced trembling (eg, in the hands)
I felt that I was using a lot of nervous energy
I was worried about situations in which I might panic and make a fool of myself
I felt that I had nothing to look forward to
I found myself getting agitated
I found it difficult to relax
I felt down-hearted and blue
I was intolerant of anything that kept me from getting on with what I was doing
I felt I was close to panic
I was unable to become enthusiastic about anything
I felt I wasn't worth much as a person
I felt that I was rather touchy
I was aware of the action of my heart in the absence of physical exertion (eg, sense of heart rate increase, heart missing a beat)
I felt scared without any good reason
I felt that life was meaningless""".split("\n")
SAQ_OPTS = ["Disagree Strongly", "Disagree Slightly", "Neutral", "Agree Slightly", "Agree Strongly"]
SAQ = """Nurse input is well received in this clinical area.
In this clinical area, it is difficult to speak up if I perceive a problem with patient care.
Disagreements in this clinical area are resolved appropriately (i.e., not who is right, but what is best for the patient).
I have the support I need from other personnel to care for patients.
It is easy for personnel here to ask questions when there is something that they do not understand.
The physicians and nurses here work together as a well-coordinated team.
I would feel safe being treated here as a patient.
Medical errors are handled appropriately in this clinical area.
I know the proper channels to direct questions regarding patient safety in this clinical area.
I receive appropriate feedback about my performance.
In this clinical area, it is difficult to discuss errors.
I am encouraged by my colleagues to report any patient safety concerns I may have.
The culture in this clinical area makes it easy to learn from the errors of others.
My suggestions about safety would be acted upon if I expressed them to management.
I like my job.
Working here is like being part of a large family.
This is a good place to work.
I am proud to work in this clinical area.
Morale in this clinical area is high.
When my workload becomes excessive, my performance is impaired.
I am less effective at work when fatigued.
I am more likely to make errors in tense or hostile situations.
Fatigue impairs my performance during emergency situations (e.g., emergency resuscitation, seizure).
Management supports my daily efforts:
Management doesn't knowingly compromise patient safety:
Management is doing a good job:
Problem personnel are dealt with constructively by our:
I get adequate, timely information about events that might affect my work, from:
The levels of staffing in this clinical area are sufficient to handle the number of patients.
This hospital does a good job of training new personnel.
All the necessary information for diagnostic and therapeutic decisions is routinely available to me.
Trainees in my discipline are adequately supervised.
I experience good collaboration with nurses in this clinical area.
I experience good collaboration with staff physicians in this clinical area.
I experience good collaboration with pharmacists in this clinical area.
Communication breakdowns that lead to delays in delivery of care are common.""".split("\n")
assert (len(DASS), len(SAQ)) == (21, 36)

PHQ_N, GAD_N = "Patient Health Questionnaire-9 (PHQ-9)", "Generalized Anxiety Disorder-7 (GAD-7)"
DASS_N, SAQ_N = "Depression Anxiety Stress Scales (DASS-21)", "Safety Attitudes Questionnaire, short form (SAQ)"
BLANK = [""] * 9
num = lambda s: {f"{s}{k}": k for k in range(1, 37)}  # noqa: E731
SAQ_CODE = {**num("SAQ_"), **{f"SAQ_{k}_1": k for k in range(24, 29)}}
# table: instrument, language, instructions, stems, {code: printed number}, options, lowest resp
T = {
    "martineztorres_2026_phq9": (PHQ_N, "Spanish", PHQ9_EN_INSTR, PHQ9_EN, num("PHQ_9_p"), EN_OPTS, 0),
    "martineztorres_2026_cuba_phq9": (PHQ_N, "Spanish", PHQ9_EN_INSTR, PHQ9_EN, num("PHQ"), EN_OPTS, 0),
    "martineztorres_2026_gad7": (GAD_N, "Spanish", GAD7_EN_INSTR, GAD7_EN, num("GAD_7_p"), EN_OPTS, 0),
    "martineztorres_2026_cuba_gad7": (GAD_N, "Spanish", GAD7_EN_INSTR, GAD7_EN, num("GAD"), EN_OPTS, 0),
    "esmero_2026_dass21": (DASS_N, "Portuguese", DASS_INSTR, DASS, num("DASS_"), DASS_OPTS, 0),
    "gaspodini_2023_dass21": (DASS_N, "Portuguese", "", DASS, {f"dass{k + 108}": k for k in range(1, 22)}, BLANK, 1),
    "esmero_2026_saq": (SAQ_N, "Portuguese", "", SAQ, SAQ_CODE, SAQ_OPTS, 1),
}


def main():
    resp_dir, out = Path(sys.argv[1]), Path(sys.argv[2])
    for table, (inst, lang, instr, stems, code, opts, lo) in T.items():
        r = pd.read_csv(resp_dir / f"{table}.csv", usecols=["item", "resp"])
        items, vals = sorted(r.item.unique(), key=lambda c: (code[c], c)), sorted(int(v) for v in r.resp.unique())
        with open(out / f"{table}__items.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, COLS, restval="NA", lineterminator="\n")
            w.writeheader()
            for c in items:
                for v in vals:
                    o = "" if c in ("SAQ_11", "SAQ_36") else opts[v - lo]
                    w.writerow(dict(table=table, section_id=f"{table}_1", item=c, instrument=inst, language=lang,
                                    instructions=instr or "NA", item_text=stems[code[c] - 1], option_text=o or "NA",
                                    resp=v))
        print(table, len(items), vals)


if __name__ == "__main__":
    main()
