"""Korea Racing Authority (KRA, 한국마사회) horse-race finishing orders, Busan-Gyeongnam and
Jeju tracks, January 2019 to July 2023: one rankings table per track.

    kra_busan_2019_2023   Busan-Gyeongnam (부산경남), thoroughbred racing
    kra_jeju_2019_2023    Jeju (제주), Jeju and Halla pony / horse racing

Source: 한국마사회_경주상세정보(제주_부경), data.go.kr file data 15116930
(https://www.data.go.kr/data/15116930/fileData.do), one XLSX registered 2023-07-20, "기간 :
20190101 - 20230630" (the rows actually run 2019-01-04 to 2023-07-02), 63,293 data rows. KRA runs
the races, so this is the originator's record. md5 pinned in MD5 below.

Licence: the data.go.kr page states "이용허락범위 제한 없음" (scope of use: no restriction)
and carries no 공공누리 (KOGL) type. The portal's use policy
(https://www.data.go.kr/ugs/selectPortalPolicyView.do, read 2026-11-29) is that public data
carrying third-party rights gets a KOGL type marking its limits, and that an agency holding
the rights itself "must provide it so that users can use it freely without separate
permission" (공공데이터 관리지침 제8조 ③). Recorded as Custom: free use, attribute KRA and
data.go.kr.

Layout (data/rankings/README.md; observed-outcome rankings ruled 2026-11-29):
- id: the race, re-keyed 1..n in date and race-number order within the track. task: 1.
- item: the horse, as KRA's horse number (마번, HR_NO, printed with leading zeros). Horses are
  not people; jockey and trainer names are never stored (only KRA's numbers).
- resp: the finishing position (착순) as recorded. Dead heats share a position and the next
  position is skipped, as recorded (a tie, which the validator reports).
- Codes 91-99 are not positions. KRA's API notes (data.go.kr 15173120): "91:실격, 92:주행중지,
  93:출전제외, 94:출전제외, 95:출전취소, 98:경주불성립, 99:경주취소" (disqualified, pulled up,
  excluded from the start (93, 94), scratched, race void, race cancelled). A horse with one of
  these has no row, as a skipped position has none; a race with no placed horse (cancelled)
  has no rows. Counts are printed and recorded in the design row.
- cov_ (race level, constant within a race): cov_date (YYYY-MM-DD), cov_race_no, cov_distance
  (metres), cov_class (경주등급, as printed: 국 domestic-bred, 혼 mixed, 제 Jeju horse, 한 Halla
  horse, then the grade or OPEN), cov_weather (translated: clear, cloudy, rain, fog, snow,
  strong wind), cov_going (주로상태, translated: dry, good, damp, saturated, sloppy) and
  cov_moisture (the track's moisture %, as printed in brackets).
- entry_ (one horse in one race): entry_gate (출주번호), entry_jockey (기수번호), entry_trainer
  (조교사번호), entry_weight_carried (부담중량, kg), entry_body_weight and
  entry_body_weight_change (마체중, kg, "311(-18)"; "0()" is missing), entry_age, entry_sex
  (female, gelding, male), entry_birth_country (출신국가, translated), entry_time (경주기록,
  seconds; 0 is missing).

Dropped: the running totals of wins and starts for horse, jockey and trainer (they are
derivable from the table and leak nothing new), sectional times and positions (track-specific
columns, mostly empty), jockey age and career years. Career years is also the one field on
which 598 horse-race pairs appear twice in the file: every such pair is identical except for
JK_CAREER (13 and 33 for one jockey number), a join artefact at source; one row is kept, and
the script asserts the pairs differ in nothing else.

Usage: python3 data/rankings/kra_racing.py build <raw dir> <out dir>
"""
import hashlib
import re
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
from rank_common import design_counts, upsert_design, write_table  # noqa: E402
from irw_validate.rankings import validate_rankings_frame  # noqa: E402

FILE = "kra_jeju_busan.xlsx"
MD5 = "d590e74f824bbe2fd2b4db5498e5b9cb"
TRACKS = {"부산경남": ("kra_busan_2019_2023", "Busan-Gyeongnam"),
          "제주": ("kra_jeju_2019_2023", "Jeju")}
WEATHER = {"맑음": "clear", "흐림": "cloudy", "비": "rain", "안개": "fog", "눈": "snow",
           "강풍": "strong wind", "-": ""}
GOING = {"건조": "dry", "양호": "good", "다습": "damp", "포화": "saturated", "불량": "sloppy",
         "-": "", "": ""}
SEX = {"암": "female", "거": "gelding", "수": "male"}
COUNTRY = {"한국": "Korea", "미국": "USA", "호주": "Australia", "일본": "Japan",
           "뉴질랜드": "New Zealand"}
NOT_PLACED = {91: "disqualified", 92: "pulled up", 93: "excluded", 94: "excluded",
              95: "scratched", 98: "race void", 99: "race cancelled"}
RACE = ["MEET", "RC_DATE", "RC_NO"]


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def num(s):
    s = str(s).strip()
    return "" if s in ("", "0", "0.0", "nan") else s


