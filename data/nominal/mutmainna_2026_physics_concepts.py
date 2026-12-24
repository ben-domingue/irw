#!/usr/bin/env python3
"""Six physics concept tests taken by Indonesian physics majors over one semester:
the option each student chose on every question.

Source: Mutmainna, Istiyono, E., & Haryanto (2026). Students' Multiple Choice Responses
for Learning Analytics in Physics Education Research (SMCR-LAPER) Dataset (Version 6)
[Data set]. Mendeley Data, doi:10.17632/j6x6n422sh.6, CC BY 4.0. irw#1593.

Tables (one per test; id is the same student in all of them)
- mutmainna_2026_fci_nom       Force Concept Inventory, 30 questions, given twice
- mutmainna_2026_mbt_nom       Mechanics Baseline Test, 16 of its 26 questions
- mutmainna_2026_fmce_nom      Force and Motion Conceptual Evaluation, 47 questions
- mutmainna_2026_emcs_nom      Energy and Momentum Conceptual Survey, 25 questions
- mutmainna_2026_rrmcs_nom     Rotational and Rolling Motion Conceptual Survey, 30
- mutmainna_2026_flipcoin_nom  Flight Physics Concept Inventory, 41 questions

Getting the file: Mendeley Data answers a script with a browser check, so download
version 6 by hand from https://data.mendeley.com/datasets/j6x6n422sh/6 and save the
workbook as ~/.cache/irw-nominal/mutmainna_2026/smcr_laper_v6.xlsx. Versions 4 and 5
have answers to MBT question 20 overwritten with C for 25 students; do not use them.

Mapping
- id = ID, "<university code>_ID<number>"; the code before the underscore says which
  students share a university
- item = the test's own question number, as in the column names (mbt_10,
  flipcoin_5.1). Gaps in the numbers are questions the deposit does not have.
- text = the letter of the option chosen
- resp = the letter's place in the alphabet (A = 1 ... H = 8, J = 10; the FMCE has no
  I). It is a code for the option, NOT a score, and its order means nothing. The
  authors keep the answer keys and the wording out of the deposit, for verified
  educators to get through PhysPort, so neither is here.
- wave (FCI only) = 1 before the teaching, 2 after it

Dropped: unanswered questions. Nearly all are whole tests a student did not take.
Not carried: the background columns (gender, ethnicity, province, home, parents'
education and so on), and the time taken, which is for a whole test. The seventh
instrument in the file, the CLASS attitude survey, is a 1-5 rating scale and not
nominal.
"""
import hashlib
import re
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

WORKBOOK = Path.home() / ".cache" / "irw-nominal" / "mutmainna_2026" / "smcr_laper_v6.xlsx"
SHA256 = "7c57445173a1aafd511b6f0415b487cba99fc8f31e580dd3b8a9f2a72c280b45"
CODE = {letter: n for n, letter in enumerate("ABCDEFGHIJ", 1) if letter != "I"}
# test: ({column prefix: wave}, questions, options)
TESTS = {
    "fci": ({"FCI1-": 1, "FCI2-": 2}, 30, "ABCDE"),
    "mbt": ({"MBT": None}, 16, "ABCDE"),
    "fmce": ({"FMCE": None}, 47, "ABCDEFGHJ"),
    "emcs": ({"EMCS": None}, 25, "ABCDE"),
    "rrmcs": ({"RRMCS": None}, 30, "ABCDE"),
    "flipcoin": ({"FliP-CoIn": None}, 41, "ABCDEFGH"),
}


def load():
    assert WORKBOOK.exists(), f"download version 6 by hand first (see above): {WORKBOOK}"
    assert hashlib.sha256(WORKBOOK.read_bytes()).hexdigest() == SHA256
    raw = pd.read_excel(WORKBOOK, sheet_name="Raw_data", dtype=object)
    assert len(raw) == 1081 and raw["ID"].is_unique
    # the fault in versions 4 and 5: question 20 all C for these students
    faulty = raw.loc[raw["ID"].isin([f"1_ID{n}" for n in range(19, 44)]), "MBT20"]
    assert len(faulty) == 25 and (faulty != "C").sum() == 20
    return raw


def build(raw, test):
    prefixes, n_items, options = TESTS[test]
    parts = []
    for prefix, wave in prefixes.items():
        columns = [c for c in raw.columns if re.fullmatch(re.escape(prefix) + r"[\d.]+", str(c))]
        assert len(columns) == n_items, (test, len(columns))
        for order, column in enumerate(columns):
            part = pd.DataFrame({"id": raw["ID"], "text": raw[column], "order": order})
            part["item"] = f"{test}_{column.removeprefix(prefix)}"
            if wave:
                part["wave"] = wave
            parts.append(part)
    out = pd.concat(parts).dropna(subset="text")
    assert set(out["text"]) == set(options)
    out["resp"] = out["text"].map(CODE).astype(int)
    waves = ["wave"] if "wave" in out else []
    out["student"] = out["id"].map({s: n for n, s in enumerate(raw["ID"])})
    out = out.sort_values(["student", *waves, "order"])
    return out[["id", "item", "resp", "text", *waves]].reset_index(drop=True)


def write(df, table, options, out_dir):
    """Validate the nominal table, then write it."""
    key = [c for c in ("id", "item", "wave") if c in df]
    assert not df.duplicated(key).any()
    pv = {i: {CODE[o] for o in options} for i in df["item"].unique()}
    fails = [(c.name, c.detail) for c in run_qc(df.drop(columns="text"), permitted_values=pv)
             if c.status == "fail"]
    assert not fails, fails
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{table}.csv"
    df.to_csv(out, index=False)
    rep = irw_validate.validate_file(str(out), profile="upload",
                                     context={"permitted_values": pv})
    for f in rep.findings:
        print(f"  [{f.severity}] {f.check}: {f.message[:220]}")
    assert rep.conforms and not rep.errors
    print(table, "rows", len(df), "ids", df["id"].nunique(), "items", df["item"].nunique(),
          "options", df["text"].nunique())


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    data = load()
    for name in TESTS:
        write(build(data, name), f"mutmainna_2026_{name}_nom", TESTS[name][2], target)
