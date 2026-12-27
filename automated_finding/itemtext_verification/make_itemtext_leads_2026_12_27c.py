"""Item text for 32 tables of the leads pass 2026-12-27c.

Run from automated_finding/ after the data/ scripts: python3 -I itemtext_verification/make_itemtext_leads_2026_12_27c.py
Wording read from the raw files in runs/raw_cache where they hold it; the rest is typed from the source named at each block.
English in the _translated columns is by IRW unless the block says otherwise.
"""
import re
import site
import sys

sys.path.append(site.getusersitepackages())
import pandas as pd  # noqa: E402
import pyreadstat  # noqa: E402

RAW = "runs/raw_cache/"


def one(x):
    return " ".join(str(x).split())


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


def ends(lo, hi, a, b):
    return {v: a if v == lo else b if v == hi else None for v in range(lo, hi + 1)}


AGREE = {1: "Strongly disagree", 2: "Disagree", 3: "Undecided", 4: "Agree", 5: "Strongly agree"}

V = pyreadstat.read_sav(RAW + "rodriguezillera_2024_online_posting/data.sav", metadataonly=True)[1]
# Rodríguez Illera et al. (2024): variable labels give question and [option]; value labels give the answers
EN = {"content": dict(zip("abcdefghijkl", ["Photo composition / collage", "Photos", "Gallery of photos in one post", "Music", "Individual selfies", "Group selfies", "Texts about things I think or that happen to me", "Texts about things that happen around me",
                                          "Texts about things that happen in fictional worlds (films, comics, video games…)", "Videos in which I appear", "Live videos", "Others (memes, gifs, ...)"])),
      "elements": {"1": "Short explanatory / descriptive text", "2": "Hashtags", "3": "Mentions / tags of people", "4": "Emoticons", "5": "Geolocation tags"},
      "topics": {"001": "Hobbies, tastes or passions", "002": "Places and spaces", "004": "Love or romantic relationships", "005": "Important events in one's own life", "006": "Important people in one's own life", "007": "Learning processes, discoveries or knowledge",
                 "008": "Work or professional activities", "009": "Personal dreams or wishes", "010": "Evocative objects or objects of sentimental value", "011": "Personal reflections", "012": "Everyday life (day-to-day things)"},
      "times": {"001": "Just when I wake up", "002": "During the morning", "003": "At midday", "004": "During the afternoon", "005": "At night"},
      "places": {"001": "Home", "002": "School playground", "003": "Classroom", "004": "Library", "005": "Street / Bar / Shop", "006": "Means of transport", "007": "Work"},
      "devices": {"1": "Desktop computer", "2": "Laptop", "3": "Tablet", "4": "Smartphone"}}
QEN = {"content": "How often do you publish the following content?", "elements": "How often do you use these elements in what you post?", "topics": "What topics do you usually publish about?", "places": "From where do you usually publish?", "devices": "How often do you publish from the following devices?"}
FEN = ["Never", "Infrequently", "Frequently", "Very frequently", "Always"]
OEN = {"content": {1: "Never", 2: "Monthly", 3: "Weekly", 4: "Daily"}, "elements": dict(enumerate(FEN, 1)), "topics": {0: "Not selected", 1: "Yes"}, "times": {0: "No", 1: "Yes"}, "places": {0: "No", 1: "Yes"}, "devices": dict(enumerate(FEN))}
for name, pat in (("content", r"P18\.([a-l])\.Rec"), ("elements", r"P19\.(\d)\.r"), ("topics", r"Tematica_SQ(\d+)"), ("times", r"FrecTiempo2?_SQ(\d+)"), ("places", r"Espacio_SQ(\d+)"), ("devices", r"P34\.(\d)\.r")):
    text, eng, asked, opt = {}, {}, set(), {}
    for c in V.column_names:
        m = re.fullmatch(pat, c)
        if m:
            t = re.search(r"\[(.+)\] (.+\?)", one(V.column_names_to_labels[c]))
            text[c], eng[c] = t[1], EN[name][m[1]]
            if name == "times":
                text[c] = t[2] + " " + t[1]
                eng[c] = ("At weekends" if "Tiempo2" in c else "On a weekday") + ", at what times do you usually publish? " + eng[c]
            asked.add(t[2])
            opt = {int(k): v for k, v in V.variable_value_labels[c].items()}
    assert set(opt) == set(OEN[name]), opt
    build("rodriguezillera_2024_posting_" + name, "Survey on online publishing by young people (Rodríguez Illera et al. 2024), " + name, text, opt, "Spanish", english=eng, options_en=OEN[name], prompt=None if name == "times" else asked.pop(), prompt_en=QEN.get(name))

