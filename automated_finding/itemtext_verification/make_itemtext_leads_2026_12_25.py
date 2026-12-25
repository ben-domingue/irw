"""Item text for ten tables of the 2026-12-25 lead batches (#4100).

Usage: make_itemtext_leads_2026_12_25.py <source folder> <irw_output folder> <itemtext_output folder>

The source folder holds the files named in SRC below, each downloaded from the address beside it.
Every item code is tied to its wording by a label or number that the source itself prints; the
checks that a number means the same column in the data are in verify_itemtext_leads_2026_12_25.py.
Where people read another language and only the authors' English is published, the English goes in
the base columns, `language` names the administered language and the _translated columns stay empty.
"""
import os
import re
import struct
import subprocess
import sys
import zipfile
from xml.etree import ElementTree

import pandas as pd
import pyreadstat

PLOS = "https://journals.plos.org/plosone/article/file?id=10.1371/journal.pone."
SRC = {
    "xml/0178447.xml": PLOS + "0178447&type=manuscript",
    "xml/0314326.xml": PLOS + "0314326&type=manuscript",
    "xml/0303683.xml": PLOS + "0303683&type=manuscript",
    "xml/0274083.xml": PLOS + "0274083&type=manuscript",
    "devriendt/s2": PLOS + "0191440.s002&type=supplementary",
    "uchiyama/s1": PLOS + "0356695.s001&type=supplementary",       # Japanese; the items are drawn text in an EMF
    "uchiyama/s2": PLOS + "0356695.s002&type=supplementary",       # English
    "sav/stahl_s006.sav": PLOS + "0246593.s006&type=supplementary",
    "sav/MoralIncongruenceData.sav": "https://osf.io/cm295",
    "sav/OSF_database_PB.sav": "https://osf.io/x54st",
}
COLS = ["table", "section_id", "subscale", "item", "instrument", "language", "instructions", "section_prompt",
        "item_text", "correct_response", "option_text", "resp", "instructions_translated",
        "section_prompt_translated", "item_text_translated", "option_text_translated"]
src, resp_dir, out_dir = sys.argv[1:4]


def path(name):
    assert name in SRC
    return os.path.join(src, name)


def text(e):
    return re.sub(r"\s+", " ", "".join(e.itertext())).strip()


def tables(article):
    root = ElementTree.parse(path(f"xml/{article}.xml")).getroot()
    return [[[text(c) for c in tr] for tr in t.iter("tr")] for t in root.iter("table-wrap")]


def docx(name):
    return subprocess.run(["pandoc", path(name), "-f", "docx", "-t", "plain", "--columns=2000"],
                          capture_output=True, text=True, check=True).stdout


def write(table, instrument, items, options, language="", **shared):
    """items: {code: str or dict of columns}; options: {resp: text or (text, English)} or a function of the item."""
    d = pd.read_csv(os.path.join(resp_dir, table + ".csv"))
    assert set(items) == set(d["item"]), (table, set(items) ^ set(d["item"]))
    rows = []
    for item, v in items.items():
        v = v if isinstance(v, dict) else {"item_text": v}
        opt = options(item) if callable(options) else options
        assert set(d.loc[d["item"] == item, "resp"]) <= set(opt), (table, item)
        for resp, o in opt.items():
            o, o_en = o if isinstance(o, tuple) else (o, "")
            rows.append({"table": table, "section_id": table + "_1", "item": item, "instrument": instrument,
                         "language": language, "option_text": o, "option_text_translated": o_en, "resp": resp,
                         **shared, **v})
    x = pd.DataFrame(rows).reindex(columns=COLS).fillna("")
    drop = [c for c in COLS if (c == "language" or c == "subscale" or c.endswith("_translated")) and
            (x[c] == "").all() and not (language and c.endswith("_translated"))]
    x = x.drop(columns=drop)
    assert not x.duplicated(["item", "resp"]).any()
    assert x.groupby("item_text")["item"].nunique().max() == 1, table
    x.to_csv(os.path.join(out_dir, table + "__items.csv"), index=False)
    print(f"{table}: {x['item'].nunique()} items, {len(x)} rows")


def ends(lo, hi, first, last, **mid):
    """A scale labelled only at some points: the rest stay blank."""
    o = {k: "" for k in range(lo, hi + 1)}
    o.update({lo: first, hi: last}, **{})
    o.update({int(k[1:]): v for k, v in mid.items()})
    return o


