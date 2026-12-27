"""Item text for the 11 strategy tables of data/clark_2023_memory_imagery.py.

Run from automated_finding/ after that script: python3 -I itemtext_verification/make_itemtext_clark_2023_strategies.py
Wording read from the headings of Strategies.xlsx by the same function that names the items in the data script, so item and wording come from the same column.
A heading that ends in "(choose one):" or "visual imagery" belongs to the answers after it; it is put before each of them.
"""
import importlib.util
import os
import site
import sys

sys.path.append(site.getusersitepackages())
import pandas as pd  # noqa: E402

spec = importlib.util.spec_from_file_location("clark", "../data/clark_2023_memory_imagery.py")
clark = importlib.util.module_from_spec(spec)
os.environ.setdefault("DRYAD_TOKEN", "")
spec.loader.exec_module(clark)

for name, tests in clark.STRATEGY.items():
    table = f"clark_2023_strategy_{name}"
    have = set(pd.read_csv(f"irw_output/{table}.csv")["item"])
    rows = []
    for k, test in enumerate(tests, 1):
        for item, words in clark.strategies(test)[1].items():
            for v, label in ((0, "No"), (1, "Yes")):
                rows.append({"table": table, "section_id": f"{table}_{k}", "item": item, "instrument": "Strategy use questionnaire (Clark, Monk & Maguire 2020)", "language": "English", "instructions": None, "section_prompt": None,
                             "item_text": words, "correct_response": None, "option_text": label, "resp": v})
    out = pd.DataFrame(rows)
    assert set(out["item"]) == have, table
    dup = out[out["resp"] == 0].duplicated(["section_id", "item_text"]).sum()
    assert dup == 0, (table, dup)
    out.to_csv(f"itemtext_output/{table}__items.csv", index=False)
    print(table, len(have), "items", len(tests), "tests")