# Tan et al. (2026): line 10 of the sheet, code(s) then statement
TAN = """I can explain how AI basically works.
I can assess the risks of AI tools.
I judge that AI can support students in learning and creating.
My school provides training on the use of AI for teachers.
I avoid uses of AI that violate codes of ethics.
I understand the potential for bias produced by AI tools.
I know the errors or weaknesses in the results given by AI.
I know that personal data I upload to AI are confidential and must be protected.
I am able to judge the role of AI in helping my tasks as a teacher.
I can explain how AI affects people's lives.
I am aware of AI's potential to take over human roles in the workplace, including in education.
I know what ethical problems AI can cause.
I am aware that AI could be used for academic cheating.
In my opinion, making small changes to AI output counts as plagiarism.
Honesty is an important moral trait that must be kept when using AI.
I judge that students' perspectives and thinking change because they get ideas from AI.
I am confident that I can integrate AI into teaching.
I am confident that I can find solutions when obstacles arise while teaching with AI tools.
I keep trying to improve my skill in using AI.
I feel motivated when learning and teaching with new AI technology.
I have designed memorable learning activities using AI.
Knowing how to use AI has helped me create interactive lessons.
The AI training provided by the school helps me apply innovative teaching methods.
My school creates and provides guidelines for the use of AI.
My school provides guidelines for the use of AI from the Ministry.
My school limits and/or recommends which AI tools I can use in class.
My school provides the devices needed to implement AI in the learning process.
My school facilitates subscriptions to paid AI tools for the learning process.
The classrooms and laboratories at my school support the use of AI-based technology.
My school has technical staff to help solve problems when using AI devices.
I am encouraged to try AI features after hearing about or seeing the use of AI by colleagues around me.
I can use AI in the assessment process.
I know exactly which tasks/data I must not hand over to AI.
I consider how well AI output fits the context of my needs.
I am able to use AI to solve problems related to education.
I am able to tell when AI will be useful and when it is better not used.
I judge that the use of AI can be justified when its benefits for learning are greater than its risks.
I will not use AI if it violates moral values (honesty, justice, transparency and autonomy), even if the result is useful.
I can use AI to create digital content to support the learning process.
I always compare several AI recommendations and choose the best.
I am able to adapt explanatory material from blackboard use to digital forms such as PPT slides, video or educational artificial intelligence (AI).
I can integrate digital-based learning (online quizzes, AI chatbots, polls) to support existing teaching strategies.
With the help of AI, I can modify rubrics or instructions that are suitable to use.
Based on teaching experience, I can identify the risks and potential of AI for students.
I respond back to the AI if the result does not fit.
Teaching experience makes me realise that AI can be used effectively and increases comfort.
I review AI recommendations to make sure they do not harm students.
I am enthusiastic about trying to use AI when teaching.
I understand how AI can be applied in education.
I know various AI applications that are suitable for use in the learning process.
I always check AI output to make sure there are no errors or hoaxes.
AI helps me complete teaching material faster without disturbing students' understanding.
AI supports me in designing varied learning activities.
I can write effective prompts to get suitable results from AI.
I use AI output as something to consider, not as the final result.
When using AI, I always put my professional judgement and thinking first.
I am careful that students' personal data are not entered into public AI.
I choose AI applications that have a clear data protection policy.
AI helps me turn abstract concepts into visuals (PPT, pictures, diagrams etc.).
I use AI to give different tasks according to students' level of competence.
The integration of AI does not cause me technical difficulties in teaching.
AI improves the quality of my teaching as a whole.
I keep following the development of AI platforms/tools.""".split("\n")
t = pd.read_excel(RAW + "tan_2026_ai_readiness/data.xlsx", header=None, nrows=10).iloc[9]
text, eng = {}, {}
assert len(TAN) == 63
CODE = r"[A-Z]+ ?\d[AB]?"
for i, e in zip(range(10, 73), TAN):
    m = re.fullmatch(rf"({CODE})(?:, {CODE})* (.+)", one(t[i]))
    text[m[1].replace(" ", "")], eng[m[1].replace(" ", "")] = m[2], e
