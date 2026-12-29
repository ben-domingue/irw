"""Item text for 34 tables of the leads pass 2026-12-26t.

Run from automated_finding/ after the data/ scripts: python3 -I itemtext_verification/make_itemtext_leads_2026_12_26t.py
Wording read from the raw files in runs/raw_cache where they hold it; the rest is typed from the source named at each block.
"""
import csv
import glob
import re
import site
import sys

sys.path.append(site.getusersitepackages())
import pandas as pd  # noqa: E402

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


def heads(script, sheet=0):
    return [" ".join(str(c).split()) for c in pd.read_excel(cache(script), sheet_name=sheet, nrows=3).columns]


# Dubost (2026): headings of the file; the answers are "1 to 5" in the questionnaire, no words given
c = heads("dubost_2026_ai_management")
for name, code, start, n, title in (("trust", "trust", 9, 4, "Trust in the employer"), ("understanding", "understanding", 13, 5, "Understanding of AI"), ("acceptance", "acceptance", 18, 5, "Acceptance of AI in people management"),
                                    ("uses", "use", 23, 8, "Uses of AI in people management"), ("scenarios", "scenario", 31, 3, "Scenarios of AI use at work")):
    build(f"dubost_2026_ai_management_{name}", f"{title} (Dubost 2026)", {f"{code}{i + 1}": c[start + i] for i in range(n)}, dict.fromkeys(range(1, 6)), "English")

# Siggery et al. (2026): headings of the first file, first row of the second
c = heads("siggery_2026_palaeo_figures")[11:21]
code = ["busy", "attention", "colour", "captions", "depth_scale", "axis_order", "context", "subplots", "metrics", "jargon"]
prompt = {x.split(" - ", 1)[0] for x in c}
assert len(prompt) == 1
build("siggery_2026_palaeo_figures", "Problems in the presentation of palaeo-environmental data (Siggery et al. 2026)", {k: x.split(" - ", 1)[1] for k, x in zip(code, c)}, {0: "Not an issue", 1: "Minor issue", 2: "Major issue"}, "English", prompt=prompt.pop())
r = pd.read_excel(cache("siggery_2026_palaeo_conservation")).iloc[0]
q = {f"Q24_{i}": r[f"Q24_{i}"].split(" - ", 1) for i in range(1, 8)}
assert len({v[0] for v in q.values()}) == 1
build("siggery_2026_palaeo_conservation", "Uses of palaeoecological research in conservation (Siggery et al. 2026)", {k: v[1] for k, v in q.items()}, {0: "Not helpful", 1: "Could be helpful", 2: "Very helpful"}, "English", prompt=q["Q24_1"][0])

# Pernin et al. (2026): French wording and the authors' English from Codebook_Healer_TPB_2018_EN.xlsx of the deposit (10.5281/zenodo.22929927), keyed by column name
# the codebook has the ends of the agreement scale in English only
A7, A7E = dict.fromkeys(range(1, 8)), ends(1, 7, "strongly disagree", "strongly agree")
P = "pernin_2026_healer_"
T = "(Pernin et al. 2026)"
S = "Je suis le type de personne "
build(P + "spiritual_identity", f"Spiritual identity, 4 items {T}", {"ID spriritualité": S + "pour qui la spiritualité c'est très important", "ID astrologie": S + "pour qui l'astrologie c'est très important", "ID esprits": S + "qui croit aux esprits", "ID réincarnation": S + "qui croit en la réincarnation"},
      A7, "French", english={"ID spriritualité": "I am the type of person for whom spirituality is very important", "ID astrologie": "I am the type of person for whom astrology is very important", "ID esprits": "I am the type of person who believes in spirits", "ID réincarnation": "I am the type of person who believes in reincarnation"}, options_en=A7E)
W = {"Att utile": ("complètement inutile", "très utile", "completely useless", "very useful"), "Att agréable": ("très désagréable", "très agréable", "very unpleasant", "very pleasant"), "Att positif": ("très négative", "très positive", "very negative", "very positive")}
build(P + "attitude", f"Attitude to consulting a healer {T}", {k: f"{v[0]} – {v[1]}" for k, v in W.items()}, lambda i: ends(1, 7, *W[i][:2]), "French", english={k: f"{v[2]} – {v[3]}" for k, v in W.items()}, options_en=lambda i: ends(1, 7, *W[i][2:]),
      prompt="L'idée de consulter un guérisseur me donne une sensation :", prompt_en="The idea of consulting a healer feels:")
