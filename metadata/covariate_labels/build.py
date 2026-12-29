#!/usr/bin/env python3
"""Stage 2 of the covariate_labels generator (irw#1775): harvest logs ->
``metadata/covariate_labels.csv`` (the irw_meta table) and
``metadata/covariate_labels/coverage.csv`` (the record of every pairing it
considered, and why each was kept, withheld or left out).

``covariate_labels.csv`` has one row per table x covariate x code:

    table      IRW table name (live: present in metadata/metadata.csv)
    covariate  the shipped cov_* column
    code       the value as it appears in the shipped column, as text ("1", "-9", "2.5")
    label      the source file's own value label for that code, verbatim
               (only leading/trailing whitespace trimmed), or WITHHELD_LABEL
               for a covariate whose codes name institutions

Rules (all ruled on #1775, 2026-10-01):
* **Verbatim.** A label is the source's wording (hombre/mujer, 1 = "female"
  in one table and 1 = "male" in another). Nothing is harmonised here.
* **Only what ships.** A row exists only for a code observed in the shipped
  column, and a table x covariate pair is kept only if
  (a) the shipped column is numeric codes, not label strings;
  (b) at least half its distinct codes carry a source label (coverage.csv
      lists any unlabelled codes);
  (c) the shipped codes are the source's codes, not a recode: for every code,
      the number of distinct ids carrying it in the shipped table is at most
      the number of source rows carrying it. A 1/2 swap, a 0/1 recode or a
      collapse fails this and the pair is left out (reason in coverage.csv); and
  (d) no unlabelled code carries more than half the respondents in the column
      (``MAX_UNLABELLED_SHARE``). Rule (b) counts *distinct* codes, so a code
      held by 216 of 250 people weighed the same as one held by 3, and
      cassidy_2024_* cov_ethnicity passed (b) at exactly half while publishing
      a label for 12% of the sample and nothing for the other 86% (#3203, Ben
      ruled withhold + this rule, 2026-10-23). The denominator is every shipped
      code, missing-value codes included, which is the conservative choice: it
      can only make the share smaller and so excludes fewer pairs. The check
      runs last, after (a)-(c), and can only turn ``included`` into
      ``excluded`` -- it never admits a pair the old rules rejected.
* **Institution names are withheld.** A pair listed as ``withhold`` in
  ``institutions.csv`` gets one row per code with ``label`` =
  WITHHELD_LABEL instead of the names. Any other pair that *looks* like an
  institution list (name or labels; see ``institution_flag``) and is not
  reviewed in ``institutions.csv`` is withheld too, and reported, until
  someone adds a ``publish`` or ``withhold`` line for it.
* **Live tables only**: tables not in metadata/metadata.csv are skipped.
  A data PR adds tables that are not live yet, so a plain build there drops
  them silently, and the harvest logs it needed exist only on the machine
  that ran the harvest. ``--pending STEM ...`` builds just those scripts'
  not-yet-live tables into the committed ``pending.csv`` and
  ``pending_coverage.csv``; ``promote_pending.py`` (pipeline stage 23) moves
  them into the live files once metadata.csv lists them, with no logs needed.
  Without it the gap ratchet failed main on the first pipeline run after
  every such release (73 tables on 2026-12-16, #3953).
* **Hand-entered pairs** (#2789) come from ``manual.csv``, for scripts the
  harvest cannot re-run (R). Each row is one shipped code, its source label
  verbatim, and the source file and column it came from; whoever adds it has
  checked rules (a)-(c) by hand. A pair the harvest also produced keeps the
  harvested rows.

    python3 metadata/covariate_labels/build.py               # logs from ~/.cache/irw/covariate_labels/logs
    python3 metadata/covariate_labels/build.py --logs DIR
    python3 metadata/covariate_labels/build.py --pending <script stem> ...   # in a data PR
"""
import argparse
import csv
import fnmatch
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PENDING = HERE / "pending.csv"
PENDING_COVERAGE = HERE / "pending_coverage.csv"
COVERAGE_COLUMNS = ["table", "covariate", "script", "source_column", "status",
                    "reason", "n_codes", "n_labelled", "unlabelled_codes"]
