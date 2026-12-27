"""Item text for 21 tables of the leads pass 2026-12-26r.

Run from automated_finding/ after the data/ scripts: python3 -I itemtext_verification/make_itemtext_leads_2026_12_26r.py
Wording read from the raw files in runs/raw_cache where they hold it; the rest is typed from the source named at each block.
"""
import glob
import re
import site
import sys

sys.path.append(site.getusersitepackages())
import pandas as pd  # noqa: E402
import pyreadstat  # noqa: E402

COLS = ["table", "section_id", "item", "instrument", "language", "instructions", "instructions_translated", "section_prompt", "section_prompt_translated", "item_text", "item_text_translated", "correct_response", "option_text", "option_text_translated", "resp"]


def build(table, instrument, stems, options, language, instructions=None, english=None, options_en=None, instructions_en=None, prompt=None, prompt_en=None):
    """stems {item: wording}; options {resp: label} or a function of the item; english/options_en go to the _translated columns."""
    r = pd.read_csv(f"irw_output/{table}.csv")
    assert set(r["item"]) == set(stems), (table, set(r["item"]) ^ set(stems))
    rows = []
    for i, text in stems.items():
        opt = options(i) if callable(options) else options
        seen = set(r.loc[r["item"] == i, "resp"])
        opt = opt or {v: None for v in seen}
        assert seen <= set(opt), (table, i, seen - set(opt))
        for v in sorted(opt):
            rows.append({"table": table, "section_id": f"{table}_1", "item": i, "instrument": instrument, "language": language, "instructions": instructions,
                         "instructions_translated": instructions_en, "section_prompt": prompt, "section_prompt_translated": prompt_en, "item_text": text, "item_text_translated": (english or {}).get(i), "option_text": opt[v], "option_text_translated": (options_en(i) if callable(options_en) else options_en or {}).get(v), "resp": v})
    out = pd.DataFrame(rows, columns=COLS)
    drop = [c for c in COLS if c.endswith("_translated") and out[c].isna().all()] + ([] if language else ["language"])
    out.drop(columns=drop).to_csv(f"itemtext_output/{table}__items.csv", index=False)
    print(table, len(stems), "items")


def cache(script):
    return glob.glob(f"runs/raw_cache/{script}/*")[0]


def ends(lo, hi, a, b):
    return {v: a if v == lo else b if v == hi else None for v in range(lo, hi + 1)}


AGREE7 = {1: "Strongly Disagree", 2: "Disagree", 3: "Somewhat Disagree", 4: "Neither Agree nor Disagree", 5: "Somewhat Agree", 6: "Agree", 7: "Strongly Agree"}

# Huber et al. (2015): first row of the file; the other two sets ask what the typical Democrat or Republican would answer to the same statements
first = pd.read_csv(cache("huber_2015_katrina")).iloc[0]
own = {f"q1{i}": re.sub(r" ?1 = strongly disagree; 7 = strongly agree$", "", first[f"q1{i}"]) for i in range(1, 7)}
ENDS7 = ends(1, 7, "strongly disagree", "strongly agree")
build("huber_2015_katrina_own", "Attitudes to the Hurricane Katrina relief effort (Huber et al. 2015)", own, ENDS7, "English")
for name, code, who in (("democrat", "qudem", "Democrat"), ("republican", "qurep", "Republican")):
    assert all(first[f"{code}{i}"].startswith(f"How much would the typical {who} agree with this statement: q1{i},") for i in range(1, 7))
    build(f"huber_2015_katrina_{name}", f"Attitudes to the Hurricane Katrina relief effort, typical {who} (Huber et al. 2015)", {f"{code}{i}": own[f"q1{i}"] for i in range(1, 7)}, ENDS7, "English",
          prompt=f"How much would the typical {who} agree with this statement:")

# Machulska et al. (2015): value labels of the file; English by IRW
PAIRS = {"gut": ("schlecht", "good", "bad"), "gesund": ("ungesund", "healthy", "unhealthy"), "sexy": ("unsexy", "sexy", "unsexy"), "angenehm": ("unangenehm", "pleasant", "unpleasant"), "harmlos": ("schädlich", "harmless", "harmful"),
         "gesellig": ("ungesellig", "sociable", "unsociable"), "glamourös": ("hässlich", "glamorous", "ugly"), "beruhigend": ("aufreibend", "calming", "stressful")}
build("machulska_2015_smoking", "Attitude to smoking, 8 word pairs (Machulska et al. 2015)", {a: f"{a} - {b[0]}" for a, b in PAIRS.items()}, lambda i: ends(1, 7, i, PAIRS[i][0]), "German",
      english={a: f"{b[1]} - {b[2]}" for a, b in PAIRS.items()}, options_en=lambda i: ends(1, 7, PAIRS[i][1], PAIRS[i][2]))

