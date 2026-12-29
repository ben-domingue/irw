"""Item text for the 2026-12-26 sweep (#4100), all tables but abusalim_2026_ai_writing.

Usage: make_itemtext_sweep_2026_12_26.py <raw deposits dir> <documents dir> <response csv dir> <output dir>

raw deposits dir: one folder per script, holding the deposit's files as data/<script>.py downloads them.
documents dir: PLOS pone.0358118.s002 as liang.txt (pandoc plain), PLOS pone.0362863.s001 as shahi_s1.docx.
Wording that is short, or that comes from a published form, is written out below with its source.
"""
import glob
import re
import site
import subprocess
import sys

sys.path.append(site.getusersitepackages())
import pandas as pd
import pyreadstat

raw, docs, resp, out = sys.argv[1:5]
BASE = ["table", "section_id", "item", "instrument", "language", "instructions", "section_prompt", "item_text", "correct_response",
        "option_text", "resp"]
TR = ["instructions_translated", "section_prompt_translated", "item_text_translated", "option_text_translated"]
squash = lambda s: re.sub(r"\s+", " ", str(s)).strip()


def table(t, instrument, items, options, language="", instructions="", translated=None):
    """items: code -> text or dict(text, en, prompt, prompt_en, section); options: resp -> text or (text, English), or code -> such a dict."""
    d = pd.read_csv(f"{resp}/{t}.csv")
    rows = []
    for code, it in items.items():
        it = it if isinstance(it, dict) else {"text": it}
        opts = options[code] if code in options else options
        used = set(d.loc[d["item"] == code, "resp"].astype(int))
        for r in sorted(set(opts) | used):
            o = opts.get(r, "")
            o, oe = o if isinstance(o, tuple) else (o, "")
            row = dict(table=t, section_id=f"{t}_{it.get('section', 1)}", item=code, instrument=instrument, language=language,
                       instructions=instructions, section_prompt=it.get("prompt", ""), item_text=it["text"], correct_response="",
                       option_text=o, resp=r)
            if translated:
                row.update(instructions_translated="", section_prompt_translated=it.get("prompt_en", ""),
                           item_text_translated=it["en"], option_text_translated=oe)
            rows.append(row)
    y = pd.DataFrame(rows, columns=[c for c in BASE if language or c != "language"] + (TR if translated else []))
    assert set(y["item"]) == set(d["item"]), (t, set(y["item"]) ^ set(d["item"]))
    assert set(y["resp"]) == set(d["resp"]), (t, set(y["resp"]) ^ set(d["resp"]))
    assert not y.duplicated(["item", "resp"]).any() and (y["item_text"] != "").all()
    y.to_csv(f"{out}/{t}__items.csv", index=False)
    print(t, y["item"].nunique(), len(y))


# --- DASS-21: Dass21.pdf, the official English form (public domain); same transcription as gerou_2023_dass21.
DASS = ["I found it hard to wind down", "I was aware of dryness of my mouth", "I couldn't seem to experience any positive feeling at all",
        "I experienced breathing difficulty (eg, excessively rapid breathing, breathlessness in the absence of physical exertion)",
        "I found it difficult to work up the initiative to do things", "I tended to over-react to situations",
        "I experienced trembling (eg, in the hands)", "I felt that I was using a lot of nervous energy",
        "I was worried about situations in which I might panic and make a fool of myself", "I felt that I had nothing to look forward to",
        "I found myself getting agitated", "I found it difficult to relax", "I felt down-hearted and blue",
        "I was intolerant of anything that kept me from getting on with what I was doing", "I felt I was close to panic",
        "I was unable to become enthusiastic about anything", "I felt I wasn't worth much as a person", "I felt that I was rather touchy",
        "I was aware of the action of my heart in the absence of physical exertion (eg, sense of heart rate increase, heart missing a beat)",
        "I felt scared without any good reason", "I felt that life was meaningless"]
DASS_OPT = {0: "Did not apply to me at all", 1: "Applied to me to some degree, or some of the time",
            2: "Applied to me to a considerable degree, or a good part of time", 3: "Applied to me very much, or most of the time"}