M = {"homéopathie": ("l'homéopathie", "homeopathy"), "kinésiologie": ("la kinésiologie", "kinesiology"), "acupuncture": ("l'acupuncture", "acupuncture"), "chiropraxie": ("la chiropraxie", "chiropractic"), "réflexologie": ("la réflexologie (massage des pieds et/ou des mains)", "reflexology (foot and/or hand massage)"),
     "phytothérapie": ("la phytothérapie (soin par les plantes)", "herbal medicine (plant-based care)"), "lithothérapie": ("la litho-thérapie (soin par les cristaux/pierres)", "crystal/stone therapy"), "aromathérapie": ("l'aromathérapie (huiles essentielles)", "aromatherapy (essential oils)"), "ostéophatie": ("l'ostéopathie", "osteopathy")}
build(P + "alternative_medicine", f"Intention to use alternative medicine {T}", {k: "Utiliser " + v[0] for k, v in M.items()}, A7, "French", english={k: "use " + v[1] for k, v in M.items()}, options_en=A7E, prompt="En cas de nécessité, j'aurai tout à fait l'intention de :", prompt_en="If needed, I fully intend to")
B = {"BenefRassurer": ("De me rassurer", "reassure me"), "BénéCroyances": ("De confirmer mes croyances ou pas sur l'efficacité des guérisseurs", "confirm or disconfirm my beliefs about healer effectiveness"), "BénéDiagnostic": ("De disposer d'un diagnostic intéressant sur ma santé", "obtain an interesting assessment/diagnosis of my health"),
     "bénéGuéri": ("D'être guéri", "be cured"), "bénéPrévention": ("De disposer de soins préventifs", "receive preventive care"), "bénéfMoral": ("D'aller mieux au niveau moral", "feel better psychologically / in morale"),
     "BénéfAlterMédClass": ("De disposer d'une médecine qui me permette de me passer de la médecine classique", "have a form of medicine that would allow me to do without conventional medicine")}
build(P + "benefits", f"Expected benefits of consulting a healer {T}", {k: v[0] for k, v in B.items()}, A7, "French", english={k: v[1] for k, v in B.items()}, options_en=A7E, prompt="Aller consulter un guérisseur me permettrait :", prompt_en="Consulting a healer would allow me to")
F = {"FreinPrix": ("Le prix de la consultation", "Price of the consultation"), "FreinCroyance": ("Ma croyance sur l'efficacité de ce type de médecine", "My belief about the effectiveness of this type of medicine"), "FreinConfiance": ("Ma confiance envers les guérisseurs", "My trust in healers"),
     "freinDistance": ("La distance pour me rendre chez un guérisseur", "Distance to travel to a healer"), "FreinConnaissance": ("Mon niveau de connaissance sur les guérisseurs", "My level of knowledge about healers"), "freinConnaissance2": ("La connaissance de guérisseurs près de chez moi", "Knowing healers near where I live")}
build(P + "barriers", f"Barriers to consulting a healer {T}", {k: v[0] for k, v in F.items()}, ends(1, 7, "Frein très important", "Pas du tout un frein"), "French", english={k: v[1] for k, v in F.items()}, options_en=ends(1, 7, "very important barrier", "not a barrier at all"))
V = {"intention1": ("A l’avenir j'ai tout à fait l'intention de consulter un guérisseur (au cas où j'ai une pathologie qui pourrait le nécessiter)", "In the future, I fully intend to consult a healer if I have a condition that might require it"),
     "intention2": ("En cas de nécessité j'aurai tout à fait l'intention de consulter un guérisseur", "If needed, I fully intend to consult a healer"),
     "PCC1": ("Rien ne m'empêche, si je le veux, d'aller consulter un guérisseur en cas de besoin", "Nothing prevents me, if I want to, from consulting a healer if needed"), "PCC2": ("Si je le veux, je peux facilement aller consulter un guérisseur", "If I want to, I can easily consult a healer"),
     "NDesc1": ("Il est très probable que la plupart des gens pour qui j'ai de l'estime consulteraient un guérisseur en cas de nécessité", "Most people I respect would probably consult a healer if needed"),
     "NDesc2": ("Il est très probable que la plupart des gens qui comptent pour moi consulteraient un guérisseur en cas de nécessité", "Most people who matter to me would probably consult a healer if needed"),
     "NInjonc1": ("Il est très probable que la plupart des personnes pour qui j'ai de l'estime pensent que je devrais consulter un guérisseur en cas de besoin", "Most people I respect probably think I should consult a healer if needed"),
     "NInjonc2": ("Il est très probable que la plupart des gens qui comptent pour moi pensent que je devrais consulter un guérisseur en cas de besoin", "Most people who matter to me probably think I should consult a healer if needed")}
