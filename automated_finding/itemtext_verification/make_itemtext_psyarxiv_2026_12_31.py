#!/usr/bin/env python3
# Item text for the PsyArXiv builds of 2026-12-31 (michalski, cardillo, strakeljahn, zajdler,
# cordonier, mcmurtrie, tobel). Reads the deposits' own files; the sources are named in
# automated_finding/itemtext_provenance.csv.
# Held scales (named instruments, no grant) are written to the second folder, a local store.
#
# Usage: python3 make_itemtext_psyarxiv_2026_12_31.py <raw folder> <folder for held text>
#   raw folder: 2zxhg/, 6uxje/, vey6t/, 4xkvd/, v96hn/, sc7nk/ (the deposits), x1/overview.xlsx (osf.io/xqepm),
#   x3/fr.txt (pdftotext of the French form registered at osf.io/8z7au), and
#   9nuyc.txt (pdftotext of preprint 9nuyc).
import csv
import json
import re
import sys
import unicodedata
import zipfile
from pathlib import Path

import pandas as pd
import pyreadstat

SRC = Path(__file__).resolve().parents[1]
RAW, HELD = Path(sys.argv[1]), Path(sys.argv[2])
COLS = ["table", "section_id", "subscale", "item", "instrument", "language", "instructions", "section_prompt",
        "item_text", "correct_response", "option_text", "resp", "raw_resp", "instructions_translated",
        "section_prompt_translated", "item_text_translated", "option_text_translated"]


def write(table, rows, held=False):
    """rows: dicts of COLS. Columns empty in every row are left out."""
    d = pd.DataFrame(rows)
    d.insert(0, "table", table)
    if "section_id" not in d:
        d["section_id"] = f"{table}_1"
    base = {"table", "section_id", "item", "instrument", "instructions", "section_prompt", "item_text",
            "correct_response", "option_text", "resp"}
    d = d[[c for c in COLS if c in d or c in base and not d.insert(len(d.columns), c, None)]]
    drop = [c for c in d if c not in base and d[c].isna().all()]
    d = d.drop(columns=drop)
    shipped = pd.read_csv(SRC / "irw_output" / f"{table}.csv", usecols=["item", "resp"], dtype={"item": str})
    assert set(d["item"].astype(str)) == set(shipped["item"]), table
    out = (HELD if held else SRC / "itemtext_output") / f"{table}__items.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    d.to_csv(out, index=False, na_rep="NA", quoting=csv.QUOTE_MINIMAL)
    print(("HELD  " if held else "") + table, d["item"].nunique(), "items", len(d), "rows")


def likert(items, options, **fixed):
    """items: {code: dict(item_text=..., ...)}; options: {resp: text or dict}."""
    rows = []
    for code, f in items.items():
        for v, o in options.items():
            o = o if isinstance(o, dict) else {"option_text": o}
            rows.append({"item": code, "resp": v, **fixed, **f, **o})
    return rows


def ends(lo, hi, low, high):
    return {v: low if v == lo else high if v == hi else None for v in range(lo, hi + 1)}


def docx(path):
    x = zipfile.ZipFile(path).read("word/document.xml").decode()
    x = re.sub("<[^>]+>", "", re.sub("</w:p>|<w:br/>", "\n", x))
    x = x.replace("&amp;", "&").replace("\xa0", " ")
    return [re.sub(r"\s+", " ", s).strip() for s in x.split("\n") if s.strip()]