def bouhnik():
    t = tables("0178447")[0]
    items, prompt, opts, cur = {}, "", {}, None
    for r in t:
        if len(r) == 1 or (len(r) > 1 and not any(r[1:]) and r[0]):
            prompt = r[0]
            if prompt.startswith("15."):
                prompt = prompt[3:]
            continue
        head = [re.match(r"(.+?)\s*\((\d)\)\s*n ?\(%\)", c) for c in r]
        if sum(m is not None for m in head) >= 4:
            cur = {int(m[2]): m[1] for m in head if m}
            continue
        m = re.match(r"(\d+)\.\s*(.+)", r[0])
        if m:
            n, stem = int(m[1]), m[2]
        elif r[0].startswith("The expected health benefits"):
            n, stem = 15, r[0]
        else:
            continue
        items[f"Item{n}"] = {"item_text": stem.replace("*", ""), "section_prompt": prompt}
        opts[f"Item{n}"] = cur
    assert len(items) == 15 and len(opts["Item15"]) == 4 and len(opts["Item1"]) == 5
    for k, v in items.items():
        n = int(k[4:])
        v["section_id"] = "bouhnik_2017_genetic_testing_attitudes_" + str(1 if n < 9 else 2 if n < 11 else 3 if n < 15 else 4)
    write("bouhnik_2017_genetic_testing_attitudes",
          "Attitudes Towards Genetic Testing for BRCA1/2 (ATGT-BRCA1/2) Scale", items, opts.get, "French")


def zhou():
    t = tables("0314326")[1]
    names, items = [c.replace("Socialsupport", "Social support") for c in t[0][1:]], {}
    for r in t:
        m = re.match(r"(\d+)\.\s*(.+)", r[0])
        if m:
            load = [abs(float(c.replace("−", "-"))) for c in r[1:]]
            items["t" + m[1]] = {"item_text": m[2], "subscale": names[load.index(max(load))]}
    assert len(items) == 22
    write("zhou_2025_caregiver_efficacy",
          "Family Caregiver Self-Efficacy Scale for patients in the early post-coronary artery bypass grafting (FCSES-EPCABG)",
          items, ends(1, 5, "not at all confident", "complete confidence"), "Chinese")


def he():
    # Table 2 prints the items by factor without numbers; Table 3 numbers them 1-36; the file runs h, g, i, w, r, a, c, b, e.
    stems, factor = [], ""
    for r in tables("0303683")[1][1:]:
        if len(r) == 2:
            factor = r[0].split(":", 1)[1]
        stems.append((factor[0].upper() + factor[1:], r[-1]))
    codes = [f"{k}{i}" for k, lo, hi in (("h", 1, 6), ("g", 1, 6), ("i", 1, 4), ("w", 1, 4), ("r", 1, 4), ("a", 1, 3),
                                         ("c", 2, 4), ("b", 2, 4), ("e", 1, 3)) for i in range(lo, hi + 1)]
    assert len(stems) == len(codes) == 36
    write("he_2024_excessive_celebrity_worship", "Excessive Celebrity Worship Behavior Questionnaire",
          {c: {"item_text": s, "subscale": f} for c, (f, s) in zip(codes, stems)},
          ends(1, 5, "very inconsistent", "very consistent"), "Chinese")


def mateer():
    items = {}
    for r in tables("0274083")[0]:
        for k, c in enumerate(r[:-1]):
            m = re.fullmatch(r"(Priv|Pub)-PEB-(\d)", c)
            if m:
                items[f"{m[1]}_PEB_{m[2]}"] = {"item_text": r[k + 1],
                                               "subscale": {"Priv": "Private Behaviors", "Pub": "Public Behaviors"}[m[1]]}
    assert len(items) == 14
    # The four items dropped from the final scale keep a descriptive column name; three match one line of Appendix A.
    items.update({"Recycle": "Recycled paper, plastic, and metal", "Reuse_Bags": "Reused shopping bags",
                  "Comm_CleanUp": "Joined in community clean-up efforts", "Vol_NatAreas": ""})
    write("mateer_2022_peb", "Pro-environmental behavior measure (Mateer et al. 2022)", items,
          ends(0, 6, "Never", "As frequently as possible", _3="Occasionally"),
          instructions="Please rate how frequently you have participated in the following activities.")


def devriendt():
    # The letters in the data do not follow the printed order. Table 3 of the article gives each statement's
    # mean and SD, which identify the letter (LETTER: subscale -> letter of printed statement 1, 2, ...).
    # Subscale 3 statements 2 and 3 differ by only .02 in the mean, and BPS3d and BPS5b differ from the printed
    # mean by what look like misprints; see verify_itemtext_leads_2026_12_25.py.
    items, sub, n = {}, 0, 0
    name = ""
    letter = {1: "bcgdefa", 2: "ecdagfb", 3: "acbd", 4: "bdcaefg", 5: "abcedf"}
    t = docx("devriendt/s2")
    for line in t.split("\n"):
        m = re.match(r"Subscale (\d): (.+)", line.strip())
        if m:
            sub, name, n = int(m[1]), m[2], 0
            continue
        m = re.match(r"\s*\d+\.\s+(.+)", line)
        if m and sub:
            items[f"BPS{sub}{letter[sub][n]}"] = {"item_text": m[1].strip(), "subscale": name}
            n += 1
    assert len(items) == 31
    write("devriendt_2018_bps_dementia_care", "Bio-Psycho-Social-Dementia-Care scale", items,
          ends(1, 5, "I totally disagree", "I totally agree"), "Dutch",
          instructions="By answering the questions, please keep your last client in mind. PwD = Person with Dementia")


