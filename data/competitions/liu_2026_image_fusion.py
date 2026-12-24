"""Which of two fused infrared-visible images is better: 25 fusion methods on 21 scenes.

Source: https://doi.org/10.5281/zenodo.24748852 (v2), `LPIFM_data_and_configs.zip`, file
preference_dataset_vifb/VIFB_labels_all_images_all_methods_pairwise.json. Licence of the
labels: CC BY-NC-SA 4.0 (the record, and LICENSE_DATA_CC-BY-NC-SA-4.0.txt in the zip).
Paper: Liu et al. (2026), arXiv 2608.01301.

Every pair of the 25 methods is compared once on each scene (300 x 21 = 6,300). Three
image-fusion researchers labelled the full set; the released label is their majority vote,
"with expert adjudication resolving three-way disagreements" (ANNOTATION_PROTOCOL.md).

Columns beyond the standard: scene.

Choices:
- The contestants are the methods, the folder in a_path / b_path; the scene is the file name.
- One row is one released label, not one person's vote. There is no `rater` column because
  the deposit does not give the three votes.
- label 0 = A better, 1 = B better, 2 = tie; score_a/score_b are 1/0, 0/1, 0.5/0.5.
- No homefield column. agent_a is only the method listed first in the source's fixed order
  of methods; the images were shown "in randomized order" and the side is not released.
- The file VIFB_labels_full_labels.json is the same labels in both directions plus made-up
  same-method ties, and the EVAFusion labels are computed from scores; neither is used.

Usage: python3 liu_2026_image_fusion.py <dir holding the json> <output dir>
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

TABLE = "liu_2026_image_fusion"
OUTCOME = {0: ("agent_a", 1, 0), 1: ("agent_b", 0, 1), 2: ("draw", 0.5, 0.5)}


def main(raw, out):
    d = json.loads((Path(raw) / "VIFB_labels_all_images_all_methods_pairwise.json").read_text(encoding="utf-8"))
    rows = []
    for r in d:
        (a, sa), (b, sb) = r["a_path"].split("/"), r["b_path"].split("/")
        assert sa == sb and a != b
        rows.append([a, b, *OUTCOME[r["label"]], sa.rsplit(".", 1)[0]])
    methods, scenes = {m for r in rows for m in r[:2]}, {r[5] for r in rows}
    assert (len(rows), len(methods), len(scenes)) == (6300, 25, 21)
    assert len({(frozenset(r[:2]), r[5]) for r in rows}) == 6300
    print(f"{TABLE}: {len(rows)} rows, {dict(Counter(r[2] for r in rows))}")
    with open(Path(out) / f"{TABLE}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["agent_a", "agent_b", "winner", "score_a", "score_b", "scene"])
        w.writerows(rows)


if __name__ == "__main__":
    main(*sys.argv[1:3])
