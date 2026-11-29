"""Madrid municipal sports games (Juegos Deportivos Municipales), senior team sports,
2014/15 to 2025/26: one competitions table per sport.

    madrid_jdm_futsal        fútbol sala
    madrid_jdm_basketball    baloncesto
    madrid_jdm_football7     fútbol 7 (spelled FUTBOL-7 to 2018/19, FUTBOL 7 after)
    madrid_jdm_football11    fútbol 11 (spelled FUTBOL to 2020/21, FUTBOL 11 after)
    madrid_jdm_volleyball    voleibol

Source: Ayuntamiento de Madrid, Portal de datos abiertos, "Deportes colectivos.
Competiciones municipales. Histórico" (dataset 300257-0-deportes-colectivos-historico),
https://datos.madrid.es/dataset/300257-0-deportes-colectivos-historico. The city runs
the leagues and publishes its own fixtures database, so this is the originator's data,
not a compilation. Licence: "Creative Commons Attribution 4.0 International (CC BY 4.0)"
(dataset page and its CKAN record, checked 2026-11-29). The "Partidos" CSV of each season
is read (11 files: 2014/15 to 2025/26, no 2019/20 file is published; 2020/21 is a short
COVID season). Field meanings are from the city's descripcionwebpartidos_.pdf in the
same dataset. Downloaded 2026-11-29; the md5 of every file is pinned in MD5 below.

Which rows count:
- Senior categories only (Nombre_categoria SENIOR, SENIOR MASCULINO / FEMENINO / MIXTO).
  The leagues are mostly school-age (the city counts ~70,000 of ~120,000 participants as
  school age); the youth categories are left out (scope decided 2026-11-29).
- Estado F (finalizado) only. Left out: N (a team did not show; the source records a
  conventional score such as 3-0 or 20-0, not a played result), R (undocumented in the
  PDF; overwhelmingly 0-0 rows), S/O/A (suspended, postponed) and blank (not played).
  Rows whose team code is 0 (a bye, "** DESCANSA **") are not matches.
- Split records: an unquoted line break inside Observaciones (the referee's remarks) splits
  a record across two lines, and the source pads each line to the full field count. The
  first line holds every field this script uses; the tail, a line that does not open with
  a season code, is dropped (16 tails over four files).
- Shifted rows: 734 rows in four files (2021/22, 2022/23, 2023/24, 2025/26) carry an extra
  field before Nombre_deporte (blank, or a repeat of the group name), so every later field
  is one place to the right. They are moved back one place; the script asserts that the
  repaired sport is a known one. The last field (Color_Camiseta_2, not used) becomes blank.
  Most are youth categories or byes; the repair matters for a handful of senior matches.
- Sports with fewer than 1,000 senior matches (baseball, pádel, tennis, pickleball) are
  not written.

Columns:
- agent_a / agent_b: the city's team codes, home (local) team first, as the source
  orders them. A code identifies a team's entry in one season: the same club re-enters
  under a new code each year (of 27,888 senior codes, 1,723 appear in two seasons and
  none in more), so the codes do NOT link a team across seasons. team_a / team_b carry
  the team names as printed, which a user can use to link seasons at their own risk:
  names are not unique (5,673 names map to more than one code, within and across sports).
- score_a / score_b: goals, points or sets (volleyball: sets won, best of five; three
  volleyball rows carry point-like values, kept as recorded).
- winner: agent_a / agent_b / draw from the scores.
- date: Fecha (dd/mm/yyyy to 2022/23, yyyy-mm-dd from 2023/24) + Hora read as Europe/Madrid local time, in Unix seconds; where Hora is
  missing, local midnight of the date.
- homefield: per the standard's rule, a column only at |z| >= 3 on agent_a's share of
  decided matches. Built 2026-11-29, no table reaches it (home share 0.499-0.505; z: futsal
  0.2, basketball 2.2, football 7 -0.6, football 11 0.5, volleyball 0.9): municipal
  venues give the listed home side no real advantage, so there is no homefield column.
- season (first year: 2014 = 2014/15), sex (group sex: F, M, X = mixed), district,
  competition / phase / group (the city's codes, joined as season-competition-phase-group: teams
  play a round robin within a group, so the comparison graph is a set of small groups),
  round (Jornada), category (as printed).

Usage: python3 madrid_jdm.py [download_dir] [out_dir]
"""
import csv
import hashlib
import io
import math
import os
import re
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd

FILES = {  # season -> Partidos CSV, from the dataset's CKAN resource list
    2014: "300257-27-deportes-colectivos-historico-csv.csv",
    2015: "300257-32-deportes-colectivos-historico-csv.csv",
    2016: "300257-26-deportes-colectivos-historico-csv.csv",
    2017: "300257-25-deportes-colectivos-historico-csv.csv",
    2018: "300257-30-deportes-colectivos-historico-csv.csv",
    2020: "300257-41-deportes-colectivos-historico-csv.csv",
    2021: "300257-16-deportes-colectivos-historico-csv.csv",
    2022: "300257-15-deportes-colectivos-historico-csv.csv",
    2023: "300257-37-deportes-colectivos-historico-csv.csv",
    2024: "300257-14-deportes-colectivos-historico-csv.csv",
    2025: "partidos20252026.csv",
}
MD5 = {  # checked on every run
    "300257-27-deportes-colectivos-historico-csv.csv": "3efefb0a8107932cd7e34658a6626abe",
    "300257-32-deportes-colectivos-historico-csv.csv": "3dcfe64a0a76d7826a64743928fe54ee",
    "300257-26-deportes-colectivos-historico-csv.csv": "9799c5574e535fc1c264ed0fc15cf3cb",
    "300257-25-deportes-colectivos-historico-csv.csv": "df6289b3c4dd4650b086da1a2a5cdc70",
    "300257-30-deportes-colectivos-historico-csv.csv": "2d9264957dc0378b04c89a42987ee3fa",
    "300257-41-deportes-colectivos-historico-csv.csv": "14918f94954a11d1087d21aa07c81f29",
    "300257-16-deportes-colectivos-historico-csv.csv": "7df723ef9964fefde6a7b1373ac119a2",
    "300257-15-deportes-colectivos-historico-csv.csv": "adb5025836f727ea2bb02523c6aecacc",
    "300257-37-deportes-colectivos-historico-csv.csv": "b0a54beb3ecdc234f6170461085c1fba",
    "300257-14-deportes-colectivos-historico-csv.csv": "3dff41c816c115d4a3e4621055306273",
    "partidos20252026.csv": "f5c0f6257879e6e3e5e7595076ce7328",
}

TABLES = {
    "madrid_jdm_futsal": ["FUTBOL SALA"],
    "madrid_jdm_basketball": ["BALONCESTO"],
    "madrid_jdm_football7": ["FUTBOL-7", "FUTBOL 7"],
    "madrid_jdm_football11": ["FUTBOL", "FUTBOL 11"],
    "madrid_jdm_volleyball": ["VOLEIBOL"],
}
SPORTS = {s for v in TABLES.values() for s in v} | {
    "MINIBALONCESTO", "BALONMANO", "WATERPOLO", "HOCKEY", "HOCKEY SALA", "BEISBOL", "RUGBY",
    "PADEL", "VOLEY PLAYA", "TENIS", "PICKLEBALL", "AJEDREZ", "CORREDOR POPULAR"}
