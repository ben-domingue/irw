#!/usr/bin/env python3
# Source: https://doi.org/10.1371/journal.pone.0154240
# DOI: 10.1371/journal.pone.0154240
# Ojeda, B., Salazar, A., Dueñas, M., Torres, L. M., Mico, J. A., & Failde, I. (2016). Assessing the Construct Validity and Internal Reliability of the Screening Tool Test Your Memory in Patients with Chronic Pain. PLOS ONE, 11(4), e0154240. https://doi.org/10.1371/journal.pone.0154240
# Data: journal.pone.0154240.s001.xlsx
# License: CC BY 4.0 (stated in the article)
# Codebook: none
# 326 adults: 254 with chronic pain and 72 without. The patient number in the file repeats, so id is the row.
# The file holds the answers as Spanish text. The points of the TYM, the Mini-Mental test and the HADS were given by the script, and they add up to the totals in the file, but for five people on the TYM.
# SF-12 and MOS sleep answers are numbered in the order of the answer list (1 is always, excellent or yes). MOS2, hours of sleep, is left out.
# Item text: not shipped -- the TYM, the Mini-Mental test, the HADS, the SF-12 and the MOS sleep scale are published instruments with no grant found; the file has Spanish answer labels only.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import sys
import urllib.request

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "ojeda_2016_pain")
FILES = {
    'journal.pone.0154240.s001.xlsx': ('https://journals.plos.org/plosone/article/file?type=supplementary&id=10.1371/journal.pone.0154240.s001',
        '4bdfc5ab37212b693d68b10200578b188db6436d6d1ef1c19433513cfe82bd00'),
}


