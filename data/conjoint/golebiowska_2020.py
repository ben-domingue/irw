#!/usr/bin/env python3
"""Electricity contracts with demand-side management, choice experiment in Poland, from
Golebiowska, B., Bartczak, A., & Czajkowski, M. (2020). Energy demand management and social norms. Energies, 13(15), 3779.
https://doi.org/10.3390/en13153779
Data: Zenodo doi:10.5281/zenodo.25139013, CC BY 4.0. File read: Baza_20190404.mat; wording questionnaire/questionnaire_PL.docx.
Usage: python3 golebiowska_2020.py <dir holding Baza_20190404.mat> <output dir>      (needs numpy, pandas, scipy)

Online survey, 2019, 1,000 respondents, 6 tasks x 3 alternatives; the third is the current contract, shown with its own levels, so it is a profile; no
opt-out. The last 6 rows of the file are empty and are left out, as in the authors' script.
LEVEL TEXT: Polish, from the example task in the questionnaire. In two attributes the data have two spellings of one level, put together here: "17:00-20:00 oraz
6:00-9:00" = "6:00-9:00 oraz 17:00-20:00", and "bez zmian" = "Brak zmian". (The authors' script codes only the second spelling of the first pair.)
Two attributes are MATLAB categorical variables, which scipy does not read; they are decoded from the object part of the file (the row-by-row copy
and the one-row-per-task copy of each attribute agree).
task = number of the choice set in its block; the sets were shown in random order. trial_sequence_code = the file's ch<task>_seq (1-6), which records that
order, but not whether it is the place of the set or the set at that place.
cov_source_code: the file's Source, not explained in the deposit. The 52 respondents with 1 saw another set of 24 choice sets (probably a pilot).
Not kept: income, electricity use, attitudes, region.
"""
import struct, sys, zlib
from io import BytesIO
from pathlib import Path
import numpy as np, pandas as pd
from scipy.io import loadmat
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402



def categoricals(p):
    """names and codes of the categorical variables in a MATLAB v5 file, in the order of the variable names"""
    raw = Path(p).read_bytes(); o = struct.unpack("<Q", raw[116:124])[0]; t, n = struct.unpack("<II", raw[o:o + 8]); el = raw[o + 8:o + 8 + n]
    el = zlib.decompress(el) if t == 15 else el
    s = el[el.find(b"\x00\x01IM"):]; b = b"MATLAB 5.0 MAT-file".ljust(124, b" ") + s[:4] + s[8:]
    c = loadmat(BytesIO(b[:136 + struct.unpack("<I", b[132:136])[0]]))["__function_workspace__"]["MCOS"][0, 0][0][2].ravel()
    return [[c[i][k, 0][0] if k >= 0 else None for k in c[i + 1].ravel().astype(int) - 1] for i in range(2, 24, 2)]


p = Path(sys.argv[1]) / "Baza_20190404.mat"; m = loadmat(p); obj = sorted((k for k, a in m.items() if k[0] != "_" and a.dtype.kind not in "fiu"), key=str)
assert len(obj) == 0 or len(obj) == 11, obj
names = ["P28_6i", "P30_8i", "Plec", "alt1info", "alt1redu", "alt2info", "alt2redu", "alt3info", "alt3redu", "info1", "redu"]
x = pd.DataFrame({k: a.ravel() for k, a in m.items() if k[0] != "_" and a.dtype.kind in "fiu" and a.shape == (18006, 1)} | dict(zip(names, categoricals(p)))).iloc[:18000]
for k in ("info", "redu"):   # the long copy equals the wide copy
    w = np.select([x.numberalt == 1, x.numberalt == 2], [x[f"alt1{k}"], x[f"alt2{k}"]], x[f"alt3{k}"]); same = (x["info1" if k == "info" else k] == w)
    assert same.all() or k == "redu" and set(x[~same].redu) <= {"bez zmian", "brak zmian"}, (k, (~same).sum())
g = x.groupby(["Id", "choiceset"]); assert x.Id.nunique() == 1000 and (g.size() == 3).all() and (g.choice.sum() == 1).all() and (x[x.choice == 1].Ch == x[x.choice == 1].numberalt).all()
c = x.choiceset.astype(int).values; seq = x[[f"ch{k}_seq" for k in range(1, 7)]].astype(int).values[np.arange(len(x)), c - 1]
d = pd.DataFrame({
    "id": x.Id.astype(int), "task": c, "profile": x.numberalt.astype(int), "choice": x.choice.astype(int),
    "attr_wylaczenie_dostaw": x.bout.astype(int).astype(str),
    "attr_redukcja_zuzycia_w_dni_powszednie": x.redu.replace({"17:00-20:00 oraz 6:00-9:00": "6:00-9:00 oraz 17:00-20:00", "bez zmian": "Brak zmian", "brak zmian": "Brak zmian"}),
    "attr_udostepnienie_informacji_o_zuzyciu": x.info1.map({"zgoda": "Zgoda", "brak zgody": "Brak zgody"}),
    "attr_rekompensata": x["comp"].astype(int).astype(str) + " PLN/miesiąc", "trial_sequence_code": seq,
    "cov_gender": x.Plec.map({"F": "female", "M": "male"}), "cov_age": x.Wiek.astype(int), "cov_education_code": x.Wyksztalcenie.astype(int),
    "cov_design_block": x.block.astype(int), "cov_source_code": x.Source.astype(int)}).sort_values(["id", "task", "profile"])
print(d.attr_redukcja_zuzycia_w_dni_powszednie.value_counts().to_dict())
assert len(d) == 18000 and not d.filter(like="attr_").isna().any().any()
rep = validate_conjoint_frame(d, label="golebiowska_2020_electricity_contracts"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "golebiowska_2020_electricity_contracts.csv", index=False)
