"""Dairy cows displacing one another at the feeder, 2020-2021.

Source: Sheng, K. et al. (2023), Borealis doi:10.5683/SP3/HT9EHX, CC BY 4.0 (Dataverse API, checked
2026-12-24), file competition_dominance_analysis.zip, member
competition_dominance_analysis/cache/master_feed_replacement_all.RData (194,631 rows, the number
in the deposit's README). Paper: Sheng, Foris, Krahn, Weary & von Keyserlingk (2024), Journal of
Dairy Science 107, 7286-7298, doi:10.3168/jds.2023-24587.

A herd kept at 48 cows at the University of British Columbia, some exchanged for others over ten
months, 159 cows in all. Electronic feed bins log every visit. A replacement is one cow leaving a
bin and another entering it within 26 seconds. These are inferred from the logs, not seen by an
observer, and the depositors' rule stands as it is.

agent_a = the cow that took the bin (Actor_cow), agent_b = the cow that left it (Reactor_cow), so
winner is always "agent_a", as in the family's other animal tables. Agents are the source's cow
numbers. date = the time of the replacement, Unix seconds; the R file holds true UTC instants
(feed delivery peaks at 13:00 UTC, 6 am at the barn). barn_date = the source's local date, bin = the
feed bin, interval = seconds between the two visits. No scores. Overlap: none of the family's other
animal tables is of cattle.

Usage: python3 sheng_2024_cow_replacements.py <dir holding master_feed_replacement_all.RData> <output dir>
(needs pyreadr)
"""
import csv
import sys
from pathlib import Path

import pandas as pd
import pyreadr


def main(raw, out):
    k = "master_feed_replacement_all"
    x = pyreadr.read_r(str(Path(raw) / f"{k}.RData"))[k]
    assert len(x) == 194631 and x.notna().all().all() and not x.duplicated().any()
    x = x.assign(t=(x.Time - pd.Timestamp(0)) // pd.Timedelta(seconds=1))
    x = x.sort_values(["t", "Bin"], kind="stable")
    ##the family has no validator (irw_validate checks item/resp tables); structure asserted here
    assert (x.Actor_cow != x.Reactor_cow).all() and x.Bout_interval.between(0, 26).all()
    cows = set(x.Actor_cow) | set(x.Reactor_cow)
    with open(Path(out) / "sheng_2024_cow_replacements.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["agent_a", "agent_b", "winner", "date", "barn_date", "bin", "interval"])
        w.writerows([a, r, "agent_a", t, d, int(b), int(i)] for a, r, t, d, b, i in zip(
            x.Actor_cow, x.Reactor_cow, x.t, x.date, x.Bin, x.Bout_interval))
    print(f"{len(x)} replacements, {len(cows)} cows, {x.Time.min()} to {x.Time.max()}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
