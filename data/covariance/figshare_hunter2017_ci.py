"""Covariance family (irw_cov, source = "cov"): early speech and language measures of
children with cochlear implants, in the first and second year after
implantation.

Source: Hunter, C. R., Kronenberger, W. G., Castellanos, I., & Pisoni, D. B. (2017). Early
postimplant speech perception and language skills predict long-term language and
neurocognitive outcomes following pediatric cochlear implantation. Journal of Speech,
Language, and Hearing Research, 60, 2321-2336, https://doi.org/10.1044/2017_JSLHR-H-16-0152.
Matrices: Supplemental Material S1 and S3, figshare, https://doi.org/10.23641/asha.5216200
(CC BY-NC-SA 4.0; the tables carry the same licence).

S2 and S4 are the same matrices controlling for age (partial correlations) and are not
used. The PDFs print n per measure, so a cell's n is the smaller of the two, an upper bound.
The values are hand-entered below; with pdftotext installed the script checks every one of
them, and the n of every measure, against the deposited PDFs.

Modification (2026-12-24): reshaped to the long lower-triangle layout in
data/covariance/README.md. Values unchanged.

Usage: python3 data/covariance/figshare_hunter2017_ci.py <out dir>
"""
import csv
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

NAMES = ["PSI-Sentences", "PSI-Words", "Reynell-Expressive", "Reynell-Receptive", "Mr. Potato Head"]
TABLES = {
    "hunter_2017_cochlearlang5y1": ("8915335", [30, 30, 31, 31, 31], [
        [], [".95"], [".92", ".85"], [".81", ".73", ".94"], [".90", ".77", ".90", ".74"]]),
    "hunter_2017_cochlearlang5y2": ("8915341", [20, 18, 21, 23, 20], [
        [], [".84"], [".69", ".83"], [".62", ".84", ".94"], [".72", ".81", ".83", ".84"]]),
}


def check(url, ns, rows):
    if not shutil.which("pdftotext"):
        print("pdftotext not found: values not compared with the PDF")
        return
    req = urllib.request.Request(url, headers={"User-Agent": "irw-cov-build"})
    with urllib.request.urlopen(req, timeout=300) as r:
        text = subprocess.run(["pdftotext", "-layout", "-", "-"], input=r.read(),
                              capture_output=True, check=True).stdout.decode("utf-8")
    if "controlling" in text:
        raise SystemExit("this is the age-controlled matrix")
    lines = re.findall(r"^([1-5])\. .*?\(n = (\d+)\)(.*)$", text, re.M)
    found = [(int(n), re.findall(r"\.\d\d", rest)) for _, n, rest in lines]
    if found != list(zip(ns, rows)):
        raise SystemExit(f"PDF differs from the values here: {found}")


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for table, (fid, ns, rows) in TABLES.items():
        check(f"https://ndownloader.figshare.com/files/{fid}", ns, rows)
        with open(out / f"{table}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["stat", "var1", "var2", "value", "n"])
            for i, a in enumerate(NAMES):
                for j in range(i):
                    w.writerow(["cor", a, NAMES[j], "0" + rows[i][j], min(ns[i], ns[j])])
                w.writerow(["cor", a, a, 1, ns[i]])
        print(f"wrote {table}.csv: 5 measures, n up to {max(ns)}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 figshare_hunter2017_ci.py <out dir>")
    main(sys.argv[1])
