"""irw#3743: drop the two count items from two chile_2023 social-welfare tables.

    python3 chile_2023_count_items_3743.py OUT_DIR

`chile_2023_social-welfare-survey_rr` carried `rr1` (number of close friends one
could ask for help, 0-130) and `chile_2023_social-welfare-survey_ss` carried `ss8`
(a count from 0 to 30) among items that are ratings or categories with 2 to 5
values. Ben ruled on #2329 that an item whose response is a count, hours or a money
amount is dropped from these tables, and confirmed it for these two on 2026-12-23.
The `_u` and `_yy` tables were checked and hold no such item.

No Stata on the build machine, so this does not rerun the .do file. It downloads
each PUBLISHED table (and its item-text table) as CSV and removes the one item's
rows at the text level, so every other cell is byte-for-byte what was live (IRW's
null is the literal string NA; a pandas round-trip would change it). The .do file
is edited to match.

Writes OUT_DIR/originals/ (the published files, kept as the record), OUT_DIR/resp/
and OUT_DIR/items/ (the two staging folders for `red_up`). Uploads nothing.
"""
import csv
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import irw_secrets
os.environ["REDIVIS_API_TOKEN"] = irw_secrets.load_write_token("chile_2023_count_items_3743")
import redivis

DROP = {"chile_2023_social-welfare-survey_rr": "rr1",
        "chile_2023_social-welfare-survey_ss": "ss8"}
RESP, TEXT = "item_response_warehouse_2", "irw_text_2"


def filter_csv(src, dest, item):
    """Copy src to dest without the rows whose `item` is `item`; return (kept, dropped, items left)."""
    kept = dropped = 0
    left = set()
    with src.open(newline="", encoding="utf-8") as fi, dest.open("w", newline="", encoding="utf-8") as fo:
        r = csv.reader(fi)
        w = csv.writer(fo, lineterminator="\n")
        head = next(r)
        k = head.index("item")
        w.writerow(head)
        for row in r:
            if row[k] == item:
                dropped += 1
            else:
                w.writerow(row)
                kept += 1
                left.add(row[k])
    return kept, dropped, left


def main(out):
    for sub in ("originals", "resp", "items"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    org = redivis.organization("datapages")
    for table, item in DROP.items():
        for ds, name, sub in ((RESP, table, "resp"), (TEXT, table + "__items", "items")):
            src = out / "originals" / f"{name}.csv"
            t = org.dataset(ds, version="current").table(name)
            live_n = t.get().properties["numRows"]
            if not src.exists():
                t.download(str(src), overwrite=True)
            dest = out / sub / f"{name}.csv"
            kept, dropped, left = filter_csv(src, dest, item)
            assert kept + dropped == live_n, (name, kept, dropped, live_n)
            assert dropped > 0, f"{name}: no {item} rows; the scope is wrong"
            assert kept > 0 and item not in left
            print(f"{name}: live {live_n} rows, dropped {dropped} ({item}), kept {kept}, {len(left)} items left")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
