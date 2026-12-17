#!/usr/bin/env python3
# Source: OSF project "Psychometric validation of the Japanese version of the
#   Compassion Scale (CS-J)", https://osf.io/kuap6/ (folder Datasets/, four
#   SPSS files: CSstudy1SPSSdatasetN573shared.sav, CSStudy2SPSSN590datasetShared
#   .sav, CSstudy3Time1N579spssdatasetShared.sav, CSstudy3TestRetestN417.sav).
# Data DOI: 10.17605/OSF.IO/KUAP6
# Paper: Miyagawa Y, Niiya Y (2024). Psychometric Validation of the Compassion
#   Scale in Japan (CS-J). Mindfulness. https://doi.org/10.1007/s12671-024-02389-4
# License: CC BY-SA 4.0 on the OSF node (OSF API, checked 2026-12-16).
#
# Three independently recruited samples of Japanese adults. The SPSS variable
#   NAMES are truncated Japanese item wording; the variable LABELS are the
#   authors' English item codes (CSkind1, SCselfjudgment2, ...), and those
#   labels are used as item names. The Japanese wording is not shipped.
#
# id = 100000 * study + the deposit's ID / no, so ids never collide across
#   studies and the same id is the same person across that study's tables.
#
# miyagawa_2024_cs: the CS-J (16 items, 1-5) from all three studies in one
#   table. The 16 Japanese item headers are identical across the four files
#   (checked), so administration is the same instrument. Study 3 adds a
#   test-retest: wave 1 = the 579 people at time 1, wave 2 = the 417 of them
#   who answered again (their time-1 answers in the retest file are identical
#   to the time-1 file, checked). cov_study = 1/2/3.
# Other instruments, one table each (study in brackets):
#   miyagawa_2024_scs        Self-Compassion Scale, 26 items, 1-5 [1]
#   miyagawa_2024_fcs        Fears of Compassion Scales as deposited: of self
#                            13, for others 7, from others 8 items, 1-5 [1]
#   miyagawa_2024_ceas       Compassionate Engagement and Action Scales as
#                            deposited: for self 7, for others 9, from
#                            others 10 items, 1-10 [1]
#   miyagawa_2024_srs18      Stress Response Scale-18, 0-3 [2]
#   miyagawa_2024_panas      PANAS, 20 items, 1-6 [2]
#   miyagawa_2024_swls       Satisfaction With Life Scale, 1-7 [2]
#   miyagawa_2024_ihs        Interdependent Happiness Scale, 9 items, 1-5 [2]
#   miyagawa_2024_pwb        Psychological well-being, 24 items, 1-6 [2]
#   miyagawa_2024_scs_sf     Self-Compassion Scale short form, 12 items [2]
#   miyagawa_2024_iri        empathic concern + perspective taking, 14 items,
#                            1-5 [3]
#   miyagawa_2024_altruism   altruism toward family/friends/strangers,
#                            21 items, 1-5 [3]
#   miyagawa_2024_forgiveness forgiveness of self and situations (9) and of
#                            others (5), 1-7 [3]
#   miyagawa_2024_maas       Mindful Attention Awareness Scale, 15 items, 1-6 [3]
#   miyagawa_2024_goals      compassionate (6) and self-image (12) goals, 1-5 [3]
#   miyagawa_2024_bidr       balanced inventory of desirable responding:
#                            self-deception (12), impression management (12),
#                            1-7 [3]
#
# KEYING: items ship RAW. The deposit also holds "...reverse-coded" copies of
#   reverse-keyed items; each equals (min + max) - raw exactly (checked), so the
#   copies are not carried. All subscale/total means are not carried.
# Covariates: sex (1 men, 2 women, 3 others: labelled in study 2; study 3
#   has only 1/2), age, education (studies 1-2 code 1-6, study 3 codes 1-5;
#   codes are not labelled in the deposit, so they ship raw, and the merged
#   CS table does not carry education). NOT carried: study 3 job code and job
#   description (free text) and an unlabelled free-text column (sc3_snt7_1).

import sys
import tempfile
import urllib.request
from pathlib import Path