build("tan_2026_ai_readiness", "Teacher readiness for artificial intelligence (Tan et al. 2026)", text, None, "Indonesian", english=eng)

# Demirel & Yılmaz Demirel (2026): headings; the answers are the words in the cells
DEM = """Artificial intelligence is a useful tool for making daily life easier.
The development of artificial intelligence means that it can replace human activities.
Artificial intelligence makes us become more attractive in areas such as entertainment and games.
The services provided by artificial intelligence (for example, voice assistants) are useful.
It bothers me that artificial intelligence seems to make better decisions than the ones we make.
Receiving training on the use of artificial intelligence contributes to my personal development.
Artificial intelligence may increase / bring about the problem of unemployment in society.
It worries me that negative use of artificial intelligence creates danger for people.
The services offered by artificial intelligence can make people's work more efficient.
I think that artificial intelligence is an innovation that will transform human life, in addition to technological change.
Artificial intelligence may violate our privacy while collecting our personal data.
Artificial intelligence can make my learning process more effective and efficient.
The conveniences offered by artificial intelligence may weaken people's thinking and problem-solving skills and cause laziness.
Artificial intelligence can improve people's creativity.
Artificial intelligence taking over routine tasks gives individuals more free time and the opportunity to focus on creative and strategic activities.
Artificial intelligence can diagnose diseases faster in the field of health.
Leaving human relationships to artificial intelligence may increase social loneliness.
The development of artificial intelligence can create new job opportunities for people.
I support the use of artificial intelligence in education and view this process positively.
Artificial intelligence can make people's decision-making processes fairer.
Artificial intelligence allows me to learn more about the world around me.
The excessive development of artificial intelligence may lead people to lose their own skills.
Artificial intelligence works only for the benefit of technology companies.
Artificial intelligence can create a revolution that will make people's lives easier.
I think that the use of artificial intelligence should be limited.
Students' opinions should also be taken into account when deciding on the use of artificial intelligence in schools.""".split("\n")
text = {}
for c in pd.read_excel(RAW + "demirel_2026_ai_awareness/data.xlsx", nrows=1).columns:
    m = re.match(r"(\d+)\. ?(.+)", one(c))
    if m:
        text["item" + m[1]] = m[2]
build("demirel_2026_ai_awareness", "Artificial Intelligence Awareness Scale (Demirel & Yılmaz Demirel 2026)", text, {1: "Kesinlikle katılmıyorum", 2: "Katılmıyorum", 3: "Kararsızım", 4: "Katılıyorum", 5: "Kesinlikle katılıyorum"}, "Turkish",
      english={f"item{i}": e for i, e in enumerate(DEM, 1)}, options_en=AGREE)

# Oonsivilai et al. (2025): the dictionary gives the English line of each variable, the translation file the Thai of that line
R = RAW + "oonsivilai_2025_learning_burnout/"
dic = pd.read_csv(R + "dictionary.csv")
tr = pd.read_csv(R + "translation.csv")
num = re.compile(r"^\d+\.? ?")
pairs = [(one(a), one(b)) for a, b in zip(tr["Thai"], tr["English"])]
lines = [p for p in pairs if num.match(p[1])]
assert len(lines) == 56
words = {"most of all": 5, "a lot": 4, "neutral": 3, "a little": 2, "least of all": 1}
opt = {words[e.split(" or feel ")[0].replace("Do so ", "")]: (a, e) for a, e in pairs if e.startswith("Do so ")}
assert sorted(opt) == [1, 2, 3, 4, 5]
k = 0
for name, code, n, full in (("exhaustion", "EEQ", 19, "emotional exhaustion"), ("depersonal", "DPQ", 19, "depersonalization"), ("accomplishment", "PAQ", 18, "reduced personal accomplishment")):
    text, eng = {}, {}
    for i in range(1, n + 1):
        a, b = lines[k]
        k += 1
        assert num.match(a)[0].strip(". ") == str(i) == num.match(b)[0].strip(". "), (a, b)
        d = [one(x) for r in dic.itertuples(index=False) if one(r[0]) == f"{code}{i}" for x in r]
        assert any(num.sub("", b)[:25] in x for x in d), (code, i, b, d)
        text[f"{code}{i}"], eng[f"{code}{i}"] = num.sub("", a), num.sub("", b)
    build("oonsivilai_2025_burnout_" + name, "Learning burnout questionnaire (Oonsivilai et al. 2025), " + full, text, {v: a for v, (a, e) in opt.items()}, "Thai", english=eng, options_en={v: e for v, (a, e) in opt.items()})

