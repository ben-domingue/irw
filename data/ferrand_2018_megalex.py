#!/usr/bin/env python3
# MEGALEX: visual and auditory lexical decision on French words and
# pseudowords, trial level. Two tables, one per modality; different people.
# Ferrand, L., Meot, A., Spinelli, E., New, B., Pallier, C., Bonin, P., Dufau,
# S., Mathot, S., & Grainger, J. (2018). MEGALEX: A megastudy of visual and
# auditory word recognition. Behavior Research Methods, 50(3), 1285-1307.
# doi:10.3758/s13428-017-0943-1
# Data: OSF https://osf.io/7z6th, "By trials Auditory & Visual-MEGALEX.zip" ->
# Visual.WpuispW.essais_ElTec.txt and Auditory.WpuispW.essais_ElTec.txt
# (semicolon-separated, UTF-8). Despite the folder name these hold both word
# ("w") and pseudoword ("p") trials. The separate pseudoword files on the
# project (vp./ap.essais_ElTec&Seuils.txt) are a subset of the "p" rows here
# with RTs trimmed to 300-2000 ms (every one of their rows matches a row here
# on subject, block and trial, with the same string, accuracy and RT), so they
# are not used.
# The OSF project sets no licence. Ludovic Ferrand gave written permission by
# email (2026-11-30) to share the data through the IRW under CC BY 4.0 with a
# citation and link to the papers and deposit (licenseinfo/emails/
# ferrand_flp_megalex_2026-11-30.txt). Lexical decision wave, #1428.
# Visual has 96 people, under the general floor but over the 50-person floor
# for lexical decision (Ben, 2026-11-27).
#
# Both files have a leading row-name column that the header does not name, so
# they are read with index_col=0 (otherwise every column shifts by one).
# Values are padded with spaces (skipinitialspace).
#
# Layout (person-first):
#   id   = `subject` (visual and auditory are different people; the codes are
#          separate numberings)
#   item = `target`, the string shown (visual) or the spelling of the spoken
#          stimulus (auditory); pseudowords are items
#   resp = `correct`
#   rt   = `rt` / 1000 in seconds, as recorded (not trimmed; 7,218 visual and
#          527 auditory RTs are under 100 ms)
#   trial_block  = `block`
#   trial_number = `trial_num_block`, trial within the block
#   trial_repeat = `repetition` (visual only, 0/1): 1 on 1,029 trials that
#          repeat a string the person saw earlier
#   itemcov_lexicality = word / nonword (`category` w / p)
# Not carried: `numinit` (visual), a unique row number in the authors' file.
#
# Usage: python3 ferrand_2018_megalex.py <dir with the two .essais_ElTec.txt> <out_dir>
import os
import sys

import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from irw_validate._checks import run_qc  # noqa: E402

src = sys.argv[1] if len(sys.argv) > 1 else "."
out_dir = sys.argv[2] if len(sys.argv) > 2 else "."


def build(fname, name, n_rows, n_ids):
    d = pd.read_csv(os.path.join(src, fname), sep=";", index_col=0, skipinitialspace=True,
                    keep_default_na=False, na_values=[""], low_memory=False)
    assert len(d) == n_rows and d.subject.nunique() == n_ids, (len(d), d.subject.nunique())
    assert d.correct.isin([0, 1]).all() and d.rt.notna().all() and (d.rt > 0).all()
    assert d.category.isin(["w", "p"]).all()
    assert (d.groupby("target").category.nunique() == 1).all()
    assert not d.duplicated(["subject", "block", "trial_num_block"]).any()
    out = pd.DataFrame({
        "id": d.subject.astype(int),
        "item": d.target.astype(str),
        "resp": d.correct.astype(int),
        "rt": (d.rt / 1000).round(6),
        "trial_block": d.block.astype(int),
        "trial_number": d.trial_num_block.astype(int),
    })
    if "repetition" in d:
        assert d.repetition.isin([0, 1]).all()
        out["trial_repeat"] = d.repetition.astype(int)
    out["itemcov_lexicality"] = d.category.map({"w": "word", "p": "nonword"})
    out = out.sort_values(["id", "trial_block", "trial_number"]).reset_index(drop=True)

    _checks = run_qc(out)
    _fails = [(c.name, c.detail) for c in _checks if c.status == "fail"]
    assert not _fails, _fails
    for _c in _checks:
        if _c.status == "warn":
            print(f"  [qc warn] {_c.name}: {_c.detail[:120]}")
    os.makedirs(out_dir, exist_ok=True)
    out.to_csv(os.path.join(out_dir, name + ".csv"), index=False)
    print(f"{name}: rows={len(out)} ids={out.id.nunique()} items={out.item.nunique()} "
          f"words={out.item[out.itemcov_lexicality == 'word'].nunique()} "
          f"resp_mean={out.resp.mean():.3f} rt={out.rt.min():.5f}-{out.rt.max():.3f}")


build("Visual.WpuispW.essais_ElTec.txt", "ferrand_2018_megalex_visual", 2596095, 96)
build("Auditory.WpuispW.essais_ElTec.txt", "ferrand_2018_megalex_auditory", 1669585, 101)