def michalski():
    lab, val = {}, {}
    for s in (1, 2):
        _, m = pyreadstat.read_sav(RAW / "2zxhg" / f"Study {s}" / f"Study {s}.sav", metadataonly=True)
        lab[s], val[s] = m.column_names_to_labels, m.variable_value_labels

    def scale(s, prefix, k, table, instrument, held=False):
        rows = []
        for i in range(1, k + 1):
            c = f"{prefix}_{i}"
            for v, t in sorted(val[s][c].items()):
                t = re.sub(r"^\d\s*", "", t)
                rows.append({"item": c, "instrument": instrument, "language": "Polish",
                             "item_text": lab[s][c], "resp": int(v), "option_text": t or None})
        write(f"michalski_2026_{table}", rows, held)

    for s in (1, 2):
        scale(s, "Conspiracy_Beliefs", 5, f"conspiracy_s{s}",
              "Generic Conspiracist Beliefs Scale, five items (Brotherton, French & Pickering 2013)")
        scale(s, "Dictatorship_Endorsement", 9 - 2 * s, f"dictatorship_s{s}",
              "Dictatorship Endorsement Scale (Michalski et al. 2026)")
        key = pd.read_csv(SRC / "irw_output" / f"michalski_2026_polknow_s{s}.csv")
        key = key[key["resp"] == 1].groupby("item")["resp_raw"].unique()
        rows = []
        for c, k in key.items():
            assert len(k) == 1
            for v, t in sorted(val[s][c].items()):
                if v <= 4:
                    rows.append({"item": c, "instrument": "Political knowledge test (Michalski et al. 2026)",
                                 "language": "Polish", "item_text": lab[s][c], "correct_response": int(k[0]),
                                 "option_text": t, "raw_resp": int(v), "resp": int(v == k[0])})
        write(f"michalski_2026_polknow_s{s}", rows)
    scale(2, "Poland_as_a_Democratic_State", 8, "poland_democratic_state",
          "Poland as a Democratic State Scale (Michalski et al. 2026)")
    scale(1, "National_Identification", 3, "national_identification", "Social Identity Scale (Cameron 2004), three items", True)
    scale(1, "National_Narcissism", 5, "national_narcissism", "Collective Narcissism Scale, five items", True)
    scale(1, "Support_for_Democracy", 8, "democracy_support", "WVS democracy items", True)


def cardillo():
    lines = docx(next((RAW / "6uxje" / "AAP Survey").glob("*.docx")))
    a, b = lines.index("A. Receptive: In-Person and Digital"), lines.index("B. Active: Creation and Performance")
    recv = [s for s in lines[a:b] if s.endswith(("?", ".", "digital.")) or "Consider" in s]
    start = next(i for i, s in enumerate(recv) if s.startswith("Artworks or exhibits"))
    intro = [s for s in lines[a + 1:lines.index(recv[start])]]
    recv = recv[start:]
    assert len(recv) == 20, len(recv)
    act = [re.sub(r"^\d+\.\s*", "", s) for s in lines[b + 2:lines.index("C. General")] if s.endswith("?")]
    assert len(act) == 20, len(act)
    codes = list(dict.fromkeys(pd.read_csv(SRC / "irw_output" / "cardillo_2026_aap.csv", usecols=["item"])["item"]))
    order = list(dict.fromkeys(re.sub(r"-(IP|D|IP/D)$", "", c) for c in codes if not c.endswith("-CP")))
    cp = [c for c in codes if c.endswith("-CP")]
    assert len(order) == 20 and len(cp) == 20
    items = {}
    for c in codes:
        if c.endswith("-CP"):
            f = {"section_id": "cardillo_2026_aap_active", "subscale": "Creation and Performance",
                 "section_prompt": "During the last 12 months did you...", "item_text": act[cp.index(c)]}
        else:
            stem = recv[order.index(re.sub(r"-(IP|D|IP/D)$", "", c))].replace("? ? ", "? ")
            mode = {"IP": "In-person", "D": "Digital", "IP/D": "In-person / Digital"}[c.rsplit("-", 1)[1] if not c.endswith("IP/D") else "IP/D"]
            f = {"section_id": "cardillo_2026_aap_receptive",
                 "subscale": None if mode.count("/") else mode,
                 "section_prompt": " ".join(intro), "item_text": f"{stem} {mode}"}
        items[c] = f
    write("cardillo_2026_aap", likert(items, dict(enumerate(["No", "Rarely", "Sometimes", "Frequently"])),
                                      instrument="Assessment of Aesthetic Participation (AAP)"))

    q = json.load(open(RAW / "6uxje" / "AAP Survey" / "Surveys_Combined.qsf"))
    sq = [e["Payload"] for e in q["SurveyElements"] if e["Element"] == "SQ"]
    af = next(p for p in sq if p["DataExportTag"] == "AF36")
    names = [af["Choices"][str(k)]["Display"] for k in af["ChoiceOrder"] if "Please select" not in af["Choices"][str(k)]["Display"]]
    assert len(names) == 36 and names[24] == "Georges Seurat" and names[25] == "Fauvism"
    instr = next(p["QuestionText"] for p in sq if p["DataExportTag"] == "AF36_Instructions")
    instr = re.sub(r"\s+", " ", re.sub("<[^>]+>|&nbsp;", " ", instr)).strip()
    items = {(f"AFS_Artists_{i + 1}" if i < 25 else f"AFS_Terms_{i - 24}"): {
        "section_id": "cardillo_2026_afs_" + ("artists" if i < 25 else "terms"), "item_text": n} for i, n in enumerate(names)}
    write("cardillo_2026_afs", likert(items, dict(enumerate(af["Answers"][k]["Display"] for k in ("1", "2", "3"))),
                                      instrument="Aesthetic Fluency Scale, revised (36 items)", instructions=instr))
    area = {}
    for p in sq:
        t = re.sub(r"\s+", " ", re.sub("<[^>]+>|&nbsp;", " ", p.get("QuestionText", ""))).strip()
        m = re.match(r"(\d+)\. (.+)", t)
        if m and isinstance(p.get("Choices"), dict) and "Very often" in str(p["Choices"]):
            area[int(m[1])] = m[2]
    write("cardillo_2026_area", likert({f"AREA_{i}": {"item_text": area[i]} for i in sorted(area)},
                                       dict(enumerate(["Never", "Rarely", "Sometimes", "Often", "Very often"])),
                                       instrument="Aesthetic Responsiveness Assessment (AReA)"), held=True)