import pandas as pd
import pyreadstat

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import irw_validate  # noqa: E402
from irw_validate._checks import run_qc  # noqa: E402

OUT_DIR = REPO_ROOT / "automated_finding" / "irw_output"
UA = {"User-Agent": "IRW-Finder/1.0"}
FILES = {  # key: (OSF download, local file name)
    "s1": ("https://osf.io/download/f9nwz/", "CSstudy1SPSSdatasetN573shared.sav"),
    "s2": ("https://osf.io/download/d8ne5/", "CSStudy2SPSSN590datasetShared.sav"),
    "s3": ("https://osf.io/download/fm7ga/", "CSstudy3Time1N579spssdatasetShared.sav"),
    "rt": ("https://osf.io/download/ajkmg/", "CSstudy3TestRetestN417.sav"),
}
CS = ([f"CSkind{i}" for i in range(1, 5)] + [f"CScommonhumantiy{i}" for i in range(1, 5)]
      + [f"CSmindfulness{i}" for i in range(1, 5)] + [f"CSindifference{i}" for i in range(1, 5)])


def rng(prefix, n, start=1):
    return [f"{prefix}{i}" for i in range(start, n + 1)]


SCALES = {  # name: (study, items, permitted codes)
    "miyagawa_2024_scs": ("s1", rng("SCselfkindness", 5) + rng("SCselfjudgment", 5)
                          + rng("SCcommonhumanity", 4) + rng("SCisolation", 4)
                          + rng("SCmindfulness", 4) + rng("SCoveridentification", 4), range(1, 6)),
    "miyagawa_2024_fcs": ("s1", rng("FearofSC", 13) + rng("FearofCompassionForOthers", 7)
                          + rng("FearofCompassionFromOthers", 8), range(1, 6)),
    "miyagawa_2024_ceas": ("s1", rng("CompassionForSelf", 7) + rng("CompassionForOthers", 9)
                           + rng("CompassionFromOthers", 10), range(1, 11)),
    "miyagawa_2024_srs18": ("s2", rng("SRS18-", 18), range(0, 4)),
    "miyagawa_2024_panas": ("s2", rng("NegativeAffect", 10) + rng("PositiveAffect", 10), range(1, 7)),
    "miyagawa_2024_swls": ("s2", rng("LifeSatisfaction", 5), range(1, 8)),
    "miyagawa_2024_ihs": ("s2", rng("InterdependentHappiness", 9), range(1, 6)),
    "miyagawa_2024_pwb": ("s2", [f"PWB{i}{s}" for i, s in zip(range(1, 25),
                          ["Growth"] * 4 + ["PurposeInLife"] * 4 + ["Autonomy"] * 4
                          + ["SelfAcceptance"] * 4 + ["EnvironmentalMastery"] * 5
                          + ["PositiveRelationships"] * 3)], range(1, 7)),
    "miyagawa_2024_scs_sf": ("s2", rng("SCselfkindness", 2) + rng("SCselfjudgment", 2)
                             + rng("SCcommonhumanity", 2) + rng("SCisolation", 2)
                             + rng("SCmindfulness", 2) + rng("SCoveridentification", 2), range(1, 6)),
    "miyagawa_2024_iri": ("s3", rng("Empathy", 7) + rng("PerspectiveTaking", 7), range(1, 6)),
    "miyagawa_2024_altruism": ("s3", rng("AltruisimforFamily", 7) + rng("AltruisimforFriends", 7)
                               + rng("AltruisimforStrangers", 7), range(1, 6)),
    "miyagawa_2024_forgiveness": ("s3", rng("ForgivenessofSituationSelf", 9)
                                  + rng("ForgivenessofOthers", 5), range(1, 8)),
    "miyagawa_2024_maas": ("s3", rng("MAASmindfulness", 15), range(1, 7)),
    "miyagawa_2024_goals": ("s3", rng("CompassionateGoals", 6) + rng("SelfimageGoals", 12), range(1, 6)),
    "miyagawa_2024_bidr": ("s3", rng("Self-deception", 12) + rng("ImpressionManipulation", 12), range(1, 8)),
}
COVS = {  # study: {source label: IRW name}
    "s1": {"sex": "cov_sex", "age": "cov_age", "education": "cov_education"},
    "s2": {"SEX": "cov_sex", "AGE": "cov_age", "EDUCATION": "cov_education"},
    "s3": {"sex at time1": "cov_sex", "age at time1": "cov_age",
           "educationattainmentattime1": "cov_education"},
}
IDCOL = {"s1": "ID", "s2": "ID", "s3": "no", "rt": "no"}


