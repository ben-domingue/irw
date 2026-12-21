"""Add `resp_miss` to CIS (spain_*) tables: the missingness collection (2026-12-14).

    python3 spain_cis_resp_miss.py STUDY TABLE SOURCE SAV OUT_DIR

STUDY is the .do name in data/ (e.g. spain_2026_love), TABLE one of its tables,
SOURCE the microdata the .do reads (DA<study> fixed-width or <study>_num.csv), SAV
the study's <study>.sav, read only for its value labels.

CIS codes "don't know" (N.S.), "no answer" (N.C.) and "not applicable" (No procede)
per item, and each .do recodes them to missing with `replace V = . if inlist(V, ...)`
(or `V == k`) before reshaping. This reads those lines, labels each recoded code from
the study's own SPSS value labels, and writes the table with the recoded rows kept,
`resp` empty and `resp_miss` set (datastandard.md, "Recording why a response is
missing"): N.S. / No sabe -> dont_know, N.C. / No contesta -> no_answer, No procede ->
not_applicable (also abbreviated N.P.). A recoded code whose label is anything else stops the table: a code
that is an answer is never relabelled as missing here.

Rows that are blank in the source (no code at all) follow the .do: a block that ends
`drop if missing(resp)` drops them, as before; a block that keeps them keeps them,
with resp_miss = missing, since the source gives no reason.

Faithfulness check: dropping the rows this adds (resp empty and resp_miss set, where
the live table did not have them) and the resp_miss column gives the live table back
exactly. Run that comparison before uploading (the 2026-12-14 batch used
scratch cmp.R against irw_fetch()).

The .do files are not changed: there is no Stata on the build machine to test an edit,
and this script, like spain_cis_code3_2864.py, is the record of how the uploaded
tables were made. Ported from that script's source and master readers.
"""
import os
import re
import sys

import pandas as pd
import pyreadstat

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "..", "data")

VOCAB = [
    (r"^\s*\(?\s*N\.?\s*S\.?\s*\)?\s*$|no sabe|^ns$", "dont_know"),
    (r"^\s*\(?\s*N\.?\s*C\.?\s*\)?\s*$|no contesta|no responde|^nc$", "no_answer"),
    (r"^\s*\(?\s*N\.?\s*P\.?\s*\)?\s*$|no procede", "not_applicable"),
]


def label_reason(label):
    for pat, val in VOCAB:
        if re.search(pat, label.strip(), re.I):
            return val
    return None


def infix_spec(do):
    m = re.search(r"infix\s+(.*?)\s+using\s+\"", do, re.S)
    toks = m[1].replace("///", " ").split()
    spec, i = [], 0
    while i < len(toks):
        t = toks[i]
        if re.fullmatch(r"str\d+", t):
            i += 1
            t = toks[i]
        a, _, b = toks[i + 1].partition("-")
        spec.append((t.lower(), int(a) - 1, int(b or a)))
        i += 2
    return spec


def read_source(do, path):
    if path.endswith(".csv"):
        d = pd.read_csv(path, sep=";", dtype=str, encoding="utf-8-sig")
        d.columns = [c.split(":")[0].strip().strip('"').lower() for c in d.columns]
    else:
        spec = infix_spec(do)
        d = pd.read_fwf(path, colspecs=[(a, b) for _, a, b in spec],
                        names=[n for n, _, _ in spec], dtype=str, header=None)
    return d.apply(pd.to_numeric, errors="coerce")       # Stata: destring, force