build(P + "planned_behavior", f"Intention, norms and control over consulting a healer {T}", {k: v[0] for k, v in V.items()}, A7, "French", english={k: v[1] for k, v in V.items()}, options_en=A7E)

# Pernin (2022): headings and answers of the file; English by IRW
c = {re.match(r"(\d+)\. ", x)[1]: re.sub(r"^\d+\. ", "", x).replace("_", " ") for x in heads("pernin_2022_dropout") if re.match(r"\d+\. ", x)}
c["2"] = c["2"].split(" : ", 1)[1]
D6 = dict(zip(range(1, 7), ("Pas du tout d'accord", "Pas d'accord", "Plutôt pas d'accord", "Plutôt d'accord", "D'accord", "Tout à fait d'accord")))
D6E = dict(zip(range(1, 7), ("Strongly disagree", "Disagree", "Rather disagree", "Rather agree", "Agree", "Strongly agree")))
DROP = "drop out of my studies in the coming months"
EN = {2: "I had no problem following classes online", 3: "Staying indoors all day was no problem for me", 4: "I had very good working conditions during the online classes", 5: "The pandemic caused me no financial problem", 6: "The pandemic had no negative financial impact on my parents",
      7: "The pandemic had no impact on the health of the people who matter to me", 10: "I get on very well with most of the people I live with", 11: "The lack of social contact during the pandemic was no problem for me", 12: "I can easily count on the help of several of my fellow students",
      16: "I have spent much more time in front of a screen since the lockdown", 17: "I have easy access to a green space near my home (garden, forest, etc.)", 18: "If I need to, I have no problem asking some of my fellow students for help",
      20: "To be financially independent", 21: "To be independent", 22: "To do practical things", 23: "To focus on myself again", 24: "To no longer be under the pressure of grades", 25: "To get my morale back", 26: "To get my motivation back", 27: "To enjoy life again", 28: "To feel free",
      29: "To free my parents from financial constraints", 30: "To be able to free myself from the weight of my family",
      33: "Not getting a degree", 34: "The difficulty of finding a job later", 35: "Ending up in an insecure job", 36: "Being stuck in an unfulfilling job", 37: "The difficulty of advancing professionally", 38: "The loss of self-esteem this could cause", 39: "No longer being in class with my friends",
      40: "Having to make one's own routine", 41: "Feeling lost in one's life", 42: "Disappointing some of the people close to me", 43: "The lack of self-confidence this can cause", 44: "The loss of social contact with the other students",
      19: f"I fully intend to {DROP}", 45: f"If I want to, I can easily {DROP}", 46: "It is very likely that most of my friends will drop out of their studies in the coming months", 47: f"It is very likely that most of my friends whom I respect think that I should {DROP}",
      48: "It is very likely that most of my fellow students (in the same programme) will drop out of their studies in the coming months", 49: f"It is very likely that most of my fellow students (in the same programme) think that I should {DROP}",
      50: f"It is very likely that most of the members of my family whom I respect think that I should {DROP}", 51: "Nothing prevents me, if I want to, from dropping out of my studies in the coming months", 52: "I am the type of person who could drop out of their studies in the coming months"}
for name, nums, title in (("pandemic", [2, 3, 4, 5, 6, 7, 10, 11, 12, 16, 17, 18], "Living conditions of students during the pandemic"), ("benefits", range(20, 31), "Expected benefits of dropping out"), ("obstacles", range(33, 45), "Obstacles to dropping out"), ("intention", [19] + list(range(45, 53)), "Intention, norms and control over dropping out")):
    o, oe = (ends(1, 6, "Frein très important", "Pas du tout un frein"), ends(1, 6, "Very important barrier", "Not a barrier at all")) if name == "obstacles" else (D6, D6E)
    build(f"pernin_2022_dropout_{name}", f"{title} (Pernin 2022)", {f"Q{k}": c[str(k)] for k in nums}, o, "French", english={f"Q{k}": EN[k] for k in nums}, options_en=oe)

