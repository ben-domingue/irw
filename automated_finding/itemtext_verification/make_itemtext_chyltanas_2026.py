#!/usr/bin/env python3
"""Item text for chyltanas_2026_czytest, from the deposit's CZYTEST-items.pdf (OSF dsxg4, CC BY 4.0).

The PDF lists the 41 test items in order with the instrument's own item code beside each one
(Yoga_0 ... Petition_40, the codes data/chyltanas_2026_czytest.py writes), the item type
(MC = multiple choice, MR = multiple region: the respondent marks regions of the text image)
and the correct responses. Every item says "select all that apply".

Layout decisions:
  * `item_text` holds the Polish stem; for MC items the four printed options follow, numbered
    "1." to "4." on their own lines, because `correct_response` refers to them by number and
    a single option is not a response category here: an item is scored 1 when the selected
    set is right, so no option maps onto resp 0 or 1. `option_text` is therefore blank.
  * `correct_response` = the PDF's key for MC items ("1;4"); blank for MR items, whose key is
    a coloured region in img/<vignette>_highlighted.png, not text.
  * `section_id` = the vignette (12 texts), the same grouping as the table's item_family. The
    texts themselves are images, so `section_prompt` is blank.
  * `*_translated` = English written by IRW (translation_source=machine_translation): the
    deposit has no English item wording.
"""
import csv
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import requests

TABLE = "chyltanas_2026_czytest"
PDF_URL = "https://osf.io/download/g3evf/"
HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "itemtext_output" / f"{TABLE}__items.csv"
RESP = HERE.parent / "irw_output" / f"{TABLE}.csv"
INSTRUMENT = "CZYTEST: online test of functional reading comprehension for adults (Polish)"