def load(key, local_dir=None):
    url, fname = FILES[key]
    if local_dir:
        path = str(Path(local_dir) / fname)
    else:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA)) as r:
            raw = r.read()
        tmp = tempfile.NamedTemporaryFile(suffix=".sav", delete=False)
        tmp.write(raw)
        tmp.close()
        path = tmp.name
    df, meta = pyreadstat.read_sav(path)
    # variable labels carry the English item codes; names are Japanese text
    df = df.rename(columns={c: (meta.column_names_to_labels.get(c) or c) for c in df.columns})
    study = {"s1": 1, "s2": 2, "s3": 3, "rt": 3}[key]
    assert df[IDCOL[key]].is_unique, key
    df.insert(0, "id", (100000 * study + df[IDCOL[key]]).astype(int))
    return df


def melt(df, items, covs):
    long = df.melt(id_vars=["id"] + covs, value_vars=items, var_name="item", value_name="resp")
    long["resp"] = pd.to_numeric(long["resp"], errors="coerce")
    return long.dropna(subset=["resp"])


def finish(name, t, pv, keys=("id", "item")):
    t = t.sort_values(list(keys)).reset_index(drop=True)
    assert not t.duplicated(list(keys)).any(), name
    assert t["id"].nunique() >= 100, name
    assert t["resp"].isin(pv).all(), name
    checks = run_qc(t, permitted_values=pv)
    fails = [(c.name, c.detail) for c in checks if c.status == "fail"]
    assert not fails, (name, fails)
    report = irw_validate.validate_frame(t, label=name, profile="upload",
                                         context={"permitted_values": pv})
    assert report.conforms and not report.errors, \
        (name, [(f.check, f.message) for f in report.errors])
    for f in report.findings:
        print(f"    [{f.severity}] {name} {f.check}: {f.message}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t.to_csv(OUT_DIR / f"{name}.csv", index=False)
    print(f"{name}.csv: rows={len(t)} ids={t['id'].nunique()} "
          f"items={t['item'].nunique()} resp={t['resp'].min():g}-{t['resp'].max():g}")


def convert(argv):
    local = argv[0] if argv else None
    data = {k: load(k, local) for k in FILES}
    for k in ("s1", "s2", "s3"):
        data[k] = data[k].rename(columns=COVS[k])
        for c in ("cov_sex", "cov_education"):
            data[k][c] = data[k][c].astype("Int64")

    # merged CS-J
    parts = []
    for k, study in (("s1", 1), ("s2", 2), ("s3", 3)):
        p = melt(data[k], CS, ["cov_sex", "cov_age"])
        p["wave"], p["cov_study"] = 1, study
        parts.append(p)
    rt = data["rt"]
    t1 = data["s3"].set_index("id")
    assert rt["id"].isin(t1.index).all()
    rt = rt.drop(columns=CS).rename(columns={f"{c}T2": c for c in CS})
    rt = rt.join(t1[["cov_sex", "cov_age"]], on="id")
    p = melt(rt, CS, ["cov_sex", "cov_age"])
    p["wave"], p["cov_study"] = 2, 3
    parts.append(p)
    cs = pd.concat(parts)[["id", "item", "resp", "wave", "cov_sex", "cov_age", "cov_study"]]
    finish("miyagawa_2024_cs", cs, list(range(1, 6)), keys=("id", "wave", "item"))

    for name, (k, items, codes) in SCALES.items():
        covs = ["cov_sex", "cov_age", "cov_education"]
        finish(name, melt(data[k], items, covs)[["id", "item", "resp"] + covs], list(codes))


if __name__ == "__main__":
    convert(sys.argv[1:])