# Arndt et al. (2024): Codebuch.pdf of the deposit (10.5281/zenodo.13853843), question by question with the variable name under it; English by IRW
UP = dict(zip(range(1, 8), ("Stimme überhaupt nicht zu", "Stimme nicht zu", "Stimme eher nicht zu", "Stimme weder zu, noch lehne ich ab", "Stimme eher zu", "Stimme zu", "Stimme voll zu")))
UPE = dict(zip(range(1, 8), ("Strongly disagree", "Disagree", "Rather disagree", "Neither agree nor disagree", "Rather agree", "Agree", "Strongly agree")))
DOWN, DOWNE = {8 - k: v for k, v in UP.items()}, {8 - k: v for k, v in UPE.items()}
RISING = {"BB_ind_bew_2", "BB_ind_kon_4", "BB_ind_bew_4", "BB_ind_kon_5", "NB_ind_bew_2", "SN_dir_3", "CB_ind_kon_1", "CB_ind_kon_2", "PBC_dir_1", "PBC_dir_2"}
BI = {"ATB_dir_1a": ("Sehr gut", "Sehr schlecht", "Very good", "Very bad"), "ATB_dir_1b": ("Sehr sinnvoll", "Sehr sinnlos", "Very meaningful", "Very pointless"), "ATB_dir_1c": ("Sehr wichtig", "Sehr unwichtig", "Very important", "Very unimportant"), "ATB_dir_1d": ("Sehr angenehm", "Sehr unangenehm", "Very pleasant", "Very unpleasant")}
FIND, FINDE = "Einen Organspendeausweis zu beantragen, finde ich:", "I find applying for an organ donor card:"


def option(i):
    if i in BI:
        return ends(1, 7, *BI[i][:2])
    o = dict(UP if i in RISING else DOWN)
    if i in ("BB_ind_kon_4", "BB_ind_bew_4"):
        o[4] = "Stimme weder zu, noch lehne ich vollständig ab"
    if i == "BB_ind_bew_5":
        o[1] = "Stimme ich voll zu"
    return o


def option_en(i):
    return ends(1, 7, *BI[i][2:]) if i in BI else UPE if i in RISING else DOWNE