def uchiyama():
    b = zipfile.ZipFile(path("uchiyama/s1")).read("word/media/image1.emf")
    lines, o = {}, 0
    while o < len(b):                                           # EMR_EXTTEXTOUTW records carry the drawn text
        kind, size = struct.unpack_from("<II", b, o)
        if kind == 84:
            x, y, n, off = struct.unpack_from("<iiII", b, o + 36)
            lines.setdefault(y, []).append((x, b[o + off:o + off + 2 * n].decode("utf-16le")))
        o += size
    ja = {}
    for y in sorted(lines):
        s = "".join(t for _, t in sorted(lines[y]))
        m = re.fullmatch(r"(\d{1,2})(\D+)1234567", s)
        if m:
            ja[int(m[1])] = m[2].strip()
    en = {}
    for line in docx("uchiyama/s2").split("\n"):
        c = [p.strip() for p in line.split("|")[1:-1]] if line.startswith("|") else []
        if len(c) == 9 and c[0].isdigit():
            en[int(c[0])], last = c[1], int(c[0])
        elif len(c) == 9 and c[1]:
            en[last] += " " + c[1]
    assert sorted(ja) == sorted(en) == list(range(1, 18)), (sorted(ja), sorted(en))
    o = {k: ("", "") for k in range(1, 8)}
    o[1], o[7] = ("全く当てはまらない", "Applies the least"), ("最も当てはまる", "Applies the most")
    sub = lambda i: ("Family to Work Interference" if i < 5 else "Work to Family Interference" if i < 9 else
                     "Work-family Strain" if i < 15 else "Work-family Enrichment")
    write("uchiyama_2026_wlis", "Work-Life Integration Scale, Japanese version (WLIS-J)",
          {f"WLI_{i}": {"item_text": ja[i], "item_text_translated": en[i], "subscale": sub(i)} for i in range(1, 18)},
          o, "Japanese",
          instructions="以下を読み、1（全く当てはまらない）から7（最も当てはまる）のうち、該当するものを1つ選んでください。",
          instructions_translated="Read the following sentences and choose the one that most applies to you from 1 "
                                  "(Applies the least) to 7 (Applies the most).")


def labels(name):
    m = pyreadstat.read_sav(path(name), metadataonly=True)[1]
    return m.column_names_to_labels, m.variable_value_labels


def stahl():
    lab, _ = labels("sav/stahl_s006.sav")
    items = {}
    for i in range(1, 10):
        full = lab[f"MR{i}" + ("R" if i > 7 else "")]
        lead, stem = re.sub(r"\s+", " ", full).split("each statement. - ")
        items[f"MR{i}"] = stem
    write("stahl_2021_moralized_rationality", "Moralized Rationality Scale (MRS)", items,
          ends(1, 7, "Completely disagree", "Completely agree"), "English; Swedish",
          instructions=lead + "each statement.")


def grubbs():
    lab, val = labels("sav/MoralIncongruenceData.sav")
    for table, q, instrument, instructions, prompt in (
            ("grubbs_2022_moral_disapproval", "Q102", "Moral disapproval of addictive behaviors (Grubbs et al. 2022)",
             "Please rate your agreement with the following statements on a scale of 1 (Strongly Disagree) to 7 (Strongly Agree).", ""),
            ("grubbs_2022_behavior_frequency", "Q55", "Past-year frequency of addictive behaviors (Grubbs et al. 2022)",
             "", "In the past year, how often have you used the following?")):
        items, opts = {}, {}
        for k in "abcdefg":
            c = f"W1_{q}_{k}"
            items[f"{q}_{k}"] = lab[c].split(" -- ", 1)[1].strip()
            opts[f"{q}_{k}"] = {int(v): re.sub(r"\s+\d$", "", t) for v, t in val[c].items() if t not in ("skipped", "not asked")}
        write(table, instrument, items, opts.get, instructions=instructions, section_prompt=prompt)


def nowak():
    lab, val = labels("sav/OSF_database_PB.sav")
    codes = ["Decontamination", "Washing", "Home", "Food", "Hygiene", "Protection"]
    write("nowak_2020_covid_behaviours", "Preventive and hoarding behaviors during the COVID-19 pandemic (Nowak et al. 2020)",
          {c: {"item_text": lab[c], "subscale": "Preventive behaviors" if i < 3 else "Hoarding behaviors"} for i, c in enumerate(codes)},
          lambda c: {int(v): t for v, t in val[c].items()}, "Polish")


if __name__ == "__main__":
    for f in (bouhnik, zhou, he, mateer, devriendt, uchiyama, stahl, grubbs, nowak):
        f()