# Beall et al. (2017): S1 Appendix, Appendix 1B; Q17 is not in the appendix, its label breaks off in the file
build("beall_2017_scientist_motives", "Judged motives of a scientist (Beall et al. 2017)", {
    "Q15": "The primary goal of Dr. Wilson's op-ed in USA Today was to provide impartial information about [topic]",
    "Q16": "The primary goal of Dr. Wilson's op-ed in USA Today was to persuade people to take action about [topic]",
    "Q17": "In his op-ed, Dr. Wilson clearly made an effort to separate his expert analysis of the scientific...",
    "Q18_12": "Dr. Wilson's op-ed in USA Today was motivated by his evaluation of the scientific evidence of the issue",
    "Q18_13": "Dr. Wilson's op-ed in USA Today was motivated by his desire for personal promotion and gain",
    "Q18_14": "Dr. Wilson's op-ed in USA Today was motivated by his desire to serve the public",
    "Q18_15": "Dr. Wilson's op-ed in USA Today was motivated by his political views on the issue"}, AGREE7, "English")

# Abdul Razak et al. (2025): headings of the file, by position as in the data script
c = [" ".join(str(x).split()) for x in pd.read_excel(cache("abdulrazak_2025_flood")).columns]
c = [re.sub(r"\.1$", "", x) for x in c]
for name, code, where, title in (("sources", "source", [6, 8] + list(range(10, 21)), "Sources of flood information"), ("beliefs", "belief", range(24, 30), "Beliefs about flash floods and warnings"),
                                 ("drive", "drive", range(30, 40), "Reasons to drive through a flooded road"), ("avoid", "avoid", range(41, 50), "Reasons not to drive through a flooded road")):
    build(f"abdulrazak_2025_flood_{name}", f"{title} (Abdul Razak et al. 2025)", {f"{code}_{i}": c[k] for i, k in enumerate(where, 1)}, {0: "Disagree", 1: "Agree"} if name == "beliefs" else None, "English")

# Yuan et al. (2026): variable and value labels of the file; English by IRW
_, m = pyreadstat.read_sav(cache("yuan_2026_sportstourism"))
label = {k: re.sub(r"^.*?[(—][A-Z]\d ", "", v)[:-1] for k, v in m.column_names_to_labels.items() if "_Row" in k}
LEVELS = {int(k): v for k, v in m.variable_value_labels["Q5_Row1"].items()}
LEVELS_EN = {1: "strongly disagree", 2: "disagree", 3: "somewhat disagree", 4: "neutral", 5: "somewhat agree", 6: "agree", 7: "strongly agree"}
C, S = " can promote the integrated development of the sports tourism industry", " can significantly promote the integrated development of the sports tourism industry"
EN = {"Q5": [x + S for x in ("Fiscal support for the sports and tourism industry", "Land policy for the sports and tourism industry", "Loan policy for the sports and tourism industry", "Guidance of the sports and tourism industry by local government",
                            "Subsidy and reward policy for the sports and tourism industry", "Government guidance of people's sports and tourism consumption")],
      "Q6": [x + C for x in ("Rich local sports and tourism resources", "Well-developed local sports and tourism infrastructure", "Local advantages of transport and location", "The local environment for innovation")],
      "Q7": [x + C for x in ("The need of sports and tourism firms to improve their business results", "The need of sports and tourism firms to transform and upgrade", "The need of sports and tourism firms to become more competitive", "The lead of major firms in industrial integration")],
      "Q9": [x + C for x in ("The spread of sports technology", "Smart sports tourism services", "Big data and new media marketing technology", "The building of sports industry parks and bases", "Innovation in the ways sports is integrated with related industries")],
      "Q10": [x + C for x in ("Innovative people in firms", "Training firms' employees in innovation", "Employees' understanding of new industries and new forms of business")],
      "Q11": ["In recent years the firm's income has grown considerably", "In recent years the firm's competitiveness has clearly increased", "In recent years the firm's industrial chain has extended quickly", "In recent years the firm's customer base has grown rapidly",
              "In recent years the firm has quickly become better known", "In recent years the firm has overlapped and integrated more with other industries"],
      "Q12": ["Government policy support is insufficient", "Financing is not easy in the sports tourism industry", "Market demand for sports tourism products is insufficient", "Sales channels for sports tourism products are limited", "Sports tourism projects tend to be all alike",
              "Technical ability to run the sports tourism business is lacking", "Technology and innovative people for sports tourism integration are scarce", "The social service system of the sports tourism industry is incomplete"]}
