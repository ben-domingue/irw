"""Age-of-acquisition ratings for 3,999 English multiword expressions (Green, Brysbaert, Wu
& Kong 2026, Behavior Research Methods 59, 13, 10.3758/s13428-026-03257-w).

Source: OSF 9gsx4 (reached through the paper's view-only link, https://tinyurl.com/3e828fj8),
`Prolific Raw Data Aggregated/All_Lists_Long_Format_Aggregated_OSF.csv`, version of
2026-12-14 (md5 62393a9d96a0e0583f4f155231573131), one row per rater x expression, with
columns Participant, Response, OriginalCondition (the expression) and SourceFile (the list).
Redistribution under CC BY 4.0 was granted by email by the first author (C. Green,
2026-12-13 and 2026-12-14); the OSF licence field was still empty on 2026-12-14. Earlier
copies of the file carry other participant codes and a `Condition` column, which the author
says is a reshaping index and not presentation order; do not build from them.

96 US-based native speakers recruited on Prolific each rated one of eight lists of 500
expressions (12 raters per list), typing an age in years, decimals allowed: "your estimate
of when you would have first understood it if somebody had used it in front of you, even if
you did not use, read, or write it at the time." List 2 has 499 expressions because the
authors merged one duplicated target by averaging its two ratings.

Stimulus-norms shape (irw#2983): id = expression, item = aoa, resp = age in years,
rater = the deposit's (random) participant code, trial_list = list 1-8.
  * 826 blank responses are kept as rows with resp NA. The form had no don't-know option,
    so what a blank means is not recorded.
  * 16 typed ages above 77, the age of the oldest rater (paper, Table 1), are impossible
    for every rater and are set to NA. Their values, 87 to 1212, are in IMPOSSIBLE below.
  * Nothing else is trimmed. Ages of 0 (15) and late ages are kept as typed. The authors'
    published means use a further 3-SD residual trim (ICC_stimulus_long.R on the node).
  * The one HTML entity in the expressions ("R &amp; R") is decoded.
Only the human ratings are built; the GPT estimates on the node are model output. The node
has no rater covariates.

    python3 data/green_2026_aoa_mwe.py --src <All_Lists_Long_Format_Aggregated_OSF.csv> -o <out dir>
"""
import argparse
import html
import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from irw_validate import validate_frame  # noqa: E402

TABLE = "green_2026_aoa_mwe"
OLDEST_RATER = 77
IMPOSSIBLE = [87, 88, 95, 96, 110, 114, 122, 122, 122, 122, 133, 144, 155, 644, 810, 1212]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--src", required=True)
    p.add_argument("-o", "--out-dir", required=True)
    a = p.parse_args()
    out = pathlib.Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    g = pd.read_csv(a.src, dtype=str, keep_default_na=False)
    assert list(g.columns) == ["Participant", "Response", "OriginalCondition", "SourceFile"]
    assert len(g) == 47988, len(g)
    resp = pd.to_numeric(g.Response.replace("", None), errors="raise")
    assert int(resp.isna().sum()) == 826
    impossible = resp > OLDEST_RATER
    assert sorted(resp[impossible]) == IMPOSSIBLE
    df = pd.DataFrame({
        "id": g.OriginalCondition.map(html.unescape),
        "item": "aoa",
        "resp": resp.where(~impossible),
        "trial_list": g.SourceFile.str.extract(r"^List (\d)\.xlsx$")[0].astype(int),
        "rater": g.Participant,
    })
    assert df.id.nunique() == 3999 and df.rater.nunique() == 96
    assert not df.duplicated(["id", "rater"]).any()
    assert (df.groupby("rater").trial_list.nunique() == 1).all()
    df = df.sort_values(["id", "rater"]).reset_index(drop=True)

    rep = validate_frame(df, label=TABLE, profile="upload")
    for f in rep.findings:
        print(f"  {f.severity}: {f.check}: {f.message}")
    assert rep.ok, "validator errors"
    df.to_csv(out / f"{TABLE}.csv", index=False)
    print(f"{TABLE}: rows={len(df)} expressions={df.id.nunique()} raters={df.rater.nunique()} "
          f"resp_na={int(df.resp.isna().sum())} resp={df.resp.min()}-{df.resp.max()}")


if __name__ == "__main__":
    main()
