#!/usr/bin/env python3
"""<core>_nom: nominal companions of the national-exams tables (irw#3498) whose
core table records the option each person marked (resp_raw).

Core tables and their scripts (data/national_exams_3498/):
  chile_<year>_inicia_<test>          chile_inicia.py              (15 tables; Biología, Física and Química 2012 are under the floor and were never written)
  lithuania_<year>_nssa_g04_<subj>    lithuania_nssa.py            (8 of 21 tables)
  canada_eqao_*                       eqao_pj.py, eqao_g9.py, eqao_osslt.py (9 tables)
  cabrerapommiez_2023_lecdis          cabrerapommiez_2023_lecdis.py
  berry_2020_cce_{hindi,math}         berry_2020_cce.py
  stuka_2016_medical                  stuka_2016_medical.py
  ma_2026_aical_math_g{4,5,6}         ma_2026_aical.py
  dimaro_2024_angola_{portuguese,math} dimaro_2024_angola.py
  rossiter_2025_wassce_{english,math} rossiter_2025_wassce.py
  thai_2022_rise_vn_{literature,math} thai_2022_rise_vn.py (round 1 has no option, so
                                      its items drop out as not multiple choice)
  enamed_2025                         enamed_2025.py
  sme_{2017,2018}_psp_*, sme_2013_provinha_* sme_sao_paulo.py
  sedu_*                              sedu_espirito_santo.py
  inep_2025_pnd_*                     inep_2025_pnd.py
  invalsi_2013_g*                     invalsi_italia.py
  inep_<year>_enade_{fg,cg<CO_GRUPO>} inep_enade.py               (138 tables, written edition by
                                      edition, so each wave is checked on its own)
Source, licence and every coding decision are in the core script's header; the
licence of each nominal table is the core table's.

Built as the nominal standard describes (datastandard.md, "The raw response
(`resp_raw`) and the nominal family"): the core table's resp_raw becomes `text`,
resp stays the core score, and every other column is carried as it is. Two
differences from a plain rename, both because these tests mix multiple-choice and
open questions in one table:

1. Only multiple-choice items are kept. An item is multiple choice when its
   resp_raw records the keyed option, i.e. some row has resp_raw set and resp = 1.
   Open questions carry resp_raw only as a not-answered code (Lithuania 99,
   Chile 2011 9 and 8), always scored 0, so they never pass; a multiple-choice
   item that nobody answered correctly would also fail, and the script prints
   every dropped item so that would show. Tables with no option at all
   (Lithuania grade 8 and 2016 grade 6, every writing table; Uruguay Aristas)
   get no companion.
2. Chile 2010 leaves resp_raw empty for an omitted or invalid mark (scored 0);
   in the nominal table that is the category "omitted_or_invalid", so an omission
   stays a recorded choice, as ENEM keeps "." (data/nominal/enem.R). Likewise
   stuka_2016_medical leaves resp_raw empty for an omitted item (scored 0), which
   becomes "omitted", and so do the ma_2026_aical tables, whose blank (scored 0) does
   not separate omitted from not reached. Every other
   table must have resp_raw on every row of a kept item; the script asserts it.
3. The INVALSI tables (Italy) leave resp_raw empty on 2,858 multiple-choice cells
   of 2014 whose option is missing from INVALSI's recoded matrix while the 0/1
   matrix scores them (1,727 as correct). No option was recorded, so those rows
   are left out of the companion rather than given a category.

Codes for blank and multiple marks are kept as the core table spells them (see
each core header), never mapped to missing.

Reads the core CSVs the core scripts wrote, from a directory given as the first
argument (how the first build was made, 2026-11-29), or else the published core
tables via irw.fetch.

Usage: python3 national_exams_3498.py [core_csv_dir or -] [out_dir] [table_prefix,...]
"""
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

CHILE = (["chile_2010_inicia_" + t for t in ("pcdgeneralista", "pcdlenguaje", "pcdmatematica", "pcdp")]
         + ["chile_2011_inicia_" + t for t in ("pcdbasica", "pcdp", "pcpbasica")]
         + ["chile_2012_inicia_" + t for t in ("pcdbasica", "pcdhistoria",
                                                "pcdlenguaje", "pcdmatematica", "pcdparvulos",
                                                "pcpbasica", "pcpmedia", "pcpparvulos")])
LITHUANIA = (["lithuania_2012_nssa_g04_" + s for s in ("mat", "sk")]
             + ["lithuania_2014_nssa_g04_" + s for s in ("mat", "pp", "sk")]
             + ["lithuania_2015_nssa_g04_" + s for s in ("mat", "pp", "sk")])