G = {"behav_beliefs": ("Behavioural beliefs about an organ donor card", {
        "BB_ind_kon_1": ("Einen Organspendeausweis zu beantragen, erhöht die Wahrscheinlichkeit Menschen zu retten:", "Applying for an organ donor card increases the probability of saving people"),
        "BB_ind_bew_1": ("Die Vorstellung, Menschen zu retten, finde ich gut:", "I like the idea of saving people"),
        "BB_ind_kon_2": ("Durch die Beantragung eines Organspendeausweises besteht die Möglichkeit, dass nach meinem Tod Organe entnommen werden:", "By applying for an organ donor card there is the possibility that organs are removed after my death"),
        "BB_ind_bew_2": ("Die Vorstellung, dass mir nach meinem Tod Organe entnommen werden, beunruhigt mich:", "The idea that organs are removed from me after my death worries me"),
        "BB_ind_kon_3": ("Durch die Beantragung eines Organspendeausweises nehme ich meinen Angehörigen die schwere Entscheidung ab, was mit meinem Körper nac...", "By applying for an organ donor card I relieve my relatives of the difficult decision about what to do with my body ..."),
        "BB_ind_bew_3": ("Ich finde es gut, meine Angehörigen zu entlasten", "I think it is good to relieve my relatives"),
        "BB_ind_kon_4": ("Meiner Meinung nach sind hirntote Menschen noch nicht vollständig tot.", "In my opinion, brain-dead people are not yet completely dead"),
        "BB_ind_bew_4": ("Die Vorstellung, dass mir Organe entnommen werden, wenn ich hirntot bin, finde ich beunruhigend", "I find the idea that organs are removed from me when I am brain-dead worrying"),
        "BB_ind_kon_5": ("Medizinisches Personal gibt sich weniger Mühe, mich am Leben zu erhalten, wenn ich einen Organspendeausweis besitze:", "Medical staff make less effort to keep me alive if I have an organ donor card"),
        "BB_ind_bew_5": ("Ich finde es wichtig, dass alle Menschen die gleiche medizinische Versorgung bekommen:", "I think it is important that all people get the same medical care")}),
     "attitude": ("Attitude to applying for an organ donor card", {**{k: (f"{FIND} {v[0]} - {v[1]}", f"{FINDE} {v[2]} - {v[3]}") for k, v in BI.items()},
        "ATB_dir_2": ("Einen Organspendeausweis zu beantragen, ist ein Gewinn für die Menschheit:", "Applying for an organ donor card is a gain for humanity")}),
     "normative_beliefs": ("Normative beliefs about an organ donor card", {
        "NB_ind_kon_1": ("Meine Freunde würden es befürworten, wenn ich einen Organspendeausweis beantrage:", "My friends would approve of my applying for an organ donor card"), "NB_ind_bew_1": ("Die Meinung meiner Freunde ist mir wichtig:", "The opinion of my friends is important to me"),
        "NB_ind_kon_2": ("Meine Familie würden es befürworten, wenn ich einen Organspendeausweis beantrage:", "My family would approve of my applying for an organ donor card"), "NB_ind_bew_2": ("Die Meinung meiner Familie ist mir nicht wichtig:", "The opinion of my family is not important to me"),
        "NB_ind_kon_3": ("Meine Kolleg*innen/Kommiliton*innen würden es befürworten, wenn ich einen Organspendeausweis beantrage:", "My colleagues/fellow students would approve of my applying for an organ donor card"),
        "NB_ind_bew_3": ("Die Meinung meiner Kolleg*innen/Kommiliton*innen ist mir wichtig:", "The opinion of my colleagues/fellow students is important to me")}),
     "norm": ("Subjective norm about an organ donor card", {
        "SN_dir_1": ("Die meisten Menschen, die mir wichtig sind, fänden es gut, wenn ich einen Organspendeausweis beantragen würde:", "Most people who are important to me would like it if I applied for an organ donor card"),
        "SN_dir_2": ("Die meisten Menschen wie ich beantragen einen Organspendeausweis:", "Most people like me apply for an organ donor card"),
        "SN_dir_3": ("Die meisten Menschen, die mir viel bedeuten, fänden es nicht gut, wenn ich einen Organspendeausweis beantragen würde:", "Most people who mean a lot to me would not like it if I applied for an organ donor card")}),
     "control": ("Control over applying for an organ donor card", {
        "CB_ind_kon_1": ("Wenn ich mehr Informationen bezüglich der Organspende hätte, würde ich mir eher einen Organspendeausweis beantragen:", "If I had more information about organ donation, I would be more likely to apply for an organ donor card"),
        "CB_ind_bew_1": ("Ich finde es wichtig, gut informiert zu sein(bevor man sich für einen Organspendeausweis entscheidet)", "I think it is important to be well informed (before deciding for an organ donor card)"),
        "CB_ind_kon_2": ("Wenn es weniger anstrengend wäre, einen Organspendeausweis zu beantragen, dann würde ich es machen:", "If applying for an organ donor card took less effort, I would do it"), "CB_ind_bew_2": ("Ich finde es gut, wenn ich mich nicht anstrengen muss:", "I like it when I do not have to make an effort"),
        "PBC_dir_1": ("Ich weiß nicht, wo ich einen Organspendeausweis beantragen kann:", "I do not know where I can apply for an organ donor card"), "PBC_dir_2": ("Ich finde es anstrengend, einen Organspendeausweis zu beantragen:", "I find it an effort to apply for an organ donor card"),
        "PBC_dir_3": ("Es kostet mich wenig Zeit, einen Organspendeausweis zu beantragen:", "Applying for an organ donor card takes me little time")})}
for name, (title, items) in G.items():
    build(f"arndt_2024_organ_donor_{name}", f"{title} (Arndt et al. 2024)", {k: v[0] for k, v in items.items()}, option, "German", english={k: v[1] for k, v in items.items()}, options_en=option_en)