DASS_INS = ("Please read each statement and circle a number 0, 1, 2 or 3 which indicates how much the statement applied to you over the past week. "
            "There are no right or wrong answers. Do not spend too much time on any statement.")
NAME = "Depression Anxiety Stress Scales (DASS-21), Lovibond & Lovibond"
table("porreca_2026_dass21", NAME, {f"DASS_{i}": s for i, s in enumerate(DASS, 1)}, DASS_OPT, "Italian", DASS_INS)
table("fatollahzadeh_2023_dass21", NAME, {f"DASS{i}": s for i, s in enumerate(DASS, 1)}, DASS_OPT, "Persian", DASS_INS)

# --- RSES: Persian from the .sav variable labels, English from the published scale (public domain, translations included).
RSES = ["I feel that I'm a person of worth, at least on an equal plane with others.", "I feel that I have a number of good qualities.",
        "I am able to do things as well as most other people.", "I take a positive attitude toward myself.",
        "On the whole, I am satisfied with myself.", "I feel I do not have much to be proud of.",
        "All in all, I am inclined to feel that I am a failure.", "I wish I could have more respect for myself.",
        "I certainly feel useless at times.", "At times I think I am no good at all."]
_, m = pyreadstat.read_sav(glob.glob(f"{raw}/fatollahzadeh_2023_battery/*.sav")[0], metadataonly=True)
lab = m.column_names_to_labels
items = {}
for i, en in enumerate(RSES, 1):
    n, s = lab[f"esteem{i}"].split(".", 1)
    assert int(n) == i
    items[f"esteem{i}"] = {"text": s.strip(), "en": en}
table("fatollahzadeh_2023_rses", "Rosenberg Self-Esteem Scale (RSES)", items, {0: "", 1: "", 2: "", 3: ""}, "Persian", translated=True)

# --- DASS-10: Halford & Frost (2021) selection and numbering of DASS items, read from NovoPsych's form.
D10 = ["I felt I was close to panic", "I found it difficult to work up the initiative to do things", "I felt down hearted and blue",
       "I was intolerant of anything that kept me from getting on with what I was doing", "I felt that I had nothing to look forward to",
       "I felt scared without any good reason", "I tended to over react to situations",
       "I was worried about situations in which I might panic and make a fool of myself", "I found it difficult to relax",
       "I couldn't seem to experience any positive feelings at all"]
table("bryan_2026_dass10", "Depression Anxiety Stress Scale-10 (DASS-10), Halford & Frost (2021)", {f"dass_{i}": s for i, s in enumerate(D10, 1)},
      {1: "Never - Did not apply to me at all", 2: "Sometimes - Applied to me to some degree, or some of the time",
       3: "Often - Applied to me to a considerable degree, or a good part of time", 4: "Almost Always - Applied to me very much, or most of the time"})

# --- SAS-SV: Kwon et al. (2013), PLOS ONE, Table 3 (CC BY). The deposit's codebook gives the two end points only.
SAS = ["Missing planned work due to smartphone use",
       "Having a hard time concentrating in class, while doing assignments, or while working due to smartphone use",
       "Feeling pain in the wrists or at the back of the neck while using a smartphone", "Won't be able to stand not having a smartphone",
       "Feeling impatient and fretful when I am not holding my smartphone", "Having my smartphone in my mind even when I am not using it",
       "I will never give up using my smartphone even when my daily life is already greatly affected by it.",
       "Constantly checking my smartphone so as not to miss conversations between other people on Twitter or Facebook",
       "Using my smartphone longer than I had intended", "The people around me tell me that I use my smartphone too much."]
table("bryan_2026_sassv", "Smartphone Addiction Scale - Short Version (SAS-SV), Kwon et al. (2013)", {f"sassv_{i}": s for i, s in enumerate(SAS, 1)},
      {1: "strongly disagree", 2: "", 3: "", 4: "", 5: "", 6: "strongly agree"})

# --- TIPI: the originator's form, gosling.psy.utexas.edu.
TIPI = ["Extraverted, enthusiastic.", "Critical, quarrelsome.", "Dependable, self-disciplined.", "Anxious, easily upset.",
        "Open to new experiences, complex.", "Reserved, quiet.", "Sympathetic, warm.", "Disorganized, careless.", "Calm, emotionally stable.",
        "Conventional, uncreative."]
