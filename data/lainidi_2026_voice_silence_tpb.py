#!/usr/bin/env python3
# Source: https://figshare.com/articles/dataset/35134597
# DOI: 10.6084/m9.figshare.35134597 (data)
#   Lainidi O, O'Connor D, Keyworth C (2026). Dataset and Questionnaire for: Predicting employee silence and voice
#   using the Theory of Planned Behaviour: a prospective study among UK healthcare workers [Data set]. figshare.
# License: CC BY 4.0 (figshare record)
# Data: "TPB 2026 study data.xlsx", sheet Data: 335 UK healthcare workers at baseline (T1), 308 of them at the
#   four-week follow-up (T2). The workbook's "Variable codebook" sheet gives every Qualtrics item (T1_QIDxx_k /
#   T2_QIDxx_k), its wording and its response coding; the deposit also carries the questionnaire and scoring docx.
#   The many derived columns (scale means, winsorised and centred scores, interactions, eligibility flags) are not
#   carried.
# Tables, item = the Qualtrics code without its wave prefix (QID59_1 at both waves), wave = t1 / t2. Per the codebook:
#   voice block -- _voice_attitude (QID53_1-6, semantic differentials, 1-7), _voice_injunctive_norm (QID55, "My
#   immediate manager expects me to voice ..."), _voice_descriptive_norm (QID56), _voice_moral_norm (QID57),
#   _voice_control (QID58, perceived behavioural control: autonomy and capacity), _voice_intention (QID59, T1 and T2),
#   _voice_intent_certainty (QID60, T1 and T2), all 1-7; the silence block mirrors it (QID64-QID70); _burnout (QID21_1-
#   12, 1 = Never .. 5 = Always); _voice_situations / _silence_situations (QID52 / QID63, the five situation types in
#   which the worker voiced / stayed silent, 1 = None of them .. 5 = All of them; T1 and T2). The single items QID48,
#   QID51, QID62 and the T2 consent item QID78 are not carried.
# Covariates: cov_age (years), cov_female, cov_clinical, cov_hospital (0/1 as coded in the codebook).
# Screens: no timestamp column; whole-row duplicate count pinned below.
# PII: none.
# Item text: in the Variable codebook sheet (English stems + anchors); not shipped this batch.
import io
import re
import sys
from pathlib import Path

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
from irw_validate._checks import run_qc  # noqa: E402

OUT = REPO_ROOT / "automated_finding" / "irw_output"
OUT.mkdir(parents=True, exist_ok=True)
URL = 'https://ndownloader.figshare.com/files/71934598'
N_ROWS = 643
EXPECTED_DUP_ROWS = 0
ID_COL = 'case_id'
WAVE_COL = 'wave_label'
COVS = {'age': 'cov_age', 'clinical': 'cov_clinical', 'female': 'cov_female', 'hospital': 'cov_hospital'}
COV_MAPS = {}
BLOCKS = {'lainidi_2026_voice_attitude': ['QID53_1', 'QID53_2', 'QID53_3', 'QID53_4', 'QID53_5', 'QID53_6'],
 'lainidi_2026_voice_injunctive_norm': ['QID55_1', 'QID55_2', 'QID55_3', 'QID55_4', 'QID55_5', 'QID55_6'],
 'lainidi_2026_voice_descriptive_norm': ['QID56_1', 'QID56_2', 'QID56_3', 'QID56_4', 'QID56_5', 'QID56_6'],
 'lainidi_2026_voice_moral_norm': ['QID57_1', 'QID57_2', 'QID57_3'],
 'lainidi_2026_voice_control': ['QID58_1', 'QID58_2', 'QID58_3', 'QID58_4', 'QID58_5', 'QID58_6'],
 'lainidi_2026_voice_intention': ['QID59_1', 'QID59_2', 'QID59_3'],
 'lainidi_2026_voice_intent_certainty': ['QID60_1', 'QID60_2', 'QID60_3'],
 'lainidi_2026_burnout': ['QID21_1',
                          'QID21_2',
                          'QID21_3',
                          'QID21_4',
                          'QID21_5',
                          'QID21_6',
                          'QID21_7',
                          'QID21_8',
                          'QID21_9',
                          'QID21_10',
                          'QID21_11',
                          'QID21_12'],
 'lainidi_2026_silence_attitude': ['QID64_1', 'QID64_2', 'QID64_3', 'QID64_4', 'QID64_5', 'QID64_6'],
 'lainidi_2026_silence_injunctive_norm': ['QID65_1', 'QID65_2', 'QID65_3', 'QID65_4', 'QID65_5', 'QID65_6'],
 'lainidi_2026_silence_descriptive_norm': ['QID66_1', 'QID66_2', 'QID66_3', 'QID66_4', 'QID66_5', 'QID66_6'],
 'lainidi_2026_silence_moral_norm': ['QID67_1', 'QID67_2', 'QID67_3'],
 'lainidi_2026_silence_control': ['QID68_1', 'QID68_2', 'QID68_3', 'QID68_4', 'QID68_5', 'QID68_6'],
 'lainidi_2026_silence_intention': ['QID69_1', 'QID69_2', 'QID69_3'],
 'lainidi_2026_silence_intent_certainty': ['QID70_1', 'QID70_2', 'QID70_3'],
 'lainidi_2026_voice_situations': ['QID52_1', 'QID52_2', 'QID52_3', 'QID52_4', 'QID52_5'],
 'lainidi_2026_silence_situations': ['QID63_1', 'QID63_2', 'QID63_3', 'QID63_4', 'QID63_5']}
