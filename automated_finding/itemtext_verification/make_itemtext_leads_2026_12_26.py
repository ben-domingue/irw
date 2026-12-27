"""Item text for the 2026-12-26 leads pass (6 tables).

Run from automated_finding/ after the data scripts, with the source files in runs/raw/<key>/.
Usage: python3 itemtext_verification/make_itemtext_leads_2026_12_26.py
"""
import glob
import re

import pandas as pd

OUT = "itemtext_output"
COLS = ["table", "section_id", "item", "instrument", "language", "instructions", "section_prompt", "item_text", "correct_response",
        "option_text", "resp", "instructions_translated", "section_prompt_translated", "item_text_translated", "option_text_translated"]


def src(key, ext):
    f = [q for q in glob.glob(f"runs/raw/{key}/*") if q.endswith(ext)]
    assert len(f) == 1, f
    return f[0]


def build(table, instrument, stems, options, language=None, instructions=None, sections=None, **tr):
    """stems {item: text}, options {resp: label or None}; sections {item: (number, prompt)}."""
    r = pd.read_csv(f"irw_output/{table}.csv")
    assert set(r["item"]) == set(stems) and set(r["resp"]) <= set(options), table
    rows = []
    for it, text in stems.items():
        k, prompt = (sections or {}).get(it, (1, None))
        for v, lab in options.items():
            rows.append(dict(table=table, section_id=f"{table}_{k}", item=it, instrument=instrument, language=language, instructions=instructions,
                             section_prompt=prompt, item_text=text and re.sub(r"\s+", " ", text).strip(), option_text=lab, resp=v,
                             instructions_translated=tr.get("instr_en"), item_text_translated=tr.get("stems_en", {}).get(it),
                             option_text_translated=tr.get("options_en", {}).get(v)))
    d = pd.DataFrame(rows, columns=COLS)
    drop = [] if tr else [c for c in COLS if c.endswith("_translated")]
    d.drop(columns=drop + ([] if language else ["language"])).to_csv(f"{OUT}/{table}__items.csv", index=False)
    print(table, len(stems), "items")


# Academics in the pandemic: the column heading is "<question> - <item>"
h = [c for c in pd.read_excel(src("a94", "xlsx")).columns if " - " in c]
scale = {1: "Not at all", 2: "Little", 3: "Much"}
for t, stem, n in (("work_ability", "has impacted your ability in", 4), ("relationships", "has influenced your relationships", 9),
                   ("routines", "has changed your routines in", 7), ("work_satisfaction", "satisfaction with...", 8)):
    c = [x for x in h if stem in x]
    assert len(c) == n
    q = {x.split(" - ")[0].strip() for x in c}
    assert len(q) == 1, q
    code = {re.sub(r"[^a-z0-9]+", "_", x.split(" - ")[-1].strip().lower()).strip("_"): x.split(" - ")[-1] for x in c}
    build("ozturkcan_2024_" + t, "Survey on academics' work and well-being during the COVID-19 pandemic", code, scale, instructions=re.sub(r"\s+", " ", q.pop()))

# Health sciences librarians: question 17 of the survey instrument (deposit Appendix A)
build("barrwalker_2019_work_feelings", "Feelings about work in the past month, 10 items",
      {"anxiety": "Anxiety", "burnout": "Burnout", "demotivation": "Demotivation", "overworked": "Feeling overworked", "passion": "Passion for your work",
       "pride": "Pride", "procrastination": "Procrastination", "satisfaction": "Satisfaction", "stress": "Stress", "delegating": "Trouble delegating"},
      dict(enumerate(["Never", "Once or twice a month", "Once a week", "More than twice a week", "Every day"], 1)),
      instructions="How often have you experienced any of the following related to your work in the past month?")

