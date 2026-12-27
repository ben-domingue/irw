#!/usr/bin/env python3
"""Order checks for the ORCETRASA item text, from the response tables (item code = question number and printed line).

Barriers: the questionnaire offers lines 6, 14, 15, 16 and 26 to current and former donors only.
Intention: lines 3 and 4 are for current and former donors only.
Emotions: lines 4 to 6 (relieved, convinced, calm; worry, regret, nervous) are of the other tone than lines 1 to 3.
Service quality: parking (line 5) has the lowest mean. Orientation: the yearly surveys of inactive donors and of non-donors (10, 11) are among the lowest three.
Each test fixes some lines, not every line, so a pass is PARTIAL.
Usage: verify_martinsantana_2024.py RESPDIR
"""
import sys

import pandas as pd

ok = []


def table(t):
    return pd.read_csv(f"{sys.argv[1]}/martinsantana_2024_{t}.csv", low_memory=False)


def check(name, got, want):
    print(name, "got", got, "expected", want)
    ok.append(got == want)


def line(s):
    return sorted(int(x.split("_")[1]) for x in s)


for t, want in (("barriers", [6, 14, 15, 16, 26]), ("intention", [3, 4]), ("motives", [])):
    d = table(t)
    check(t + ", lines never answered by people who never donated", line(set(d["item"]) - set(d.loc[d["cov_donor_status"] == "never donated", "item"])), want)
for t in ("emotions_donating", "emotions_not_donating"):
    r = table(t).pivot(index="id", columns="item", values="resp").corr()
    c = sorted(r.columns)
    check(t + ", lines with a lower mean correlation with lines 1-3 than with 4-6", line(i for i in c if r.loc[i, [j for j in c[:3] if j != i]].mean() < r.loc[i, [j for j in c[3:] if j != i]].mean()), [4, 5, 6])
m = table("service_quality").groupby("item")["resp"].mean()
check("service_quality, lowest mean", line([m.idxmin()]), [5])
m = table("staff_orientation").groupby("item")["resp"].mean().nsmallest(3)
print(m.round(2).to_dict())
check("staff_orientation, lines 10 and 11 among the lowest three", {10, 11} <= set(line(m.index)), True)
print("VERDICT:", "PASS" if all(ok) else "FAIL")
