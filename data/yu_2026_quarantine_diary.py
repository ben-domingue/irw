#!/usr/bin/env python3
# Source: https://doi.org/10.6084/m9.figshare.35307994
# DOI: 10.6084/m9.figshare.35307994
# Yu, G., Zheng, Y., Xu, Y., & Li, Y. (2026). Daily diary dataset on work, family life and well-being during COVID-19 quarantine in China [Data set]. figshare. https://doi.org/10.6084/m9.figshare.35307994
# Data: Quarantine_Diary_Data_Dictionary.xlsx
# License: CC BY 4.0 (stated in the deposit's DataCite record)
# Codebook: none
# Ten-day diary (wave = day 1 to 10) with a morning, an afternoon and an evening survey, and a baseline survey of the same 172 people; ids are the same in all tables. Answers run 1 (strongly disagree) to 7 (strongly agree); perceived success runs 1 to 10. The item code is the column name without the time of day, with underscores; the dictionary of the deposit gives the construct names. Scales with fewer than three items are not built. The occupation is not used. All answers are as given: the dictionary gives the wording and no reversed scoring.
# Item text: not shipped -- the data dictionary has the English and Chinese wording of published scales, with no grant found.
# PII: none in the file.
# id is the row position in the source file unless stated above; resp is as recorded unless stated above.

import hashlib
import os
import re
import sys
import urllib.request

import pandas as pd
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from irw_validate._checks import run_qc  # noqa: E402

