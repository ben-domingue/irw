"""Checks for conjoint-experiment tables (the `irw_conjoint` source).

A conjoint table does not have the core layout. There is no `item` or `resp`:
one row is one respondent x task x profile, with the profile's attribute levels
in `attr_` columns and the answers in `choice` and/or `rating`. The layout is the
draft conjoint standard, written down in `data/conjoint/README.md`. Its rules are
numbered J1-J9 so they cannot be confused with the core standard's C1-C7.

The core checks (`validate_file`) would fail every one of these tables on C1, so
`red_up` runs this module instead for the `conj` source. It replaces the R
checker the first conjoint tables were built with (data/conjoint/check_conj.R),
so the rules live in one place.

    python3 -m irw_validate.conjoint table.csv [table.csv ...]

Exit codes as for `irw-validate`: 0 ok, 1 something blocks, 2 bad input.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from .extra import MIN_IDS, check_name
from .model import Finding, Report
from .pii import check_pii

REQUIRED = ("id", "task", "profile")
#: Named columns a conjoint table may carry besides the prefixed ones.
NAMED = {"id", "task", "profile", "choice", "rating"}
PREFIXES = ("attr_", "attrpos_", "cov_", "trial_", "choice_", "rating_")
OUTCOME = re.compile(r"^(choice|rating)(_.+)?$")
CHOICE = re.compile(r"^choice(_.+)?$")
#: The reserved attr_ value for an attribute the design left off a profile (data/conjoint/README.md).
NOT_SHOWN = "(not shown)"
#: Column names that usually mean an identifier or a location was kept. A hint,
#: not a rule: the README's intake rules say to strip these at ingest.
PII = re.compile(r"(^|_)(ip(_?address)?|lat(itude)?|lon(gitude)?|lng|gps|prolific(_?id)?|"
                 r"worker(_?id)?|mturk(_?id)?|email|response_?id|respondent_?id_raw)($|_)", re.I)


#: Reserved covariates with fixed codings, and older names that map to them.
GENDER_VALUES = {"female", "male", "other"}
DEPRECATED_COV = {"cov_female": "cov_gender", "cov_male": "cov_gender", "cov_sex": "cov_gender",
                  "cov_educ": "cov_education", "cov_pid": "cov_party_id", "cov_pid3": "cov_party_id",
                  "cov_pid7": "cov_party_id7", "cov_partyid": "cov_party_id",
                  "cov_birthyr": "cov_birth_year", "cov_agegroup": "cov_age_group"}


def optout_column(choice: str) -> str:
    """The opt-out flag of a choice column: choice -> trial_optout, choice_vote -> trial_optout_vote."""
    return "trial_optout" + choice[len("choice"):]


def _level_problems(df, cols, outcomes, opt_out):
    """J9: each fact sits at one level (respondent, task, profile). -> [(check, severity, message, details)]

    The table stores respondent and task facts once per profile row, so nothing in
    the layout stops the copies from disagreeing; these checks do (#3681).
    """
    import pandas as pd
    out = []
    by_task = df.groupby(["id", "task"], sort=False)
    by_id = df.groupby("id", sort=False)
    for groups, prefix, unit in ((by_task, "trial_", "task"), (by_id, "cov_", "respondent")):
        bad = {}
        for c in (c for c in cols if c.startswith(prefix)):
            n = int((groups[c].nunique(dropna=False) > 1).sum())
            if n:
                bad[c] = n
        if bad:
            out.append(("conj_levels", "error",
                        f"[J9] {prefix}* column(s) that vary within a {unit}: "
                        + ", ".join(f"{c} ({n} {unit}s)" for c, n in bad.items()), tuple(bad)))
    sizes = by_task.size().value_counts().sort_index()
    if len(sizes) > 1:
        out.append(("conj_levels", "warn",
                    "[J9] tasks differ in their number of profile rows ("
                    + ", ".join(f"{int(v)} tasks with {int(k)}" for k, v in sizes.items())
                    + "): fine only if the design varied it; otherwise profiles that were shown are missing", ()))

    keys = [df["id"], df["task"]]
    for c in (c for c in outcomes if CHOICE.match(c)):
        flag = optout_column(c)
        chosen = pd.to_numeric(df[c], errors="coerce").groupby(keys).sum(min_count=1)
        if flag not in cols:
            # With one profile per task, rejecting it is the opt-out: the flag would be 1 - choice.
            if (opt_out or {}).get(c) == "yes" and sizes.index.max() > 1:
                out.append(("conj_optout", "warn",
                            f"[J9] {c}: the design had an opt-out but the table has no {flag} "
                            "(1 = took the opt-out, 0 = chose a profile, NA = did not answer)", (c,)))
            continue
        v = pd.to_numeric(df[flag], errors="coerce")
        if (df[flag].notna() & ~v.isin([0, 1])).any():
            out.append(("conj_optout", "error", f"[J9] {flag} must be 1, 0 or missing", (flag,)))
            continue
        f = v.groupby(keys).first()
        wrong = int(((f == 1) & (chosen != 0)).sum() + ((f == 0) & (chosen != 1)).sum()
                    + (f.isna() & chosen.notna()).sum())
        if wrong:
            out.append(("conj_optout", "error",
                        f"[J9] {flag} disagrees with {c} in {wrong} tasks: 1 needs {c} = 0 on every profile, "
                        f"0 needs one chosen profile, NA needs {c} = NA", (flag,)))
    if "trial_optout" in cols and "choice" not in cols:
        out.append(("conj_optout", "error",
                    "[J9] trial_optout describes `choice`, which this table does not have; the flag for "
                    "choice_<name> is trial_optout_<name>", ("trial_optout",)))
    if "trial_answered" in cols and outcomes:
        answered = df[outcomes].notna().any(axis=1).groupby(keys).any()
        v = pd.to_numeric(df["trial_answered"], errors="coerce")
        wrong = int((v.groupby(keys).first() != answered.astype(int)).sum())
        if wrong or not v.isin([0, 1]).all():
            out.append(("conj_optout", "error",
                        f"[J9] trial_answered must be 1 when any outcome of the task is answered and 0 "
                        f"otherwise ({wrong} tasks disagree)", ("trial_answered",)))
    return out


def _reserved_cov_problems(df, cols):
    """(column, problem) for reserved covariates whose values break their coding."""
    import pandas as pd
    out = []
    if "cov_gender" in cols:
        bad = sorted(set(df["cov_gender"].dropna().astype(str)) - GENDER_VALUES)
        if bad:
            out.append(("cov_gender", f"values must be female/male/other or missing (also {bad[:5]})"))
    for c in ("cov_age", "cov_birth_year", "cov_duration_sec"):
        if c in cols and not pd.api.types.is_numeric_dtype(df[c]) and df[c].notna().any():
            out.append((c, "must be numeric"))
    if "cov_age" in cols and pd.api.types.is_numeric_dtype(df["cov_age"]):
        a = df["cov_age"].dropna()
        if len(a) and (a.min() < 10 or a.max() > 120):
            out.append(("cov_age", f"is age in years; observed {a.min()}-{a.max()}"))
    for c in cols:
        if c == "cov_attention_pass" or c.startswith("cov_attention_pass_"):
            bad = sorted(set(pd.to_numeric(df[c], errors="coerce").dropna()) - {0, 1})
            if bad or (df[c].notna() & pd.to_numeric(df[c], errors="coerce").isna()).any():
                out.append((c, "must be 1 (passed), 0 (failed) or missing"))
    for c in ("cov_education", "cov_party_id", "cov_party_id7", "cov_age_group"):
        if c in cols and pd.api.types.is_numeric_dtype(df[c]) and df[c].notna().any():
            out.append((c, "holds codes; it is the answer text"))
    return out


def _f(check: str, severity: str, message: str, table: str, details: tuple = ()) -> Finding:
    return Finding(check, severity, message, table=table, group="conjoint", details=details)


def validate_conjoint_frame(df, *, label: str = "", opt_out: dict | None = None) -> Report:
    """Check one conjoint table against rules J1-J9 and the intake floor.

    `opt_out` maps a choice column to its design_outcomes.csv value (yes/no/unknown).
    The table alone cannot say whether a task with no chosen profile is an opt-out,
    so without it (standalone use) such tasks only warn. red_up passes it: "no"
    makes them an error, "yes" allows them, "unknown" keeps the warning. A
    trial_optout column (J9) states the opt-out in the table, and also ends the warning.
    """
    table = Path(label).stem if label else ""
    report = Report(label=label, profile="upload", kind="conjoint")
    out = report.findings
    cols = list(df.columns)
    report.checks_run = ["conj_required_columns", "conj_duplicates", "conj_outcomes",
                         "conj_choice", "conj_rating", "conj_attributes", "conj_columns",
                         "conj_pii_hint", "conj_levels", "conj_optout", "sample_floor"]

    # J1: rows and keys
    missing = [c for c in REQUIRED if c not in cols]
    if missing:
        out.append(_f("conj_required_columns", "error",
                      f"[J1] missing required column(s): {', '.join(missing)}", table))
    else:
        for c in REQUIRED:
            n = int(df[c].isna().sum())
            if n:
                out.append(_f("conj_required_columns", "error", f"[J1] {n} rows with no {c}", table))
        # J2: one row per respondent x task x profile
        dup = int(df.duplicated(list(REQUIRED)).sum())
        if dup:
            out.append(_f("conj_duplicates", "error",
                          f"[J2] {dup} duplicated id-task-profile rows", table))
        # J2: profile is the position within the task, counted from 1 (1 = left or first).
        # A 0-based or negative index shifts every position by one (weaver_2021, #3547).
        import pandas as pd
        prof = pd.to_numeric(df["profile"], errors="coerce")
        bad = int(((prof < 1) | (prof % 1 != 0)).sum())
        if bad:
            out.append(_f("conj_duplicates", "error",
                          f"[J2] {bad} rows with a profile index that is not a whole number from 1 "
                          "(1 = left or first profile)", table))
        pt = df.groupby(["id", "task"]).size().value_counts().sort_index()
        report.stats["profiles_per_task"] = {int(k): int(v) for k, v in pt.items()}

    # J3: outcomes
    outcomes = [c for c in cols if OUTCOME.match(c)]
    if not outcomes:
        out.append(_f("conj_outcomes", "error",
                      "[J3] no outcome column (choice, rating, choice_<name>, rating_<name>)", table))
    for c in outcomes:
        vals = df[c].dropna()
        if CHOICE.match(c):
            bad = sorted(set(vals.unique()) - {0, 1})
            if bad:
                out.append(_f("conj_choice", "error", f"[J3] {c} is not 0/1 (also {bad[:5]})", table))
            elif not missing:
                # A choice is answered on every profile of a task or on none: one profile
                # at NA and the other at 0 is a lost answer, not an opt-out.
                g = df[c].notna().groupby([df["id"], df["task"]])
                k, n = g.sum(), g.size()
                mixed = (k > 0) & (k < n)
                if mixed.any():
                    out.append(_f("conj_choice", "error",
                                  f"[J3] {c}: {int(mixed.sum())} tasks with a choice on some profiles "
                                  "but not others", table))
                s = df[c].groupby([df["id"], df["task"]]).sum()[(k == n) & (n > 0)]
                many, none = int((s > 1).sum()), int((s == 0).sum())
                if many:
                    out.append(_f("conj_choice", "error",
                                  f"[J3] {c}: {many} tasks with more than one chosen profile", table))
                design = (opt_out or {}).get(c, "unknown")
                if none and design == "no":
                    out.append(_f("conj_choice", "error",
                                  f"[J3] {c}: {none} tasks with no chosen profile, but "
                                  "design_outcomes.csv says the design had no opt-out (opt_out=no)", table))
                elif none and design != "yes" and optout_column(c) not in cols:
                    out.append(_f("conj_choice", "warn",
                                  f"[J3] {c}: {none} tasks with no chosen profile -- valid only "
                                  "when the design offered an opt-out; say so in the script header "
                                  "and the processing note", table))
        else:
            import pandas as pd  # deferred like core: red_up imports this module without pandas
            if not pd.api.types.is_numeric_dtype(df[c]):
                out.append(_f("conj_rating", "error", f"[J3] {c} is not numeric", table))
    if outcomes and not missing:
        # A task that was shown but not answered keeps its rows, every outcome NA (#3681).
        # Counted, not warned about: it is how break-off and non-response are stored.
        rowna = df[outcomes].isna().all(axis=1)
        report.stats["n_unanswered_tasks"] = int(rowna.groupby([df["id"], df["task"]]).all().sum())
        # J9: facts at one level agree across the rows that repeat them
        for check, severity, msg, details in _level_problems(df, cols, outcomes, opt_out):
            out.append(_f(check, severity, msg, table, details))

    # J4: attributes, as displayed text
    attrs = [c for c in cols if c.startswith("attr_")]
    if len(attrs) < 2:
        out.append(_f("conj_attributes", "error", f"[J4] {len(attrs)} attr_ column(s); at least 2", table))
    empty = [c for c in attrs if df[c].isna().all()]
    if empty:
        out.append(_f("conj_attributes", "error", f"[J4] attr_ column(s) entirely missing: {', '.join(empty)}",
                      table, tuple(empty)))
    import pandas as pd
    # A profile without an attribute is the reserved text NOT_SHOWN, never a blank:
    # a blank cannot say whether the design hid the attribute or the source lost it.
    blank = [c for c in attrs if c not in empty and df[c].isna().any()]
    if blank:
        out.append(_f("conj_attributes", "error",
                      f"[J4] blank attr_ cell(s) in {', '.join(blank)}: an attribute left off a profile by "
                      f"design is the text '{NOT_SHOWN}'; a level missing in the source means dropping that task",
                      table, tuple(blank)))
    def _variant(col):
        v = df[col].dropna().astype(str)
        return (v.str.contains(r"not\s*(?:shown|displayed)", case=False) & (v != NOT_SHOWN)).any()
    variant = [c for c in attrs if c not in empty and not pd.api.types.is_numeric_dtype(df[c]) and _variant(c)]
    if variant:
        out.append(_f("conj_attributes", "warn",
                      f"[J4] attr_ column(s) with a 'not shown' variant: {', '.join(variant)}; the reserved text is "
                      f"exactly '{NOT_SHOWN}'", table, tuple(variant)))
    # attr_<name>_code holds the deposit's codes because no source gives the displayed
    # text (#3474); codes are what it promises, so it is not warned about.
    coded = [c for c in attrs if c not in empty and not c.endswith("_code")
             and pd.api.types.is_numeric_dtype(df[c])
             and df[c].dropna().nunique() > 1 and (df[c].dropna() % 1 == 0).all()
             and df[c].dropna().max() <= 20]
    if coded:
        out.append(_f("conj_attributes", "warn",
                      f"[J4] attr_ column(s) look like numeric codes, not displayed text: "
                      f"{', '.join(coded)}. Fine if the levels really are numbers (an age, a size); codes with no "
                      f"source for the text take a _code suffix (attr_<name>_code).",
                      table, tuple(coded)))

    # J7: column names
    undefined = [c for c in cols if c not in NAMED and not c.startswith(PREFIXES)]
    if undefined:
        out.append(_f("conj_columns", "error",
                      f"[J7] column(s) with no defined meaning: {', '.join(undefined)}",
                      table, tuple(undefined)))
    # J8: reserved respondent covariates (data/conjoint/README.md, "Respondent covariates")
    for c, msg in _reserved_cov_problems(df, cols):
        out.append(_f("conj_reserved_cov", "error", f"[J8] {c}: {msg}", table, (c,)))
    old = [c for c in cols if c in DEPRECATED_COV]
    if old:
        out.append(_f("conj_reserved_cov", "warn",
                      "[J8] covariate name(s) with a reserved equivalent: "
                      + ", ".join(f"{c} -> {DEPRECATED_COV[c]}" for c in old)
                      + " (map the codes to the reserved coding from the codebook)", table, tuple(old)))
    if "trial_repeat_of" in cols:
        r = df["trial_repeat_of"].dropna()
        if len(r) and not (pd.to_numeric(r, errors="coerce") % 1 == 0).all():
            out.append(_f("conj_columns", "error", "[J8] trial_repeat_of must hold task numbers", table))
    pii = [c for c in cols if PII.search(c)]
    if pii:
        out.append(_f("conj_pii_hint", "warn",
                      f"column name(s) suggest an identifier or a location: {', '.join(pii)}. "
                      "Platform IDs, IP addresses and coordinates are stripped at ingest.",
                      table, tuple(pii)))

    # intake policy
    if "id" in cols:
        n = int(df["id"].nunique())
        report.stats["n_respondents"] = n
        # Respondents who answered nothing are kept, but do not count towards the floor.
        if outcomes:
            n = int(df.loc[df[outcomes].notna().any(axis=1), "id"].nunique())
        if n < MIN_IDS:
            out.append(_f("sample_floor", "warn",
                          f"{n} unique ids with an answer; IRW intake policy sets a flat floor of {MIN_IDS}", table))
    report.stats["n_rows"] = int(len(df))
    out.extend(check_name(table))
    # The write-path PII screen (#3227). The registry had no PII check for any
    # family, so a table arriving by any route other than automated-finding
    # triage reached Redivis unscreened; see irw_validate/pii.py for why a
    # value match fails and a name match warns.
    _findings, _checks = check_pii(df, report.label or "")
    report.checks_run.extend(_checks)
    report.findings.extend(_findings)
    return report


def validate_conjoint_file(path, *, label: str | None = None, opt_out: dict | None = None) -> Report:
    import pandas as pd
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(path)
    # Only an empty cell is missing: "None" and "NA" are displayed levels in some designs
    # (no sanctions, no scandal), and pandas would otherwise read them as missing.
    df = pd.read_csv(path, low_memory=False, keep_default_na=False, na_values=[""])
    return validate_conjoint_frame(df, label=label or str(path), opt_out=opt_out)


def main(argv=None) -> int:
    paths = (argv if argv is not None else sys.argv[1:])
    if not paths:
        print(__doc__.strip().splitlines()[0])
        print("usage: python3 -m irw_validate.conjoint table.csv [...]")
        return 2
    worst = 0
    for p in paths:
        try:
            r = validate_conjoint_file(p)
        except (FileNotFoundError, ValueError) as exc:
            print(f"{p}: cannot read ({exc})")
            worst = max(worst, 2)
            continue
        status = "blocked" if r.errors else "passes"
        print(f"{p}: {status} (conjoint draft standard; {r.stats.get('n_respondents', '?')} respondents, "
              f"{r.stats.get('n_rows', '?')} rows)")
        for f in r.findings:
            print(f"  {f.severity.upper():5} {f.check:22} {f.message}")
        if r.errors:
            worst = max(worst, 1)
    return worst


if __name__ == "__main__":
    sys.exit(main())