REPO = HERE.parents[1]
DEFAULT_LOGS = Path.home() / ".cache" / "irw" / "covariate_labels" / "logs"
COLUMNS = ["table", "covariate", "code", "label"]
WITHHELD_LABEL = "[institution name withheld]"
MIN_COVERAGE = 0.5
#: Rule (d): the largest unlabelled code may carry at most this share of the
#: respondents in the column. Ruled on #3203 (2026-10-23).
MAX_UNLABELLED_SHARE = 0.5

NO_LABELS = "source file carries no value labels for this column"
#: Ends the reason for a column of numbers. audit_gaps.py reads it as nothing owed.
NOT_CODED = "not a coded categorical"
#: Names of columns that hold a number whatever their range (cov_age, not cov_age_group),
#: and cov_repeated_row, the 0/1 mark our own scripts add.
NUMBER_NAME_RX = re.compile(r"(^cov|_)_?(age|years?|time_s|score|repeated_row)$", re.I)
MAX_CODES = 20

MISSING_RX = re.compile(
    r"^(missing|no answer|n/?a|na|refused|don'?t know|sin respuesta|sysmis|not asked|-?9+)$", re.I)
# Covariate names that usually hold one institution per code.
INSTITUTION_NAME_RX = re.compile(
    r"school|universit|college|institut|hospital|clinic|campus|centre|center|compan(y|ies)|employer|"
    r"organi[sz]ation|firm|facility|kindergarten|classroom|^cov_class$|^cov_site$|^cov_ward$", re.I)
# ...unless the name says the codes are a kind, level or attribute, not one place each.
NOT_INSTITUTION_RX = re.compile(
    r"type|level|locat|size|absen|enjoy|going|educ|degree|grade|qualif|hospitali[sz]|companion|sector", re.I)
# Words that, inside a label, suggest the label names one institution.
INSTITUTION_LABEL_RX = re.compile(
    r"\b(universit\w*|universidad|college|hospital|klinik|clinic|CEIP|CPR|IES|"
    r"colegio|escuela|liceo|lycée|gymnasium|school|schule|institute|instituto)\b|大学|学院|医院|学校", re.I)


def norm(v):
    s = str(v).strip()
    try:
        f = float(s)
        if f == int(f):
            return str(int(f))
        return s
    except (ValueError, OverflowError):
        return s


def is_num(vals):
    try:
        [float(v) for v in vals]
        return True
    except ValueError:
        return False


def code_key(c):
    try:
        return (0, float(c), "")
    except ValueError:
        return (1, 0.0, c)


def meaningful(labels):
    """Labels that say more than the code itself."""
    return {k: str(v).strip() for k, v in labels.items()
            if str(v).strip() not in ("", k) and norm(v) != k}


