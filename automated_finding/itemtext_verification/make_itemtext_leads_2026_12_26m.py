"""Item text for tables of the 2026-12-26 lead groups that were first left without a full check (2026-12-26m).

Run from automated_finding/ after data/yuan_2025_fooddelivery.py, lin_2022_shortvideo.py, alkindi_2026_chatgpt.py and
manavopoulos_2025_participatory_budgeting.py. Usage: python3 -I itemtext_verification/make_itemtext_leads_2026_12_26m.py
"""
import glob
import site
import sys

sys.path.append(site.getusersitepackages())
import pandas as pd  # noqa: E402

COLS = ["table", "section_id", "item", "instrument", "language", "instructions", "section_prompt", "item_text", "option_text", "resp",
        "instructions_translated", "item_text_translated", "option_text_translated"]


def build(table, instrument, stems, options, language, instructions=None, sections=None, english=None, options_en=None):
    """stems {item: text}; options {resp: label}; sections {item: (number, prompt)}; english {item: text}."""
    r = pd.read_csv(f"irw_output/{table}.csv")
    assert set(r["item"]) == set(stems) and set(r["resp"]) <= set(options), table
    rows = []
    for it, text in stems.items():
        k, prompt = (sections or {}).get(it, (1, None))
        for v in sorted(set(r["resp"])):
            rows.append(dict(table=table, section_id=f"{table}_{k}", item=it, instrument=instrument, language=language, instructions=instructions, section_prompt=prompt,
                             item_text=text, option_text=options[v], resp=v, item_text_translated=(english or {}).get(it), option_text_translated=(options_en or {}).get(v)))
    d = pd.DataFrame(rows, columns=COLS)
    d = d[[c for c in COLS if c in COLS[:10] or d[c].notna().any()]]
    d.to_csv(f"itemtext_output/{table}__items.csv", index=False)
    print(table, len(stems), "items")


# Yuan & Wang (2025), S2 File. Three statements a topic, in the order printed; the data codes are the topic and a number.
I = "This survey was conducted using the Likert Scale. The scoring scale is: 1= strongly disagree; 2= disagree; 3= general agreement; 4= Agree; 5= Strongly agree. Please choose according to your actual feelings."
O = {1: "strongly disagree", 2: "disagree", 3: "general agreement", 4: "Agree", 5: "Strongly agree"}
W = {
    "food": ("Food", "Food quality", ["Fresh food will increase my consumption intention", "Good taste in food will increase my consumption intention", "Nutritious food will increase my consumption intention"]),
    "comments": ("Comment", "Comments", ["Before ordering food online, I usually browse comments about the store or the food", "Positive comments from other buyers will increase my consumption intention",
                                         "Negative comments from other buyers will decrease my consumption intention"]),
    "photos": ("Photo", "Photos of kitchen", ["Before ordering food online, I usually browse photos of kitchen about the store", "Clear kitchen will increase my consumption intention", "Dirty kitchen will decrease my consumption intention"]),
    "speed": ("Speed", "Delivery speed", ["Fast or on-time delivery can increase my consumption intention", "The longer the delivery time, the lower my willingness to consume",
                                          "Real-time updates on the status of online food delivery service orders can increase my consumption intention"]),
    "packaging": ("Packaging", "Packaging", ["Before ordering food online, I usually browse the food package", "Good quality or attractive packaging will increase my consumption intention",
                                             "Poor quality or unattractive packaging will decrease my consumption intention"]),
    "intention": ("Intention", "Consumption intention", ["I will continue to use online food delivery services in the future", "I would like to recommend online food delivery service to friends around me", "I am willing to order food online for a long time"]),
}
Q = "Online food delivery questionnaire of Yuan & Wang (2025)"
for name, (p, head, st) in W.items():
    build("yuan_2025_fooddelivery_" + name, Q, {f"{p}{i}": t for i, t in enumerate(st, 1)}, O, "Chinese", I, {f"{p}{i}": (1, head) for i in (1, 2, 3)})
st = ["Before I buy this type of food, I want to browse calorie labels", "The use of calorie labels for this type of store is necessary", "For this type of store, I would want to buy food with a calorie label"]
S = [("Dessert", "Dessert stores"), ("Fried", "Fried food stores"), ("Homecooked", "Home-cooked food stores"), ("Lightmeal", "Light meal stores")]
build("yuan_2025_fooddelivery_calorie", Q, {f"{p}{i}": t for p, _ in S for i, t in enumerate(st, 1)}, O, "Chinese", I, {f"{p}{i}": (k, h) for k, (p, h) in enumerate(S, 1) for i in (1, 2, 3)})