table("foulkes_2017_tipi", "Ten-Item Personality Inventory (TIPI), Gosling, Rentfrow & Swann (2003)", {f"TIPI{i}": s for i, s in enumerate(TIPI, 1)},
      {1: "Disagree strongly", 2: "Disagree moderately", 3: "Disagree a little", 4: "Neither agree nor disagree", 5: "Agree a little",
       6: "Agree moderately", 7: "Agree strongly"},
      instructions="Here are a number of personality traits that may or may not apply to you. Please write a number next to each statement to indicate the "
                   "extent to which you agree or disagree with that statement. You should rate the extent to which the pair of traits applies to you, "
                   "even if one characteristic applies more strongly than the other. I see myself as:")

# --- SRQ-20: WHO/MNH/PSF/94.8, the English form. The column headers are the stems cut at 28 characters.
SRQ = {"DO_YOU_OFTEN_HAVE_HEADACHES": "Do you often have headaches?", "IS_YOUR_APPETITE_POOR": "Is your appetite poor?",
       "DO_YOU_SLEEP_BADLY": "Do you sleep badly?", "ARE_YOU_EASILY_FRIGHTENED": "Are you easily frightened?",
       "DO_YOUR_HANDS_SHAKE": "Do your hands shake?", "DO_YOU_FEEL_NERVOUS_TENSE_OR": "Do you feel nervous, tense or worried?",
       "IS_YOUR_DIGESTION_POOR": "Is your digestion poor?", "DO_YOU_HAVE_TROUBLE_THINKING": "Do you have trouble thinking clearly?",
       "DO_YOU_FEEL_UNHAPPY": "Do you feel unhappy?", "DO_YOU_CRY_MORE_THAN_USUAL": "Do you cry more than usual?",
       "DO_YOU_FIND_IT_DIFFICULT_TO": "Do you find it difficult to enjoy your daily activities?",
       "DO_YOU_FIND_IT_DIFFICULT_TP": "Do you find it difficult to make decisions?", "IS_YOUR_DAILY_WORK_SUFFERING": "Is your daily work suffering?",
       "ARE_YOU_UNABLE_TO_PLAY_A_USE": "Are you unable to play a useful part in life?",
       "HAVE_YOU_LOST_INTEREST_IN_TH": "Have you lost interest in things?",
       "DO_YOU_FEEL_THAT_YOU_ARE_A_W": "Do you feel that you are a worthless person?",
       "HAS_THE_THOUGHT_OF_ENDING_YO": "Has the thought of ending your life been on your mind?",
       "DO_YOU_FEEL_TIRED_ALL_THE_TI": "Do you feel tired all the time?",
       "DO_YOU_HAVE_UNCOMFORTABLE_FE": "Do you have uncomfortable feelings in your stomach?", "ARE_YOU_EASILY_TIRED": "Are you easily tired?"}
for c, s in SRQ.items():
    assert c[-1] == "P" or re.sub("[^A-Z]+", "_", s.upper()).startswith(c), c
table("nakyaze_2025_srq20", "Self-Reporting Questionnaire (SRQ-20), World Health Organization", SRQ, {0: "no", 1: "yes"}, "Luganda")

# --- Mini-IPIP neuroticism: the deposit's Codebook.csv (English; each country was given its own language).
cb = pd.read_csv(glob.glob(f"{docs}/schneider_codebook.csv")[0], sep=";", header=None, names=list("abcde"), encoding="utf-8-sig").set_index("a")
items = {}
for c in ("MiniIPIP_neuroticism_1", "MiniIPIP_neuroticism_2_R", "MiniIPIP_neuroticism_3", "MiniIPIP_neuroticism_4_R"):
    items[c] = re.sub(r"^Neuroticism \d( \(reverse-scored\))?\. ", "", cb.loc[c, "b"])
opts = {int(k): v.strip() for k, v in (p.split("=") for p in cb.loc["MiniIPIP_neuroticism_1", "d"].split(","))}
table("schneider_2026_miniipip_neuroticism", "Mini-IPIP, neuroticism scale (International Personality Item Pool)", items, opts,
      "English; Bulgarian; Czech; Polish; Chinese; Portuguese")