SENIOR = {"SENIOR", "SENIOR MASCULINO", "SENIOR FEMENINO", "SENIOR MIXTO"}
MADRID = ZoneInfo("Europe/Madrid")
COLUMNS = ["agent_a", "agent_b", "winner", "score_a", "score_b", "date", "homefield",
           "season", "sex", "district", "group", "round", "category", "team_a", "team_b"]


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def read(path):
    """The file, minus the tails of split records. An unquoted line break inside a field
    (Observaciones, the referee's remarks) splits a record, and the source pads each
    physical line to the full field count: the first line keeps every field up to and
    including the start of the remark (all this script uses), and the tail is a line that
    does not open with a season code. Tails are dropped and counted."""
    raw = open(path, "rb").read()
    for enc in ("utf-8-sig", "latin1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    recs = [ln for ln in lines[1:] if re.match(r"\s*\d{4}\s*;", ln)]
    tails = sum(1 for ln in lines[1:] if ln.strip() and not re.match(r"\s*\d{4}\s*;", ln))
    d = pd.read_csv(io.StringIO("\n".join([lines[0]] + recs)), sep=";", dtype=str,
                    keep_default_na=False)
    assert len(d) == len(recs), path
    d = d.loc[:, ~d.columns.str.startswith("Unnamed")]
    return d.apply(lambda s: s.str.strip()), tails


def unix(fecha, hora):
    ## to 2022/23 dd/mm/yyyy; from 2023/24 "yyyy-mm-dd 00:00:00.000"
    day = (datetime.strptime(fecha[:10], "%Y-%m-%d") if re.match(r"\d{4}-", fecha)
           else datetime.strptime(fecha, "%d/%m/%Y"))
    hh, mm = (hora or "0:00").split(":")
    d = day.replace(hour=int(hh), minute=int(mm))
    return int(d.replace(tzinfo=MADRID).timestamp())


def main(src, out):
    frames, report = [], []
    for season, f in FILES.items():
        path = os.path.join(src, f)
        assert md5(path) == MD5[f], (f, "changed since the first build (2026-11-29)")
        d, tails = read(path)
        assert set(d["Codigo_temporada"]) == {str(season)}, (f, set(d["Codigo_temporada"]))
        n = len(d)
        ## shifted rows: an extra field (blank or a repeat of the group name) sits before
        ## Nombre_deporte, so every later field is one place right; move them back
        shifted = ~d["Nombre_deporte"].isin(SPORTS)
        if shifted.any():
            cols = list(d.columns)
            tail = cols[cols.index("Nombre_deporte"):]
            assert d.loc[shifted, "Nombre_categoria"].isin(SPORTS).all(), (f, "unrepairable row")
            fixed = d.loc[shifted, tail[1:]].to_numpy()
            d.loc[shifted, tail[:-1]] = fixed
            d.loc[shifted, tail[-1]] = ""
            assert d["Nombre_deporte"].isin(SPORTS).all(), f
        d = d[d["Nombre_categoria"].isin(SENIOR)]
        n_sen = len(d)
        d = d[(d["Estado"] == "F") & (d["Codigo_equipo1"] != "0") & (d["Codigo_equipo2"] != "0")]
        report.append(f"  {season}: {n} rows ({tails} split-record tails dropped), {int(shifted.sum())} shifted and repaired, {n_sen} senior, "
                      f"{len(d)} senior finished")
        frames.append(d)
    d = pd.concat(frames, ignore_index=True)
    key = ["Codigo_temporada", "Codigo_competicion", "Codigo_fase", "Codigo_grupo",
           "Jornada", "Partido"]
    assert not d.duplicated(key).any()
    assert (d["Codigo_equipo1"] != d["Codigo_equipo2"]).all()
    assert d["Resultado1"].str.fullmatch(r"\d+").all() and d["Resultado2"].str.fullmatch(r"\d+").all()
    assert d["Sexo_grupo"].isin(["F", "M", "X"]).all()

    os.makedirs(out, exist_ok=True)
    for table, sports in TABLES.items():
        t = d[d["Nombre_deporte"].isin(sports)]
        a, b = t["Resultado1"].astype(int), t["Resultado2"].astype(int)
        o = pd.DataFrame({
            "agent_a": t["Codigo_equipo1"].astype(int), "agent_b": t["Codigo_equipo2"].astype(int),
            "winner": ["agent_a" if x > y else "agent_b" if y > x else "draw" for x, y in zip(a, b)],
            "score_a": a, "score_b": b,
            "date": [unix(f, h) for f, h in zip(t["Fecha"], t["Hora"])],
            "season": t["Codigo_temporada"].astype(int), "sex": t["Sexo_grupo"],
            "district": t["Distrito"],
            "group": t["Codigo_temporada"] + "-" + t["Codigo_competicion"] + "-" + t["Codigo_fase"] + "-" + t["Codigo_grupo"],
            "round": t["Jornada"].astype(int), "category": t["Nombre_categoria"],
            "team_a": t["Equipo_local"], "team_b": t["Equipo_visitante"]})
        dec = o[o["winner"] != "draw"]
        p = (dec["winner"] == "agent_a").mean()
        z = (p - 0.5) / math.sqrt(0.25 / len(dec))
        if abs(z) >= 3:
            o["homefield"] = "agent_a"
        o = o[[c for c in COLUMNS if c in o.columns]].sort_values(["date", "group", "round"], kind="stable")
        assert len(o) >= 1000, table
        ## the family has no validator (irw_validate checks item/resp tables), so the
        ## structure is asserted here, and the file is written with csv as the other
        ## competitions builders do (aiide_starcraft.py)
        assert o["winner"].isin(["agent_a", "agent_b", "draw"]).all()
        assert (o["agent_a"] != o["agent_b"]).all() and o.notna()[["agent_a", "agent_b", "date"]].all().all()
        assert ((o["winner"] == "draw") == (o["score_a"] == o["score_b"])).all()
        with open(os.path.join(out, table + ".csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(list(o.columns))
            w.writerows(o.astype(object).where(o.notna(), "").itertuples(index=False, name=None))
        agents = len(set(o["agent_a"]) | set(o["agent_b"]))
        report.append(f"  wrote {table}: {len(o)} matches, {agents} team codes, "
                      f"{o['group'].nunique()} groups, draws {int((o['winner'] == 'draw').sum())}, "
                      f"home share {p:.3f} of {len(dec)} decided, z = {z:.1f}, "
                      f"homefield {'yes' if 'homefield' in o else 'no'}")
    print("\n".join(report), file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.cache/irw-comps/madrid_jdm"),
         sys.argv[2] if len(sys.argv) > 2 else ".")
