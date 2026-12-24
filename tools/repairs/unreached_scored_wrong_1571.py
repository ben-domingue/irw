"""Drop "never reached" rows that two timed tests carry as wrong answers (irw#1571).

Same defect as amatus_cipora_2024_arithmetic (irw#961): a test with one overall time
limit, a source that scores every item the person did not get to as 0, and an IRW
table that carried the 0 through as a wrong answer. In both tables below the source
itself says which items were answered, so the fix is mechanical: those rows go
(datastandard.md, "omitted vs. not reached": a not-reached item was never
administered to that person). Nothing else in either table changes.

  anunciacao_2024_intelligence_gmi   (item_response_warehouse_2)
      General Matrix of Intelligence, 28 items, 6-minute limit (Anunciacao et al.
      2024, doi:10.47679/jopp.617532024). The OSF file (osf.io/kvu42) has the raw
      answer in `figuras1..28` (A-D, "NA" when nothing was marked) next to the
      scored `fig_1..28` (0/1, never missing). 11,605 of the 37,128 scored cells
      are an unanswered item scored 0; 11,259 of them are the run after the
      person's last answer. Rows with no raw answer are dropped: 37,128 -> 25,523.

  gilbert_meta_41                    (item_response_warehouse)
      Mohohlwane et al. 2023 (EGRS II), wave 1 English letter-sound task
      (`LA_q4_1..80`), 60 seconds allowed. The replication file has
      `w2_LA_q4_attempted`, the number of letters the child got to; every letter
      after it is scored 0 (172,112 cells, none of them a 1). The other timed
      tasks in the file leave those cells empty, so they were never rows. Rows
      for letters past `attempted` are dropped: 1,837,594 -> 1,665,482. Three
      children have letter scores but no `attempted` value; their 240 rows stay.

Both are repaired on the published table (id in each is the source row number,
checked here cell by cell before anything is removed), because neither build can
be re-run end to end: one is a Stata .do, the other comes out of an external
`il_hte_data.Rdata`. The build scripts are amended to match so a rebuild keeps it.

Checked before a file is written: every published row of the affected items
matches the source score for that person and item; every dropped row has resp 0;
the dropped count equals the expected count; every other row is carried
unchanged, in the published order.

    python3 tools/repairs/unreached_scored_wrong_1571.py -o /some/dir \
        --egrs2 "/path/to/41 Mohohlwane (2023)/EGRS2.dta"
    cd /some/dir/item_response_warehouse   && python3 -m red_up . --dataset item_response_warehouse   --yes
    cd /some/dir/item_response_warehouse_2 && python3 -m red_up . --dataset item_response_warehouse_2 --yes
"""
import argparse
import io
import os
import pathlib
import sys
import urllib.request

OWNER = "datapages"
GMI_URL = "https://osf.io/download/t5sez/"  # "R base - IQ test manuscript.csv"
EXPECT = {"anunciacao_2024_intelligence_gmi": (37128, 11605),
          "gilbert_meta_41": (1837594, 172112)}


def published(redivis, shard, name):
    ref = redivis.organization(OWNER).dataset(shard, version="current").table(
        name).get().properties["qualifiedReference"]
    return redivis.query(f"SELECT * FROM `{ref}`").to_arrow_table(progress=False)


def finish(name, shard, tb, drop_mask, out):
    """drop_mask: numpy bool per published row. Verify, then write the CSV."""
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.csv as pacsv

    n_before, n_drop = EXPECT[name]
    resp = tb.column("resp").to_numpy(zero_copy_only=False)
    ok = (tb.num_rows == n_before and int(drop_mask.sum()) == n_drop
          and bool((resp[drop_mask] == 0).all()))
    kept = tb.filter(pa.array(~drop_mask))
    ok = ok and kept.num_rows == n_before - n_drop
    ones_before = pc.sum(pc.equal(tb.column("resp"), 1)).as_py()
    ones_after = pc.sum(pc.equal(kept.column("resp"), 1)).as_py()
    ok = ok and ones_before == ones_after
    print(f"{name}: rows {tb.num_rows} -> {kept.num_rows} (dropped {int(drop_mask.sum())}, "
          f"expected {n_drop}); resp=1 rows {ones_before} -> {ones_after}; "
          f"{'OK' if ok else 'MISMATCH'}")
    if not ok:
        return False
    d = out / shard
    d.mkdir(parents=True, exist_ok=True)
    pacsv.write_csv(kept, d / f"{name}.csv")
    return True