# Chowdhury et al. (2026): dataset_codebook.pdf, statement beside each variable name
CH = {"depression": {"feel_restless_less_time": "Do you feel restless or tense if you are unable or get less time than usual to play mobile video games ?", "negative_mood_change": "Does playing video games less than usual times affect your mood negatively?",
                     "frustrated_unable_play": "Do you feel frustrated when you can’t play video games?", "stressed_less_time": "Do you feel stressed if you get less time than usual to play video games",
                     "harm_academic_professional": "Do you feel that playing video games too much has harmed your academic or professional activities?"},
      "social_anxiety": {"low_attention_real_life": "When you enter a game, do you feel that you have less attention on your real life?", "escape_anxiety_helpless": "To run from the feeling of anxiety, frustration or helplessness, do you always go for playing video games?",
                         "distraction_random_thoughts": "Does playing video games help you to stop thinking random things?"},
      "loneliness": {"disconnected_real_world": "Do you feel when you enter a game, you get disconnected from the real world?", "goal_win_every_time": "Is your goal during a game to win every time?", "play_all_night": "Do you play games all night long?",
                     "less_time_family_friends": "Do you feel that you spend less time with your friends and family because you spend most of the time on video games?"}}
for name, text in CH.items():
    build("chowdhury_2026_gaming_" + name, "Video gaming questionnaire (Chowdhury et al. 2026), " + name.replace("_", " "), text, {1: "Never", 2: "Rarely", 3: "Sometimes", 4: "Often", 5: "Very Often"}, None,
          instructions="Please read each statement carefully and indicate how often it applies to you by selecting ONE response.")

# Vierkant (2021): headings, code, question and [option]
VEN = dict(zip([f"Wahrnehmung_SQ00{i}" for i in range(2, 10)], ["Management of article processing charges / billing processes", "Unambiguous naming of organisations (disambiguation)", "Possibility of implementation in existing systems (e.g. research information systems)",
           "Reporting / measurement of research output (bibliometrics)", "Simplification of metadata management", "Linking organisations with other organisation ID systems", "Linking people with organisations (e.g. affiliation)",
           "Linking scholarly results (publications, research data, software) with organisations"]))
cols = pd.read_csv(RAW + "vierkant_2021_organisation_ids/data.csv", sep=None, engine="python", nrows=2).columns
for name, stem, opt, oen, qen in (("perceived", "Wahrnehmung", {0: "Nein", 1: "Ja"}, {0: "No", 1: "Yes"}, "4. Which properties or use cases do you see for organisation IDs?"),
                                  ("known", "Kenntnis", {0: "Nein", 1: "Ja"}, {0: "No", 1: "Yes"}, "5. Which organisation IDs do you know?"),
                                  ("used", "BisherigeNutzung", {1: "nutzen wir nicht, und planen wir nicht zu nutzen", 2: "nutzen wir nicht, aber planen wir zu nutzen", 3: "nutzen wir bereits"},
                                   {1: "we do not use it and do not plan to use it", 2: "we do not use it but plan to use it", 3: "we already use it"}, "6. Which organisation IDs do you already use?")):
    text, asked = {}, set()
    for c in cols:
        m = re.fullmatch(stem + r"\[(SQ\d+)\]\. (.+\?) \[(.+)\]", one(c))
        if m and m[3] != "Keine":
            text[f"{stem}_{m[1]}"] = m[3]
            asked.add(m[2])
    assert len(asked) == 1
    build("vierkant_2021_org_ids_" + name, "Survey on organisation identifiers at German universities and research institutes (Vierkant 2021)", text, opt, "German", english=VEN if name == "perceived" else {**{i: s for i, s in text.items()}, f"{stem}_SQ003": "GERit ID (ID of the German Research Foundation)", f"{stem}_SQ004": "GND-IDN (Integrated Authority File)"},
          options_en=oen, prompt=asked.pop(), prompt_en=qen)

