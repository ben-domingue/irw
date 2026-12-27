"""Item text for 9 tables of the leads pass 2026-12-26p.

Run from automated_finding/ after the data/ scripts: python3 -I itemtext_verification/make_itemtext_leads_2026_12_26p.py
Wording read from the raw files in runs/raw_cache where they hold it; the rest is typed from the source named at each block.
"""
import glob
import site
import sys

sys.path.append(site.getusersitepackages())
import pandas as pd  # noqa: E402

COLS = ["table", "section_id", "item", "instrument", "language", "instructions", "instructions_translated", "section_prompt", "item_text", "item_text_translated", "correct_response", "option_text", "option_text_translated", "resp"]


def build(table, instrument, stems, options, language, instructions=None, english=None, options_en=None, instructions_en=None):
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
                         "instructions_translated": instructions_en, "item_text": text, "item_text_translated": (english or {}).get(i), "option_text": opt[v], "option_text_translated": (options_en or {}).get(v), "resp": v})
    out = pd.DataFrame(rows, columns=COLS)
    drop = [c for c in COLS if c.endswith("_translated") and out[c].isna().all()] + ([] if language else ["language"])
    out.drop(columns=drop).to_csv(f"itemtext_output/{table}__items.csv", index=False)
    print(table, len(stems), "items")


def cache(script):
    return glob.glob(f"runs/raw_cache/{script}/*")[0]


def ends(lo, hi, a, b):
    return {v: a if v == lo else b if v == hi else None for v in range(lo, hi + 1)}



AGREE5 = {1: "strongly disagree", 2: "disagree", 3: "general", 4: "agree", 5: "strongly agree"}

# Li et al. (2022): headings of the file; the first word is the item code
d = pd.read_excel(cache("li_2022_onlinemuseum"))
build("li_2022_onlinemuseum", "Evaluation scale for virtual museum tours, 18 items (Li et al. 2022)", {c.split(" ", 1)[0]: c.split(" ", 1)[1].strip() for c in d.columns if c.startswith("Q")}, AGREE5, "Chinese")

# Suzuki et al. (2015): headings of the file, in order
d = pd.read_csv(cache("suzuki_2015_preq"), encoding="shift_jis")
build("suzuki_2015_preq", "Parenting Resilience Elements Questionnaire (PREQ)", {f"PREQ_{i}": " ".join(c.split()) for i, c in enumerate(d.columns, 1)}, ends(1, 7, "strongly disagree", "strongly agree"), "Japanese")

# Kirby et al. (2019): headings of the two sheets, in order
for name, sheet, who in (("natural", "Nat Sci", "natural science"), ("social", "Soc Sci", "social science")):
    c = list(pd.read_excel(cache("kirby_2019_sciencecompetence"), sheet_name=sheet).columns)
    build(f"kirby_2019_sciencecompetence_{name}", f"Respect for scientists and methodological rigor, {who} (Kirby et al. 2019)", {f"S{i}": " ".join(x.split()) for i, x in enumerate(c[1:16], 1)},
          {1: "strongly disagree", 2: "disagree", 3: "agree", 4: "strongly agree"}, "English")
    build(f"kirby_2019_sciencecompetence_{name}_iq", f"Perceived intelligence of {who.replace('science', 'scientists')}, 5 word pairs (after Bartneck et al. 2009)", {x: x.replace("-", " - ") for x in c[16:21]},
          lambda i: ends(1, 5, *i.split("-")), "English")

# Menninghaus et al. (2015): column names; English from Table 4 of the article, turned to the order of the German pair
en = dict(freudig_freudlos="joyful - cheerless", traurig_gluecklich="sad - happy", sonnig_wolkig="sunny - cloudy", hell_dunkel="bright - dark", angenehm_unangenehm="pleasant - unpleasant", lustig_nervig="funny - annoying", erhebend_niederdrueckend="elevating - depressing",
          anziehend_abstossend="attractive - repulsive", angespannt_entspannt="tense - relaxed", warm_kalt="warm - cold", klar_truebe="clear - hazy", tragisch_komisch="tragic - funny", sicher_unsicher="safe/ certain - insecure/ uncertain", schwer_leicht="difficult/ heavy - easy/ light",
          eingebunden_ausgeschlossen="involved - excluded", langweilig_interessant="boring - interesting", allein_zusammen="alone - together", offen_geschlossen="open - closed", weit_eng="wide - narrow", erregend_beruhigend="arousing - soothing", bewegt_ruhig="in motion - still",
          nachdruecklich_zurueckhaltend="vehement - restrained", geraeuschvoll_still="noisy - silent", wach_muede="awake - tired", schnell_langsam="quick - slow", hart_weich="hard - soft", fest_fluessig="solid/ firm - liquid", eckig_rund="angular - round", rational_emotional="rational - emotional",
          grob_fein="coarse - fine", maskulin_feminin="masculine - feminine", egoistisch_altruistisch="egoistic - altruistic", ueberlegen_unterlegen="superior - inferior", maechtig_fuegsam="powerful - submissive", gross_klein="big/ large/ grand - small", kraeftig_schwach="strong - weak",
          starr_flexibel="rigid - flexible", ernst_spielerisch="serious - playful", kindlich_erwachsen="childlike - adult", hungrig_satt="hungry - sated")