DASS = """I found it hard to wind down
I was aware of dryness of my mouth
I couldn't seem to experience any positive feeling at all
I experienced breathing difficulty (e.g. excessively rapid breathing, breathlessness in the absence of physical exertion)
I found it difficult to work up the initiative to do things
I tended to over-react to situations
I experienced trembling (e.g. in the hands)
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
I was aware of the action of my heart in the absence of physical exertion (e.g. sense of heart rate increase, heart missing a beat)
I felt scared without any good reason
I felt that life was meaningless""".split("\n")
DASS_KEY = {"Stress": [1, 6, 8, 11, 12, 14, 18], "Anxiety": [2, 4, 7, 9, 15, 19, 20], "Depression": [3, 5, 10, 13, 16, 17, 21]}


def strakeljahn():
    o = pd.read_excel(RAW / "x1" / "overview.xlsx").dropna(subset=["R-Code item label"])
    o.columns = ["facet", "de", "source", "code", "final", "en"]
    o = o.set_index(o["code"].str.strip())
    assert o.index.is_unique
    codes = list(dict.fromkeys(pd.read_csv(SRC / "irw_output" / "strakeljahn_2026_ajourney.csv", usecols=["item"])["item"]))
    print("  A-JOURNEY codes with no wording:", [c for c in codes if c not in o.index])
    items = {}
    for c in codes:
        f = {"subscale": re.sub(r"_\d+$", "", c), "item_text": None, "item_text_translated": None}
        if c in o.index:
            f["item_text"] = re.sub(r"\s+", " ", o.at[c, "de"]).strip()
            # The English column is filled for the final 53 items; two other cells repeat another item's English.
            if str(o.at[c, "final"]).strip() == "x":
                f["item_text_translated"] = re.sub(r"\s+", " ", o.at[c, "en"]).strip()
        items[c] = f
    opt = ends(1, 4, {"option_text": "Trifft überhaupt nicht zu", "option_text_translated": "Does not apply at all"},
               {"option_text": "Trifft voll und ganz zu", "option_text_translated": "Fully applies"})
    opt = {k: v or {"option_text": None} for k, v in opt.items()}
    write("strakeljahn_2026_ajourney", likert(
        items, opt, instrument="A-JOURNEY questionnaire, candidate items", language="German",
        instructions="Bitte geben Sie für die folgenden Aussagen an, inwiefern und in welchem Ausmaß diese in den "
                     "letzten 2 Wochen auf Sie zutrafen.",
        instructions_translated="For the following statements, please indicate whether and to what extent they applied "
                                "to you in the last 2 weeks."))
    sub = {i: s for s, k in DASS_KEY.items() for i in k}
    write("strakeljahn_2026_dass21", likert(
        {f"DASS_{i}": {"subscale": sub[i], "item_text": t} for i, t in enumerate(DASS, 1)},
        {0: "Did not apply to me at all", 1: "Applied to me to some degree, or some of the time",
         2: "Applied to me to a considerable degree, or a good part of time",
         3: "Applied to me very much, or most of the time"},
        instrument="Depression Anxiety Stress Scales (DASS-21)", language="German"))