# Roy (2024): variable and value labels
m = pyreadstat.read_sav(RAW + "roy_2024_teacher_burnout/data.sav", metadataonly=True)[1]
E = [f"E{i}" for i in range(1, 9)]
assert all(m.variable_value_labels[c] == m.variable_value_labels["E1"] for c in E)
build("roy_2024_burnout_effects", "Effects of teacher burnout (Roy 2024)", {c: one(m.column_names_to_labels[c]) for c in E}, {int(k): v for k, v in m.variable_value_labels["E1"].items()}, None)

# Vasquez-Velasquez (2026): sheet Instrumento gives wording and variable, sheet Libreria the answer words
VAS = """What do you think of the unethical use of AI tools in the development of research?
How complicated do you consider the use of artificial intelligence tools in research to be?
How important do you consider the use of AI tools to be for fostering collaborative work in research?
Do you use AI tools as support in the development of your research work?
How often do you use AI tools for the development of your academic work?
Do you consider that artificial intelligence tools reduce the effort required to complete a scientific article, allowing you to do it more quickly?
Do you consider that the use of artificial intelligence tools improves your efficiency in producing academic research, allowing you to complete more tasks in less time and with less effort?
Do you believe that artificial intelligence tools help you meet the deadlines set for producing scientific articles?
Do you consider that AI facilitates access to information relevant to your research?
Do you believe that AI tools are useful for identifying trends, patterns and meaningful connections in research data?
Do you perceive that AI facilitates the integration of your findings with previous research?
Do you consider that AI can facilitate the integration of your ideas with the findings of previous research?
Do you believe that AI generates high-quality content for your research?
Do you consider that AI helps you generate content in various formats and adaptable to different research needs?
Do you perceive that AI adapts easily to different tasks and fields of research?
Do you consider that AI is easy to use for people with different levels of technical experience?
Do you consider that artificial intelligence tools are intuitive and easy to use?
How important do you consider it to maintain originality and avoid plagiarism when using AI in your research?
Do you consider that the use of AI can introduce biases into your research? (prejudice, preference, etc.)
Do you believe that depending excessively on AI could affect your academic development?
How important do you consider the responsible use of artificial intelligence in academic research to be for guaranteeing the integrity and quality of the results?""".split("\n")
s = pd.read_excel(RAW + "vasquez_velasquez_2026_ai_perception/data.xlsx", sheet_name=2, header=None)
text = {}
for r in s.itertuples(index=False):
    r = [one(x) for x in r if str(x) != "nan"]
    v = [x for x in r if re.fullmatch(r"V\d+", x)]
    if v:
        text[v[0]] = re.sub(r"^\d+\. ?", "", r[0])
assert list(text) == [f"V{i}" for i in range(1, 22)]
s = pd.read_excel(RAW + "vasquez_velasquez_2026_ai_perception/data.xlsx", sheet_name=1, header=None)
opts = {}
for c in range(s.shape[1] - 1):
    cur = []
    for a, b in zip(s[c], s[c + 1]):
        if re.fullmatch(r"V\d+(,? ?[Yy]? ?V\d+)*", one(a)):
            cur = re.findall(r"V\d+", one(a))
        elif cur and str(a) != "nan" and str(b) != "nan":
            for v in cur:
                opts.setdefault(v, {})[int(b)] = one(a)
assert set(opts) == set(text) and all(sorted(o) == [1, 2, 3, 4, 5] for o in opts.values()), opts
W = {"Pésimo": "Terrible", "Malo": "Bad", "Regular": "Fair", "Bueno": "Good", "Excelente": "Excellent", "Muy dificil": "Very difficult", "dificil": "difficult", "regular": "fair", "fácil": "easy", "muy fácil": "very easy", "No es importante": "Not important",
     "Poco importante": "Slightly important", "Algo importante": "Somewhat important", "Importante": "Important", "Muy importante": "Very important", "Nunca": "Never", "Casi nunca": "Almost never", "A veces": "Sometimes", "Casi siempre": "Almost always", "Siempre": "Always",
     "Totalmente en desacuerdo": "Strongly disagree", "En desacuerdo": "Disagree", "Ni de acuerdo ni en desacuerdo": "Neither agree nor disagree", "De acuerdo": "Agree", "Totalmente de acuerdo": "Strongly agree"}
