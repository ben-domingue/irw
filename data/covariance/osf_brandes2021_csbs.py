"""Covariance family (irw_cov, source = "cov"): correlation matrices of the Children's Social
Behavior Scale (CSBS) relational aggression subscale, parent and youth report.

Source: Brandes, C. M., Reardon, K. W., Shields, A. N., & Tackett, J. L. (2021). Towards
construct validity of relational aggression: An examination of the Children's Social Behavior
Scale. Psychological Assessment, 33(9), 855-870, https://doi.org/10.1037/pas0001005.
Matrices: OSF, https://osf.io/gpjr9.

Licence: the OSF project states none. Jennifer Tackett gave written permission by email on
2026-12-28; shared as CC BY 4.0, the terms proposed in the request (the reply names no others).

Five tables:
  brandes_2021_csbsitems5       items of the subscale; groups parent, youth
  brandes_2021_csbsconvergent   convergent/discriminant measures; groups parent, youth
  brandes_2021_csbsbigfive6     Big Five Inventory and life events; groups parent, youth
  brandes_2021_csbscriterion    criterion measures; groups parent, youth
  brandes_2021_csbscrossinf     one informant's CSBS with the other's criteria; three groups

Pearson, pairwise deletion (psych::corr.test defaults), with the deposited pairwise n. Two
exceptions, both read from the deposited analysis output (PiAD-2019-Main-Analyses-De-IDed.pdf):
  - the item matrices are printed there (7 decimals) and use complete cases. The number of
    complete cases is not printed, so n is an upper bound: the smallest item n.
  - the pairwise n of the parent Big Five matrix is printed there, not deposited as a file.
A pair of measures never given together (n = 0, NA in the source) is a row with an empty value.
Such a row has no pairwise n, and n must be positive, so it carries the smaller of the two
measures' own n.

Modification (2026-12-28): reshaped to the long lower-triangle layout in
data/covariance/README.md. Values unchanged, copied as text.

Usage: python3 data/covariance/osf_brandes2021_csbs.py <out dir>
"""
import csv
import hashlib
import io
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ITEMS = ["CSBS2", "CSBS5", "CSBS7", "CSBS9", "CSBS11"]
#: Printed in the analysis output, section "Internal Consistency" (pp. 10 and 12).
ITEM_COR = {
    "parent": """1.0000000 0.5777314 0.6596579 0.5958138 0.5378221
                 0.5777314 1.0000000 0.6593698 0.6337582 0.4430609
                 0.6596579 0.6593698 1.0000000 0.6891296 0.5123736
                 0.5958138 0.6337582 0.6891296 1.0000000 0.4896462
                 0.5378221 0.4430609 0.5123736 0.4896462 1.0000000""",
    "youth": """1.0000000 0.3407585 0.4954695 0.3110695 0.3880809
                0.3407585 1.0000000 0.4116621 0.2857152 0.2658185
                0.4954695 0.4116621 1.0000000 0.3645346 0.3585720
                0.3110695 0.2857152 0.3645346 1.0000000 0.2281356
                0.3880809 0.2658185 0.3585720 0.2281356 1.0000000""",
}
#: Smallest item n in Descriptives Parent.csv / Descriptives Youth.csv (CSBS11 in both).
ITEM_N = {"parent": 2998, "youth": 1054}
#: Printed in the analysis output under conv.discp4, "Sample Size".
BFI_PARENT_N = """2617 1067 1067 1067 920 892
                  1067 1067 1067 1067 784 757
                  1067 1067 1067 1067 784 757
                  1067 1067 1067 1067 784 757
                  920 784 784 784 920 892
                  892 757 757 757 892 892"""