# Garrido-Donoso et al. (2026): headings of the file, the item in square brackets; English by IRW
c = [str(x).replace("\u200b", "") for x in pd.read_excel(cache("garridodonoso_2026_genai"), nrows=2).columns]
part = lambda i: re.match(r"(.*)\[(.*)\]$", c[i], re.S)  # noqa: E731
SUB = ["Calculus I", "Optimization", "General education course other than sport", "Chemistry", "Probability and Statistics"]
O5 = ("Totalmente en desacuerdo", "En desacuerdo", "Ni de acuerdo ni en desacuerdo (neutral)", "De acuerdo", "Totalmente de acuerdo")
O5E = ("Strongly disagree", "Disagree", "Neither agree nor disagree (neutral)", "Agree", "Strongly agree")
RATE = "Rate from 1 to 5 "
GEN = (("use", 9, 5, "Use of AI to study, by course", SUB, ("No la uso para estudiar", "La uso siempre para entender la materia"), ("I do not use it to study", "I always use it to understand the material"), RATE + "how much you would use artificial intelligence as a support tool to study, understand and review the contents of these courses."),
       ("delegation", 14, 5, "Delegation of tasks to AI, by course", SUB, ("Nunca le delego tareas", "Le delego casi todas mis tareas"), ("I never delegate tasks to it", "I delegate almost all my tasks to it"), RATE + "to what extent you would delegate solving tasks of these courses to artificial intelligence."),
       ("relevance", 19, 5, "Relevance of the courses", SUB, ("Nada relevante", "Totalmente fundamental"), ("Not at all relevant", "Absolutely fundamental"), RATE + "how relevant or fundamental you consider the following courses to be for your education."),
       ("skills", 29, 6, "Skills in using AI", ["I understand when it is appropriate to use AI for an academic or everyday problem.", "I recognise that the answers of an AI may contain biases or errors or violate rights of privacy and intellectual property.", "When I use AI, I check that the information is true and protect personal or sensitive data.",
                                              "I know how to choose the right AI for each task and give it detailed instructions (such as role, context or examples) to get good results", "I have guided AI to help me design a proposal or solution to a real problem in my surroundings.", "When proposing solutions with AI, I assess their ethical and social impact before they are put into practice."], None, None, None),
       ("benefits", 35, 5, "Perceived benefits of AI", ["The free versions of AI are enough for me to solve the complex tasks my degree demands.", "Having access to a premium version of AI gives an academic advantage", "AI makes it possible to organise large volumes of information much faster.",
                                                "Using AI lets me recover valuable hours for my personal life and my rest", "My assignments done with the help of AI are better presented technically and get better grades than those I do without AI."], None, None, None),
       ("pressure", 40, 7, "Fatigue, pressure and dependence in the use of AI", ["When I have to read long or complex academic texts, I feel mental exhaustion and my capacity", "When a task or long report from scratch is tedious or demands too much energy, I usually delegate its first draft to AI.", "I feel that spending too many hours in a row on writing or solving an assignment by hand stops adding real value to my final grade.",
                                                "The heavy course load and the pressure to keep my average push me to delegate tasks to AI.", "I delegate tasks to AI mainly when I am up against the deadline", "I retain and understand the material much better when I make my own notes and exercises without delegating them to AI",
                                                "I feel that frequent use of AI has reduced my patience or ability to solve complex academic problems from scratch without help."], None, None, None))
for name, start, n, title, en, o, oe, pe in GEN:
    k = [f"{name}{i}" for i in range(1, n + 1)]
    p = " ".join(part(start)[1].split())
    assert {" ".join(part(start + i)[1].split()) for i in range(n)} == {p} and len(en) == n
    p = re.split(r" ?\(1 ?[=:]", p)[0].rstrip(" .") + "."
    build(f"garridodonoso_2026_genai_{name}", f"{title} (Garrido-Donoso et al. 2026)", {x: part(start + i)[2].strip() for i, x in enumerate(k)}, ends(1, 5, *o) if o else dict(zip(range(1, 6), O5)), "Spanish", english=dict(zip(k, en)),
          options_en=ends(1, 5, *oe) if o else dict(zip(range(1, 6), O5E)), prompt=p, prompt_en=pe or "Rate each statement from 1 to 5 according to how much you agree.")

# Held et al. (2024): codebook of study 2 of the deposit (10.5281/zenodo.11367936), German with the authors' English
H = [("Bezahlbare nachhaltige Energie ist für mich ein wichtiges Recht.", "Affordable sustainable energy is an important right for me."),
     ("Es ist für mich ein wichtiges Recht, über die Energieeffizienz verschiedener Produkte informiert zu werden.", "It is an important right for me to be informed about the energy efficiency of various products."),
     ("Ich halte die Möglichkeit, aktiv am Energiemarkt teilnehmen zu können (z. B. Energie produzieren / verkaufen / tauschen / speichern), für ein wichtiges Recht.", "I consider the ability to actively participate in the energy market (e.g. produce/sell/exchange/store energy) to be an important right."),
     ("Ich fühle mich dafür verantwortlich, andere zu unterstützen an der nachhaltigen Energiewende teilzunehmen (z.B. in dem ich mein Wissen weitergebe).", "I feel responsible for supporting others to participate in the sustainable energy transition (e.g. by passing on my knowledge)."),
     ("Ich fühle mich dafür verantwortlich, selbst etwas zu einer nachhaltigen Energiewende beizutragen.", "I feel responsible for contributing to a sustainable energy transition myself."),
     ("Ich fühle mich dafür verantwortlich, aktiv am Energiemarkt teilzunehmen (z. B. Energie produzieren / verkaufen / tauschen / speichern).", "I feel responsible for actively participating in the energy market (e.g. producing/selling/exchanging/storing energy)."),
     ("Ich bin bereit, mich aktiv dafür einzusetzen, dass in der nachhaltigen Energiewende niemand benachteiligt wird.", "I am willing to actively work to ensure that no one is disadvantaged in the sustainable energy transition."),
     ("Zeit, Mühe und Geld zu investieren, um mehr erneuerbare Energie nutzen zu können, erfüllt mich mit Stolz.", "Investing time, effort and money to use more renewable energy makes me proud."),
     ("Ich bin dafür offen, Energiepolitik und -gesetze mitzugestalten.", "I am open to helping shape energy policy and laws.")]