# English for each stem, then (MC only) the four options, in PDF order.
EN = {
 "Yoga_0": ("Look at this notice. In which part is the information about what to bring to the class? Select all the correct parts of the notice.", []),
 "Yoga_1": ("In which part of the notice is the information about the name of the club? Select all the correct parts.", []),
 "Yoga_2": ("Should you bring a training mat to the class? Select all the correct answers.",
            ["Yes, you need to bring a towel and a mat", "Yes, because the classes are free", "No, you need to bring a towel but not a mat", "No, because the classes are free"]),
 "Yoga_3": ("What are all the times when the classes take place? Select all the correct answers.",
            ["Mondays at 11.00", "Mondays at 17.00", "Wednesdays at 11.00", "Wednesdays at 17.00"]),
 "Swimming_4": ("Look at this notice about swimming lessons. In which part of the notice is the information about group size? Select all the correct parts.", []),
 "Swimming_5": ("How long do the classes for non-advanced groups last? Select all the correct answers.",
                ["15 minutes", "45 minutes", "60 minutes", "75 minutes"]),
 "Swimming_6": ("When does the break in classes end? Select all the correct answers.",
                ["4 May", "8 June", "11 June", "23 July"]),
 "Declaration_7": ("Look at this declaration. What reasons for choosing a new clinic does the declaration provide for? Select all the correct answers.",
                   ["Consumer rights", "Moving house", "Turning 18, if your doctor until now was a paediatrician", "Serious illness, if your doctor until now has a different specialisation"]),
 "Declaration_8": ("At most how many times a year can you choose a new clinic? Select all the correct answers.",
                   ["Only once", "Once or twice", "Three times", "There is no information about the maximum number of changes"]),
 "Declaration_9": ("When do you have to answer point 11? Select all the correct answers.",
                   ["In every case the whole application must be completed", "When choosing a clinic for the second time in a year", "When choosing a clinic for the third or a later time in a year", "When you want to give additional information"]),
 "Elevator_10": ("Look at this notice for residents. In which part are the dates of the repair given? Select all the correct parts of the notice.", []),
 "Elevator_11": ("According to the notice, how can you successfully contact the housing cooperative with questions? Select all the correct answers.",
                 ["By phone, Monday to Friday", "By phone, only on Monday and Thursday", "By email at kontakt@naszdom.pl", "In person at the administration office, Monday to Friday"]),
 "Elevator_12": ("What is expected of the residents of stairwell 3? Select all the correct answers.",
                 ["Turning off the electricity in their flats", "Removing private belongings from the shared parts of the building", "Phoning the building administrator", "Having a meeting with the building administrator"]),
 "Yoghurt_13": ("Look at this comparison of two yoghurts. What can you learn from it? Select all the correct answers.",
                ["That the milk in 'Rzeka Mleka' was pasteurised", "That 'Zielona Dolina' contains less sugar than 'Rzeka Mleka'", "That both yoghurts contain live bacterial cultures", "That both yoghurts have the same amount of fat"]),
 "Yoghurt_14": ("Which of the bacterial cultures listed in the comparison are live yoghurt cultures? Select all the correct answers.",
                ["Streptococcus thermophilus", "Lactobacillus bulgaricus", "L. acidophilus", "Bifidobacterium lactis"]),
 "Yoghurt_15": ("Which brand's package contains more yoghurt? Select all the correct answers.",
                ["Rzeka Mleka", "Zielona Dolina", "No information is given", "The packages are the same"]),
 "Yoghurt_16": ("From which part of the comparison can you find out the weight of the 'Zielona Dolina' yoghurt? Select all the correct parts.", []),
 "Cancer_17": ("Look at this poster. How many women worldwide are diagnosed with breast cancer each year? Select all the correct parts of the notice.", []),
 "Cancer_18": ("On which days of the week can the offered examination be done? Select all the correct answers.",
               ["Monday", "Tuesday", "Wednesday", "Friday"]),
 "Cancer_19": ("How can you register for the examination? Select all the correct answers.",
               ["By phone", "Through the website", "In person at the registration desk", "At the Breast Cancer Prevention Programme"]),
 "Cancer_20": ("Which criteria must be met to be examined under the programme? Select all the correct answers.",
               ["Being a woman aged 50-55", "Having a referral issued by a National Health Fund doctor", "No preventive mammogram in the last 2 years", "No cancer diagnosis in the last 5 years"]),
 "Course_21": ("Look at this notice about a language course. Which languages are offered? Select all the correct answers.",
               ["English", "Russian", "German", "Italian"]),
 "Course_22": ("What does the price of the course depend on? Select all the correct answers.",
               ["On the number of lessons you take", "On the number of people in the group", "On the language chosen", "On whether you work or study at UWr"]),
 "Course_23": ("Where is the price list for people who do not work or study at UWr? Select all the correct parts.", []),
 "Budget_24": ("Look at this leaflet. According to it, who can vote in the Civic Budget? Select all the correct answers.",
               ["Only people living in Warsaw", "Only people living in the Masovian Voivodeship", "Only people with Polish citizenship", "Only people employed in the Masovian Voivodeship"]),
 "Budget_25": ("What are the possible ways of submitting projects? Select all the correct answers.",
               ["Website", "Collecting signatures", "Paper form", "Multimedia presentation"]),
 "Budget_26": ("What can you learn from this poster? Select all the correct answers.",
               ["What the deadline for submitting projects is", "What amount is available in this edition of the programme", "That on the website bom.mazovia.pl you can both submit a project and cast a vote", "Which projects won in the previous edition"]),
 "Recycling_27": ("Look at this rubbish collection schedule. Where is the information about the year the schedule applies to? Select all the correct areas.", []),
 "Recycling_28": ("What rubbish will be collected in Walim on 3 January? Select all the correct answers.",
                  ["Mixed", "Plastic", "Paper", "Glass"]),
 "Recycling_29": ("How many times in January will plastic be collected from the residents of Rzeczka? Select all the correct answers.",
                  ["1 time", "2 times", "3 times", "4 times"]),
 "Recycling_30": ("When will glass be collected from the residents of Olszyniec? Select all the correct answers.",
                  ["10 January", "14 January", "10 February", "14 February"]),
 "Remotework_31": ("Look at this request. Where in it is the place for a signature? Select all the correct places in the request.", []),
 "Remotework_32": ("Which directive does the request refer to? Select all the correct answers.",
                   ["On introducing compulsory remote work", "On ending compulsory remote work", "On introducing compulsory on-site work", "On ending compulsory on-site work"]),
 "Remotework_33": ("What is the employee requesting? Select all the correct answers.",
                   ["Access to the regulations", "Permission to work from the office", "Permission to work from home", "A change in working conditions at home"]),
 "Remotework_34": ("What can you learn from the request? Select all the correct answers.",
                   ["In which company the directive was introduced", "Whether the employee must have suitable conditions to work from home", "What form of work will apply in the company in the last weeks of December", "For what reason the directive was introduced"]),
 "Spraying_35": ("Look at this notice. What is the building number of the County Office? Select all the correct answers.",
                 ["5", "10", "15", "56"]),
 "Spraying_36": ("Who is the supplementary training addressed to? Select all the correct answers.",
                 ["People who took part in the basic training", "People with a lot of experience in using sprays", "Members of the Polish Chamber of Agriculture", "People from the County Office"]),
 "Spraying_37": ("Where is the information about the certificate issued after the training? Select all the correct parts.", []),
 "Petition_38": ("Look at this petition. How many trees have the institutions designated for felling? Select all the correct answers.",
                 ["10", "50", "100", "758"]),
 "Petition_39": ("What do the authors of the petition think about most of the trees designated for felling? Select all the correct answers.",
                 ["They are dead and pose a danger", "They are alive and have leaves", "They are weakened and need care", "They should be replaced with new plantings"]),
 "Petition_40": ("What are the goals of the petition's authors? Select all the correct answers.",
                 ["Persuading the city mayor to intervene", "Stopping the felling of trees", "Felling trees along the banks of the Struga", "Drawing attention to the needs of animals and birds"]),
}