#: OSF file id -> sha256
FILES = {
    "9exys": "60e6d73a9691775816fafd41d46de60e93bfff5622f02c90e47337aade7b77a9",
    "gcrf5": "c248d62f897f13085a07b892060a11d40eb0f2b1b7e02ec282559c1be73a6625",
    "swy87": "23a0520bd86a608664ec734a3d399bd8523218c3e12d2ba776b6bcb943ad7dd4",
    "y4e9k": "7f9fe15fe52aed51b57e66adb460a2ab45a5eb9a6db77357d8939f93240682de",
    "tfwcv": "4188e8fa3499d03a4df6dd3e6b2473b8887540384ac734d1bb82892ef7053383",
    "prkb6": "811d0175c156a92cded49f5a9730ea31afe38b9a1b258e419d716be84ae945a1",
    "p2qtv": "f03112d35790c8758af5716a2676b05cd14d52b8676b8730b5184b8e7e7f8277",
    "8ytwq": "6a6e01a43956f5f13170428cba1c7bcd5d86d4df58a040629393239071eafa9e",
    "g9e36": "c0c6aa239887c0b0a848d10372efaf268203bab94ff513f119376dcbad8f2681",
    "ysva7": "11d549eb959ef5a96c07ff7b24e8231375ccaf7a096e05bd02759c43de1b190d",
    "zqh6c": "2f5a8a81378aeb66c362ac2d7e2a675e2a332933267c5ca9664b947f955371fa",
    "dze8j": "ad506291c7449f31c7e708a6a10a00aa6f98dce73031a546300b2e35a1ad1e34",
    "d6kyu": "2cb3538a307b913b64c57d5af21b5e95547f1571311b62264ebdaf5de2d80bad",
    "af4be": "c9b8485b7b4ace11da82ffb5560006f665773b86424e25b15926284ede297a44",
    "z5j29": "e645baefd6397200eaa12cff33d0229eee8dbf26658139b6c6369effa22dfeba",
    "sbngq": "d067f3c588ef3416536e3205c198f6f50308c53b68c5ed97675045ec604e9f98",
    "vumtw": "0789821cfd27c09b32ea9a14e46ab3ec7b5cbb2ca0ef4ef5087185821acd0086",
}
#: table -> [(group, correlation file, n file or None for the printed n)]
TABLES = {
    "brandes_2021_csbsconvergent": [("parent", "9exys", "gcrf5"), ("youth", "swy87", "y4e9k")],
    "brandes_2021_csbsbigfive6": [("parent", "tfwcv", None), ("youth", "prkb6", "p2qtv")],
    "brandes_2021_csbscriterion": [("parent", "8ytwq", "g9e36"), ("youth", "ysva7", "zqh6c")],
    "brandes_2021_csbscrossinf": [
        ("parent csbs, youth criteria 1", "dze8j", "d6kyu"),
        ("parent csbs, youth criteria 2", "af4be", "z5j29"),
        ("youth csbs, parent criteria", "sbngq", "vumtw"),
    ],
}


def fetch(key):
    req = urllib.request.Request(f"https://osf.io/download/{key}/",
                                 headers={"User-Agent": "irw-cov-build"})
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read()
    if hashlib.sha256(raw).hexdigest() != FILES[key]:
        raise SystemExit(f"{key}: the deposited file has changed: check it before rebuilding")
    head, *rows = [r for r in csv.reader(io.StringIO(raw.decode("ascii"))) if r]
    if [r[0] for r in rows] != head[1:]:
        raise SystemExit(f"{key}: row and column names differ")
    return head[1:], [r[1:] for r in rows]


def block(text):
    return [line.split() for line in text.splitlines()]


def cells(where, names, cor, ns):
    """Lower-triangle rows, after checking symmetry, the diagonal and NA against n."""
    out = []
    for i, a in enumerate(names):
        for j in range(i + 1):
            r, n = cor[i][j], int(ns[i][j])
            at = f"{where}: {a}, {names[j]}"
            if n != int(ns[j][i]):
                raise SystemExit(f"{at}: n not symmetric")
            if (r == "NA") != (n == 0) or (r == "NA") != (cor[j][i] == "NA"):
                raise SystemExit(f"{at}: blank cell and n disagree")
            if r == "NA":
                r, n = "", min(int(ns[i][i]), int(ns[j][j]))
            elif abs(float(r) - float(cor[j][i])) > 1e-12 or (i == j and float(r) != 1):
                raise SystemExit(f"{at}: not a correlation matrix")
            out.append(["cor", a, names[j], r, n])
    return out


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(6) as ex:
        got = dict(zip(FILES, ex.map(fetch, FILES)))
    built = {"brandes_2021_csbsitems5": [
        (g, ITEMS, block(ITEM_COR[g]), [[ITEM_N[g]] * 5] * 5) for g in ("parent", "youth")]}
    for table, groups in TABLES.items():
        built[table] = []
        for g, cor, n in groups:
            names, m = got[cor]
            n_names, ns = got[n] if n else (names, block(BFI_PARENT_N))
            if n_names != names:
                raise SystemExit(f"{table} {g}: n and correlation files name different variables")
            built[table].append((g, names, m, ns))
    for table, groups in built.items():
        with open(out / f"{table}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["stat", "var1", "var2", "value", "n", "group"])
            for g, names, m, ns in groups:
                w.writerows(r + [g] for r in cells(f"{table} {g}", names, m, ns))
        print(f"wrote {table}.csv:", "; ".join(f"{g}, {len(v)} variables" for g, v, *_ in groups))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 osf_brandes2021_csbs.py <out dir>")
    main(sys.argv[1])
