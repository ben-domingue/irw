"""Ock (2024), "How Dark Is the Core of Dark Personality Traits?": SD3 and CWB-C item responses.

Source: OSF mzvpt, https://osf.io/mzvpt/, file `data_upload.csv` (509 rows, 37 columns:
m1-m9, n1-n9, p1-p9, cwb1-cwb10). Codebook: `codes.docx` on the same node.
Paper: Ock, J. (2024). Journal of Individual Differences, 45(3), 148-155.
DOI 10.1027/1614-0001/a000418.
License: CC BY 4.0, set on the OSF node by the depositor on 2026-11-11 at IRW's request
(outreach_log.csv; verified via the OSF API on 2026-12-17).

Two instruments, so two tables:
  * ock_2024_sd3 -- Short Dark Triad (Jones & Paulhus, 2014): 27 items, m1-m9
    Machiavellianism, n1-n9 narcissism, p1-p9 psychopathy, resp 1-5.
  * ock_2024_cwb -- Counterproductive Work Behavior Checklist (CWB-C; Spector et al., 2010):
    10 items, cwb1-cwb10, resp 1-5.
Item text: not shipped. The SD3 row in the rights register is on hold, and the deposit
carries no wording.

Keying: in the standard SD3 order N2, N6, N8, P2 and P7 are reverse-keyed. Here each of them
correlates positively with the rest of its subscale (0.11 to 0.44), so they appear to be
reverse-scored already; the codebook does not say. Shipped as deposited.

The deposit has no identifier, so id is the row number (1..509). It has no missing cells and
no derived columns. PII: none (37 integer item columns).

    python3 data/ock_2024_dark_triad.py --src <data_upload.csv> -o <out dir>
"""
import argparse
import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from irw_validate import validate_frame  # noqa: E402

SD3 = [f"{s}{i}" for s in "mnp" for i in range(1, 10)]
CWB = [f"cwb{i}" for i in range(1, 11)]
TABLES = {"ock_2024_sd3": SD3, "ock_2024_cwb": CWB}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--src", required=True)
    p.add_argument("-o", "--out-dir", required=True)
    a = p.parse_args()
    d = pd.read_csv(a.src, encoding="utf-8-sig")
    assert list(d.columns) == SD3 + CWB and len(d) == 509, (d.shape, list(d.columns))
    assert d.notna().all().all() and d.isin([1, 2, 3, 4, 5]).all().all()
    d.insert(0, "id", range(1, len(d) + 1))

    out = pathlib.Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for name, cols in TABLES.items():
        df = d.melt("id", cols, "item", "resp").sort_values(["id", "item"], kind="stable")
        df = df.reset_index(drop=True)
        rep = validate_frame(df, label=name, profile="upload")
        for f in rep.findings:
            print(f"  {f.severity}: {f.check}: {f.message}")
        assert rep.ok, "validator errors"
        df.to_csv(out / f"{name}.csv", index=False)
        print(f"{name}: rows={len(df)} ids={df.id.nunique()} items={df['item'].nunique()}")


if __name__ == "__main__":
    main()