flat = str.maketrans({"\u00e4": "ae", "\u00f6": "oe", "\u00fc": "ue", "\u00df": "ss"})
cols = pd.read_csv(cache("menninghaus_2015_beingmoved"), sep=";", encoding="latin1", nrows=1).columns
stems = {c.translate(flat): c.replace("_", " - ") for c in cols if c.translate(flat) in en}
t = "menninghaus_2015_beingmoved"
build(t, "Semantic differential, 40 adjective pairs (Menninghaus et al. 2015)", stems, lambda i: ends(1, 7, *stems[i].split(" - ")), "German", english=en,
      instructions="Sch\u00e4tzen Sie dieses Gef\u00fchl anhand der untenstehenden Skalen ein, indem Sie den Wert ankreuzen, der Ihre Gef\u00fchlslage am zutreffendsten beschreibt.")
x = pd.read_csv(f"itemtext_output/{t}__items.csv")
x["option_text_translated"] = [en[i].split(" - ")[0 if v == 1 else 1] if v in (1, 7) else None for i, v in zip(x["item"], x["resp"])]
x.to_csv(f"itemtext_output/{t}__items.csv", index=False)

# Stewart et al. (2023): first row of the file; the text before " - " is the lead-in
first = pd.read_csv(cache("stewart_2023_medai")).iloc[0]
full = {c: " ".join(str(first[c]).split()) for c in first.index if c.startswith(("Q5_", "Q7_", "Q8_", "Q10_"))}
t = "stewart_2023_medai"
build(t, "Attitudes towards artificial intelligence in medicine, 17 items (Stewart et al. 2023)", {c: v.split(" - ", 1)[1] for c, v in full.items()},
      {1: "Strongly disagree", 2: "Somewhat disagree", 3: "Neither agree nor disagree", 4: "Somewhat agree", 5: "Strongly agree"}, "English")
x = pd.read_csv(f"itemtext_output/{t}__items.csv")
q = x["item"].str.split("_").str[0]
x["section_id"] = t + "_" + q
x["section_prompt"] = [full[i].split(" - ", 1)[0] for i in x["item"]]
x.to_csv(f"itemtext_output/{t}__items.csv", index=False)

# Aldhorman (2025): column headings without their number; English from Table 3 of the article
en = ["I have knowledge of the development of art throughout history.", "I am familiar with artistic concepts.", "I have the ability to analyze artworks.", "I link the content of artistic works to life and contemporary events in society.", "I follow developments in the field of plastic arts.",
      "I have the ability to compare works of art.", "I have the skill of drawing with a pencil.", "I have skill in painting using colors.", "I make use of appropriate environmental materials to produce my artworks.", "I use modern artistic techniques when implementing my artistic works.",
      "I abstain from imitating others while producing artistic works.", "I improve my experience by attending workshops and training courses in the arts.", "I appreciate artworks in exhibitions.", "I appreciate works of art from different cultures.", "I express my feelings through my art practice.",
      "I can taste the beauty of works of art.", "I realize the aesthetic dimensions of the colors used in the artwork."]
c = [str(x).split("-", 1)[1].strip() for x in pd.read_excel(cache("aldhorman_2025_artskills"), nrows=1).columns[4:21]]
code = [f"item_{i}" for i in range(1, 18)]
build("aldhorman_2025_artskills", "Artistic skills questionnaire, 17 items (Aldhorman 2025)", dict(zip(code, c)), {k: None for k in range(1, 6)}, "Arabic", english=dict(zip(code, en)), options_en=ends(1, 5, "strongly disagree", "strongly agree"))
r = pd.read_csv("irw_output/aldhorman_2025_artskills.csv").groupby("item")["resp"].mean()
table3 = [3.74, 3.91, 3.73, 4.06, 3.56, 4.01, 4.02, 3.84, 3.79, 3.87, 3.81, 3.16, 4.45, 4.63, 4.22, 4.37, 4.31]
assert all(abs(r[i] - m) < 0.0061 for i, m in zip(code, table3)), [(i, round(r[i], 3), m) for i, m in zip(code, table3)]
