#!/usr/bin/env python3
"""Mapping check for villarreal_2026_phq9 and villarreal_2026_gad7.

Codes PHQ9_Pk / GAD7_Pk are tied to the wording only by the form's numbering (paper_order). Routes, as in
verify_phq_gad_2026_11_08.py, with the same 1,182 respondents on both scales:
  - PHQ-9 item 9 (better off dead) should have the lowest PHQ-9 mean;
  - GAD-7 item 5 (restlessness) and PHQ-9 item 8 (psychomotor) should be each other's strongest cross-scale correlate.
That pins PHQ-9 items 8 and 9 and GAD-7 item 5; the others stay positional, so the best verdict is PARTIAL.
Downloads the deposit through data/villarreal_2026_phq9_gad7.py.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "data"))
import villarreal_2026_phq9_gad7 as src  # noqa: E402


def main():
    d = pd.read_excel(src.fetch(src.URL), sheet_name="Sheet1")
    p, g = d[[f"PHQ9_P{i}" for i in range(1, 10)]], d[[f"GAD7_P{i}" for i in range(1, 8)]]
    print("n", len(d))
    print("PHQ-9 means", p.mean().round(2).to_dict())
    a, b = g.corrwith(d["PHQ9_P8"]), p.corrwith(d["GAD7_P5"])
    print("GAD-7 items with PHQ9_P8", a.round(2).to_dict())
    print("PHQ-9 items with GAD7_P5", b.round(2).to_dict())
    pair = a.idxmax() == "GAD7_P5" and b.idxmax() == "PHQ9_P8"
    low = p.mean().idxmin() == "PHQ9_P9"
    print("villarreal_2026_phq9:", "PARTIAL" if pair and low else "FAIL")
    print("villarreal_2026_gad7:", "PARTIAL" if pair else "FAIL")
    print("VERDICT:", "PASS" if pair and low else "FAIL")


if __name__ == "__main__":
    main()