K = [("Für uns EU-Bürger/innen ist bezahlbare nachhaltige Energie ein wichtiges Recht.", "For us EU citizens, affordable sustainable energy is an important right."),
     ("Es ist für uns EU-Bürger/innen ein wichtiges Recht, über die Energieeffizienz verschiedener Produkte informiert zu werden.", "It is an important right for us EU citizens to be informed about the energy efficiency of various products."),
     ("Für uns EU-Bürger/innen ist es ein wichtiges Recht, aktiv am Energiemarkt teilnehmen zu können (z.B. Energie produzieren / verkaufen / tauschen/ speichern).", "For us EU citizens, it is an important right to be able to actively participate in the energy market (e.g. produce/sell/exchange/store energy)."),
     ("Wir EU-Bürger/innen fühlen uns dafür verantwortlich, andere zu unterstützen an der nachhaltigen Energiewende teilzunehmen (z.B. in dem wir unser Wissen weitergeben).", "We EU citizens feel responsible for supporting others to participate in the sustainable energy transition (e.g. by passing on our knowledge)."),
     ("Wir EU-Bürger/innen fühlen uns dafür verantwortlich, zu einer nachhaltigen Energiewende beizutragen.", "We EU citizens feel responsible for contributing to a sustainable energy transition."),
     ("Wir EU-Bürger/innen fühlen uns dafür verantwortlich, aktiv am Energiemarkt teilzunehmen (z. B. Energie produzieren / verkaufen / tauschen / speichern).", "We EU citizens feel responsible for actively participating in the energy market (e.g. producing/selling/exchanging/storing energy)."),
     ("Wir EU-Bürger/innen sind bereit, uns aktiv dafür einzusetzen, dass in der nachhaltigen Energiewende niemand benachteiligt wird.", "We EU citizens are prepared to actively work to ensure that no one is disadvantaged in the sustainable energy transition."),
     ("Zeit, Mühe und Geld zu investieren, um mehr erneuerbare Energie nutzen zu können, erfüllt uns EU-Bürger/innen mit Stolz.", "Investing time, effort and money to use more renewable energy is a source of pride for us EU citizens."),
     ("Wir EU-Bürger/innen sind dafür offen, Energiepolitik und -gesetze mitzugestalten.", "We EU citizens are open to helping shape energy policy and laws.")]
for name, code, items in (("individual", "Ich", H), ("collective", "Wir", K)):
    build(f"held_2024_energy_{name}", f"Energy Citizenship Scale, {name} (Held et al. 2024)", {f"{code}{i}": x[0] for i, x in enumerate(items, 1)}, ends(1, 7, "stimme überhaupt nicht zu", "stimme voll und ganz zu"), "German",
          english={f"{code}{i}": x[1] for i, x in enumerate(items, 1)}, options_en=ends(1, 7, "strongly disagree", "strongly agree"))