EQAO = (["canada_eqao_g%s_%s" % (g, s) for g in ("03", "06") for s in ("read", "write", "math")]
        + ["canada_eqao_g09_math_academic", "canada_eqao_g09_math_applied", "canada_eqao_g10_osslt"])
AICAL = ["ma_2026_aical_math_g%d" % g for g in (4, 5, 6)]
PND = ["inep_2025_pnd_%s" % c for c in (
    "fg", "cg1402", "cg1502", "cg1602", "cg2001", "cg2402", "cg2501", "cg3002", "cg3202",
    "cg3502", "cg4005", "cg4301", "cg5402", "cg6407", "cg702", "cg904", "cg905", "cg906")]
## ENADE: the fg table and the 137 field tables (fields under 100 persons were never written)
ENADE = ["inep_2004_enade_fg"] + ["inep_%d_enade_cg%s" % (y, c) for y, c in (
    (2006, "1"), (2015, "100"), (2015, "101"), (2015, "102"), (2015, "103"), (2015, "104"),
    (2015, "105"), (2015, "106"), (2004, "12"), (2006, "13"), (2005, "14"), (2011, "1401"),
    (2011, "1402"), (2005, "15"), (2011, "1501"), (2011, "1502"), (2011, "1503"), (2005, "16"),
    (2011, "1601"), (2011, "1602"), (2004, "17"), (2006, "18"), (2004, "19"), (2006, "2"),
    (2005, "20"), (2011, "2001"), (2005, "21"), (2006, "22"), (2004, "23"), (2005, "24"),
    (2011, "2401"), (2011, "2402"), (2011, "2501"), (2006, "26"), (2004, "27"), (2004, "28"),
    (2006, "29"), (2005, "30"), (2011, "3001"), (2011, "3002"), (2005, "32"), (2011, "3201"),
    (2011, "3202"), (2004, "35"), (2011, "3501"), (2014, "3502"), (2004, "36"), (2004, "38"),
    (2006, "39"), (2005, "40"), (2017, "4003"), (2011, "4004"), (2011, "4005"), (2011, "4006"),
    (2011, "4007"), (2006, "43"), (2011, "4301"), (2004, "5"), (2004, "51"), (2004, "52"),
    (2005, "54"), (2011, "5401"), (2011, "5402"), (2006, "55"), (2005, "57"), (2011, "5710"),
    (2005, "58"), (2014, "5806"), (2014, "5809"), (2014, "5814"), (2005, "59"), (2011, "5901"),
    (2011, "5902"), (2004, "6"), (2005, "60"), (2017, "6002"), (2011, "6008"), (2011, "6009"),
    (2005, "61"), (2005, "62"), (2011, "6208"), (2011, "6209"), (2011, "6214"), (2005, "63"),
    (2011, "6306"), (2011, "6307"), (2011, "6310"), (2005, "64"), (2011, "6405"), (2017, "6407"),
    (2017, "6409"), (2019, "6410"), (2023, "6411"), (2006, "65"), (2006, "66"), (2006, "67"),
    (2006, "68"), (2007, "69"), (2005, "7"), (2007, "70"), (2011, "701"), (2011, "702"),
    (2008, "71"), (2008, "72"), (2008, "73"), (2008, "74"), (2008, "75"), (2008, "76"),
    (2008, "77"), (2008, "78"), (2008, "79"), (2006, "8"), (2008, "80"), (2012, "803"),
    (2012, "804"), (2009, "81"), (2009, "82"), (2009, "83"), (2009, "84"), (2009, "85"),
    (2009, "86"), (2009, "87"), (2009, "88"), (2009, "89"), (2005, "9"), (2010, "90"),
    (2011, "901"), (2011, "902"), (2014, "903"), (2014, "904"), (2014, "905"), (2014, "906"),
    (2010, "91"), (2010, "92"), (2012, "93"), (2012, "94"), (2016, "95"),)]