def gmi(redivis, out):
    import numpy as np
    import pandas as pd

    name, shard = "anunciacao_2024_intelligence_gmi", "item_response_warehouse_2"
    req = urllib.request.Request(GMI_URL, headers={"User-Agent": "irw-repair/1.0"})
    src = pd.read_csv(io.BytesIO(urllib.request.urlopen(req, timeout=120).read()),
                      low_memory=False, keep_default_na=False, na_values=["NA", ""])
    assert len(src) == 1326, len(src)
    raw = src[[f"figuras{i}" for i in range(1, 29)]].to_numpy(dtype=object)
    score = src[[f"fig_{i}" for i in range(1, 29)]].to_numpy(dtype=float)
    blank = pd.isna(raw)
    assert not np.isnan(score).any() and (score[blank] == 0).all()

    tb = published(redivis, shard, name)
    pid = tb.column("id").to_numpy(zero_copy_only=False).astype(int)  # .do: gen id = _n
    pos = np.array([int(s.split("_")[1]) for s in tb.column("item").to_pylist()])
    resp = tb.column("resp").to_numpy(zero_copy_only=False).astype(float)
    if not (resp == score[pid - 1, pos - 1]).all():
        print(f"ABORT {name}: published resp does not match the source fig_ columns")
        return False
    return finish(name, shard, tb, blank[pid - 1, pos - 1], out)


def egrs(redivis, out, dta):
    import numpy as np
    import pandas as pd
    import pyreadstat

    name, shard = "gilbert_meta_41", "item_response_warehouse"
    cols = ["w2_LA_q4_attempted"] + [f"w2_LA_q4_{i}" for i in range(1, 81)]
    src, _ = pyreadstat.read_dta(dta, encoding="latin1", usecols=cols)
    att = pd.to_numeric(src["w2_LA_q4_attempted"], errors="coerce").to_numpy(dtype=float)
    score = src[cols[1:]].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=float)
    past = np.arange(1, 81)[None, :] > att[:, None]          # False where attempted is missing
    assert np.nansum(score[past]) == 0, "a letter past `attempted` is scored 1"

    tb = published(redivis, shard, name)
    items = np.array(tb.column("item").to_pylist(), dtype=object)
    wave = tb.column("wave").to_numpy(zero_copy_only=False)
    is_q4 = np.array([s.startswith("LA_q4_") for s in items])
    assert (wave[is_q4] == 1).all()
    pid = tb.column("id").to_numpy(zero_copy_only=False).astype(int)[is_q4]  # s_id = row_number()
    pos = np.array([int(s.rsplit("_", 1)[1]) for s in items[is_q4]])
    resp = tb.column("resp").to_numpy(zero_copy_only=False).astype(float)[is_q4]
    if not (resp == score[pid - 1, pos - 1]).all():
        print(f"ABORT {name}: published LA_q4 rows do not match the source")
        return False
    drop = np.zeros(tb.num_rows, dtype=bool)
    drop[np.flatnonzero(is_q4)] = past[pid - 1, pos - 1]
    return finish(name, shard, tb, drop, out)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("-o", "--out-dir", required=True)
    p.add_argument("--egrs2", help="path to EGRS2.dta (Mohohlwane 2023 replication kit); "
                                   "omit to repair only the GMI table")
    a = p.parse_args()
    out = pathlib.Path(a.out_dir)

    tok = pathlib.Path("~/.redivis_api_token").expanduser()
    if "REDIVIS_API_TOKEN" not in os.environ and tok.exists():
        os.environ["REDIVIS_API_TOKEN"] = tok.read_text().strip()
    import redivis

    ok = gmi(redivis, out)
    if a.egrs2:
        ok = egrs(redivis, out, a.egrs2) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