# Kai et al. (2026): Wave3_retest_questionnaire_text.txt of the deposit (10.6084/m9.figshare.35479741), questions 15 to 31; English by IRW
Z = [("COG05", "我相信保持良好体态对自己的整体健康有重要影响。", "I believe that keeping a good posture has an important effect on my overall health."),
     ("COG10", "出现持续性颈肩腰部疼痛时，我知道应该及时就医，而不是单纯依赖自我处理或硬撑。", "When I have lasting neck, shoulder or lower back pain, I know that I should see a doctor promptly and not simply rely on self-treatment or put up with it."),
     ("COG12", "当我在网上看到纠正体态的教程时，我能判断它是否科学靠谱。", "When I see a posture correction tutorial online, I can judge whether it is scientific and reliable."),
     ("COG14", "我知道很多“一秒矫正”的网红产品（如形体棍）效果存疑。", "I know that the effect of many popular online \"one-second correction\" products (such as posture sticks) is doubtful."),
     ("N04", "我知道脊柱有自然的生理弯曲，不良体态会破坏这种弯曲并影响健康。", "I know that the spine has natural physiological curves and that poor posture damages these curves and affects health."),
     ("AWA06", "我会有意识地检查自己的身体是否过于紧绷。", "I consciously check whether my body is too tense."), ("AWA07", "运动完之后的酸痛，和坐久了的酸痛，我能感觉出哪里不一样。", "I can feel the difference between soreness after exercise and soreness from sitting for a long time."),
     ("N01", "闭上眼睛，我能清楚感知自己的脊柱是否挺直。", "With my eyes closed, I can clearly sense whether my spine is straight."),
     ("N02", "持续两天以上的颈肩腰部不适，我能意识到这是需要关注的身体信号，而不只是忍一忍就好。", "When neck, shoulder or lower back discomfort lasts more than two days, I realise that it is a body signal that needs attention and not just something to put up with."),
     ("CON02", "我会刻意控制自己低头或久坐的时间。", "I deliberately control the time I spend with my head down or sitting."), ("CON11", "即使知道某个姿势对身体不好，我还是难以改掉。", "Even when I know that a posture is bad for my body, I still find it hard to change."),
     ("CON13", "我能识别日常碎片时间，并有意识地将其用于体态调整或短暂活动。", "I can recognise spare moments in the day and consciously use them for posture adjustment or short activity."),
     ("CON17", "发现体态问题后，我会给自己定一个具体的改善目标，而不只是随想随改。", "When I find a posture problem, I set myself a specific goal for improvement and do not just correct it when it comes to mind."),
     ("N03", "我会不时回想一下自己近期的体态习惯，并试着作出调整。", "From time to time I think back over my recent posture habits and try to adjust them."),
     ("N05", "当体态出现持续问题时，我会主动寻求专业人士（如体育教师、康复师）的指导，而不只是自行摸索。", "When a posture problem persists, I actively seek guidance from professionals (such as physical education teachers or rehabilitation therapists) and do not just work it out by myself."),
     ("N07", "当我意识到自己体态不正确时，我会立刻进行纠正。", "When I realise that my posture is incorrect, I correct it at once."), ("candidate", "说实话，我平时很少主动关注自己的体态问题。", "To be honest, I rarely pay active attention to my posture problems.")]
build("kai_2026_posture_health_literacy", "Posture Health Literacy scale, 17 items (Kai et al. 2026)", {k: t for k, t, _ in Z}, dict(zip(range(1, 8), ("完全不符合", "大部分不符合", "比较不符合", "一般/说不清", "比较符合", "大部分符合", "完全符合"))), "Chinese", english={k: e for k, _, e in Z},
      options_en=dict(zip(range(1, 8), ("Not true of me at all", "Mostly not true of me", "Rather not true of me", "Neutral/hard to say", "Rather true of me", "Mostly true of me", "Completely true of me"))))

# Lei et al. (2026): headings of the file, English for a survey given in Chinese
for name, sheet, code, title, o in (("ethos", "T1", "TPES", "Teacher professional ethos scale", ends(1, 5, "completely inconsistent", "completely consistent")), ("dev_frequency", "T3", "PDBF", "Frequency of professional development activities", dict.fromkeys(range(1, 6)))):
    items = dict(x.split(" | ", 1) for x in heads("lei_2026_teacher", sheet) if x.startswith(code))
    build(f"lei_2026_teacher_{name}", f"{title} (Lei et al. 2026)", items, o, "Chinese")

# Garrett et al. (2023): second row of the English file
with open([f for f in glob.glob("runs/raw_cache/garrett_2023_raah/*") if "English" in f][0], encoding="utf-8-sig", newline="") as f:
    rows = csv.reader(f)
    codes, text = next(rows), next(rows)
q = {codes[i]: re.split(r" - (?=\d+\. |Prolotherapy)", " ".join(text[i].split()), maxsplit=1) for i in range(28, 63)}
build("garrett_2023_raah_risky", "Risky and actively harmful alternative healthcare practices (Garrett et al. 2023)", {k: f"{v[0]} {re.sub(r'^[0-9]+[.] ', '', v[1])}" for k, v in q.items()}, {0: "No", 1: "Yes"}, "English")
