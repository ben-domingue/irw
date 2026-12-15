"""Trial-level concreteness ratings for ~63,000 English words (Brysbaert, Warriner &
Kuperman 2014, "Concreteness ratings for 40 thousand generally known English word
lemmas", Behavior Research Methods 46, 904-911, 10.3758/s13428-013-0403-5).

Source: OSF qpmf4, https://osf.io/qpmf4/, `concreteness_trial.rda` (one data frame,
`concreteness.participant`, 2,008,857 rows) and `legend.txt`. The paper's supplement holds
only the per-word means; this deposit holds the Amazon Mechanical Turk trials. The node
carries no licence: the authors (Brysbaert, Kuperman) granted redistribution under CC BY
4.0 by email in November 2026 (licenseinfo/emails/brysbaert_kuperman_wang_2026-11-29.txt).

Raters judged how concrete each word is, 1 (abstract, language-based) to 5 (concrete,
experience-based), or typed n / N for a word they did not know (`legend.txt`). Each
assignment (HIT) was one list of about 300 words plus about 40 calibration words shared
by every list (gas, shirt, milk, ...), so those words have ~6,000 ratings each and the
rest 21-33.

Stimulus-norms shape (irw#2983): id = word, item = `concreteness`, rater = `Worker_code`
(the authors' anonymised code). The file also carries `WorkerId`, the raw MTurk worker
ID, which the legend does not list; it is dropped here and never written. n and N are not
ratings: the row is kept with resp NA and `dontknow` = 1 (0 otherwise). The legend gives
both as "unknown word", and 565 assignments use both, so they are not distinguished. Those
rows also carry `resp_miss` = dont_know (datastandard.md, "Recording why a response is
missing"), which puts the table in the missingness collection.

`trial_hit` numbers the assignments. The rows are not in HIT order and there is no HIT
id, so an assignment is the set of rows sharing worker, `WorkTimeInSeconds`, the three
approval rates and every demographic answer (a missing answer counts as a value); that
gives 6,106 assignments, almost all of 332-339 words. Numbering follows worker then work
time, so it is not chronological. Workers did up to 50+ assignments and some met a word
again in a later one, which trial_hit separates. Eight "assignments" hold 672-678 rows,
two HITs with identical work time and answers that the file cannot pull apart; their
calibration words appear twice under one trial_hit. `trial_repeat` (1, or 2 for the
second such row in file order) keeps both ratings; it is 1 on every other row.

Covariates are as the worker entered them on that assignment (a few workers' answers
differ between assignments): cov_age (ages over 100 or non-numeric blanked), cov_gender,
cov_education (the dropdown's unselected value "Educational Level" blanked), cov_hand,
cov_state_raised (US state lived in most before age 7, as given, including "None" and
"X"), cov_language (language(s), free text as typed; entries that are only digits, such
as ages or a ZIP code typed in the wrong box, blanked). Not carried: WorkerId,
WorkTimeInSeconds and the MTurk approval rates (platform data, not measures of the rater).

The words "true" and "false" are stored as TRUE and FALSE in the .rda (an R logical
coercion); they are restored to lower case, as in the authors' published means file on
the same node, which then matches the 63,039 words here on all 39,954 of its entries.
"Inf" (a calibration word) is as in both files. Several words are strings that CSV
readers turn into missing or boolean values ("null", "none", "true", "false", "Inf");
read `id` as text with NA detection off. About 300 assignments are partial (under 300
words) and are kept.

    python3 data/brysbaert_2014_concreteness.py --src <concreteness_trial.rda> -o <out dir>
"""
import argparse
import pathlib
import sys

import pandas as pd
import pyreadr
import pyreadr._pyreadr_parser

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from irw_validate import validate_frame  # noqa: E402


def _fast_value_labels(self):
    """Drop-in for pyreadr's factor decoding. pyreadr 0.5.x calls DataFrame.replace once per
    factor column; under pandas 3 that stalls for hours on the 63,039-level `Word` factor over
    2M rows. A per-column map from code to label gives the same categories (codes with no
    label, i.e. NA, stay NA)."""
    if not self.value_labels:
        return
    cols = self.df.columns.tolist()
    if self.dim_num > 0:
        dim = self.dim[1] if len(self.dim) > 1 else 1
        pairs = [(x, self.value_labels[0]) for x in range(dim)]
    else:
        pairs = list(self.value_labels.items())
    for i, labels in pairs:
        self.df[cols[i]] = self.df[cols[i]].map(labels).astype("category")


pyreadr._pyreadr_parser.Table._handle_value_labels = _fast_value_labels

