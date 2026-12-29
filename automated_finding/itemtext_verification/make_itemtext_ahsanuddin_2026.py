"""Item text for ahsanuddin_2026_arabic_needs (#4100).

Usage: make_itemtext_ahsanuddin_2026.py <supplementary_anonymised_dataset.xlsx> <response csv> <output csv>

The workbook (Zenodo 25311384, CC BY 4.0) has a "codebook" sheet that prints each item code beside its Indonesian
wording; the "data" sheet uses the same codes as headers. The English is ours, not the depositors'. The deposit gives
no labels for the points 1-4, only that it is an agreement scale, so option_text is blank.
"""
import sys

import pandas as pd

EN = """I enjoy taking Arabic lessons
Arabic is an interesting subject for me
I pay attention to my teacher's explanations during Arabic lessons
I try to memorize the new vocabulary the teacher gives
I often forget the meaning of Arabic vocabulary I have already learned
I have difficulty remembering how to read Arabic vocabulary
I find it hard to use Arabic vocabulary in exercises or conversation
I need more practice to memorize vocabulary
The teacher often uses pictures when teaching Arabic vocabulary
The teacher uses media other than the textbook
I understand vocabulary more easily when interesting media are used.
I feel Arabic learning would be more enjoyable if it used interactive media.
I am used to using a computer or laptop.
I often use a mobile phone to study
I enjoy learning with apps or digital media
I have no difficulty using computer-based learning media
I enjoy playing educational games
I am more enthusiastic about learning when there are games
I am interested if learning Arabic is made like a game
I like it when there are challenges or missions in learning
I want to learn Arabic vocabulary with interesting games
I am happy if there are points each time I answer a question correctly
I am happy if I get stars or prizes after finishing an exercise
I want there to be levels that must be completed one by one
I am happy if there is sound or animation when an answer is correct
I want to learn while playing so that I do not get bored
I want learning media that have colorful pictures
I want media that can immediately tell me whether my answer is right or wrong
I want media that help me memorize vocabulary more easily
I hope there will be Arabic learning media that are interesting and enjoyable""".split("\n")

book, resp, out = sys.argv[1:4]
c = pd.read_excel(book, sheet_name="codebook", dtype=str)
assert list(c.columns) == ["item", "Indonesian wording"] and len(c) == len(EN) == 30
head = pd.read_excel(book, sheet_name="data", nrows=0).columns
assert [q for q in head if q.startswith("Q")] == c["item"].tolist() == [f"Q{i}" for i in range(1, 31)]
d = pd.read_csv(resp)
assert set(d["item"]) == set(c["item"]) and set(d["resp"]) == {1, 2, 3, 4}
t = "ahsanuddin_2026_arabic_needs"
rows = [{"table": t, "section_id": t + "_1", "item": q, "instrument": "Learner needs questionnaire for gamified Arabic vocabulary media",
         "language": "Indonesian", "instructions": "", "section_prompt": "", "item_text": w.strip(), "correct_response": "",
         "option_text": "", "resp": r, "instructions_translated": "", "section_prompt_translated": "",
         "item_text_translated": e, "option_text_translated": ""}
        for q, w, e in zip(c["item"], c["Indonesian wording"], EN) for r in (1, 2, 3, 4)]
pd.DataFrame(rows).to_csv(out, index=False)
print(t, len(rows))