build("vasquez_velasquez_2026_ai_perception", "Perception of artificial intelligence in higher education (Vasquez-Velasquez 2026)", text, lambda i: opts[i], "Spanish", english={f"V{i}": e for i, e in enumerate(VAS, 1)}, options_en=None)
f = "itemtext_output/vasquez_velasquez_2026_ai_perception__items.csv"
o = pd.read_csv(f)
o.insert(o.columns.get_loc("option_text") + 1, "option_text_translated", o["option_text"].map(W))
assert o["option_text_translated"].notna().all()
o.to_csv(f, index=False)

# Cremades (2026): headings; the answers are the words in the cells
c3 = [one(c) for c in pd.read_csv(RAW + "cremades_2026_inclusive_language/data.csv", sep=";", encoding="utf-8-sig", nrows=2).columns if re.match(r"1[012]\. ", c)]
text = {"p" + c[:2]: c[4:] for c in c3}
build("cremades_2026_inclusive_language", "Questionnaire on inclusive language for university students (CLIAU, Cremades 2026)", text, {1: "Nada de acuerdo.", 2: "De acuerdo en parte.", 3: "De acuerdo.", 4: "Muy de acuerdo.", 5: "Totalmente de acuerdo."}, "Spanish",
      english={k: "Rate from 1 to 5 your degree of agreement with the preceding newspaper text by " + v.split(" de ")[-1] for k, v in text.items()}, options_en={1: "Do not agree at all.", 2: "Partly agree.", 3: "Agree.", 4: "Strongly agree.", 5: "Totally agree."})

# Kerr et al. (2026): codebook of the deposit; stems and answers of the Need for Cognition scale only
build("kerr_2026_need_for_cognition", "Need for Cognition scale, six items (Cacioppo & Petty)", {
    "NCT.6_1": "I prefer complex to simple problems.", "NCT.6_2": "I like to have the responsibility of handling a situation that requires a lot of thinking.", "NCT.6_3": "Thinking is not my idea of fun.",
    "NCT.6_4": "I would rather do something that requires little thought than something that is sure to challenge my thinking abilities.", "NCT.6_5": "I really enjoy a task that involves coming up with new solutions to problems.",
    "NCT.6_6": "I would prefer a task that is intellectual, difficult, and important to one that is somewhat important but does not require much thought."},
      {1: "extremely uncharacteristic of me", 2: "somewhat uncharacteristic of me", 3: "uncertain", 4: "somewhat characteristic of me", 5: "extremely characteristic of me"}, None)

# Cotter et al. (2023): README.txt describes brew codes, attributes and scales
def brew(x):
    a, b, c = x.split("-")
    return f"Black coffee brewed at {a} °C, {b}% total dissolved solids, {c}% extraction"


JAR = {"Temp": ("beverage temperature", ["much too cold", "somewhat too cold", "just-about-right", "somewhat too hot", "much too hot"]), "Mouthfeel": ("overall mouthfeel", ["much too thin", "somewhat too thin", "just-about-right", "somewhat too thick", "much too thick"])}
for a, w in (("Flavor.intensity", "overall flavor intensity"), ("Acidity", "overall acidity")):
    JAR[a] = (w, ["too little", "somewhat too little", "just-about-right", "somewhat too much", "too much"])
for name, title in (("liking", "liking"), ("purchase_intent", "purchase intent"), ("just_about_right", "just-about-right ratings"), ("flavor_notes", "flavor notes")):
    t = "cotter_2023_coffee_" + name
    its = sorted(pd.read_csv(f"irw_output/{t}.csv", usecols=["item"])["item"].unique())
    title = "Consumer tasting of black coffee (Cotter et al. 2021), " + title
    if name == "liking":
        build(t, title, {i: brew(i) for i in its}, None, None, prompt="Liking of the coffee on the 9-point hedonic scale")
    elif name == "purchase_intent":
        build(t, title, {i: brew(i) for i in its}, ends(1, 5, "very unlikely", "very likely"), None, prompt="Whether they would purchase this coffee at a $3 price point")
    else:
        sp = {i: i.split("_", 1) for i in its}
        if name == "flavor_notes":
            build(t, title, {i: f"{a.replace('.', ' ')}: {brew(b)}" for i, (a, b) in sp.items()}, {0: "not detected", 1: "detected"}, None)
        else:
            build(t, title, {i: f"Adequacy of the {JAR[a][0]}: {brew(b)}" for i, (a, b) in sp.items()}, lambda i: dict(enumerate(JAR[sp[i][0]][1], 1)), None)