# Lin, Chen & Zhang (2022), Table 1: code and wording side by side. Only the four scales whose Table 1 order agrees with the S1 questionnaire.
W = {
    "value": ("CPV", ["I think the products sold on short video platforms have good performance.", "I think the products sold on short video platforms have high quality.", "I think the products sold on short video platforms are reliable."]),
    "satisfaction": ("CS", ["I’m satisfied with the shopping on short video apps.", "I think it wise to buy products on short video apps.", "I’m more satisfied with the shopping on short video apps than on other platforms."]),
    "loyalty": ("CL", ["Compared with other shopping platforms, this short video app is used by me most frequently.", "I prefer short video apps to other shopping platforms.", "I will keep using this short video app if I have no special need."]),
    "repurchase": ("RI", ["I’d like to use short video platforms for a long time.", "I’d like to recommend my friends to shop on short video platforms.", "If necessary, it is likely for me to buy other products on short video platforms."]),
}
for name, (p, st) in W.items():
    build("lin_2022_shortvideo_" + name, "Short video repurchase questionnaire of Lin, Chen & Zhang (2022)", {f"{p}{i}": t for i, t in enumerate(st, 1)},
          {1: "Strongly disagree", 2: None, 3: None, 4: None, 5: "Strongly agree"}, "Chinese")

# Alkindi et al. (2026), sheet Keterangan Kode: code and Indonesian wording. English by the IRW.
f = glob.glob("runs/raw_cache/alkindi_2026_chatgpt/*.xlsx")[0]
k = pd.read_excel(f, sheet_name="Keterangan Kode", header=None)
k = {a: " ".join(str(b).split()) for a, b in zip(k[0], k[2])}
EN = {
    "LCSR1": "I feel that OpenAI applies user data safety rules properly.",
    "LCSR2": "I feel that OpenAI has set appropriate rules for its users to follow.",
    "LCSR3": "I feel that OpenAI makes an effort to comply with regulations relating to the safety of its users.",
    "LCSR4": "I feel that OpenAI's management makes an effort to comply with applicable law in operating its platform.",
    "LCSR5": "I feel that OpenAI will not use the ChatGPT platform for purposes that harm its users.",
    "PC1": "I am worried about how my personal data is handled by the ChatGPT platform.",
    "PC2": "I feel I have little control over my personal data when using the ChatGPT platform.",
    "PC3": "I am worried that ChatGPT collects more information than is actually needed.",
    "PC4": "I am worried about the potential misuse of my personal information by OpenAI.",
    "PC5": "I feel that my conversations and activity on ChatGPT are monitored excessively.",
    "CT1": "I trust ChatGPT to answer my questions accurately.",
    "CT2": "I feel that ChatGPT can be relied on to provide relevant and useful information.",
    "CT3": "I feel that ChatGPT has sufficient ability to help meet my needs.",
    "CT4": "I believe that ChatGPT gives responses that are in my best interest.",
    "CT5": "I feel that ChatGPT gives information honestly in every interaction.",
    "CT6": "I can rely on ChatGPT to give consistent results every time it is used.",
    "CT7": "Overall, I trust ChatGPT as a dependable AI-based tool.",
}
for name, p, n in (("legal_csr", "LCSR", 5), ("privacy_concern", "PC", 5), ("trust", "CT", 7)):
    c = [f"{p}{i}" for i in range(1, n + 1)]
    build("alkindi_2026_chatgpt_" + name, "ChatGPT customer trust questionnaire of Alkindi, Tanwira & Sebayang (2026)", {i: k[i] for i in c}, {1: "strongly disagree", 2: None, 3: None, 4: None, 5: "strongly agree"},
          "Indonesian", english={i: EN[i] for i in c})

# Manavopoulos (2025), codebook PDF: variable name and English wording.
Q = "DEMOTEC participatory budgeting questionnaire, Manavopoulos 2025"
st = ["Local authorities take residents’ views into account when making decisions.", "Local authorities need to make more effort to find out what local people want.",
      "I feel informed about the services and benefits provided by the local authorities.", "Corruption in the local authorities is widespread."]
build("manavopoulos_2025_pb_local_government", Q, {f"localGov{i}": t for i, t in enumerate(st, 1)}, {1: "Completely disagree", 2: "Disagree", 3: "Neither agree nor disagree", 4: "Agree", 5: "Completely agree"}, "Dutch; English; Greek; Polish; Romanian",
      "Thinking specifically about local authorities in [city name]. How do you feel about the following statements, using the same scale as before (from “Completely Disagree - CD” to “Completely Agree - CA”?")
st = ["I felt comfortable speaking up.", "I was able to put forward my views.", "I learnt things from others.", "I feel that my time was well spent.", "People in the group have very different ideas about what is good for [city name].",
      "I am very satisfied with the decisions made by the group.", "Others in the group did not change their minds, even if the others presented good arguments.", "It is difficult, maybe even impossible, to find solutions on which everyone agrees."]
build("manavopoulos_2025_pb_process", Q, {f"processEval{i}": t for i, t in enumerate(st, 1)}, {0: "Does not apply at all", **{i: None for i in range(1, 10)}, 10: "Applies perfectly"}, "Dutch; English; Greek; Polish; Romanian",
      "When thinking back on your entire experience through these meetings, how much do the following apply to you? Use the scale below, where: 0 indicates: “this does not apply to my experience at all” and 10 indicates: “this applies to my experience perfectly")
