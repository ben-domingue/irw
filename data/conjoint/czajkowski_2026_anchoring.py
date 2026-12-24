#!/usr/bin/env python3
"""Forest protection in the Tatra National Park and shorter travel time, two choice experiments with one sample in Poland, from
Czajkowski, M., Zawadzki, W., Giergiczny, M., Budzinski, W., & Zawojska, E. (2027). Anchoring and cost vector design in discrete choice experiments:
Testing rational choice, coherent arbitrariness, and discovered preferences. Journal of Environmental Economics and Management, 141, 103436.
https://doi.org/10.1016/j.jeem.2026.103436
Data: Zenodo doi:10.5281/zenodo.25309776, CC BY 4.0. File read: data/TPN_data_all_cleaned.mat (MATLAB v7.3); wording
survey_materials/questionnaire_english_translation.docx; order of the tasks as in tpn_prepare_data.m.
Usage: python3 czajkowski_2026_anchoring.py <dir holding TPN_data_all_cleaned.mat> <output dir>      (needs h5py, numpy, pandas)

Online survey, 2021, 5,917 respondents. Table 1: 12 tasks on the share of the park's forests under passive protection and its yearly cost. Table 2: 8 tasks
on minutes saved on a four-hour weekend trip and the additional cost. Same id in both tables. Each task has one or two new options (by random
treatment) and the status quo, shown with its own levels, so it is a profile; no opt-out.
Treatments (cov_*_treatment 1-6): low, medium, high costs with two new options (1-3), the same with one (4-6).
LEVEL TEXT: English translation of the questionnaire in the deposit; respondents saw Polish. The card also gave the share under active protection, which
is 100% minus the passive share, and is not a separate attribute. profile 3 = status quo.
task = the order shown, from the screen numbers of the cards; where they are incomplete, the number in the file (cov_order_recorded = 0).
Not kept: visits to the Tatra mountains, attitudes, income, region, the open-ended questions on willingness to pay.
"""
import sys
from pathlib import Path
import h5py, numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402

f = h5py.File(Path(sys.argv[1]) / "TPN_data_all_cleaned.mat", "r"); N = 5917
v = lambda k: f[k][()].ravel()
x = pd.DataFrame({k: v(k) for k in ("RID", "CT", "ALT", "ANS", "passive", "time", "cost", "choice_card")}); assert len(x) == N * 60
r = pd.DataFrame({"t6": f["treatment6"][0], "t7": f["treatment7"][0], "male": v("male")[::60], "age": v("age1")[::60], "edu": v("wyksztalcenie"), "car": v("q8")})
assert (x.RID.values == np.repeat(np.arange(1, N + 1), 60)).all() and (x.ALT == np.arange(len(x)) % 3 + 1).all() and (r.t6 == v("treatment")[::60]).all() and (r.t7 == v("treatment")[59::60]).all()
EDU = ["Primary and secondary education", "Basic vocational education", "Secondary vocational education", "General secondary education", "Secondary and post-secondary education",
       "Higher education - bachelor's degree, first-cycle academic diploma", "Higher education - Master's degree, PhD"]


def order(y, tr, name, base):
    """place of each card among the screens of the respondent, and whether all places are recorded and the recorded answer agrees"""
    i = y.RID.astype(int).values - 1; card = y.choice_card.astype(int).values - base; pos = np.full(len(y), np.nan); ans = np.full(len(y), np.nan)
    for t in range(1, 7):
        for c in np.unique(card):
            m = (tr[i] == t) & (card == c); k = name(t, c)
            if m.any(): pos[m] = v(k)[i[m]]; ans[m] = v(k + "_h1_r1")[i[m]]
    s = pd.Series(pos, index=y.index); g = s.groupby(y.RID); ok = (g.transform("nunique") == g.transform("size"))
    return g.rank(), ok, ans


for t, lo, hi, col, a, tr, name, base, n in (
        ("czajkowski_2026_tatra_forests", 1, 12, "passive", "attr_passive_protection", r.t6.values, lambda t, c: f"t6{t}_{c}", 0, 0),
        ("czajkowski_2026_travel_time", 13, 20, "time", "attr_time_saved", r.t7.values, lambda t, c: f"q9_7{t}_{c:02d}", 100, 0)):
    y = x[x.CT.between(lo, hi)].copy(); one = y[y.ALT == 1]; rank, ok, ans = order(one, tr, name, base)
    y = y[y.ANS.notna()]; two = y.RID.astype(int).map(pd.Series(tr, index=range(1, N + 1))) >= 4
    assert ((y.ALT == 2) & two).sum() == 0 and (y.groupby(["RID", "CT"]).size() == np.where(y.groupby(["RID", "CT"]).ALT.nunique() == 2, 2, 3)).all() and (y.groupby(["RID", "CT"]).ANS.sum() == 1).all()
    ch = y[y.ANS == 1].set_index(["RID", "CT"]).ALT.reindex(pd.MultiIndex.from_arrays([one.RID, one.CT])).values
    w2 = tr[one.RID.astype(int).values - 1] >= 4; exp = np.where(w2, np.where(ch == 3, 2, 1), ch); kn = ~np.isnan(ans)
    print(t, "answers recorded", kn.sum(), "agree", (exp[kn] == ans[kn]).mean(), "order known", one.RID[ok].nunique())
    o = pd.DataFrame({"RID": one.RID, "CT": one.CT, "place": rank, "ok": ok}); y = y.merge(o, on=["RID", "CT"], validate="m:1"); i = y.RID.astype(int).values - 1
    assert (y[y.ALT == 3].cost == 0).all() and (y[y.ALT == 3][col] == (45 if col == "passive" else 0)).all()
    d = pd.DataFrame({
        "id": y.RID.astype(int), "task": np.where(y.ok, y.place, y.CT - lo + 1).astype(int), "profile": y.ALT.astype(int), "choice": y.ANS.astype(int),
        a: y[col].astype(int).astype(str) + ("%" if col == "passive" else " min"), "attr_cost": y.cost.astype(int).astype(str) + " PLN",
        "trial_card": y.choice_card.astype(int) - base, "cov_cost_treatment": tr[i].astype(int), "cov_gender": np.where(r.male.values[i] == 1, "male", "female"),
        "cov_age": r.age.values[i].astype(int), "cov_education": pd.Series(r.edu.values[i]).map(dict(enumerate(EDU, 1))), "cov_order_recorded": y.ok.astype(int)})
    if col == "time": d["cov_travel_mode"] = np.where(r.car.values[i] == 1, "by car", "by train")
    d = d.sort_values(["id", "task", "profile"]); print(len(d), d.id.nunique())
    assert not d.filter(like="attr_").isna().any().any() and not d.duplicated(["id", "task", "profile"]).any()
    rep = validate_conjoint_frame(d, label=t); assert rep.ok, rep
    d.to_csv(Path(sys.argv[2]) / f"{t}.csv", index=False)