def parse(raw):
    lines = raw.split("\n")
    lines = lines[next(i for i, l in enumerate(lines) if l.strip() == "Test items") + 1:]
    items, cur, mode = [], None, None
    for l in lines:
        l = l.replace("​", "").strip()
        if not l or l.startswith("Item Item code") or l == "responses":
            continue
        m = re.match(r"^(\d+) (.*)$", l)
        c = re.match(r"^([A-Za-z]+_\d+) (\S+\.png) (MR|MC)(?: (.*))?$", l)
        if c:
            cur.update(code=c[1], type=c[3], key=(c[4] or "").replace(" ", "").replace(",", ";"))
            mode = "after"
        elif l.startswith("●"):
            cur["options"].append(l.lstrip("●").strip())
            mode = "opt"
        elif m and (cur is None or "code" in cur) and int(m[1]) == len(items):
            cur = {"n": int(m[1]), "stem": m[2], "options": []}
            items.append(cur)
            mode = "stem"
        elif mode == "stem":
            cur["stem"] += " " + l
        elif mode in ("opt", "after") and cur["options"]:
            cur["options"][-1] += " " + l
        else:
            raise SystemExit(f"unplaced line: {l!r}")
    return items


def with_options(stem, opts):
    return stem + "".join(f"\n{k}. {o}" for k, o in enumerate(opts, 1))


def main():
    r = requests.get(PDF_URL, timeout=120, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    with tempfile.TemporaryDirectory() as td:
        pdf = Path(td) / "items.pdf"
        pdf.write_bytes(r.content)
        raw = subprocess.run(["pdftotext", "-raw", str(pdf), "-"], capture_output=True, text=True,
                             check=True).stdout
    items = parse(raw)
    assert [it["n"] for it in items] == list(range(41))
    # the PDF's position number is the number in its item code, which is the number in the data column
    assert all(int(it["code"].split("_")[1]) == it["n"] for it in items)
    resp = list(csv.DictReader(open(RESP, encoding="utf-8")))
    assert {it["code"] for it in items} == {r["item"] for r in resp}
    assert set(EN) == {it["code"] for it in items}
    rows = []
    for it in items:
        code, en_stem, en_opts = it["code"], *EN[it["code"]]
        if it["type"] == "MC":
            assert len(it["options"]) == 4 == len(en_opts) and re.fullmatch(r"[1-4](;[1-4])*", it["key"]), code
        else:
            assert not it["options"] and not it["key"] and not en_opts, code
        fam = code.split("_")[0]
        for resp_v in (0, 1):
            rows.append({"table": TABLE, "section_id": f"{TABLE}_{fam}", "item": code, "instrument": INSTRUMENT,
                         "language": "Polish", "instructions": "", "section_prompt": "",
                         "item_text": with_options(it["stem"], it["options"]), "correct_response": it["key"],
                         "option_text": "", "resp": resp_v, "instructions_translated": "",
                         "section_prompt_translated": "", "item_text_translated": with_options(en_stem, en_opts),
                         "option_text_translated": ""})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]), quoting=csv.QUOTE_ALL)
        w.writeheader()
        w.writerows(rows)
    n_mc = sum(it["type"] == "MC" for it in items)
    print(f"{OUT.name}: {len(rows)} rows, {len(items)} items ({n_mc} MC with key, {len(items) - n_mc} MR)")
    print(json.dumps(items[2], ensure_ascii=False))


if __name__ == "__main__":
    main()