for name, q in (("government", "Q5"), ("resources", "Q6"), ("firms", "Q7"), ("technology", "Q9"), ("staff", "Q10"), ("effects", "Q11"), ("problems", "Q12")):
    items = [f"{q}_Row{i}" for i in range(1, len(EN[q]) + 1)]
    build(f"yuan_2026_sportstourism_{name}", "Survey on factors in the integration of sports and tourism (Yuan et al. 2026)", {i: label[i] for i in items}, LEVELS, "Chinese", english=dict(zip(items, EN[q])), options_en=LEVELS_EN)

# Kucuksonmez et al. (2026): headings of the file; English of 17 motives from Table 3 of the article, the rest by IRW
stem, block = {}, {}
for c in pd.read_excel(cache("kucuksonmez_2026_cinema")).columns:
    k = re.match(r"(S7|S9|S10|S12|S17)[-_.](\d+)[-. ]+(.*)$", str(c))
    if k:
        name = f"{k[1]}_{k[2]}"
        part = re.match(r"(.*) \(([^()]*(?:Tercihi|Belirlemede))\)$", k[3])
        stem[name] = part[1] if part else k[3].strip()
        block[k[1]] = part[2] if part else None
PREFER = {1: "Hiç tercih etmem", 2: "Tercih etmem", 3: "Ne tercih ederim, ne tercih etmem", 4: "Biraz tercih ederim", 5: "Çok tercih ederim"}
PREFER_EN = {1: "I do not prefer it at all", 2: "I do not prefer it", 3: "I neither prefer it nor not", 4: "I prefer it somewhat", 5: "I prefer it a lot"}
OFTEN, OFTEN_EN = {1: "Hiç", 2: "Nadiren", 3: "Ara sıra", 4: "Çoğu zaman", 5: "Her zaman"}, {1: "never", 2: "rarely", 3: "occasionally", 4: "most of the time", 5: "always"}
AGREE, AGREE_EN = {1: "Hiç Katılmıyorum", 2: "Katılmıyorum", 3: "Ne Katılıyorum Ne Katılmıyorum", 4: "Katılıyorum", 5: "Tamamen Katılıyorum"}, {1: "strongly disagree", 2: "disagree", 3: "neither agree nor disagree", 4: "agree", 5: "completely agree"}
KEN = {"S7": ["Comedy", "Action", "Science fiction", "Fantasy", "Documentary", "Romance", "Thriller", "War", "Drama", "Animation", "Horror", "Classic", "Independent", "Festival films", "Erotic", "Musical", "Children's", "Western", "Gay/Lesbian", "Disaster films"],
       "S9": ["Circle of friends", "Internet", "Social media", "IMDb score", "Posters", "Cinema programmes", "Trailer"],
       "S10": ["I watch films to clear my head after a tiring day.", "I watch films to have fun.", "I watch films to take part in an artistic activity.", "I watch films to relax.", "I watch films so that I can talk about them with my social circle afterwards."],
       "S12": ["Cinemas", "DVD", "Internet", "Digital platforms"],
       "S17": ["I feel good while watching movies in the cinema.", "Watching movies in the cinema entertains me a lot.", "Watching movies in the cinema has always relaxed me.", "I enjoy spending time at the cinema with people I love.",
               "I enjoy talking about movies I watch at the cinema with my friends.", "I feel rested while watching movies in the cinema.", "I go to the cinema to escape the dull pace of life.", "I go to the cinema to get rid of boredom.",
               "Going to the cinema helps me forget my problems.", "I have not adopted other ways of watching films.", "I go to the cinema because I feel lonely.", "I think going to the cinema increases my taste in art.",
               "I think going to the cinema improves my aesthetic understanding.", "I go to the cinema because I think it is an important cultural-artistic activity.", "I think going to the cinema increases my general cultural knowledge.",
               "I enjoy watching movies on the big screen with high-quality image and sound technology.", "I enjoy watching movies in the ambiance of the cinema hall.", "I think 3D movies are more effective and satisfying in the cinema.",
               "I think it is easier to focus on the movie in the dark environment of the cinema hall."]}
PROMPT = {"S7": "Film preference", "S9": "In making the decision", "S12": "Preference for watching films"}
for name, q, o, oe, title in (("genres", "S7", PREFER, PREFER_EN, "Kinds of film"), ("influences", "S9", OFTEN, OFTEN_EN, "What decides the choice of a film"), ("reasons", "S10", AGREE, AGREE_EN, "Reasons to watch films"),
                              ("places", "S12", OFTEN, OFTEN_EN, "Where films are watched"), ("motivation", "S17", AGREE, AGREE_EN, "Cinema-going motivation scale (CGMS)")):
    items = [f"{q}_{i}" for i in range(1, len(KEN[q]) + 1)]
    build(f"kucuksonmez_2026_cinema_{name}", f"{title} (Küçüksönmez et al. 2026)", {i: stem[i] for i in items}, o, "Turkish", english=dict(zip(items, KEN[q])), options_en=oe, prompt=block[q], prompt_en=PROMPT.get(q))
