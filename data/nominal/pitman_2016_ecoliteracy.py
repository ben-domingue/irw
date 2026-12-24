#!/usr/bin/env python3
"""pitman_2016_ecoliteracy_nom: which answer 1,183 Australian adults chose on a
30-item ecological literacy test.

Source: Pitman, S. D., & Daniels, C. B. (2016). Quantifying Ecological Literacy
in an Adult Western Community: The Development and Application of a New
Assessment Tool and Community Standard. PLoS ONE 11(3), e0150648,
doi:10.1371/journal.pone.0150648. S1 Appendix (the questions, options and credit
of every option) and S1 Master Data (the Survey Monkey export plus the authors'
score sheet). CC BY 4.0 (the article and its supporting information).

Each question has five options, and every option has its own credit: 4 for the
best answer, 2 for each partly right one, 0, and -2 for the worst. So which
option was chosen is the response, and the credit is its score.

Mapping
- id    = row number of the respondent in the export (its RespondentID is a
          Survey Monkey id and is not carried)
- item  = Q1..Q30, the numbers of the S1 Appendix
- text  = the wording of the option chosen, from the S1 Appendix. The export
          stores the option's position (1-5), in the appendix's order. Q30 shows
          five photographs that are not reproduced; its text is picture_1..5.
- resp  = the credit the authors gave the option (-2, 0, 2, 4)

How the key was checked. The authors' score sheet is in another row order and
holds a 0 for every unanswered question. Scoring the export with the appendix
gives their count of -2s, 2s and 4s on every item but one: Q2 "shade the soil"
is printed with credit 0 but scored 2 (48 people). Their scoring is used. The
credits for Q30 are not printed; the option counts identify them uniquely
(13 / 905 / 31 answers scored -2 / 4 / 2). With those two points settled the two
sheets hold the same 1,390 rows of 30 scores, whatever the order: build() asserts it.

Dropped: 207 people who opened the survey and answered none of the 30 questions;
unanswered questions; postcode and all background questions (the export stores
their option positions and no source gives the labels, so sex, age group and
education cannot be decoded).
"""
import hashlib
import html
import re
import sys
import urllib.request
import zipfile
from collections import Counter
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

TABLE = "pitman_2016_ecoliteracy_nom"
CACHE = Path.home() / ".cache" / "irw-nominal" / "pitman_2016"
PLOS = ("https://journals.plos.org/plosone/article/file?type=supplementary"
        "&id=10.1371/journal.pone.0150648.s00")
SOURCES = {
    "s001.docx": (PLOS + "1",
                  "712500592f9f543c1b4596eed996d7f227a813bc668aa81ceaded45ccaa0538b"),
    "s002.xls": (PLOS + "2",
                 "99d8e247102c5c5578dc0f43e9d7f78a835e5bff0fd6a77b8f6facf1bcbd8420"),
}
KEY = ["id", "item"]
EXPECTED = set()
PERMITTED = {-2, 0, 2, 4}


def fetch(name):
    """The deposited file, from the cache or the source, pinned by sha256."""
    url, sha = SOURCES[name]
    path = CACHE / name.replace(" ", "_")
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(url, headers={"User-Agent": "dataset-build/1.0"})
        path.write_bytes(urllib.request.urlopen(req, timeout=300).read())
    assert hashlib.sha256(path.read_bytes()).hexdigest() == sha, name
    return path



def options():
    """{question: [(wording, credit), ...]} in the appendix's order."""
    xml = zipfile.ZipFile(fetch("s001.docx")).read("word/document.xml").decode("utf-8")
    out, q = {}, None
    for par in re.split("</w:p>", xml):
        line = html.unescape(re.sub("<[^>]+>", "", par)).strip()
        head = re.match(r"Q(\d+)\.", line)
        opt = re.match(r"\u2022\s*(.*?)\s*\((-?\d)\)$", line)
        if head:
            q = int(head.group(1))
            out[q] = []
        elif q and opt:
            out[q].append((opt.group(1).rstrip("."), int(opt.group(2))))
    assert sorted(out) == list(range(1, 31))
    assert all(len(out[i]) == 5 for i in range(1, 30)) and out[30] == []
    assert out[2][0] == ("shade the soil", 0)
    out[2][0] = ("shade the soil", 2)
    out[30] = [(f"picture_{k}", c) for k, c in zip(range(1, 6), (0, -2, 4, 2, 0))]
    return out


def build():
    opts = options()
    raw = pd.read_excel(fetch("s002.xls"), sheet_name=None, header=None)
    data = raw["data"].iloc[2:].reset_index(drop=True)
    assert len(data) == 1390
    items = data[list(range(10, 40))].apply(pd.to_numeric)
    items.columns = range(1, 31)
    credit = pd.DataFrame({q: items[q].map({k + 1: c for k, (_, c) in enumerate(opts[q])})
                           for q in items})
    ## same rows as the authors' score sheet, order aside
    sheet = raw["Eco Quiz calculations"].iloc[2:, :30].apply(pd.to_numeric)
    ours = Counter(map(tuple, credit.fillna(0).astype(int).to_numpy()))
    theirs = Counter(map(tuple, sheet.fillna(0).astype(int).to_numpy()))
    blank = (0,) * 30
    ours.pop(blank)
    theirs.pop(blank)
    assert ours == theirs, (sum((ours - theirs).values()), sum((theirs - ours).values()))

    items.insert(0, "id", range(1, len(items) + 1))
    df = items.melt("id", var_name="q", value_name="pos").dropna()
    df["pos"] = df["pos"].astype(int)
    assert df["pos"].between(1, 5).all()
    df["resp"] = [opts[q][p - 1][1] for q, p in zip(df["q"], df["pos"])]
    df["text"] = [opts[q][p - 1][0] for q, p in zip(df["q"], df["pos"])]
    df = df.sort_values(["id", "q"])
    df["item"] = "Q" + df["q"].astype(str)
    assert df["id"].nunique() == 1183
    return df[["id", "item", "resp", "text"]].reset_index(drop=True)


def write(df, out_dir, permitted):
    """Validate the nominal table, then write it."""
    assert df["text"].notna().all() and (df["text"].str.strip() != "").all()
    assert not df.duplicated(KEY).any()
    pv = {i: permitted for i in df["item"].unique()}
    fails = [(c.name, c.detail) for c in run_qc(df.drop(columns="text"), permitted_values=pv)
             if c.status == "fail" and c.name not in EXPECTED]
    assert not fails, fails
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{TABLE}.csv"
    df.to_csv(out, index=False)
    rep = irw_validate.validate_file(str(out), profile="upload",
                                     context={"permitted_values": pv})
    for f in rep.findings:
        print(f"  [{f.severity}] {f.check}: {f.message[:220]}")
    assert rep.conforms and not rep.errors
    print(TABLE, "rows", len(df), "ids", df["id"].nunique(), "items", df["item"].nunique(),
          "categories", df["text"].nunique(), "mean resp", round(df["resp"].mean(), 4))


if __name__ == "__main__":
    write(build(), Path(sys.argv[1]) if len(sys.argv) > 1 else Path("."), PERMITTED)