ESPIRITO_SANTO = [
    "sedu_2023_esdiag_g03_lp",
    "sedu_2023_esdiag_g03_mt",
    "sedu_2023_esdiag_g04_lp",
    "sedu_2023_esdiag_g04_mt",
    "sedu_2023_esdiag_g05_lp",
    "sedu_2023_esdiag_g05_mt",
    "sedu_2023_esdiag_g06_cn",
    "sedu_2023_esdiag_g06_geo",
    "sedu_2023_esdiag_g06_his",
    "sedu_2023_esdiag_g06_lp",
    "sedu_2023_esdiag_g06_mt",
    "sedu_2023_esdiag_g07_cn",
    "sedu_2023_esdiag_g07_geo",
    "sedu_2023_esdiag_g07_his",
    "sedu_2023_esdiag_g07_lp",
    "sedu_2023_esdiag_g07_mt",
    "sedu_2023_esdiag_g08_cn",
    "sedu_2023_esdiag_g08_geo",
    "sedu_2023_esdiag_g08_his",
    "sedu_2023_esdiag_g08_lp",
    "sedu_2023_esdiag_g08_mt",
    "sedu_2023_esdiag_g09_cn",
    "sedu_2023_esdiag_g09_geo",
    "sedu_2023_esdiag_g09_his",
    "sedu_2023_esdiag_g09_lp",
    "sedu_2023_esdiag_g09_mt",
    "sedu_2023_esdiag_g10_bio",
    "sedu_2023_esdiag_g10_fis",
    "sedu_2023_esdiag_g10_geo",
    "sedu_2023_esdiag_g10_his",
    "sedu_2023_esdiag_g10_lp",
    "sedu_2023_esdiag_g10_mt",
    "sedu_2023_esdiag_g10_qui",
    "sedu_2023_esdiag_g11_bio",
    "sedu_2023_esdiag_g11_fis",
    "sedu_2023_esdiag_g11_geo",
    "sedu_2023_esdiag_g11_his",
    "sedu_2023_esdiag_g11_lp",
    "sedu_2023_esdiag_g11_mt",
    "sedu_2023_esdiag_g11_qui",
    "sedu_2023_esdiag_g12_bio",
    "sedu_2023_esdiag_g12_fis",
    "sedu_2023_esdiag_g12_geo",
    "sedu_2023_esdiag_g12_his",
    "sedu_2023_esdiag_g12_lp",
    "sedu_2023_esdiag_g12_mt",
    "sedu_2023_esdiag_g12_qui",
    "sedu_2025_paebes_g05_lp",
    "sedu_2025_paebes_g05_mt",
    "sedu_2025_paebes_g09_cn",
    "sedu_2025_paebes_g09_lp",
    "sedu_2025_paebes_g09_mt",
    "sedu_2025_paebes_g12_bio",
    "sedu_2025_paebes_g12_fis",
    "sedu_2025_paebes_g12_lp",
    "sedu_2025_paebes_g12_mt",
    "sedu_2025_paebes_g12_qui",
    "sedu_2025_paebesalfa_g02_lp",
    "sedu_2025_paebesalfa_g02_mt",
]
SAO_PAULO = (["sme_2018_psp_g02_%s" % s for s in ("portuguese", "math")]
             + ["sme_2017_psp_g%02d_%s" % (g, s) for g in range(3, 10)
                for s in ("portuguese", "math", "science")]
             + ["sme_2013_provinha_g02_%s" % s for s in ("portuguese", "math")])
ITALIA = ["invalsi_2013_g%s_%s" % (g, s) for g in ("02", "05", "08", "10")
          for s in ("italian", "math")]
OTHER = ["cabrerapommiez_2023_lecdis", "berry_2020_cce_hindi", "berry_2020_cce_math",
         "stuka_2016_medical"] + AICAL + [
         "dimaro_2024_angola_portuguese", "dimaro_2024_angola_math",
         "rossiter_2025_wassce_english", "rossiter_2025_wassce_math",
         "thai_2022_rise_vn_literature", "thai_2022_rise_vn_math",
         "enamed_2025"] + SAO_PAULO + ESPIRITO_SANTO + PND + ITALIA + ENADE
CORE = CHILE + LITHUANIA + EQAO + OTHER

## tables whose core resp_raw is empty for a documented reason, and the category it becomes
EMPTY_MEANS = {t: "omitted_or_invalid" for t in CHILE if t.startswith("chile_2010_")}
EMPTY_MEANS["stuka_2016_medical"] = "omitted"
EMPTY_MEANS.update({t: "omitted" for t in AICAL})
## tables whose empty resp_raw means no option was recorded: those rows are left out
EMPTY_DROPPED = set(ITALIA)


CHUNK = 2_000_000


def read_core(name, core_dir, usecols=None):
    """The core table as text, so every value is written back exactly as the core CSV
    has it, in chunks: the EQAO tables run to 6 GB."""
    if core_dir is not None:
        yield from pd.read_csv(core_dir / f"{name}.csv", dtype=str, keep_default_na=False,
                               usecols=usecols, chunksize=CHUNK)
        return
    import irw
    df = pd.DataFrame(irw.fetch(name)).astype(str).replace({"nan": "", "<NA>": "", "None": ""})
    yield df if usecols is None else df[usecols]