OUT = os.path.join(ROOT, "automated_finding", "irw_output")
CACHE = os.path.join(ROOT, "automated_finding", "runs", "raw_cache", "yu_2026_quarantine_diary")
FILES = {
    'Quarantine_Diary_Data_Dictionary.xlsx': ('https://ndownloader.figshare.com/files/72572686',
        'd44eff9f201a37ee2255065695ea70b2e7ca4e37658610520fee1c110df2268f'),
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
    book = pd.read_excel(raw(list(FILES)[0]), sheet_name=["Diary data", "Baseline data"])
    diary, base = book["Diary data"], book["Baseline data"]
    for x in (diary, base):
        x.columns = [str(c).strip() for c in x.columns]
    base = base.reset_index(drop=True)
    ids = dict(zip(base["participant ID"], range(1, len(base) + 1)))
    assert len(ids) == 172 and set(diary["participant ID"]) == set(ids)
    base["id"], diary["id"] = base["participant ID"].map(ids), diary["participant ID"].map(ids)
    base["cov_gender"] = base["baseline gender"].map({1: "male", 2: "female"})
    base["cov_age"] = pd.to_numeric(base["baseline age"], errors="coerce")
    base["cov_tenure_years"] = pd.to_numeric(base["baseline work tenure"], errors="coerce")
    base["cov_education"] = base["baseline education"].map({1: "primary school", 2: "junior secondary school", 3: "senior secondary school", 4: "junior college", 5: "bachelor", 6: "postgraduate"})
    base["cov_supervisor"] = base["baseline supervisory position"].map({1: 1, 2: 0})
    covs = [c for c in base.columns if c.startswith("cov_")]
    diary = diary.merge(base[["id"] + covs], on="id")
    diary["wave"] = diary["DAY"]
    patterns = {"empowerment": "empowerment [a-z ]+", "mindfulness": "mindfulness [a-z ]+", "sensation seeking": "sensation seeking [a-z ]+", "emotional intelligence": "(self emotion appraisal|others emotion appraisal|use of emotion|regulation of emotion)", "time perspective": "(past|present|future oriented)[a-z ]* time perspective"}
    for time, construct, n, table in [('morning', 'insomnia symptom', 4, 'yu_2026_diary_am_insomnia_symptom'), ('morning', 'work rumination', 5, 'yu_2026_diary_am_work_rumination'), ('morning', 'emotional exhaustion', 3, 'yu_2026_diary_am_emotional_exhaustion'), ('morning', 'negative affect', 3, 'yu_2026_diary_am_negative_affect'), ('morning', 'physical symptoms', 5, 'yu_2026_diary_am_physical_symptoms'), ('morning', 'recovery state', 4, 'yu_2026_diary_am_recovery_state'), ('morning', 'recovery self efficacy', 6, 'yu_2026_diary_am_recovery_efficacy'), ('morning', 'reattachment', 5, 'yu_2026_diary_am_reattachment'), ('afternoon', 'emotional exhaustion', 3, 'yu_2026_diary_pm_emotional_exhaustion'), ('afternoon', 'negative affect', 3, 'yu_2026_diary_pm_negative_affect'), ('afternoon', 'interpersonal conflict', 3, 'yu_2026_diary_pm_conflict'), ('afternoon', 'loneliness', 3, 'yu_2026_diary_pm_loneliness'), ('afternoon', 'work engagement', 3, 'yu_2026_diary_pm_work_engagement'), ('afternoon', 'perceived success', 3, 'yu_2026_diary_pm_perceived_success'), ('evening', 'loneliness', 3, 'yu_2026_diary_eve_loneliness'), ('evening', 'perceived success', 3, 'yu_2026_diary_eve_perceived_success'), ('evening', 'work procrastination', 3, 'yu_2026_diary_eve_work_procrastination'), ('evening', 'time theft', 3, 'yu_2026_diary_eve_time_theft'), ('evening', 'interpersonal deviance', 3, 'yu_2026_diary_eve_deviance'), ('evening', 'task performance', 3, 'yu_2026_diary_eve_task_performance'), ('evening', 'subjective well being', 3, 'yu_2026_diary_eve_wellbeing'), ('evening', 'psychological detachment', 4, 'yu_2026_diary_eve_detachment'), ('baseline', 'workplace status', 5, 'yu_2026_diary_base_workplace_status'), ('baseline', 'job satisfaction', 6, 'yu_2026_diary_base_job_satisfaction'), ('baseline', 'subjective well being', 3, 'yu_2026_diary_base_wellbeing'), ('baseline', 'empowerment', 12, 'yu_2026_diary_base_empowerment'), ('baseline', 'cooperative norms', 3, 'yu_2026_diary_base_cooperative_norms'), ('baseline', 'perceived organizational support', 6, 'yu_2026_diary_base_org_support'), ('baseline', 'distributive justice', 5, 'yu_2026_diary_base_distributive_justice'), ('baseline', 'interactional justice', 5, 'yu_2026_diary_base_interactional_justice'), ('baseline', 'procedural justice', 3, 'yu_2026_diary_base_procedural_justice'), ('baseline', 'competitive psychological climate', 4, 'yu_2026_diary_base_competitive_climate'), ('baseline', 'work family segmentation preference', 4, 'yu_2026_diary_base_segmentation'), ('baseline', 'perceived overqualification', 9, 'yu_2026_diary_base_overqualification'), ('baseline', 'extraversion', 4, 'yu_2026_diary_base_extraversion'), ('baseline', 'conscientiousness', 4, 'yu_2026_diary_base_conscientiousness'), ('baseline', 'agreeableness', 4, 'yu_2026_diary_base_agreeableness'), ('baseline', 'openness', 4, 'yu_2026_diary_base_openness'), ('baseline', 'neuroticism', 4, 'yu_2026_diary_base_neuroticism'), ('baseline', 'self esteem', 6, 'yu_2026_diary_base_self_esteem'), ('baseline', 'general self efficacy', 3, 'yu_2026_diary_base_general_self_efficacy'), ('baseline', 'proactive personality', 10, 'yu_2026_diary_base_proactive_personality'), ('baseline', 'emotional intelligence', 16, 'yu_2026_diary_base_emot_intelligence'), ('baseline', 'self control', 13, 'yu_2026_diary_base_self_control'), ('baseline', 'mindfulness', 20, 'yu_2026_diary_base_mindfulness'), ('baseline', 'time perspective', 10, 'yu_2026_diary_base_time_perspective'), ('baseline', 'future time perspective', 10, 'yu_2026_diary_base_future_time'), ('baseline', 'chronotype morningness eveningness', 8, 'yu_2026_diary_base_morningness'), ('baseline', 'chronotype distinctness', 6, 'yu_2026_diary_base_distinctness'), ('baseline', 'time management', 6, 'yu_2026_diary_base_time_management'), ('baseline', 'sensation seeking', 8, 'yu_2026_diary_base_sensation_seeking'), ('baseline', 'leadership', 4, 'yu_2026_diary_base_leadership'), ('baseline', 'prestige', 9, 'yu_2026_diary_base_prestige'), ('baseline', 'dominance', 8, 'yu_2026_diary_base_dominance'), ('baseline', 'trait competitiveness', 4, 'yu_2026_diary_base_competitiveness'), ('baseline', 'resilience', 6, 'yu_2026_diary_base_resilience'), ('baseline', 'phone independence', 5, 'yu_2026_diary_base_phone_independence'), ('baseline', 'supervisor coworker support', 4, 'yu_2026_diary_base_work_support'), ('baseline', 'family friend support', 4, 'yu_2026_diary_base_family_support'), ('baseline', 'job burnout', 5, 'yu_2026_diary_base_job_burnout'), ('baseline', 'interpersonal conflict', 4, 'yu_2026_diary_base_conflict'), ('baseline', 'status threat', 3, 'yu_2026_diary_base_status_threat'), ('baseline', 'role conflict', 3, 'yu_2026_diary_base_role_conflict'), ('baseline', 'role clarity', 5, 'yu_2026_diary_base_role_clarity'), ('baseline', 'role overload', 5, 'yu_2026_diary_base_role_overload')]:
        x = base if time == "baseline" else diary
        items = {c: c.split(" ", 1)[1].replace(" ", "_") for c in x.columns if re.fullmatch(f"{time} {patterns.get(construct, construct)} \\d+", c)}
        assert len(items) == n, (time, construct, len(items))
        write(table, x, items, list(range(1, 11 if construct == "perceived success" else 8)), covs if time == "baseline" else ["wave"] + covs)


if __name__ == "__main__":
    main()