def read_live(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return {r["table"] for r in csv.DictReader(f)}


def read_manual(path):
    if not path.exists():
        return []
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def add_manual(rows, record, manual, live):
    """Append the hand-entered pairs from manual.csv to build()'s output."""
    have = {(r["table"], r["covariate"]) for r in rows}
    pairs = {}
    for m in manual:
        pairs.setdefault((m["table"], m["covariate"]), []).append(m)
    for (table, cov), ms in sorted(pairs.items()):
        if table not in live or (table, cov) in have:
            continue
        for m in ms:
            rows.append(dict(table=table, covariate=cov, code=norm(m["code"]), label=m["label"].strip()))
        m = ms[0]
        # The harvest records the pair too, as having no labels in its file.
        record[:] = [r for r in record if (r["table"], r["covariate"]) != (table, cov)]
        record.append(dict(table=table, covariate=cov, script=m["script"], source_column=m["source_column"],
                           status="included", reason=f"entered by hand from {m['source_file']} (manual.csv)",
                           n_codes=len(ms), n_labelled=len(ms), unlabelled_codes=""))
    rows.sort(key=lambda r: (r["table"], r["covariate"], code_key(r["code"])))
    record.sort(key=lambda r: (r["table"], r["covariate"]))


def read_institutions(path):
    if not path.exists():
        return []
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def institution_decision(table, cov, rules):
    for r in rules:
        if fnmatch.fnmatchcase(table, r["table_pattern"]) and r["covariate"] == cov:
            return r["decision"]
    return None


def institution_flag(cov, labels):
    """True when a pair looks like a list of named institutions."""
    if NOT_INSTITUTION_RX.search(cov):
        return False
    if INSTITUTION_NAME_RX.search(cov):
        return True
    hits = sum(1 for v in labels.values() if INSTITUTION_LABEL_RX.search(v))
    # several labels each naming an institution; one "University degree" in an
    # education scale is not that
    return hits >= 3 and hits >= len(labels) / 2


def source_links(src, cov):
    """Source column names the script ties to `cov`, and quoted tokens on lines mentioning it."""
    q = r"[\"']"
    adj = set()
    for rx in (q + r"([^\"']+)" + q + r"\s*:\s*" + q + re.escape(cov) + q,
               q + re.escape(cov) + q + r"\s*:\s*" + q + r"([^\"']+)" + q,
               re.escape(cov) + r"\s*=\s*[\w.]*\[?" + q + r"([^\"']+)" + q,
               q + re.escape(cov) + q + r"\]\s*=\s*[^\n]*?\[" + q + r"([^\"']+)" + q,
               r"\(\s*" + q + re.escape(cov) + q + r"\s*,\s*" + q + r"([^\"']+)" + q + r"\s*[,)]",
               r"\(\s*" + q + r"([^\"']+)" + q + r"\s*,\s*" + q + re.escape(cov) + q + r"\s*[,)]"):
        adj |= set(re.findall(rx, src))
    toks = set()
    for ln in src.splitlines():
        if cov in ln:
            toks |= set(re.findall(r"[\"']([^\"']+)[\"']", ln))
    return adj, toks


def read_live_covs(path):
    """{live table: the cov_* columns it ships}, from metadata.csv."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        return {r["table"]: {v.strip() for v in r["variables"].split("|") if v.strip().startswith("cov_")}
                for r in csv.DictReader(f)}


def other_writers(logs, live_covs):
    """{(script stem, table)} to ignore: two scripts write the same live table, and this one's
    cov_* columns are not the ones the live table ships while another's are.

    data/sadish_2021_covid_beliefs.py built the live table of that name; a later script
    writes a different one under the same name, and labelling both doubled its rows (#4222)."""
    by = {}
    for log in logs.glob("*.jsonl"):
        for table, w in load_log(log)[1].items():
            if table in live_covs:
                by.setdefault(table, {})[log.stem] = set(w["covs"]) == live_covs[table]
    return {(b, t) for t, m in by.items() if len(m) > 1 and any(m.values())
            for b, same in m.items() if not same}


def load_log(path):
    reads, writes = [], {}
    with open(path, encoding="utf-8") as f:
        lines = f.readlines()
    for line in lines:
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("ev") == "read":
            reads.append(r)
        elif r.get("ev") == "write" and r.get("has_item") and str(r["path"]).endswith(".csv"):
            writes[Path(r["path"]).name[:-4]] = r  # last write of a table wins
    return reads, writes


def source_columns(reads):
    """col -> (labels, summed counts over every read carrying that column)."""
    lab, cnt = {}, {}
    for r in reads:
        for col, lv in r.get("value_labels", {}).items():
            m = meaningful({norm(k): v for k, v in lv.items()})
            if not m:
                continue
            lab.setdefault(col, m)
            for k, n in (r.get("counts", {}).get(col) or {}).items():
                cnt.setdefault(col, {})
                cnt[col][k] = cnt[col].get(k, 0) + n
    return lab, cnt


def column_presence(reads):
    """col -> list of the meaningful labels each read carrying it had ({} = none).
    Reads logged without a column list (older hook) are returned as None."""
    pres = {}
    for r in reads:
        if "columns" not in r:
            return None
        lv = r.get("value_labels", {})
        for col in r["columns"]:
            pres.setdefault(col, []).append(meaningful({norm(k): v for k, v in (lv.get(col) or {}).items()}))
    return pres


def consistent_source(cov, col, lab, pres, src):
    """Empty string if every source column the script feeds into `cov` carries
    the same labels as `col` in every file read; else the reason it does not.
    Several files (one per study or wave) can feed one covariate, and a label
    set taken from one of them says nothing about the others."""
    if pres is None:
        return "harvest log predates the column list; re-run harvest.py --force for this script"
    adj, _ = source_links(src, cov)
    for name in {col} | adj:
        for got in pres.get(name, []):
            if got != lab[col]:
                if name == col:
                    return f"{col} is unlabelled or labelled differently in another file the script read"
                return f"the script also feeds {name} into {cov}, and it is not labelled like {col}"
    return ""


def pick_source(cov, vals, lab, src):
    """The labelled source column behind `cov`, or (None, why)."""
    adj, toks = source_links(src, cov)
    cands = []
    for col, m in lab.items():
        hit = [v for v in vals if v in m]
        if not hit:
            continue
        strength = 3 if col in adj else 2 if col.lower() == cov[4:].lower() else 1 if col in toks else 0
        frac = len(hit) / max(len(vals), 1)
        if frac < MIN_COVERAGE and strength < 3:
            continue
        cands.append((strength, frac, col))
    best = max((c[0] for c in cands), default=0)
    if adj and best < 3:
        return None, "script maps it to an unlabelled source column"
    named = [c for c in cands if c[0] == best and best > 0]
    if best == 3 and len(named) > 1:
        named = [max(named, key=lambda c: c[1])]
    if len(named) == 1:
        return named[0][2], ""
    if len(named) > 1:
        return None, "ambiguous source column: " + ",".join(sorted(c[2] for c in named)[:5])
    if len(cands) == 1 and len(vals) <= 20:
        return cands[0][2], ""
    if cands:
        return None, "ambiguous source column: " + ",".join(sorted(c[2] for c in cands)[:5])
    return None, "no labelled source column"


def assess(cov, info, labels, src_counts):
    """Decide one table x covariate pair. Returns (status, reason, unlabelled codes)."""
    vals = info.get("values")
    if vals is None:
        return "excluded", f"{info.get('n_unique')} distinct values: {NOT_CODED}", []
    substantive = {k: v for k, v in labels.items() if not MISSING_RX.match(v)}
    if not substantive:
        return "excluded", "source labels mark missing values only", []
    unlabelled = [v for v in vals if v not in labels]
    cov_frac = (len(vals) - len(unlabelled)) / max(len(vals), 1)
    if cov_frac < MIN_COVERAGE:
        return "excluded", f"only {cov_frac:.0%} of shipped codes are labelled", unlabelled
    shipped = info.get("counts") or {}
    if info.get("count_basis") != "ids":
        return "excluded", "shipped table has no id column to check the codes against", unlabelled
    if not src_counts:
        return "excluded", "no source counts to check the codes against", unlabelled
    over = [k for k, n in shipped.items() if n > src_counts.get(k, 0)]
    if over:
        return ("excluded", "shipped counts exceed source counts for code(s) " + ",".join(sorted(over, key=code_key))
                + ": the script recoded this column", unlabelled)
    people = sum(shipped.values())
    if people and unlabelled:
        worst = max(unlabelled, key=lambda k: shipped.get(k, 0))
        share = shipped.get(worst, 0) / people
        if share > MAX_UNLABELLED_SHARE:
            return ("excluded", f"code {worst} carries {share:.0%} of respondents and has no source label: "
                    "the label set does not describe this column", unlabelled)
    return "included", "", unlabelled


def build(logs, live, rules, script_dir, only=None, skip=frozenset()):
    rows, record, flagged = [], [], []
    for log in sorted(logs.glob("*.jsonl")):
        b = log.stem
        if only is not None and b not in only:
            continue
        script = script_dir / f"{b}.py"
        if not script.exists():
            continue
        src = script.read_text(errors="replace")
        reads, writes = load_log(log)
        lab, cnt = source_columns(reads)
        pres = column_presence(reads)
        if not reads:
            continue  # the hook saw no labelled file opened: this log settles nothing
        for table, w in sorted(writes.items()):
            if table not in live or (b, table) in skip:
                continue
            for cov, info in sorted(w["covs"].items()):
                vals = info.get("values")
                if vals is not None and (not vals or not is_num(vals)):
                    # Label strings or text ship already: nothing to label. Recorded
                    # so audit_gaps.py can tell "looked, nothing owed" from "never
                    # looked" (it called endeshaw_2026, ghulman_2025 and perttula_2026
                    # never_examined until 2026-11-26).
                    record.append(dict(table=table, covariate=cov, script=f"data/{b}.py", source_column="",
                                       status="text", reason="shipped as label text; nothing to label",
                                       n_codes=len(vals or []), n_labelled=0, unlabelled_codes=""))
                    continue
                col, why = pick_source(cov, vals or [], lab, src) if vals is not None else (None, "")
                if col is None:
                    # Always recorded: a pair dropped in silence made its table read
                    # as never_examined in audit_gaps.py, harvested or not.
                    if vals is None or len(vals) > MAX_CODES or NUMBER_NAME_RX.search(cov):
                        why = f"{info.get('n_unique') or len(vals)} distinct values: {NOT_CODED}"
                    elif not why.startswith("ambiguous"):
                        why = NO_LABELS
                    record.append(dict(table=table, covariate=cov, script=f"data/{b}.py", source_column="",
                                       status="excluded", reason=why,
                                       n_codes=info.get("n_unique") if vals is None else len(vals),
                                       n_labelled=0, unlabelled_codes=""))
                    continue
                labels = lab[col]
                status, reason, unl = assess(cov, info, labels, cnt.get(col))
                if status == "included":
                    why = consistent_source(cov, col, lab, pres, src)
                    if why:
                        status, reason = "excluded", why
                shipped = [v for v in vals if v in labels]
                if status == "included":
                    decision = institution_decision(table, cov, rules)
                    if decision is None and institution_flag(cov, {k: labels[k] for k in shipped}):
                        decision = "withhold"
                        reason = "looks like named institutions; not reviewed in institutions.csv, withheld until it is"
                        flagged.append((table, cov))
                    if decision == "withhold":
                        status = "withheld"
                        reason = reason or "institution names withheld (institutions.csv)"
                    for k in sorted(shipped, key=code_key):
                        rows.append(dict(table=table, covariate=cov, code=k,
                                         label=WITHHELD_LABEL if status == "withheld" else labels[k]))
                record.append(dict(table=table, covariate=cov, script=f"data/{b}.py", source_column=col,
                                   status=status, reason=reason, n_codes=len(vals),
                                   n_labelled=len(shipped), unlabelled_codes="|".join(sorted(unl, key=code_key))))
    rows.sort(key=lambda r: (r["table"], r["covariate"], code_key(r["code"])))
    record.sort(key=lambda r: (r["table"], r["covariate"]))
    return rows, record, flagged


def write_csv(path, rows, cols):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def read_csv(path):
    if not path.exists():
        return []
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def carry_over(rows, record, old_rows, old_record, live):
    """Keep the committed rows of live tables this build has nothing on.

    Harvest logs are machine-local, so a table harvested elsewhere has no log
    here; rebuilding without this would delete its labels. Returns the tables kept."""
    have = {r["table"] for r in record}
    kept = {r["table"] for r in old_record if r["table"] in live} - have
    rows += [r for r in old_rows if r["table"] in kept]
    record += [r for r in old_record if r["table"] in kept]
    rows.sort(key=lambda r: (r["table"], r["covariate"], code_key(r["code"])))
    record.sort(key=lambda r: (r["table"], r["covariate"]))
    return kept


def logged_tables(logs, stems):
    """Tables each named script's harvest log wrote; exits if a log is missing."""
    out = set()
    for b in stems:
        log = logs / f"{b}.jsonl"
        if not log.exists():
            sys.exit(f"no harvest log for {b} in {logs}: run harvest.py --commit HEAD {b} first")
        out |= set(load_log(log)[1])
    return out


def build_pending(logs, stems, live, rules, script_dir):
    """Rows and coverage records for the named scripts' tables that are not live yet."""
    tables = logged_tables(logs, stems) - live
    rows, record, flagged = build(logs, tables, rules, script_dir, only=set(stems))
    add_manual(rows, record, read_manual(HERE / "manual.csv"), tables)
    return tables, rows, record, flagged


def merge_pending(tables, rows, record, pending=PENDING, pending_coverage=PENDING_COVERAGE):
    """Replace whatever pending.csv / pending_coverage.csv held for `tables`."""
    keep = [r for r in read_csv(pending) if r["table"] not in tables] + rows
    keep_rec = [r for r in read_csv(pending_coverage) if r["table"] not in tables] + record
    keep.sort(key=lambda r: (r["table"], r["covariate"], code_key(r["code"])))
    keep_rec.sort(key=lambda r: (r["table"], r["covariate"]))
    write_csv(pending, keep, COLUMNS)
    write_csv(pending_coverage, keep_rec, COVERAGE_COLUMNS)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--logs", type=Path, default=DEFAULT_LOGS)
    ap.add_argument("--out", type=Path, default=REPO / "metadata" / "covariate_labels.csv")
    ap.add_argument("--coverage", type=Path, default=HERE / "coverage.csv")
    ap.add_argument("--pending", nargs="+", metavar="STEM",
                    help="build only these scripts' not-yet-live tables, into pending.csv and "
                         "pending_coverage.csv (the live files are not touched)")
    a = ap.parse_args(argv)
    live = read_live(REPO / "metadata" / "metadata.csv")
    rules = read_institutions(HERE / "institutions.csv")
    if a.pending:
        tables, rows, record, flagged = build_pending(a.logs, a.pending, live, rules, REPO / "data")
        merge_pending(tables, rows, record)
        print(f"{len(tables)} not-yet-live table(s); {len(rows)} label rows and {len(record)} coverage "
              f"rows -> {PENDING.name}, {PENDING_COVERAGE.name}")
        for t, c in sorted(set(flagged)):
            print(f"REVIEW: {t} {c} looks like named institutions; withheld. Add a line to institutions.csv.",
                  file=sys.stderr)
        return
    skip = other_writers(a.logs, read_live_covs(REPO / "metadata" / "metadata.csv"))
    for b, t in sorted(skip):
        print(f"{t}: data/{b}.py also writes this name, but with other columns than the live table; ignored")
    rows, record, flagged = build(a.logs, live, rules, REPO / "data", skip=skip)
    add_manual(rows, record, read_manual(HERE / "manual.csv"), live)
    kept = carry_over(rows, record, read_csv(REPO / "metadata" / "covariate_labels.csv"),
                      read_csv(HERE / "coverage.csv"), live)
    if kept:
        print(f"{len(kept)} table(s) with no harvest log here keep their committed rows")
    write_csv(a.out, rows, COLUMNS)
    write_csv(a.coverage, record, COVERAGE_COLUMNS)
    pairs = {(r["table"], r["covariate"]) for r in rows}
    print(f"{len(rows)} rows, {len({t for t, _ in pairs})} tables, {len(pairs)} table x covariate pairs "
          f"-> {a.out}")
    for t, c in sorted(set(flagged)):
        print(f"REVIEW: {t} {c} looks like named institutions; withheld. Add a line to institutions.csv.",
              file=sys.stderr)


if __name__ == "__main__":
    main()