def parts(name, core_dir):
    """The core table one wave at a time when its waves are written in order (the EQAO
    scripts write year by year), else whole. Rows keep the core order either way."""
    buf, last, by_wave = [], None, True
    for chunk in read_core(name, core_dir):
        if not by_wave or "wave" not in chunk.columns:
            buf.append(chunk)
            continue
        w = chunk["wave"].astype(int).to_numpy()
        if (w[1:] < w[:-1]).any() or (last is not None and w[0] < last):
            by_wave = False  ## interleaved waves (berry): keep the table whole
            buf.append(chunk)
            continue
        cuts = [0] + [i for i in range(1, len(w)) if w[i] != w[i - 1]] + [len(w)]
        for a, b in zip(cuts[:-1], cuts[1:]):
            if last is not None and w[a] != last and buf:
                yield pd.concat(buf)
                buf = []
            buf.append(chunk.iloc[a:b])
            last = w[a]
    if buf:
        yield pd.concat(buf)


def keyed_items(name, core_dir):
    """Items whose resp_raw records the keyed option on some row: the multiple-choice items."""
    keyed, items = set(), set()
    for c in read_core(name, core_dir, usecols=["item", "resp", "resp_raw"]):
        items.update(c["item"].unique())
        keyed.update(c.loc[(c["resp_raw"] != "") & c["resp"].isin(["1", "1.0"]), "item"].unique())
    return keyed, sorted(items - keyed)


def to_nominal(core, name, keyed):
    assert "resp_raw" in core.columns and "text" not in core.columns, name
    df = core.loc[core["item"].isin(keyed)].rename(columns={"resp_raw": "text"})
    empty = df["text"] == ""
    if name in EMPTY_MEANS:
        assert (df.loc[empty, "resp"].isin(["0", "0.0"])).all(), name
        df.loc[empty, "text"] = EMPTY_MEANS[name]
    elif name in EMPTY_DROPPED:
        df = df.loc[~empty]
    else:
        assert not empty.any(), (name, int(empty.sum()))
    ## kept rows are the core rows, in core order, unchanged but for the rename
    for c in [c for c in core.columns if c != "resp_raw"]:
        assert df[c].equals(core.loc[df.index, c]), (name, c)
    cols = ["id", "item", "resp", "text"] + [c for c in df.columns
                                             if c not in ("id", "item", "resp", "text")]
    return df[cols], int(empty.sum())


def check(df, name):
    resp = pd.to_numeric(df["resp"].replace("", None)).astype(float)
    assert resp.dropna().isin([0.0, 1.0]).all(), (name, resp.value_counts().to_dict())
    qc = df.copy()
    for c in ("id", "resp"):
        qc[c] = pd.to_numeric(qc[c].replace("", None)).astype(float)
    checks = run_qc(qc, permitted_values={i: {0, 1} for i in qc["item"].unique()})
    fails = [(c.name, c.detail) for c in checks if c.status == "fail"]
    assert not fails, (name, fails)


def main():
    core_dir = Path(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1] != "-" else None
    out_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(".")
    out_dir.mkdir(parents=True, exist_ok=True)
    only = sys.argv[3].split(",") if len(sys.argv) > 3 else None
    for name in CORE:
        if only and not any(name.startswith(o) for o in only):
            continue
        nom = name + "_nom"
        assert len(nom) <= 40, nom
        keyed, dropped = keyed_items(name, core_dir)
        assert keyed, name
        out = out_dir / f"{nom}.csv"
        n_core = n_rows = n_empty = 0
        ids, items, text = set(), set(), {}
        ## a wave of a big table is checked on its own; the id x item key never spans
        ## waves there, since year is in both id and item
        first = True
        for core in parts(name, core_dir):
            df, e = to_nominal(core, name, keyed)
            n_core += len(core); n_empty += e
            if df.empty:  ## a wave with no multiple-choice item (INVALSI 2019 grade 2 Italian)
                continue
            check(df, name)
            df.to_csv(out, index=False, mode="w" if first else "a", header=first)
            first = False
            n_rows += len(df)
            ids.update(df["id"].unique()); items.update(df["item"].unique())
            for k, v in df["text"].value_counts().items():
                text[k] = text.get(k, 0) + v
        assert items == keyed, name
        print(f"{nom}: rows {n_rows} of {n_core}, ids {len(ids)}, items {len(items)} kept / "
              f"{len(dropped)} dropped, empty resp_raw {n_empty} (filled or left out), text {text}")
        if dropped:
            print("   dropped:", " ".join(dropped))


if __name__ == "__main__":
    main()