# (lo, hi) response range per table
RANGES = {'lainidi_2026_voice_attitude': (1, 7),
 'lainidi_2026_voice_injunctive_norm': (1, 7),
 'lainidi_2026_voice_descriptive_norm': (1, 7),
 'lainidi_2026_voice_moral_norm': (1, 7),
 'lainidi_2026_voice_control': (1, 7),
 'lainidi_2026_voice_intention': (1, 7),
 'lainidi_2026_voice_intent_certainty': (1, 7),
 'lainidi_2026_burnout': (1, 5),
 'lainidi_2026_silence_attitude': (1, 7),
 'lainidi_2026_silence_injunctive_norm': (1, 7),
 'lainidi_2026_silence_descriptive_norm': (1, 7),
 'lainidi_2026_silence_moral_norm': (1, 7),
 'lainidi_2026_silence_control': (1, 7),
 'lainidi_2026_silence_intention': (1, 7),
 'lainidi_2026_silence_intent_certainty': (1, 7),
 'lainidi_2026_voice_situations': (1, 5),
 'lainidi_2026_silence_situations': (1, 5)}
# source columns deliberately not shipped, with the reason
NOT_CARRIED = {}

QIDS = ["QID53", "QID55", "QID56", "QID57", "QID58", "QID59", "QID60", "QID21", "QID64", "QID65", "QID66", "QID67",
        "QID68", "QID69", "QID70", "QID52", "QID63"]


def load(content):
    d = pd.read_excel(io.BytesIO(content), sheet_name="Data")
    d.columns = [str(c).strip() for c in d.columns]
    assert len(d) == 335 and d["case_id"].is_unique
    out = []
    for w in ("T1", "T2"):
        keep = {c: c[3:] for c in d.columns if c.startswith(w + "_QID") and c.split("_")[1] in QIDS}
        x = d[["case_id", "age", "female", "clinical", "hospital"] + list(keep)].rename(columns=keep)
        x["wave_label"] = w.lower()
        x = x[x[list(keep.values())].notna().any(axis=1)]   # a T2 row with no answers (non-completer) is not a wave
        out.append(x)
    return pd.concat(out, ignore_index=True)


def prep(d):
    return d


def slug(v):
    """lower-case snake form of a text covariate value"""
    return v if pd.isna(v) else re.sub(r"[^0-9a-z]+", "_", str(v).strip().lower()).strip("_")


def main():
    r = requests.get(URL, timeout=300, headers={"User-Agent": "irw-pipeline/1.0"})
    r.raise_for_status()
    d = load(r.content)
    assert len(d) == N_ROWS, len(d)
    d = prep(d)
    dups = int(d.drop(columns=[c for c in (ID_COL,) if c], errors="ignore").duplicated().sum())
    assert dups == EXPECTED_DUP_ROWS, ("whole-row duplicate submissions", dups)
    if ID_COL:
        assert not d.duplicated([ID_COL] + ([WAVE_COL] if WAVE_COL else [])).any(), "duplicate ids"
        d["id"] = d[ID_COL]
    else:
        assert not WAVE_COL
        d["id"] = range(1, len(d) + 1)
    if WAVE_COL:
        d["wave"] = d[WAVE_COL]
    for src, cov in COVS.items():
        if cov in COV_MAPS:
            d[cov] = d[src].map(COV_MAPS[cov])
            assert d[cov].notna().sum() == d[src].notna().sum(), (cov, set(d[src].dropna()) - set(COV_MAPS[cov]))
        elif pd.api.types.is_numeric_dtype(d[src]):
            d[cov] = d[src]
        else:
            d[cov] = d[src].map(slug)
    covs = (["wave"] if WAVE_COL else []) + list(COVS.values())
    items_all = [c for v in BLOCKS.values() for c in v]
    assert len(items_all) == len(set(items_all)), "item in two tables"
    used = set(items_all) | set(COVS) | set(NOT_CARRIED) | {ID_COL, "id", WAVE_COL} | set(covs)
    unbalanced = [c for c in d.columns if c not in used]
    assert not unbalanced, ("source columns neither shipped nor explained", unbalanced)
    shipped = set()
    total = 0
    for name, items in BLOCKS.items():
        assert len(name) <= 40 and name not in shipped, name
        assert all(c in d for c in items), [c for c in items if c not in d]
        lo, hi = RANGES[name]
        t = d[["id"] + covs + items].melt(id_vars=["id"] + covs, var_name="item", value_name="resp")
        t["resp"] = pd.to_numeric(t["resp"], errors="raise")
        t = t.dropna(subset=["resp"])
        assert t["resp"].between(lo, hi).all(), (name, sorted(t.resp.unique()))
        assert (t["resp"] % 1 == 0).all(), (name, "non-integer resp")
        t["resp"] = t["resp"].astype(int)
        t = t[["id", "item", "resp"] + covs].sort_values(["id", "item"])
        fails = [c for c in run_qc(t, permitted_values=range(lo, hi + 1)) if c.status == "fail"]
        assert not fails, (name, fails)
        shipped.add(name)
        t.to_csv(OUT / f"{name}.csv", index=False)
        total += len(t)
        print(name, len(t), t.id.nunique(), t.item.nunique())
    print("total responses", total)


if __name__ == "__main__":
    main()
