#!/usr/bin/env python3
"""Item text found on a second look at three sources whose first pass said "codes only" (2026-12-26).

bozoyan_2016_trust_vignettes: Table 1 of the article prints the authors' English wording of the nine
  vignettes, keyed by source x valence x reliability; the item codes are the data file's columns for
  the same three factors (friend/stranger, pos/neg, e = experience, g = gossip).
missanga_2026_dp_knowledge: the SPSS variable labels hold the cases, the value labels the answers.
armijo_2025_mini_ipip: the deposit has item numbers only and was given in Spanish; the public domain English
  wording is from ipip.ori.org, in the published item order (numbered table in PMC6064137, after Donnellan
  et al. 2006). The deposit marks 11 items as reversed; they are the 11 that order predicts when
  neuroticism is scored as stability. verify_armijo_2025_mini_ipip.R checks the order on the responses.
Run the three data scripts first (they download the sources).
"""
import glob
import html
import os
import re
import urllib.request

import pandas as pd
import pyreadstat

A = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(A, "runs", "raw_cache")
OUT = os.path.join(A, "itemtext_output")


def save(table, rows, cols):
    d = pd.DataFrame(rows)
    d.insert(0, "section_id", table + "_1")
    d.insert(0, "table", table)
    live = pd.read_csv(os.path.join(A, "irw_output", table + ".csv"))
    assert set(d.item) == set(live.item) and set(live.resp) <= set(d.resp)
    assert d.groupby("item").item_text.nunique().eq(1).all() and d.item_text.nunique() == d.item.nunique()
    os.makedirs(OUT, exist_ok=True)
    d[["table", "section_id", "item"] + cols].to_csv(os.path.join(OUT, table + "__items.csv"), index=False)
    print(table, d.item.nunique(), "items", len(d), "rows")


def bozoyan():
    path = os.path.join(CACHE, "bozoyan_2016_trust_vignettes", "article.xml")
    if not os.path.exists(path):
        url = "https://journals.plos.org/plosone/article/file?id=10.1371/journal.pone.0149542&type=manuscript"
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as r:
            open(path, "wb").write(r.read())
    s = open(path, encoding="utf-8").read()
    for q in ("What is your decision?", "Yes, I will send the money and expect to receive the tickets in return", "No, I won’t send the money"):
        assert q in s, q
    clean = lambda x: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", x))).strip()
    t = re.findall(r"<table-wrap .*?</table-wrap>", s, re.S)[0]
    pairs = [[clean(c) for c in re.findall(r"<t[dh][ >].*?</t[dh]>", r, re.S)] for r in re.findall(r"<tr.*?</tr>", t, re.S)][1:]
    rows = []
    for name, text in pairs:
        if name == "No third-party information":
            code = "no_information"
        else:
            who, val, how = re.fullmatch(r"(Friend|Stranger) tells (positive|negative) (experience|gossip)", name).groups()
            code = f"{who.lower()}_{val[:3]}_{how[0]}"
            # the wording itself must agree with the code
            assert text.startswith(f"A {who.lower()} ") and (("not send" in text or "weren’t sent" in text) == (val == "negative"))
            assert ("Somebody told me" in text) == (how == "gossip")
        for resp, opt in ((0, "No, I won’t send the money"), (1, "Yes, I will send the money and expect to receive the tickets in return")):
            rows.append(dict(item=code, instrument="Third-party information vignettes, Bozoyan & Vogt (2016)",
                             section_prompt="What is your decision?",
                             item_text=text, option_text=opt, resp=resp, language="German"))
    save("bozoyan_2016_trust_vignettes", rows, ["instrument", "section_prompt", "item_text", "option_text", "resp", "language"])


def missanga():
    _, m = pyreadstat.read_sav(glob.glob(os.path.join(CACHE, "missanga_2026_digital_professionalism", "*.sav"))[0], metadataonly=True)
    items = sorted(pd.read_csv(os.path.join(A, "irw_output", "missanga_2026_dp_knowledge.csv")).item.unique())
    rows = []
    for i in items:
        text, labels = m.column_names_to_labels[i].strip(), m.variable_value_labels[i]
        if i == "Baby_with_rareskin_condition":  # SPSS cut this label at 255 bytes, inside the closing question
            assert text.endswith("Is t")
            text = text[: -len("Is t")] + "[...]"
        else:
            assert text[-1] in '?"' or i == "It_wasnt_easy", (i, text[-20:])
        for resp, opt in sorted(labels.items()):
            rows.append(dict(item=i, instrument="Digital professionalism knowledge cases, Missanga & Furia (2026)",
                             item_text=text, correct_response=labels[1.0], option_text=opt, resp=int(resp)))
    save("missanga_2026_dp_knowledge", rows, ["instrument", "item_text", "correct_response", "option_text", "resp"])


# number, trait, wording at https://ipip.ori.org/MiniIPIPKey.htm, sign of the item on the trait
MINI = [
    (1, "Extraversion", "Am the life of the party.", 1), (2, "Agreeableness", "Sympathize with others' feelings.", 1),
    (3, "Conscientiousness", "Get chores done right away.", 1), (4, "Neuroticism", "Have frequent mood swings.", 1),
    (5, "Intellect/Imagination", "Have a vivid imagination.", 1), (6, "Extraversion", "Don't talk a lot.", -1),
    (7, "Agreeableness", "Am not interested in other people's problems.", -1),
    (8, "Conscientiousness", "Often forget to put things back in their proper place.", -1),
    (9, "Neuroticism", "Am relaxed most of the time.", -1),
    (10, "Intellect/Imagination", "Am not interested in abstract ideas.", -1),
    (11, "Extraversion", "Talk to a lot of different people at parties.", 1), (12, "Agreeableness", "Feel others' emotions.", 1),
    (13, "Conscientiousness", "Like order.", 1), (14, "Neuroticism", "Get upset easily.", 1),
    (15, "Intellect/Imagination", "Have difficulty understanding abstract ideas.", -1),
    (16, "Extraversion", "Keep in the background.", -1), (17, "Agreeableness", "Am not really interested in others.", -1),
    (18, "Conscientiousness", "Make a mess of things.", -1), (19, "Neuroticism", "Seldom feel blue.", -1),
    (20, "Intellect/Imagination", "Do not have a good imagination.", -1)]


def armijo():
    codes = pd.read_csv(os.path.join(A, "irw_output", "armijo_2025_mini_ipip.csv")).item.unique()
    byn = {int(re.match(r"ipip\.(\d+)", c).group(1)): c for c in codes}
    rows = []
    for n, trait, text, sign in MINI:
        reversed_in_file = byn[n].endswith("i")
        assert reversed_in_file == ((sign if trait != "Neuroticism" else -sign) == -1), n
        for resp in range(1, 6):
            rows.append(dict(item=byn[n], subscale=trait, instrument="Mini-IPIP, Donnellan et al. (2006)",
                             item_text=text, option_text="", resp=resp, language="Spanish"))
    save("armijo_2025_mini_ipip", rows, ["subscale", "instrument", "item_text", "option_text", "resp", "language"])


bozoyan()
missanga()
armijo()