def zajdler():
    s = pd.read_excel(RAW / "4xkvd" / "codebook.xlsx", sheet_name="statements")
    s.columns = ["n", "text", "status"]
    d = pd.read_csv(SRC / "irw_output" / "zajdler_2026_truth.csv", usecols=["item", "itemcov_statement_true"]).drop_duplicates()
    m = s.merge(d, left_on="n", right_on="item", validate="1:1")
    assert len(m) == 300 and (m["status"].astype(str).str.lower().eq("true") == (m["itemcov_statement_true"] == 1)).all()
    items = {str(n): {"item_text": t.strip()} for n, t in zip(s["n"], s["text"])}
    write("zajdler_2026_truth", likert(items, ends(1, 6, "definitely false", "definitely true"),
                                       instrument="Trivia statements, truth rating (Zajdler et al. 2026)"))
    write("zajdler_2026_interest", likert(items, ends(1, 6, "not interesting at all", "very interesting"),
                                          instrument="Trivia statements, interest rating (Zajdler et al. 2026)"))


CMQ = ["many very important things happen in the world, which the public is never informed about.",
       "politicians usually do not tell us the true motives for their decisions.",
       "government agencies closely monitor all citizens.",
       "events which superficially seem to lack a connection are often the result of secret activities.",
       "there are secret organizations that greatly influence political decisions."]


def cordonier():
    x = re.sub(r"\s+", " ", (RAW / "x3" / "fr.txt").read_text())
    fr = [re.search(rf"(?<!à )Consp{i} (?!à)(.+?) o Assurément vrai", x)[1].strip() for i in range(1, 6)]
    opts = ["Assurément faux", "Très improbable", "Improbable", "Indécis", "Probable", "Très probable", "Assurément vrai"]
    en = ["Certainly false", "Very unlikely", "Unlikely", "Undecided", "Probable", "Very likely", "Certainly true"]
    o = {i + 1: {"option_text": a, "option_text_translated": b} for i, (a, b) in enumerate(zip(opts, en))}
    print("  French CMQ:", fr)
    for table, code in (("cmq", "TC{}_R"), ("cmq_experiment", "Consp{}")):
        items = {code.format(i): {"item_text": fr[i - 1], "item_text_translated": CMQ[i - 1][0].upper() + CMQ[i - 1][1:]} for i in range(1, 6)}
        write(f"cordonier_2026_{table}", likert(items, o, language="French",
              instrument="Conspiracy Mentality Questionnaire (CMQ), French version"))
    v = pd.read_excel(RAW / "v96hn" / "Data_complot_corruption.xlsx", sheet_name="VARIABLE_DICTIONARY")
    items = {unicodedata.normalize("NFKD", c).encode("ascii", "ignore").decode(): {"item_text": t}
             for c, t in zip(v["Variable name"], v["Description"]) if str(c).startswith("Confiance_")}
    write("cordonier_2026_trust", likert(items, dict.fromkeys(range(1, 6)), language="French",
          instrument="Trust in institutions, nine items (Cordonier et al. 2026)"))