def raw(name):
    """Download once, check the sha256, return the local path."""
    url, sha = FILES[name]
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research data)"})
        with urllib.request.urlopen(req, timeout=300) as r:
            body = r.read()
        assert hashlib.sha256(body).hexdigest() == sha, name + " changed at the source"
        with open(path, "wb") as fh:
            fh.write(body)
    with open(path, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sha, name + " changed at the source"
    return path


def repeated(d, cols):
    """1 for a later row that repeats an earlier row's answers to all of `cols` (3 or more distinct values)."""
    x = d[cols].apply(pd.to_numeric, errors="coerce")
    return (x.duplicated() & (x.nunique(axis=1) >= 3) & (x.notna().sum(axis=1) >= 20)).astype(int)


def write(table, wide, items, allowed, covs, undo=(), top=None):
    """Melt `items` ({source column: item code}) and write one IRW table.

    `undo` lists item codes the deposit had reverse-coded; they are returned to the answer given (top - x).
    """
    items = items if isinstance(items, dict) else {c: c for c in items}
    x = wide[list(items) + covs].rename(columns=items).copy()
    x.insert(0, "id", wide["id"])
    long = x.melt(id_vars=["id"] + covs, value_vars=list(items.values()), var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    long = long.dropna(subset=["resp"])
    bad = ~long["resp"].isin(allowed)
    if bad.any():
        print(table, "dropped", int(bad.sum()), "cells outside", allowed)
    long = long[~bad]
    long["resp"] = long["resp"].astype(int)
    if undo:
        assert set(undo) <= set(long["item"])
        long["resp"] = long["resp"].where(~long["item"].isin(undo), top - long["resp"])
    long = long[["id", "item", "resp"] + covs].sort_values(["id", "item"] + (["wave"] if "wave" in covs else []))
    assert not long.duplicated(["id", "item"] + (["wave"] if "wave" in covs else [])).any()
    assert long["id"].nunique() >= 100 and long["item"].nunique() == len(items)
    fails = [c for c in run_qc(long, permitted_values=allowed) if c.status == "fail"]
    assert not fails, fails
    os.makedirs(OUT, exist_ok=True)
    long.to_csv(os.path.join(OUT, table + ".csv"), index=False)
    print(f"{table}: {long['id'].nunique()} ids, {long['item'].nunique()} items, {len(long)} rows")


def main():
    d = pd.read_excel(raw('journal.pone.0154240.s001.xlsx'))
    assert len(d) == 326
    d["id"] = range(1, 327)
    d["cov_group"] = d["Caso_Control"].map({"Casos": "chronic pain", "Controles": "no pain"})
    d["cov_pain_type"] = d["Tipo_Dolor"].map({"Neuropático": "neuropathic", "Musculoesquelético": "musculoskeletal", "Fibromialgia": "fibromyalgia"})
    d["cov_age"] = d["Edad"]
    d["cov_sex"] = d["Sexo"].map({"Mujer": "female", "Hombre": "male"})
    covs = ["cov_group", "cov_pain_type", "cov_age", "cov_sex"]


    def score(cols, *answers, start=0):
        """Number the answers in the order given; every answer has to be known."""
        table = {a.lower(): i for i, a in enumerate(answers, start)}
        for c in cols:
            x = d[c].astype("string").str.strip().str.lower()
            assert x.dropna().isin(list(table)).all(), (c, set(x.dropna()) - set(table))
            d[c] = x.map(table).astype(float)


    def n(prefix, a, b):
        return [f"{prefix}{i}" for i in range(a, b + 1)]


    # Test Your Memory
    score(["TYM_1.1"], "No Respuesta/Respuesta Incorrecta", "Solo Iniciales/Algun pequeño error/Falta nombre o apellido", "Nombre completo")
    score(n("TYM_1.", 2, 9) + ["TYM_3.2"] + n("TYM_4.", 1, 4), "Incorecto", "Correcto")
    score(["TYM_2"], "Dos o más fallos", "Fallo en una palabra", "Todo correcto")
    score(["TYM_3.1"], "no repuesta/respuesta incorrecta", "Solo nombre/solo apellido", "Nombre y apellido correcto")
    score(["TYM_5"], "Ninguno", "Uno correcto", "Dos correctos", "Tres correctos", "Cuatro correctos")
    score(["TYM_6.1", "TYM_6.2"], "no respuesta/respuesta incorrecta", "Respuesta poco específica/respuesta única", "Respuesta específica/respuesta múltiple")
    score(n("TYM_7.", 1, 5), "No", "Sí")
    score(["TYM_8.1"], "Incorrecto", "Círculos unidos sin formar letra", "Círculos unidos formando otra letra", "Círculos unidos formando la W")
    score(["TYM_8.2"], "Nada bien", "Una habilidad bien", "Dos habilidades bien", "Tres habilidades bien", "Cuatro habilidades bien")
    score(["TYM_9"], "No recuerda nada", "Recuerda 1 palabra", *[f"Recuerda {i} palabras" for i in range(2, 7)])
    score(["TYM_10"], "Considerable", "Moderada", "Menor", "Insignificante", "Ninguna", start=1)
    tym = n("TYM_1.", 1, 9) + ["TYM_2", "TYM_3.1", "TYM_3.2"] + n("TYM_4.", 1, 4) + ["TYM_5", "TYM_6.1", "TYM_6.2"] + n("TYM_7.", 1, 5) + ["TYM_8.1", "TYM_8.2", "TYM_9", "TYM_10"]
    full = d[tym].notna().all(axis=1)
    print("TYM total differs:", int((d.loc[full, tym].sum(axis=1) != d.loc[full, "TYM_total"].astype(float)).sum()))
    write("ojeda_2016_pain_tym", d, tym, list(range(0, 7)), covs)

    # Mini-Mental test, Spanish version
    ones = n("MEC_1.", 1, 10) + n("MEC_5.", 1, 5) + n("MEC_5.", 7, 9)
    score(ones, "Incorrecto", "Correcto")
    score(["MEC_3.1"], "Incorrecto", "1 resta bien", "2 restas bien", "3 restas bien", "4 restas bien", "Todo correcto")
    score(["MEC_4"], "0 palabras recordadas", "1 palabra recordada", "2 palabras recordadas", "3 palabras recordadas")
    score(["MEC_5.6"], "Coje el papel mano derecha", "Coje el papel mano derecha y lo dobla por la mitad", start=2)
    mec = n("MEC_1.", 1, 10) + ["MEC_3.1", "MEC_4"] + n("MEC_5.", 1, 9)
    check = d[[c for c in mec if c not in ("MEC_5.4", "MEC_5.5")]].sum(axis=1) + 3
    print("MMSE total differs:", int((check != d["MEC30_Total"].astype(float)).sum()))
    mec = [c for c in mec if d[c].nunique() > 1]  # everyone was right on the others
    write("ojeda_2016_pain_mmse", d, mec, list(range(0, 6)), covs)

    # Hospital Anxiety and Depression Scale
    score(["HAD_1"], "Nunca", "A veces", "Muchas veces", "Todos los días")
    score(["HAD_2"], "Como siempre", "No lo bastante", "Solo un poco", "Nada")
    score(["HAD_3"], "Nada", "Un poco, pero me preocupa", "Sí, pero no es muy fuerte", "Definitivamente, y es muy fuerte")
    score(["HAD_4"], "Al igual que lo hice siempre", "No tanto ahora", "Casi nunca", "Nunca")
    score(["HAD_5"], "Solo en ocasiones", "A veces aunque no muy a menudo", "Con bastante frecuencia", "La mayoría de las veces")
    score(["HAD_6"], "Casi siempre", "A veces", "No muy a menudo", "Nunca")
    score(["HAD_7"], "Siempre", "Por lo general", "No muy a menudo", "Nunca")
    score(["HAD_8"], "Nunca", "A veces", "Muy a menudo", "Por lo general en todo momento")
    score(["HAD_9"], "Nunca", "En ciertas ocasiones", "Con bastante frecuencia", "Muy a menudo")
    score(["HAD_10"], "Me preocupo al igual que siempre", "Podría tener un poco más de cuidado", "No me preocupo tanto como debiera", "Totalmente")
    score(["HAD_11"], "Nada", "No mucho", "Bastante", "Mucho")
    score(["HAD_12"], "Igual que siempre", "Menos de lo que acostumbraba", "Mucho menos de lo que acostumbraba", "Nada")
    score(["HAD_13"], "Nada", "No muy a menudo", "Bastante a menudo", "Muy frecuentemente")
    score(["HAD_14"], "A menudo", "A veces", "No muy a menudo", "Rara vez")
    for total, first in (("HADS_Ansi_Bruta", 1), ("HADS_Depre_Bruta", 2)):
        print(total, "differs:", int((d[n("HAD_", 1, 14)[first - 1::2]].sum(axis=1) != d[total].astype(float)).sum()))
    write("ojeda_2016_pain_hads", d, n("HAD_", 1, 14), list(range(0, 4)), covs)

    # SF-12
    score(["GH1"], "Excelente", "Muy buena", "Buena", "Regular", "Mala", start=1)
    score(["PF02", "PF04"], "SI, LIMITA MUCHO", "SI, LIMITA UN POCO", "NO, NO LIMITA NADA", start=1)
    score(["RP2", "RP3", "RE2", "RE3"], "SÍ", "NO", start=1)
    score(["BP2"], "Nada", "Un poco", "Regular", "Bastante", "Mucho", start=1)
    for c in ("MH3", "VT2", "MH4", "SF2"):
        d[c] = d[c].astype("string").str.lower().str.replace("sólo", "solo")
    score(["MH3", "VT2", "MH4"], "Siempre", "Casi siempre", "Muchas veces", "Algunas veces", "Solo alguna vez", "Nunca", start=1)
    score(["SF2"], "Siempre", "Casi siempre", "Algunas veces", "Solo alguna vez", "Nunca", start=1)
    write("ojeda_2016_pain_sf12", d, ["GH1", "PF02", "PF04", "RP2", "RP3", "RE2", "RE3", "BP2", "MH3", "VT2", "MH4", "SF2"], list(range(1, 7)), covs)

    # MOS sleep scale
    score(["MOS1"], "0-15 minutos", "16-30 minutos", "31-45 minutos", "46-60 minutos", "Más de 60 minutos", start=1)
    score(n("MOS", 3, 12), "Siempre", "La mayoría de los días", "Bastantes días", "Algunos días", "Pocos días", "Nunca", start=1)
    write("ojeda_2016_pain_mos_sleep", d, ["MOS1"] + n("MOS", 3, 12), list(range(1, 7)), covs)


if __name__ == "__main__":
    main()
