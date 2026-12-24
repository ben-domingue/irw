#!/usr/bin/env python3
"""Passive protection of the Bialowieza Forest on both sides of the border, choice experiments in Poland and Belarus, from
Valasiuk, S., Czajkowski, M., Giergiczny, M., Zylicz, T., Veisten, K., Elbakidze, M., & Angelstam, P. (2017). Are bilateral conservation policies
for the Bialowieza forest unattainable? Analysis of stated preferences of Polish and Belarusian public. Journal of Forest Economics, 27, 70-79.
https://doi.org/10.1016/j.jfe.2017.03.001
Data: Zenodo doi:10.5281/zenodo.25338250, CC BY 4.0. Files read: data/data_PL.csv, data/data_BY.csv; meanings from data/codebook.md.
Usage: python3 valasiuk_2017.py <dir holding data_PL.csv and data_BY.csv> <output dir>      (needs pandas)

Interviews (CAPI), Belarus July-December 2015, Poland December 2015-February 2016. 16 tasks of 2, 3 or 4 alternatives; the first is the status quo,
shown with its own levels, so it is a profile; no opt-out. Alternatives that were not shown (Missing = 1) are left out. One table per country: the
currency differs (Poland PLN, Belarus US dollars), and the costs of the 100 Belarusian pilot respondents differ (cov_pilot).
LEVEL TEXT: English descriptions of the codebook; respondents saw Polish or Russian / Belarusian. The data also hold the share of the forest that the
extension leads to (P_PL, P_BY); it follows from the extension and is not a separate attribute.
Kept: everyone. The article leaves out protesters (753 and 763 respondents remain); cov_always_status_quo_reason has the answer it is based on.
id = the respondent's place in the file. In Poland number 944 has two blocks of rows that are identical in every variable (one interview recorded twice,
says the deposit): the second is left out, so 1,000 respondents. In Belarus number 754 belongs to two different respondents, 753 and 754 here.
The same two files are in Zenodo 25418721 and 25309739 (other articles on the same surveys).
Not kept: visits, attitudes, income, household.
"""
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402

p = Path(sys.argv[1])
for c, n, rows, cur in (("PL", 1001, 47856, "PLN"), ("BY", 1000, 47968, "USD")):
    x = pd.read_csv(p / f"data_{c}.csv"); assert len(x) == n * 64
    x["id"] = x.index // 64 + 1; assert (x.groupby("id").RESPID.nunique() == 1).all()
    if c == "PL":
        a, b = (x[x.id == i].drop(columns="id").reset_index(drop=True) for i in (944, 945))
        assert a.equals(b); x = x[x.id != 945]
    for v in ("SEX", "AGE", "EDU", "SETTL", "VER", "WSQ"): x[v] = x.groupby("id")[v].transform("first")
    x = x[x.S_PL.notna()]
    assert (x.groupby(["id", "CARDSTEP"]).CHOICE.sum() == 1).all() and (x.groupby("id").CARDSTEP.nunique() == 16).all()
    assert ((x.ALTIDX == 1) == (x[["S_PL", "S_BY", "BID"]].sum(axis=1) == 0)).all()
    km = lambda s: s.map({0: "no extension", 35: "35 km²", 70: "70 km²", 105: "105 km²"})
    d = pd.DataFrame({
        "id": x.id, "task": x.CARDSTEP.astype(int), "profile": x.ALTIDX.astype(int), "choice": x.CHOICE.astype(int),
        "attr_passive_protection_extension_poland": km(x.S_PL), "attr_passive_protection_extension_belarus": km(x.S_BY),
        "attr_yearly_tax_for_5_years": x.BID.astype(int).astype(str) + " " + cur, "trial_card": x.CARDIDX.astype(int),
        "cov_gender": x.SEX.map({1: "male", 2: "female"}), "cov_age": x.AGE.astype("Int64"),
        "cov_education": x.EDU.map({1: "primary", 2: "basic secondary", 3: "secondary", 4: "vocational", 5: "higher"}),
        "cov_place_size": x.SETTL.map({1: "countryside", 2: "town less than 25k", 3: "town 25-100k", 4: "big city over 100k"}),
        "cov_always_status_quo_reason": x.WSQ.map({1: "difficult", 2: "negative", 3: "indifferent", 4: "expensive", 5: "protest", 6: "other"}),
        "cov_pilot": (x.VER == 1).astype(int)}).sort_values(["id", "task", "profile"])
    t = f"valasiuk_2017_bialowieza_{c.lower()}"
    print(t, len(d))
    assert len(d) == rows and not d.filter(like="attr_").isna().any().any()
    rep = validate_conjoint_frame(d, label=t); assert rep.ok, rep
    d.to_csv(Path(sys.argv[2]) / f"{t}.csv", index=False)