# --- HEMLEM: column headers of S4.
x = pd.read_excel(f"{raw}/malik_2025_hemlem/pone.0337641.s004.xlsx", nrows=1)
heads = [squash(c) for c in x.columns[5:17]]
assert heads[0].startswith("This placement had") and heads[11].startswith("I was given tasks")
table("malik_2025_hemlem", "Healthcare Education Micro Learning Environment Measure (HEMLEM), as worded for this study",
      {f"HEMLEM{i}": h for i, h in enumerate(heads, 1)}, {1: "Strongly Disagree", 2: "Disagree", 3: "Neutral", 4: "Agree", 5: "Strongly Agree"},
      instructions="Please rate the following statements based on your clinical placement experience using the 5-point Likert scale:")

# --- HD-CDS: S2 File. Points are read from the end of each criterion.
txt = open(f"{docs}/liang.txt", encoding="utf-8").read()
txt = squash(re.sub("-{3,}", " ", txt.split("Scale Development Information")[0]))
heads = list(re.finditer(r"(?<![\d.])([123]\.\d) (?!\d)([A-Z].*?) ?\((\d)-(\d) points?\)", txt))
items, opts, lo = {}, {}, {}
for h in heads:
    items[f"Item_{h[1]}"], opts[f"Item_{h[1]}"] = h[2].strip(), {}
    if h[3] == "0":
        opts[f"Item_{h[1]}"][0] = ""
for c in re.finditer(r"(?<![\d.])([123]\.\d)\.\d ([\dA-Z].*?) ?\((\d) (?:points?|minute)\)", txt):
    s = re.sub(r" [123]\.\d [A-Z].*$", "", c[2])
    assert int(c[3]) not in opts[f"Item_{c[1]}"], c[0]
    opts[f"Item_{c[1]}"][int(c[3])] = s
for h in heads:
    assert max(opts[f"Item_{h[1]}"]) == int(h[4]) and len(opts[f"Item_{h[1]}"]) == int(h[4]) - int(h[3]) + 1, h[0]
table("liang_2026_hd_care_dependency", "Hemodialysis Patient Care Dependency Scale (HD-CDS), Liang, Niu & Xue (2024)", items, opts, "Chinese")

# --- Item wording experiment: the formats are given in item_wording_approved_protocol.docx.
special = {"broad_minded": "broad-minded", "self_disciplind": "self-disciplined"}
frames = {"a": "{A}", "b": "Am {a}", "c": "Tend to be {a}", "d": "See myself as someone who tends to be {a}", "bi": "I am {a}",
          "ci": "I tend to be {a}", "di": "I see myself as someone who tends to be {a}"}
items = {}
for code in pd.read_csv(f"{resp}/condon_2021_item_wording.csv")["item"].unique():
    adj, f = code.rsplit("_", 1)
    a = special.get(adj, adj)
    items[code] = frames[f].format(a=a, A=a[0].upper() + a[1:])
table("condon_2021_item_wording", "Trait-descriptive adjectives (MIDI, Big Five Mini-Markers and IDRIA) in seven wordings", items,
      {1: "Very inaccurate", 2: "Moderately inaccurate", 3: "Slightly inaccurate", 4: "Slightly accurate", 5: "Moderately accurate", 6: "Very accurate"},
      instructions="Please indicate how well each of the following describes you.")

# --- Antimicrobial resistance survey: S1 Table prints each statement in English, then in Nepali in brackets.
form = subprocess.run(["pandoc", "-f", "docx", "-t", "plain", "--wrap=none", "--columns=400", f"{docs}/shahi_s1.docx"], capture_output=True, text=True).stdout
st = {k: (squash(e), squash(n)) for k, e, n in re.findall(r"^\s*([34]\.\d+) ([^(\n]+)\(([^()\n]*[\u0900-\u097f][^()\n]*)\)", form, re.M)}
assert len(st) == 20, len(st)
opts = {i: (s, s) for i, s in enumerate(["Completely disagree", "Disagree", "Agree", "Completely agree"], 1)}
for t, sec in (("shahi_2026_amr_attitude", "3"), ("shahi_2026_amr_practice", "4")):
    items = {}
    for code in pd.read_csv(f"{resp}/{t}.csv")["item"].unique():
        k = f"{sec}.{code.split('_')[0][1:]}"
        assert code[0] == sec
        items[code] = {"text": st[k][1], "en": st[k][0]}
        print("   ", code, "|", st[k][0])
    table(t, "Knowledge, attitudes and practices questionnaire on antimicrobial use and resistance, Kathmandu Valley", items, opts, "Nepali", translated=True)