# Death, Osgood semantic differential: word pairs in questionnaire order, Greek and English
GR = """ΕΥΧΑΡΙΣΤΟΣ ΔΥΣΑΡΕΣΤΟΣ ΜΕΓΑΛΟΣ ΜΙΚΡΟΣ ΓΡΗΓΟΡΟΣ ΑΡΓΟΣ ΚΑΛΟΣ ΚΑΚΟΣ ΔΥΝΑΤΟΣ ΑΔΥΝΑΤΟΣ ΖΩΝΤΑΝΟΣ ΝΕΚΡΟΣ ΓΛΥΚΟΣ ΞΙΝΟΣ
ΙΣΧΥΡΟΣ ΑΝΙΣΧΥΡΟΣ ΘΟΡΥΒΩΔΗΣ ΗΡΕΜΟΣ ΧΡΗΣΙΜΟΣ ΑΧΡΗΣΤΟΣ ΟΥΣΙΑΣΤΙΚΟΣ ΕΠΙΠΟΛΑΙΟΣ ΝΕΟΣ ΓΕΡΟΣ""".split()
EN = """PLEASANT UNPLEASANT BIG SMALL FAST SLOW GOOD BAD STRONG WEAK ALIVE DEAD SWEET SOUR POWERFUL POWERLESS NOISY CALM USEFUL USELESS
IMPORTANT TRIVIAL YOUNG OLD""".split()
pair = lambda w: {f"Q{i + 1}": (w[2 * i], w[2 * i + 1]) for i in range(12)}
g, e = pair(GR), pair(EN)
t = "vasilopoulos_2026_death_semdiff"
build(t, "Osgood semantic differential, meaning of death", {k: " - ".join(v) for k, v in g.items()}, dict.fromkeys(range(1, 8)), language="Greek",
      instructions="Η προκείμενη βαθμονόμηση αναφέρεται στη συσχέτιση που αποδίδεις στη σημασία της έννοιας ΘΑΝΑΤΟΣ με τα εννοιολογικά δίπολα που ακολουθούν.",
      instr_en="The scoring refers to the correlation you attribute to the meaning of DEATH with the conceptual dipoles that follow.",
      stems_en={k: " - ".join(v) for k, v in e.items()})
d = pd.read_csv(f"{OUT}/{t}__items.csv", dtype={"option_text": object, "option_text_translated": object})
for r, side in ((1, 0), (7, 1)):  # the end points are the two words
    m = d["resp"] == r
    d.loc[m, "option_text"] = d.loc[m, "item"].map(lambda k: g[k][side])
    d.loc[m, "option_text_translated"] = d.loc[m, "item"].map(lambda k: e[k][side])
d.to_csv(f"{OUT}/{t}__items.csv", index=False)

# Emotions attributed to two groups (0-100 slider, only the ends are labelled): the column heading is the question
h = [str(v).strip() for v in pd.read_excel(src("r3", "infrahumanization_experiment.xlsx"), header=None).iloc[1]]
code = {}
for i, q in enumerate(h[26:98]):
    group, word = re.fullmatch(r"How strongly do you think (Christians|Muslims) typically feel (?:feels )?(\w+)\?", q).groups()
    code[f"{'most' if i < 40 else 'least'}_{group.lower()}_{word}"] = q.replace("feel feels", "feel")
build("bunce_2025_emotion_attribution", "Emotion attribution ratings, Christians and Muslims", code,
      {v: {0: "Not at all", 100: "Very strongly"}.get(v) for v in range(101)})

# Visits to green areas and forests: sheet "Question code" gives each question by its code, in English (asked in Polish)
q = pd.read_excel(src("r4", "forests.xlsx"), sheet_name="Question code")
q = dict(zip(q["Question code"], q["Question"]))
build("korcz_2024_green_visits", "Frequency of visits to green and forest areas", {c: q[c] for c in ("A1", "A2", "A3", "A4")},
      dict(enumerate(["never", "weekends only", "1-2 times a week", "3-4 times a week", "5-6 times a week", "every day"])), language="Polish")