def mcmurtrie():
    lines = docx(RAW / "sc7nk" / "Questionnaire_time_15.docx")
    codes = {}
    for i, s in enumerate(lines):
        m = re.match(r"((?:consp|cmq|PCL|discontent|lonely|connect|precarity)_\w+)\s+(.+)", s)
        if m:
            opt = []
            for t in lines[i + 1:]:
                n = re.match(r"(.+?)\s*\((\d+)\)$", t)
                if not n:
                    break
                opt.append((int(n[2]), n[1].strip()))
            codes[m[1]] = (m[2].strip(), opt)
    text = " ".join(lines)
    agree = "Please indicate the extent to which you agree with each of the statements below. Please answer carefully and honestly; we're interested in what you really think."
    assert agree.split(".")[0] in text
    scales = {"conspiracy": ("consp_", "Belief in conspiracy theories, 16 items (Williams et al.)", agree, False),
              "cmq": ("cmq_", "Conspiracy Mentality Questionnaire (CMQ)", "I think that...", False),
              "paranoia": ("PCL_", "Paranoia Checklist, three items", None, True),
              "discontent": ("discontent_", "Societal discontent, three items (PsyCorona)", None, True),
              "loneliness": ("lonely_", "Loneliness, three items", None, True),
              "connectedness": ("connect_", "Connectedness, six items", None, True),
              "precarity": ("precarity_", "Economic precarity, three items", None, True)}
    for name, (p, instrument, instr, held) in scales.items():
        table = f"mcmurtrie_2026_{name}"
        want = set(pd.read_csv(SRC / "irw_output" / f"{table}.csv", usecols=["item"])["item"])
        rows = [{"item": c, "instrument": instrument, "instructions": instr, "item_text": re.sub(r"^…\s*", "", t),
                 "resp": v, "option_text": o} for c, (t, opt) in codes.items() if c in want for v, o in opt]
        write(table, rows, held)


def tobel():
    x = re.sub(r"\s+", " ", re.sub(r"\n\s*\d{2}\s*\f", "\n", (RAW / "9nuyc.txt").read_text()))
    x = x[x.index("Section 1 — Trait-SPI: Active Scenarios. Read"):x.index("Feedback and satisfaction (optional).")]

    def part(a, b):
        i = x.index(a)
        return x[i:x.index(b, i)].strip()

    blocks = {"negative": part("You rush into the office", "Scenario 2 (high"), "deliberate": part("Think about times over the past year when you", "Part B:"),
              "unintentional": part("Think about times over the past year when imagery arose", "Part C:"),
              "positive": part("You open the door", "The same 21 items"), "dreaming": part("Think about your dreams", "The same 21 items")}
    pat = r"(\w+)(?: \(([^)]*)\))?: (Vividness|Complexity|Agency / Control) (How .{8,70}?\?) Anchors: (0 = .*?) No imagery \(0\)"
    intro = {k: re.split(r"Visual: Vividness", v)[0].strip() for k, v in blocks.items()}
    dim = {"Vividness": "vividness", "Complexity": "complexity", "Agency / Control": "agency"}
    found = {k: re.findall(pat, blocks[k]) for k in ("negative", "deliberate", "unintentional")}
    assert all(len(v) == 21 for v in found.values()), {k: len(v) for k, v in found.items()}
    found["positive"], found["dreaming"] = found["negative"], found["deliberate"]
    rows = []
    for ctx, items in found.items():
        for sense, gloss, d, stem, anchors in items:
            a = {int(k): v.strip() for k, v in re.findall(r"(\d) = (.*?)(?:; (?=\d = )|$)", anchors)}
            assert sorted(a) == [0, 1, 3, 5], anchors
            head = f"{sense} ({gloss})" if gloss else sense
            for v in range(6):
                rows.append({"item": f"{ctx}_{sense.lower()}_{dim[d]}", "section_id": f"tobel_2026_spi_{ctx}", "subscale": d,
                             "instrument": "Simulative Profile Index (SPI)", "section_prompt": intro[ctx],
                             "item_text": f"{head}: {d}. {stem}", "resp": v, "option_text": a.get(v)})
    write("tobel_2026_spi", rows)
    for k, v in intro.items():
        print("  ", k, "|", v[:60], "...", v[-160:])


for f in (michalski, cardillo, strakeljahn, zajdler, cordonier, mcmurtrie, tobel):
    f()