# --- Quiet quitting scale: Indonesian from the deposit's questionnaire, English from Galanis et al. (2023).
AG = {1: ("Sangat Tidak Setuju", "Strongly disagree"), 2: ("Tidak Setuju", "Disagree"), 3: ("Netral", "Neutral"), 4: ("Setuju", "Agree"),
      5: ("Sangat Setuju", "Strongly agree")}
FR = {1: ("Tidak Pernah", "Never"), 2: ("Jarang", "Rarely"), 3: ("Kadang-kadang", "Sometimes"), 4: ("Sering", "Often"), 5: ("Selalu", "Always")}
P1 = ("Pernyataan/pertanyaan di bawah ini berkaitan dengan apa yang terjadi pada diri anda di tempat kerja. Pilih dan tuliskan angka yang paling "
      "menggambarkan diri Anda berdasarkan pilihan di bawah ini:",
      "The statements/questions below concern what happens to you at work. Choose and write the number that best describes you, based on the options below:")
P2 = ("Untuk bagian ini, mohon berikan setiap pernyataan/pertanyaan sesuai dengan kondisi yang Anda lakukan di tempat kerja berdasarkan pilihan di bawah ini:",
      "For this part, please answer each statement/question according to what you do at work, based on the options below:")
Q = [("Lackini_qq1", 1, P1, AG, "Saya tidak mengungkapkan opini dan gagasan tentang pekerjaan saya karena saya takut atasan akan memberikan tugas lebih.",
      "I don't express opinions and ideas about my work because I am afraid that the manager assigns me more tasks."),
     ("Lackini_qq2", 1, P1, AG, "Saya tidak mengungkapkan pendapat dan gagasan tentang pekerjaan saya karena saya berpikir kondisi pekerjaan saya tidak akan berubah",
      "I don't express opinions and ideas about my work because I think that working conditions are not going to change."),
     ("Lackini_qq3", 1, P1, FR, "Seberapa sering Anda mengambil inisiatif dalam pekerjaan Anda?", "How often do you take initiative at your work?"),
     ("Sep_qq1", 2, P2, FR, "Saya mengerjakan tugas sebatas tuntutan minimum, dan tidak akan melakukan lebih dari itu",
      "I do the basic or minimum amount of work without going above and beyond."),
     ("Sep_qq2", 2, P2, FR, "Jika seorang rekan kerja dapat melakukan sebagian pekerjaan saya, maka saya akan membiarkan dia untuk melakukannya",
      "If a colleague can do some of my work, then I let him/her do it."),
     ("Sep_qq3", 2, P2, FR, "Saya mengambil istirahat sebanyak yang saya bisa", "I take as many breaks as I can."),
     ("Sep_qq4", 2, P2, FR, "Seberapa sering Anda berpura-pura sedang bekerja agar terhindar dari pekerjaan lainnya?",
      "How often do you pretend to be working in order to avoid another task?"),
     ("Lackmot_qq1", 3, P2, AG, "Saya menemukan alasan dalam pekerjaan saya", "I find motives in my job."),
     ("Lackmot_qq2", 3, P2, AG, "Saya merasa terinspirasi ketika bekerja", "I feel inspired when I work.")]
_, m = pyreadstat.read_sav(glob.glob(f"{raw}/setiawan_2024_quiet_quitting/*.sav")[0], metadataonly=True)
for c, *_, s, _e in Q:
    assert squash(m.column_names_to_labels[c]).rstrip(".")[-20:] == s.rstrip(".")[-20:], c