def build(raw_dir: Path, out_dir: Path) -> int:
    path = raw_dir / FILE
    assert md5(path) == MD5, "source file changed"
    d = pd.read_excel(path, dtype=str, keep_default_na=False)
    d = d.iloc[1:]  # row 1 repeats the header in Korean
    assert len(d) == 63293, len(d)  # the portal counts 63,295 lines: two header rows
    ## the source's duplicate horse-race rows differ only in JK_CAREER
    dup = d.duplicated(RACE + ["HR_NO"], keep=False)
    other = [c for c in d.columns if c != "JK_CAREER"]
    assert not d.loc[dup].duplicated(other, keep=False).ne(True).any(), "duplicates differ elsewhere"
    n_dup = int(d.duplicated(RACE + ["HR_NO"]).sum())
    d = d.drop_duplicates(RACE + ["HR_NO"])
    d["ord"] = d["ORD"].astype(int)
    assert set(d.loc[d["ord"] > 90, "ord"]) <= set(NOT_PLACED), set(d["ord"])
    for col, m in (("WEATHER", WEATHER), ("SEX", SEX), ("NAME", COUNTRY)):
        assert set(d[col]) <= set(m), (col, set(d[col]) - set(m))
    going = d["TRACK"].str.extract(r"^\s*([^\s(]*)\s*(?:\((\d+)%\))?\s*$")
    assert going[0].notna().all() and set(going[0].fillna("")) <= set(GOING), set(going[0])
    d["going"], d["moisture"] = going[0].map(GOING), going[1].fillna("")
    bw = d["WG_HR"].str.extract(r"^(\d+)\(([-+]?\d*)\)$")
    assert bw[0].notna().all(), d.loc[bw[0].isna(), "WG_HR"].unique()[:5]

    for meet, (table, track) in TRACKS.items():
        t = d[d["MEET"] == meet].copy()
        tb, tbw = t.index, bw.loc[t.index]
        races = t.groupby(RACE, sort=False).ngroups
        codes = t.loc[t["ord"] > 90, "ord"].map(NOT_PLACED).value_counts().to_dict()
        placed = t[t["ord"] < 90].copy()
        keyed = placed[RACE].drop_duplicates().sort_values(["RC_DATE", "RC_NO"],
                                                         key=lambda s: s.astype(int))
        rid = {tuple(r): i for i, r in enumerate(keyed.itertuples(index=False, name=None), 1)}
        placed["id"] = [rid[k] for k in placed[RACE].itertuples(index=False, name=None)]
        placed = placed.sort_values(["id", "ord", "CHUL_NO"], key=lambda s: s.astype(int))
        rows = []
        for r, w in zip(placed.itertuples(), tbw.loc[placed.index].itertuples(index=False)):
            date = f"{r.RC_DATE[:4]}-{r.RC_DATE[4:6]}-{r.RC_DATE[6:]}"
            rows.append({
                "id": r.id, "task": 1, "item": r.HR_NO, "resp": r.ord,
                "cov_date": date, "cov_race_no": r.RC_NO, "cov_distance": r.RC_DIST,
                "cov_class": "" if r.RANK == "-" else r.RANK, "cov_weather": WEATHER[r.WEATHER],
                "cov_going": r.going, "cov_moisture": r.moisture,
                "entry_gate": r.CHUL_NO, "entry_jockey": r.JK_NO, "entry_trainer": r.TR_NO,
                "entry_weight_carried": r.WG_BUDAM,
                "entry_body_weight": "" if w[0] == "0" else w[0],
                "entry_body_weight_change": "" if w[0] == "0" else w[1],
                "entry_age": r.AGE, "entry_sex": SEX[r.SEX], "entry_birth_country": COUNTRY[r.NAME],
                "entry_time": num(r.RC_TIME)})
        df = pd.DataFrame(rows)
        ## within a race, every placed horse appears once and positions start at 1
        assert not df.duplicated(["id", "item"]).any()
        assert (df.groupby("id")["resp"].min() == 1).all()
        counts = design_counts([{k: str(v) for k, v in r.items()} for r in rows])
        design = {
            "table": table, "source_file": f"{FILE} (data.go.kr 15116930, md5 {MD5})",
            "collection": "https://www.data.go.kr/data/15116930/fileData.do",
            "jurisdiction": f"Korea Racing Authority, {track}", "date": df["cov_date"].min(),
            "office": f"horse races, {track}, {df['cov_date'].min()} to {df['cov_date'].max()}",
            "method": "race", "seats": "na", **counts,
            "n_ballots_cast": races, "n_ballots_eligible_est": races,
            "write_in_allowed": "no", "candidate_order": "unknown",
            "evidence": (f"KRA race details file, {track} rows: {races} races in the source, "
                         f"{counts['n_ballots_with_marks']} with a placed horse; finishing positions "
                         f"as recorded, dead heats kept as ties; entrants with no position "
                         f"(not rows): {codes}; {n_dup} duplicate horse-race rows across both "
                         f"tracks dropped (a JK_CAREER join artefact); method race (observed "
                         f"finishing order, Ben 2026-11-29); seats na; write_in_allowed no; "
                         f"candidate_order unknown (gates are drawn, not a ballot order); counts "
                         f"computed by kra_racing.py")}
        rep = validate_rankings_frame(df, label=f"{table}.csv", design={k: str(v) for k, v in design.items()})
        errors = [(f.check, f.message) for f in rep.findings if f.severity == "error"]
        assert not errors, errors
        write_table(out_dir / f"{table}.csv", rows)
        upsert_design(design)
        print(f"{table}: {races} races, {df['id'].nunique()} ranked, {len(df)} rows, "
              f"{df['item'].nunique()} horses, {df['entry_jockey'].nunique()} jockeys, "
              f"ties in {rep.stats.get('n_tied_ballots', 0)} races, not placed {codes}")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["build"] and len(a) == 3:
        sys.exit(build(Path(a[1]), Path(a[2])))
    print(__doc__, file=sys.stderr)
    sys.exit(2)