# Hernández Castro & Torres-Vindas (2026): headings, block and [value]; the answers are the words in the cells
VAL = {"useful": "Eating|Health|Cleanliness|Work|Salary|Clothing|Housing|Wealth", "vital": "Intimacy|Creativity|Deciding|Work|Cooperation|Health|Well-being|Living together|Caressing|Respecting|Being thankful|Dialoguing|Having fun|Soft skills|Hard skills",
       "legal": "Equality|Justice|Equity|Human rights|Civil rights|Dignity|Respect|Solidarity|Virtue|Tolerance", "aesthetic": "Poetry|Painting|Novel|Sculpture|Music|Theatre|Cinema|Literature|Art|Beautiful|Ugly",
       "ethical": "Truth|Falsehood|Correct|Incorrect|Conscience|Authentic|Character|Emancipation|Independence|Freedom|Honesty|Responsibility|Sincerity|Courage|Deciding|Fidelity|Consensus|Dissent|Dialogue|Multiculturality|Loyalty",
       "spiritual": "Loving|Prayer or meditation|Forgiving|Peace|Non-violence|Tolerance|Living together|Resilience|Justice|Respect for the person|Respect for nature"}
heads = [one(c) for c in pd.read_excel(RAW + "hernandezcastro_2026_values/data.xlsx", nrows=1).columns]
for name, a, b in (("useful", 0, 8), ("vital", 13, 28), ("legal", 28, 38), ("aesthetic", 38, 49), ("ethical", 49, 70), ("spiritual", 70, 81)):
    its = [re.search(r"\[(.+)\]", h)[1] for h in heads[a:b]]
    en = VAL[name].split("|")
    assert len(en) == len(its)
    block = heads[a].split(" [")[0] if name != "spiritual" else None
    build("hernandezcastro_2026_values_" + name, "Survey on values and artificial intelligence (Hernández Castro & Torres-Vindas 2026), " + name + " values", {i: i for i in its}, {1: "Muy desagradable", 2: "Desagradable", 3: "Indiferente", 4: "Muy agradable"}, "Spanish",
          english=dict(zip(its, en)), options_en={1: "Very unpleasant", 2: "Unpleasant", 3: "Indifferent", 4: "Very pleasant"}, prompt=block, prompt_en={"useful": "Useful values", "vital": "Vital values", "legal": "Legal", "aesthetic": "Aesthetic", "ethical": "Ethical"}.get(name))
AI = {85: "Are robots AI?", 86: "Is software AI?", 87: "Can I encounter AI in everyday life?", 88: "Can AI learn?", 89: "Does AI recognise emotions?", 90: "Is AI more intelligent than humans?", 91: "Does AI evaluate its own actions?", 92: "Are machines capable of reproducing intelligence?",
      94: "Can human creative production surrender to advances in AI?", 95: "Can you imagine a machine with superhuman creative capacity able to make decisions in developing the strategies of an organisation or institution?", 96: "Could there be a machine that invents a new way of doing strategic planning?",
      97: "Does a machine need a creative and immeasurable sense of what is socially necessary for decision making?", 98: "Can a machine visualise the future?", 99: "Are creativity and intelligence reduced to bits of information?", 100: "Can only a human being be seen as genuinely creative?",
      102: "Could a machine generate mathematical and statistical proofs that force human beings to give up?", 106: "Is there an insurance policy to deal with the potential harm caused by artificial intelligence?", 109: "Are there oversight mechanisms for the collection, storage, processing and use of data?"}
build("hernandezcastro_2026_ai_beliefs", "Survey on values and artificial intelligence (Hernández Castro & Torres-Vindas 2026), artificial intelligence", {f"ia{i}": heads[i] for i in AI}, {1: "No", 2: "Tal vez", 3: "Sí"}, "Spanish", english={f"ia{i}": e for i, e in AI.items()}, options_en={1: "No", 2: "Maybe", 3: "Yes"})