def master(do, d):
    sex = re.search(r"rename (\w+) cov_sex", do, re.I)[1].lower()
    age = re.search(r"rename (\w+) cov_age", do, re.I)[1].lower()
    out = pd.DataFrame({"id": range(1, len(d) + 1)})
    if re.search(r"label values cov_sex", do):
        out["cov_sex"] = d[sex].map({1: "Hombre", 2: "Mujer"}).astype(object)
        out.loc[out.cov_sex.isna() & d[sex].notna(), "cov_sex"] = d[sex].astype("Int64").astype(str)
    else:
        out["cov_sex"] = d[sex].astype("Int64")
    age_na = [int(x) for m in re.finditer(r"replace cov_age = \. if (?:inlist\(cov_age, ([\d, ]+)\)|cov_age == (\d+))", do)
              for x in (m[1] or m[2]).split(",")]
    out["cov_age"] = d[age].where(~d[age].isin(age_na)).astype("Int64")
    return out


def block(do, table):
    m = re.search(r"((?:(?!export delimited).)*?)export delimited using \"" + re.escape(table) + r"\.csv\"",
                  do, re.S)
    body = m[1][m[1].rfind("**#"):] if "**#" in m[1] else m[1]
    items = re.search(r"local (?:survey_cols|question_cols) ([^\n]+)", body)[1].split()
    # expand `foreach var of varlist a b c { ... }` bodies that use `var'
    for fm in re.finditer(r"foreach var of varlist ([^{]+)\{(.*?)\}", body, re.S):
        exp = "".join(fm[2].replace("`var'", v) for v in fm[1].split())
        body = body.replace(fm[0], exp)
    codes = {}
    for v, a, b in re.findall(r"replace (\w+) = \. if (?:inlist\(\1, ([\d, ]+)\)|\1 == (\d+))", body):
        codes.setdefault(v.lower(), []).extend(int(x) for x in (a or b).split(","))
    pre = body.split("foreach var of local")[0]
    other = [l.strip() for l in pre.splitlines()
             if re.match(r"\s*(replace|recode|gen|egen|drop|mvdecode)\b", l)
             and not re.match(r"\s*replace (\w+) = \. if (inlist\(\1,|\1 ==)", l.strip())]
    if other:
        raise SystemExit(f"{table}: unhandled statements before the reshape: {other}")
    drops_missing = bool(re.search(r"drop if missing\(resp\)", body))
    return [i.lower() for i in items], codes, drops_missing


def main(study, table, source, sav, out_dir):
    do = open(os.path.join(DATA, study + ".do"), encoding="utf-8", errors="replace").read().replace("\r", "")
    d = read_source(do, source)
    _, meta = pyreadstat.read_sav(sav, metadataonly=True)
    labels = {k.lower(): v for k, v in meta.variable_value_labels.items()}
    items, codes, drops_missing = block(do, table)
    base = master(do, d)
    w = base.copy()
    reason = {}
    for v in items:
        w[v] = d[v]
        r = pd.Series(pd.NA, index=d.index, dtype="string")
        for c in codes.get(v, []):
            lab = labels.get(v, {}).get(float(c)) or labels.get(v, {}).get(c)
            val = label_reason(lab or "")
            if val is None:
                raise SystemExit(f"{table}: {v} code {c} is recoded to missing but labelled {lab!r}")
            r[d[v] == c] = val
            w.loc[d[v] == c, v] = pd.NA
        if not drops_missing:
            r[d[v].isna()] = "missing"
        reason[v] = r
    long = w.melt(id_vars=["id", "cov_sex", "cov_age"], value_vars=items, var_name="item", value_name="resp")
    long["resp_miss"] = pd.concat([reason[v] for v in items], ignore_index=True).values
    keep = long.resp.notna() | long.resp_miss.notna()
    long = long[keep]
    long["resp"] = long.resp.astype("Int64")
    long = long.sort_values(["id", "item"])[["id", "item", "resp", "resp_miss", "cov_sex", "cov_age"]]
    os.makedirs(out_dir, exist_ok=True)
    long.to_csv(os.path.join(out_dir, table + ".csv"), index=False, na_rep="")
    print(f"{table}: rows={len(long)} ids={long.id.nunique()} items={long.item.nunique()} "
          f"resp_miss={long.resp_miss.value_counts().to_dict()} drops_missing={drops_missing}")


if __name__ == "__main__":
    main(*sys.argv[1:6])