TABLE = "brysbaert_2014_concreteness"
KEY = ["Worker_code", "WorkTimeInSeconds", "LifetimeApprovalRate", "Last30DaysApprovalRate",
       "Last7DaysApprovalRate", "Answer.QAge", "Answer.QEducation", "Answer.QGender",
       "Answer.QHand", "Answer.QLang", "Answer.QRaised"]


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--src", required=True)
    p.add_argument("-o", "--out-dir", required=True)
    a = p.parse_args()
    out = pathlib.Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    g = pyreadr.read_r(a.src)["concreteness.participant"]
    assert len(g) == 2008857, len(g)
    # WorkerId is the raw MTurk id; check it maps 1:1 to the anonymised code, then drop it.
    pairs = g[["WorkerId", "Worker_code"]].astype(str).drop_duplicates()
    assert pairs.WorkerId.is_unique and pairs.Worker_code.is_unique
    g = g.drop(columns="WorkerId")
    for c in g.columns:
        if c not in ("WorkTimeInSeconds", "Worker_code"):
            g[c] = g[c].astype(object).where(g[c].notna(), "").astype(str).str.strip()
    g["Worker_code"] = g["Worker_code"].astype(int)

    asg = g[KEY].drop_duplicates().sort_values(KEY).reset_index(drop=True)
    asg["trial_hit"] = range(1, len(asg) + 1)
    g = g.merge(asg, on=KEY, how="left", validate="many_to_one")
    assert g.trial_hit.notna().all()
    print(f"  assignments={len(asg)}")

    rating = g["Rating"]
    assert rating.isin(["1", "2", "3", "4", "5", "n", "N"]).all()
    dk = rating.isin(["n", "N"])
    word = g["Word"].replace({"TRUE": "true", "FALSE": "false"})
    df = pd.DataFrame({
        "id": word,
        "item": "concreteness",
        "resp": pd.to_numeric(rating.where(~dk)),
        "dontknow": dk.astype(int),
        "trial_hit": g["trial_hit"],
    })
    age = pd.to_numeric(g["Answer.QAge"], errors="coerce")
    print(f"  cov_age: {int(((age > 100) | (age.isna() & (g['Answer.QAge'] != ''))).sum())} "
          f"rows blanked (over 100 or non-numeric); {int((age < 18).sum())} rows under 18 kept")
    df["cov_age"] = age.where(age <= 100)
    blank = lambda s, bad: s.where(~s.isin(bad))  # noqa: E731
    df["cov_gender"] = blank(g["Answer.QGender"], [""])
    df["cov_education"] = blank(g["Answer.QEducation"], ["", "Educational Level"])
    df["cov_hand"] = blank(g["Answer.QHand"], [""])
    df["cov_state_raised"] = blank(g["Answer.QRaised"], [""])
    lang = g["Answer.QLang"]
    df["cov_language"] = lang.where(~(lang.eq("") | lang.str.fullmatch(r"\d+")))
    df["rater"] = g["Worker_code"]

    big = asg.trial_hit[g.groupby("trial_hit").size().reindex(asg.trial_hit).values > 400]
    print(f"  assignments over 400 rows (merged HITs): {len(big)}")
    df["trial_repeat"] = df.groupby(["id", "trial_hit"]).cumcount() + 1   # file order
    rep2 = df.trial_repeat > 1
    assert df.loc[rep2, "trial_hit"].isin(big).all() and df.trial_repeat.max() == 2
    print(f"  trial_repeat = 2 rows (merged HITs): {int(rep2.sum())}")
    df["resp_miss"] = pd.Series(pd.NA, index=df.index, dtype="string")
    df.loc[df["dontknow"].eq(1), "resp_miss"] = "dont_know"
    cols = ["id", "item", "resp", "dontknow", "resp_miss", "trial_hit", "trial_repeat", "cov_age",
            "cov_gender", "cov_education", "cov_hand", "cov_state_raised", "cov_language",
            "rater"]
    df = df[cols].sort_values(["id", "rater", "trial_hit", "trial_repeat"]).reset_index(drop=True)
    assert not df.duplicated(["id", "item", "trial_hit", "trial_repeat"]).any()

    rep = validate_frame(df, label=TABLE, profile="upload")
    for f in rep.findings:
        print(f"  {f.severity}: {f.check}: {f.message}")
    assert rep.ok, "validator errors"
    path = out / f"{TABLE}.csv"
    df.to_csv(path, index=False)

    back = pd.read_csv(path, dtype={"id": str}, keep_default_na=False, usecols=["id"])
    assert back.id.nunique() == g["Word"].nunique() == 63039
    print(f"{TABLE}: rows={len(df)} words={df.id.nunique()} raters={df.rater.nunique()} "
          f"dontknow_rows={int(df.dontknow.sum())} resp={df.resp.min()}-{df.resp.max()}")


if __name__ == "__main__":
    main()