table("setiawan_2024_quiet_quitting", "Quiet Quitting Scale (QQS), Galanis et al. (2023), Indonesian version",
      {c: {"text": s, "en": e, "prompt": p[0], "prompt_en": p[1], "section": n} for c, n, p, o, s, e in Q}, {c: o for c, n, p, o, s, e in Q},
      "Indonesian", translated=True)

# --- Quiet quitting, 20 statements: workbook row 1 holds the wording, row 2 the code. English by IRW.
EN = ["I only do the tasks that are officially assigned to me", "I only give enough time and effort to get my work done",
      "I am comfortable working just enough as long as I do not lose my job, even if I have to pass up chances of promotion",
      "I do not want to do tasks beyond my responsibilities and pay", "I avoid answering work messages or calls on holidays or leave",
      "I try to keep a clear boundary between work life and personal life", "I do not look for extra tasks, even if that could lead to a promotion",
      "I do not want work to become my main identity", "I only do the work needed to meet the minimum standard",
      "Completing tasks in line with one's responsibilities is efficient, not lazy", "I feel unmotivated when asked to do extra tasks without reward",
      "I do not feel guilty when I work just enough not to be fired", "I do not care if there are extra tasks left unfinished",
      "I feel more emotionally stable when I do not burden myself with extra responsibilities",
      "I often feel anxious or stressed when I have to work more than I should.",
      "My stress level rises when I have to do tasks outside my responsibilities",
      "I feel I do not burn out easily if I focus only on the work that is needed",
      "My mental health is better protected when I do not put extra effort into my work", "I rarely think about work problems outside working hours",
      "Limiting my thoughts about work when I am outside the office makes my life more balanced"]
x = pd.read_excel(glob.glob(f"{raw}/candika_2025_quiet_quitting/*.xlsx")[0], header=None, nrows=2)
word = {x.iloc[1, j]: squash(x.iloc[0, j]) for j in range(x.shape[1])}
table("candika_2025_quiet_quitting", "Quiet quitting, 20 statements adapted from the Multidimensional Quiet Quitting Scale item pool (2025)",
      {f"QQ{i}": {"text": word[f"QQ{i}"], "en": e} for i, e in enumerate(EN, 1)}, {i: "" for i in range(1, 6)}, "Indonesian", translated=True)

# --- Live commerce: article Table 1 (English; construct tags in brackets at the end of an item are left out).
HE = {"streamer_professionalism": ("SP", ["The streamer demonstrates in-depth knowledge of promoted products (e.g., tech products).",
        "The streamer clearly explains product features helpful to users.", "The streamer promptly answers viewers\u2019 questions during live sessions.",
        "The streamer provides objective evidence (e.g., test reports) to support product claims."]),
      "interactive_experience": ("IE", ["Live posts, Q&A sessions, and interactive games enhanced my shopping experience.",
        "The streamer proactively responded to my comments/requests.", "The live stream ran smoothly without delays or freezes.",
        "The streamer\u2019s interactive features matched my age group\u2019s preferences."]),
      "aftersales_support": ("AS", ["The platform\u2019s return/refund policy is transparent and easy to follow.",
        "Timely assistance is provided for after-sales issues (e.g., delivery delays, defects).", "The customer service team resolves issues professionally.",
        "The platform provides clear order status updates (e.g., shipping time)."]),
      "trust": ("CT", ["I trust the streamer\u2019s accurate, unbiased product information.", "I have confidence in the streamer\u2019s recommendations.",
        "The streamer makes me feel secure in purchase decisions.", "Shopping via this streamer reduces product quality concerns."]),
      "repurchase_intention": ("RI", ["I will prioritize products recommended by this streamer.", "I will follow this streamer even if I switch platforms.",
        "I will recommend this streamer to family/friends.", "I am willing to try new products from this streamer."])}
for k, (p, s) in HE.items():
    table(f"he_2026_{k}", f"Live commerce questionnaire, {k.replace('_', ' ')} items", {f"{p}{i}": v for i, v in enumerate(s, 1)},
          {1: "strongly disagree", 2: "", 3: "", 4: "", 5: "", 6: "", 7: "strongly agree"}, "Chinese")
